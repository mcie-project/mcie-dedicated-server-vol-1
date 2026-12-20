#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
MCIE ARK Server Manager — panneau web de configuration d'un serveur ARK: Survival Evolved (Debian 13).
Aucune dépendance : Python 3.9+ et sa bibliothèque standard uniquement.

  python3 app.py --setup --ark-dir /home/ark/arkserver   # première configuration
  python3 app.py --set-password                          # changer le mot de passe
  python3 app.py                                          # lancer le panneau
"""
import argparse
import base64
import datetime
import getpass
import hashlib
import hmac
import json
import os
import re
import secrets
import shlex
import shutil
import socket
import struct
import subprocess
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

VERSION = "1.0.7"
PRODUCT = "MCIE ARK Server Manager"
BASE = Path(__file__).resolve().parent
DATA = Path(os.environ.get("MCIE_ARK_DATA", "/var/lib/mcie-ark"))
CONF_PATH = Path(os.environ.get("MCIE_ARK_CONF", "/etc/mcie-ark/panel.json"))
INSTALL_CONF = Path("/etc/mcie-ark/install.conf")
LAUNCH_PATH = DATA / "launch.json"
ARK_APPID = "376030"
FILES = {"gus": "GameUserSettings.ini", "game": "Game.ini"}

DEFAULT_CONF = {
    "listen": "0.0.0.0",
    "port": 9090,
    "user": "admin",
    "password_hash": "",
    "salt": "",
    "ark_dir": "/home/ark/arkserver",
    "steamcmd": "/usr/games/steamcmd",
    "service": "ark-server",
    "use_sudo": True,
}

DEFAULT_LAUNCH = {
    "launch": {
        "map": "TheIsland", "customMap": "", "port": 7777, "queryPort": 27015,
        "rcon": True, "rconPort": 27020, "multihome": "", "altSaveDir": "",
        "noBattlEye": True, "crossplay": False, "clusterId": "", "clusterDir": "",
        "noTransferFromFiltering": False, "forceCaveFlyers": False,
        "automanagedmods": False, "gameLog": False, "extra": "",
    },
    "args": ["TheIsland?listen?Port=7777?QueryPort=27015?RCONEnabled=True?RCONPort=27020",
             "-server", "-log", "-NoBattlEye"],
}


# ---------------------------------------------------------------- configuration
def load_conf():
    c = dict(DEFAULT_CONF)
    if CONF_PATH.exists():
        c.update(json.loads(CONF_PATH.read_text("utf-8")))
    return c


def save_conf(c):
    CONF_PATH.write_text(json.dumps(c, indent=2), "utf-8")
    os.chmod(CONF_PATH, 0o600)


def hash_pw(pw, salt_hex):
    return hashlib.pbkdf2_hmac("sha256", pw.encode("utf-8"), bytes.fromhex(salt_hex), 200_000).hex()


CONF = load_conf()
AUTH_CACHE = set()
UPDATE = {"running": False, "started": None}
LOCK = threading.Lock()


def ark_dir():
    return Path(CONF["ark_dir"])


def cfg_dir():
    return ark_dir() / "ShooterGame" / "Saved" / "Config" / "LinuxServer"


def read_text(p):
    try:
        return p.read_text("utf-8", errors="replace")
    except FileNotFoundError:
        return ""


def tail(p, max_bytes=60_000, lines=250):
    try:
        with open(p, "rb") as f:
            f.seek(0, 2)
            size = f.tell()
            f.seek(max(0, size - max_bytes))
            data = f.read().decode("utf-8", errors="replace")
        return "\n".join(data.splitlines()[-lines:])
    except FileNotFoundError:
        return ""


def ini_get(text, key):
    m = re.search(r"^\s*" + re.escape(key) + r"\s*=\s*(.*?)\s*$", text, re.M | re.I)
    return m.group(1) if m else None


# ---------------------------------------------------------------- système
def sysinfo():
    info = {"cpus": os.cpu_count() or 1}
    try:
        mem = {}
        for line in open("/proc/meminfo"):
            k, v = line.split(":", 1)
            mem[k] = int(v.split()[0]) * 1024
        info["ramTotal"] = mem.get("MemTotal", 0)
        info["ramAvailable"] = mem.get("MemAvailable", 0)
        info["swapTotal"] = mem.get("SwapTotal", 0)
    except OSError:
        pass
    try:
        target = ark_dir() if ark_dir().exists() else Path("/")
        du = shutil.disk_usage(target)
        info["diskTotal"], info["diskFree"] = du.total, du.free
    except OSError:
        pass
    try:
        info["load"] = os.getloadavg()[0]
    except OSError:
        pass
    # mémoire réellement utilisée par le processus ARK
    rc, out = run(["systemctl", "show", "-p", "MemoryCurrent", "--value", CONF["service"]], 5)
    if rc == 0 and out.strip().isdigit():
        info["arkMemory"] = int(out.strip())
    return info


def install_info():
    res = {}
    try:
        for line in INSTALL_CONF.read_text("utf-8").splitlines():
            if "=" in line and not line.lstrip().startswith("#"):
                k, v = line.split("=", 1)
                res[k.strip()] = v.strip().strip('"')
    except OSError:
        pass
    return res


# ---------------------------------------------------------------- systemd
def run(cmd, timeout=60):
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
        return p.returncode, (p.stdout + p.stderr).strip()
    except FileNotFoundError as e:
        return 127, str(e)
    except subprocess.TimeoutExpired:
        return 124, "Délai dépassé"


def systemctl(action):
    cmd = ["systemctl", action, CONF["service"]]
    if CONF.get("use_sudo") and os.geteuid() != 0:
        cmd = ["sudo", "-n"] + cmd
    return run(cmd, 200)


def service_state():
    rc, out = run(["systemctl", "is-active", CONF["service"]], 10)
    return (out.splitlines() or ["unknown"])[-1].strip() if rc != 127 else "unknown"


def is_running():
    return service_state() in ("active", "activating", "reloading", "deactivating")


# ---------------------------------------------------------------- lancement
def load_launch():
    if LAUNCH_PATH.exists():
        try:
            return json.loads(LAUNCH_PATH.read_text("utf-8"))
        except ValueError:
            pass
    return json.loads(json.dumps(DEFAULT_LAUNCH))


# ---------------------------------------------------------------- réseau : diagnostic « délai dépassé »
def local_ip():
    """Adresse IPv4 principale de la machine (aucun paquet n'est envoyé)."""
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.connect(("192.0.2.1", 9))
            return s.getsockname()[0]
    except OSError:
        return ""


def has_default_route():
    try:
        with open("/proc/net/route") as f:
            return any(len(l.split()) > 2 and l.split()[1] == "00000000" for l in f.read().splitlines()[1:])
    except OSError:
        return True


def wait_network(max_wait=120, host="api.steampowered.com"):
    """Au démarrage de la machine, attend l'adresse IP, la passerelle et le DNS.
    Sans cela, le jeu démarre avant le réseau : sa connexion aux services en ligne
    (Steam, Epic, Cfx.re) échoue et les joueurs obtiennent « délai dépassé »."""
    end = time.time() + max_wait
    while time.time() < end:
        ip = local_ip()
        if ip and not ip.startswith("127.") and has_default_route():
            try:
                socket.getaddrinfo(host, 443)
                return True
            except OSError:
                pass
        time.sleep(2)
    print(f"Réseau non prêt après {max_wait} s : démarrage quand même.", flush=True)
    return False


def listening_ports():
    """Ports TCP/UDP à l'écoute sur la machine : {("tcp", 26900), ("udp", 26900), …}."""
    res = set()
    try:
        out = subprocess.run(["ss", "-H", "-lntu"], capture_output=True, text=True, timeout=5).stdout
    except (OSError, subprocess.TimeoutExpired):
        return None
    for line in out.splitlines():
        f = line.split()
        if len(f) >= 5:
            try:
                res.add((f[0].lower(), int(f[4].rsplit(":", 1)[1])))
            except (ValueError, IndexError):
                pass
    return res


def ensure_steamclient(fallback=(), targets=()):
    """Les serveurs Steam sous Linux cherchent steamclient.so dans ~/.steam/sdk64 (et sdk32).
    S'il manque : « SteamAPI_Init() failed », le serveur tourne mais n'accepte pas les
    joueurs Steam, qui restent bloqués jusqu'au « délai dépassé »."""
    home = Path(os.environ.get("HOME") or Path.home())
    done = []
    for arch, sdk in (("linux64", "sdk64"), ("linux32", "sdk32")):
        sdk_dir = home / ".steam" / sdk
        src = None
        for base in (home / ".local/share/Steam/steamcmd", home / ".steam/steamcmd", home / ".local/share/Steam",
                     home / ".steam/steam", home / "Steam", home / "steamcmd"):
            cand = base / arch / "steamclient.so"
            if cand.is_file() and cand.resolve().parent != sdk_dir.resolve():
                src = cand
                break
        if src is None and arch == "linux64":
            src = next((Path(c) for c in fallback if Path(c).is_file()), None)
        if src is None:
            continue
        dst = sdk_dir / "steamclient.so"
        try:
            # ~/.steam/sdk64 peut être un lien vers le dossier de SteamCMD : on n'y touche pas s'il est valide
            if sdk_dir.is_symlink() and dst.is_file():
                pass
            elif not dst.is_file() or dst.stat().st_size != src.stat().st_size:
                sdk_dir.mkdir(parents=True, exist_ok=True)
                if dst.is_symlink() or dst.exists():
                    dst.unlink()
                shutil.copy2(src, dst)
                done.append(str(dst))
            if arch == "linux64":
                for t in map(Path, targets):
                    if t.parent.is_dir() and not t.exists():
                        shutil.copy2(src, t)
                        done.append(str(t))
        except OSError as e:
            print(f"steamclient.so : copie impossible vers {dst} ({e})", flush=True)
    return done


def steamclient_ok():
    home = Path(os.environ.get("HOME") or Path.home())
    return (home / ".steam" / "sdk64" / "steamclient.so").is_file()


def net_status(expected, log_text, problems_re, starting_msg):
    """Diagnostic affiché dans le tableau de bord : ports réellement à l'écoute et erreurs du journal."""
    lst = listening_ports()
    running = is_running()
    ports = [{"proto": pr.upper(), "port": po, "ouvert": None if lst is None else (pr, po) in lst} for pr, po in expected]
    problems = []
    for rx, msg in problems_re:
        if re.search(rx, log_text or "", re.I | re.M) and msg not in problems:
            problems.append(msg)
    if not running:
        problems.insert(0, "Le serveur est arrêté : démarrez-le, sinon les joueurs obtiennent « délai dépassé ».")
    elif lst is not None and not all(p["ouvert"] for p in ports):
        problems.insert(0, starting_msg)
    return {"ipLocale": local_ip(), "ports": ports, "problemes": problems, "enMarche": running,
            "pret": running and lst is not None and all(p["ouvert"] for p in ports) and not problems}


PROBLEMS_ARK = [
    (r"SteamAPI_Init\(\) failed|\[S_API FAIL\]|steamclient\.so.*(not found|cannot open)",
     "Steam ne s'est pas initialisé (steamclient.so introuvable) : les joueurs ne peuvent pas entrer. "
     "Redémarrez le serveur : le panneau répare ce fichier avant chaque démarrage."),
    (r"Address already in use|could not bind|failed to bind",
     "Un port du jeu est déjà utilisé par un autre programme (deux serveurs sur le même port ?)."),
    (r"Too many open files",
     "Limite de fichiers ouverts atteinte : relancez « sudo sh install.sh » pour réinstaller le service."),
]


def game_ports():
    l = load_launch().get("launch", {})
    try:
        port, query = int(l.get("port", 7777)), int(l.get("queryPort", 27015))
    except (TypeError, ValueError):
        port, query = 7777, 27015
    return [("udp", port), ("udp", port + 1), ("udp", query)]


def net_diag():
    _, journal = run(["journalctl", "-u", CONF["service"], "-n", "600", "--no-pager", "-o", "cat"], 15)
    # seules les lignes depuis le dernier démarrage comptent
    m = list(re.finditer(r"(?m)^.*(Started|Démarr).*$", journal))
    return net_status(game_ports(), journal[m[-1].start():] if m else journal, PROBLEMS_ARK,
                      "ARK charge la carte (5 à 15 minutes au démarrage) : les ports du jeu s'ouvrent à la fin. "
                      "Une connexion avant donne « délai dépassé ».")


def effective_args(args):
    """Arguments réellement passés au serveur.

    ARK réécrit GameUserSettings.ini à chaque arrêt et peut ignorer certaines valeurs du
    fichier : le nom (SessionName) et le nombre de joueurs (MaxPlayers) sont donc aussi
    passés sur la ligne de commande, qui est prioritaire (comme le fait arkmanager).
    L'adresse d'écoute (MultiHome) est fixée sur l'adresse principale de la machine pour
    éviter que le serveur apparaisse en double dans la liste LAN.
    """
    args = list(args)
    gus = read_text(cfg_dir() / FILES["gus"])
    name = (ini_get(gus, "SessionName") or "").replace("?", "").replace('"', "").strip()
    mp = (ini_get(gus, "MaxPlayers") or "").strip()
    parts = args[0].split("?")
    keep = [x for x in parts[1:] if x and not re.match(r"(?i)(SessionName|MaxPlayers)=", x)]
    if name:
        keep.append("SessionName=" + name)
    if mp.isdigit() and int(mp) > 0:
        keep.append("MaxPlayers=" + mp)
    if not any(re.match(r"(?i)MultiHome=", x) for x in keep):
        ip = local_ip()
        if ip and not ip.startswith("127."):
            keep.insert(1 if keep[:1] == ["listen"] else 0, "MultiHome=" + ip)
            if not any(a.upper().startswith("-MULTIHOME=") for a in args):
                args.append("-MULTIHOME=" + ip)
    args[0] = "?".join([parts[0]] + keep)
    return args


def write_start_script(args):
    exe_dir = ark_dir() / "ShooterGame" / "Binaries" / "Linux"
    cmd = "exec ./ShooterGameServer " + " ".join(shlex.quote(a) for a in effective_args(args))
    script = (
        "#!/bin/sh\n"
        "# Généré par MCIE ARK Server Manager — modifiez plutôt l'onglet « Lancement » du panneau.\n"
        f"cd {shlex.quote(str(exe_dir))} || exit 1\n"
        f"{cmd}\n"
    )
    DATA.mkdir(parents=True, exist_ok=True)
    p = DATA / "start.sh"
    p.write_text(script, "utf-8")
    p.chmod(0o755)


def save_launch(obj):
    args = obj.get("args")
    if not isinstance(args, list) or not args or not all(isinstance(a, str) for a in args):
        raise ValueError("Arguments de lancement invalides")
    if any(ch in a for a in args for ch in "\n\r\0"):
        raise ValueError("Caractère interdit dans les arguments")
    DATA.mkdir(parents=True, exist_ok=True)
    LAUNCH_PATH.write_text(json.dumps(obj, indent=2, ensure_ascii=False), "utf-8")
    write_start_script(args)


# ---------------------------------------------------------------- RCON (protocole Source)
def _recvall(s, n):
    buf = b""
    while len(buf) < n:
        chunk = s.recv(n - len(buf))
        if not chunk:
            raise ConnectionError("Connexion RCON fermée")
        buf += chunk
    return buf


def rcon(command, timeout=6):
    launch = load_launch().get("launch", {})
    if not launch.get("rcon", True):
        raise RuntimeError("RCON désactivé dans l'onglet Lancement")
    port = int(launch.get("rconPort", 27020))
    pw = ini_get(read_text(cfg_dir() / FILES["gus"]), "ServerAdminPassword")
    if not pw:
        raise RuntimeError("Aucun mot de passe admin (ServerAdminPassword) défini")
    with socket.create_connection(("127.0.0.1", port), timeout=timeout) as s:
        def send(pid, ptype, body):
            b = body.encode("utf-8") + b"\x00\x00"
            s.sendall(struct.pack("<iii", len(b) + 8, pid, ptype) + b)

        def recv():
            size = struct.unpack("<i", _recvall(s, 4))[0]
            data = _recvall(s, size)
            pid, ptype = struct.unpack("<ii", data[:8])
            return pid, ptype, data[8:-2].decode("utf-8", errors="replace")

        send(1, 3, pw)
        pid, ptype, _ = recv()
        if ptype == 0:  # certains serveurs envoient d'abord une réponse vide
            pid, ptype, _ = recv()
        if pid == -1:
            raise RuntimeError("Mot de passe RCON refusé")
        send(2, 2, command)
        _, _, body = recv()
        return body.strip()


# ---------------------------------------------------------------- actions
def backup_configs():
    ts = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
    dest = DATA / "backups" / ts
    copied = False
    for name in FILES.values():
        src = cfg_dir() / name
        if src.exists():
            dest.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dest / name)
            copied = True
    root = DATA / "backups"
    if root.exists():
        for old in sorted(root.iterdir())[:-40]:
            shutil.rmtree(old, ignore_errors=True)
    return ts if copied else None


def list_backups():
    root = DATA / "backups"
    if not root.exists():
        return []
    return sorted((d.name for d in root.iterdir() if d.is_dir()), reverse=True)


def graceful_stop():
    if not is_running():
        return "déjà arrêté"
    try:
        rcon("saveworld")
        time.sleep(3)
    except Exception:
        pass
    rc, out = systemctl("stop")
    if rc != 0:
        raise RuntimeError("Arrêt impossible : " + out)
    return "arrêté"


PENDING = DATA / "en-attente"


def write_configs(gus, game, pending=False):
    """Écrit la configuration. Si le serveur tourne (pending=True), une copie est gardée :
    ARK réécrit ses fichiers en s'arrêtant, la copie est réappliquée juste avant le
    prochain démarrage (prepare_start)."""
    cfg_dir().mkdir(parents=True, exist_ok=True)
    backup = backup_configs()
    (cfg_dir() / FILES["gus"]).write_text(gus, "utf-8")
    (cfg_dir() / FILES["game"]).write_text(game, "utf-8")
    if pending:
        PENDING.mkdir(parents=True, exist_ok=True)
        (PENDING / FILES["gus"]).write_text(gus, "utf-8")
        (PENDING / FILES["game"]).write_text(game, "utf-8")
    else:
        shutil.rmtree(PENDING, ignore_errors=True)
    return backup


def prepare_start():
    """Lancé par systemd juste avant chaque démarrage (ExecStartPre)."""
    applied = False
    wait_network()  # l'adresse MultiHome et la connexion à Steam ont besoin du réseau
    for f in ensure_steamclient():
        print(f"steamclient.so installé : {f}", flush=True)
    if PENDING.is_dir():
        cfg_dir().mkdir(parents=True, exist_ok=True)
        for name in FILES.values():
            if (PENDING / name).exists():
                shutil.copy2(PENDING / name, cfg_dir() / name)
                applied = True
        shutil.rmtree(PENDING, ignore_errors=True)
    write_start_script(load_launch()["args"])
    return applied


def do_update():
    log = DATA / "update.log"
    try:
        with open(log, "w", encoding="utf-8") as f:
            f.write(f"=== Mise à jour ARK ({ARK_APPID}) — {datetime.datetime.now():%d/%m/%Y %H:%M} ===\n")
            f.flush()
            p = subprocess.Popen(
                [CONF["steamcmd"], "+force_install_dir", str(ark_dir()), "+login", "anonymous",
                 "+app_update", ARK_APPID, "validate", "+quit"],
                stdout=f, stderr=subprocess.STDOUT)
            p.wait()
            f.write(f"\n=== Terminé (code {p.returncode}) ===\n")
    except Exception as e:
        with open(log, "a", encoding="utf-8") as f:
            f.write(f"\nERREUR : {e}\n")
    finally:
        UPDATE["running"] = False


# ---------------------------------------------------------------- HTTP
class Handler(BaseHTTPRequestHandler):
    server_version = "MCIE-ARK/" + VERSION

    def log_message(self, fmt, *args):
        pass

    def _authorized(self):
        h = self.headers.get("Authorization", "")
        if h in AUTH_CACHE:
            return True
        if h.startswith("Basic "):
            try:
                user, _, pw = base64.b64decode(h[6:]).decode("utf-8").partition(":")
            except Exception:
                return False
            if hmac.compare_digest(user, CONF["user"]) and \
                    hmac.compare_digest(hash_pw(pw, CONF["salt"]), CONF["password_hash"]):
                AUTH_CACHE.add(h)
                return True
            time.sleep(1.5)
        return False

    def _send(self, code, body, ctype="application/json; charset=utf-8"):
        if isinstance(body, (dict, list)):
            body = json.dumps(body, ensure_ascii=False)
        if isinstance(body, str):
            body = body.encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("X-Frame-Options", "DENY")
        self.end_headers()
        self.wfile.write(body)

    def _deny(self):
        self.send_response(401)
        self.send_header("WWW-Authenticate", 'Basic realm="MCIE ARK Server Manager", charset="UTF-8"')
        self.send_header("Content-Length", "0")
        self.end_headers()

    def _body(self):
        n = int(self.headers.get("Content-Length") or 0)
        if n > 4_000_000:
            raise ValueError("Requête trop volumineuse")
        return json.loads(self.rfile.read(n).decode("utf-8") or "{}")

    # -------- GET
    def do_GET(self):
        if not self._authorized():
            return self._deny()
        path = urlparse(self.path).path
        try:
            if path in ("/", "/index.html"):
                return self._send(200, (BASE / "index.html").read_bytes(), "text/html; charset=utf-8")
            if path.startswith("/assets/"):
                name = path[len("/assets/"):]
                f = BASE / "assets" / name
                if re.fullmatch(r"[\w.-]+\.(png|jpg|svg)", name) and f.is_file():
                    ctype = {"png": "image/png", "jpg": "image/jpeg", "svg": "image/svg+xml"}[name.rsplit(".", 1)[1]]
                    return self._send(200, f.read_bytes(), ctype)
                return self._send(404, {"error": "Introuvable"})
            if path == "/api/status":
                exe = ark_dir() / "ShooterGame" / "Binaries" / "Linux" / "ShooterGameServer"
                return self._send(200, {
                    "version": VERSION, "state": service_state(), "installed": exe.exists(),
                    "arkDir": str(ark_dir()), "configDir": str(cfg_dir()),
                    "updating": UPDATE["running"], "service": CONF["service"],
                    "product": PRODUCT, "system": sysinfo(), "install": install_info(), "net": net_diag(),
                })
            if path == "/api/config":
                return self._send(200, {
                    "gus": read_text(cfg_dir() / FILES["gus"]),
                    "game": read_text(cfg_dir() / FILES["game"]),
                    "path": str(cfg_dir()),
                })
            if path == "/api/launch":
                return self._send(200, load_launch())
            if path == "/api/logs":
                rc, journal = run(["journalctl", "-u", CONF["service"], "-n", "150", "--no-pager", "-o", "short-iso"], 15)
                return self._send(200, {
                    "ark": tail(ark_dir() / "ShooterGame" / "Saved" / "Logs" / "ShooterGame.log"),
                    "journal": journal,
                    "update": tail(DATA / "update.log"),
                })
            if path == "/api/backups":
                return self._send(200, {"backups": list_backups()})
            return self._send(404, {"error": "Introuvable"})
        except Exception as e:
            return self._send(500, {"error": str(e)})

    # -------- POST
    def do_POST(self):
        if not self._authorized():
            return self._deny()
        if self.headers.get("X-ARK-Panel") != "1":  # protection CSRF
            return self._send(403, {"error": "En-tête manquant"})
        path = urlparse(self.path).path
        try:
            body = self._body()
            if path == "/api/config":
                gus, game = body.get("gus"), body.get("game")
                if not isinstance(gus, str) or not isinstance(game, str):
                    raise ValueError("Contenu INI manquant")
                with LOCK:
                    if body.get("restart"):
                        was = is_running()
                        graceful_stop()
                        backup = write_configs(gus, game)
                        rc, out = systemctl("start")
                        if rc != 0:
                            raise RuntimeError("Fichiers enregistrés, mais démarrage impossible : " + out)
                        msg = "Enregistré et serveur " + ("redémarré" if was else "démarré")
                    else:
                        running = is_running()
                        backup = write_configs(gus, game, pending=running)
                        msg = ("Enregistré. Le serveur est en marche : les changements seront appliqués "
                               "au prochain démarrage (bouton Redémarrer)." if running else "Enregistré")
                    write_start_script(load_launch()["args"])
                return self._send(200, {"ok": True, "message": msg, "backup": backup})
            if path == "/api/launch":
                save_launch(body)
                return self._send(200, {"ok": True, "message": "Paramètres de lancement enregistrés"})
            if path == "/api/server":
                action = body.get("action")
                with LOCK:
                    if action == "start":
                        if UPDATE["running"]:
                            raise RuntimeError("Mise à jour en cours")
                        rc, out = systemctl("start")
                    elif action == "stop":
                        return self._send(200, {"ok": True, "message": "Serveur " + graceful_stop()})
                    elif action == "restart":
                        graceful_stop()
                        rc, out = systemctl("start")
                    elif action == "update":
                        if is_running():
                            raise RuntimeError("Arrêtez le serveur avant de le mettre à jour")
                        if UPDATE["running"]:
                            raise RuntimeError("Mise à jour déjà en cours")
                        UPDATE["running"] = True
                        threading.Thread(target=do_update, daemon=True).start()
                        return self._send(200, {"ok": True, "message": "Mise à jour lancée (voir Journaux)"})
                    else:
                        raise ValueError("Action inconnue")
                if rc != 0:
                    raise RuntimeError(out or "Échec de la commande systemctl")
                return self._send(200, {"ok": True, "message": "Commande envoyée"})
            if path == "/api/rcon":
                cmd = str(body.get("command", "")).strip()
                if not cmd or "\n" in cmd:
                    raise ValueError("Commande vide ou invalide")
                return self._send(200, {"ok": True, "output": rcon(cmd)})
            if path == "/api/backups/restore":
                name = str(body.get("name", ""))
                if not re.fullmatch(r"\d{8}-\d{6}", name):
                    raise ValueError("Sauvegarde invalide")
                src = DATA / "backups" / name
                return self._send(200, {
                    "gus": read_text(src / FILES["gus"]), "game": read_text(src / FILES["game"])})
            return self._send(404, {"error": "Introuvable"})
        except (ConnectionError, socket.timeout, OSError) as e:
            return self._send(502, {"error": f"Connexion impossible : {e}"})
        except Exception as e:
            return self._send(400, {"error": str(e)})


# ---------------------------------------------------------------- main
def ask_password(from_stdin):
    if from_stdin:
        pw = sys.stdin.readline().rstrip("\r\n")
    else:
        pw = getpass.getpass("Mot de passe du panneau : ")
        if pw != getpass.getpass("Confirmez : "):
            sys.exit("Les mots de passe ne correspondent pas.")
    if len(pw) < 6:
        sys.exit("Mot de passe trop court (6 caractères minimum).")
    return pw


def print_diag(n):
    print(f"{PRODUCT} {VERSION} — connexion des joueurs")
    print(f"  Adresse locale : {n['ipLocale'] or '?'}    serveur : {'en marche' if n['enMarche'] else 'arrêté'}")
    for p in n["ports"]:
        print(f"  {p['port']}/{p['proto']:<4} {'inconnu' if p['ouvert'] is None else 'à l’écoute' if p['ouvert'] else 'FERMÉ'}")
    for m in n["problemes"]:
        print("  ⚠ " + m)
    if n["pret"]:
        print("  ✔ Le serveur accepte les connexions. Si « délai dépassé » persiste en ligne : redirections de ports "
              "de la box / du routeur, NAT loopback ou IP partagée (voir le guide).")


def main():
    ap = argparse.ArgumentParser(description=PRODUCT)
    ap.add_argument("--setup", action="store_true", help="configuration initiale")
    ap.add_argument("--set-password", action="store_true", help="changer le mot de passe")
    ap.add_argument("--password-stdin", action="store_true", help="lire le mot de passe sur l'entrée standard")
    ap.add_argument("--ark-dir")
    ap.add_argument("--steamcmd")
    ap.add_argument("--port", type=int)
    ap.add_argument("--user")
    ap.add_argument("--prepare-start", action="store_true",
                    help="avant chaque démarrage : réapplique la configuration en attente et régénère start.sh")
    ap.add_argument("--diagnostic", action="store_true", help="diagnostic de connexion des joueurs (« délai dépassé »)")
    a = ap.parse_args()

    if a.diagnostic:
        print_diag(net_diag())
        return
    if a.prepare_start:
        applied = prepare_start()
        print("Configuration en attente appliquée." if applied else "start.sh à jour.")
        return

    if a.setup or a.set_password:
        for k, v in (("ark_dir", a.ark_dir), ("steamcmd", a.steamcmd), ("port", a.port), ("user", a.user)):
            if v:
                CONF[k] = v
        if a.set_password or not CONF["password_hash"]:
            CONF["salt"] = secrets.token_hex(16)
            CONF["password_hash"] = hash_pw(ask_password(a.password_stdin), CONF["salt"])
        CONF_PATH.parent.mkdir(parents=True, exist_ok=True)
        save_conf(CONF)
        DATA.mkdir(parents=True, exist_ok=True)
        if not (DATA / "start.sh").exists():
            write_start_script(load_launch()["args"])
        print("Configuration enregistrée dans", CONF_PATH)
        return

    if not CONF["password_hash"]:
        sys.exit("Aucun mot de passe défini. Lancez : python3 app.py --setup")
    DATA.mkdir(parents=True, exist_ok=True)
    if not (DATA / "start.sh").exists():
        write_start_script(load_launch()["args"])
    srv = ThreadingHTTPServer((CONF["listen"], int(CONF["port"])), Handler)
    print(f"{PRODUCT} {VERSION} — http://{CONF['listen']}:{CONF['port']}/  (serveur ARK : {ark_dir()})", flush=True)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
