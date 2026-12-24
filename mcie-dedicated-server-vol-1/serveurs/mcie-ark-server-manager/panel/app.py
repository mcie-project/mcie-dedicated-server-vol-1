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

VERSION = "2.0.0"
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


def local_ip():
    """Adresse IPv4 principale de la machine (aucun paquet n'est envoyé)."""
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.connect(("192.0.2.1", 9))
            return s.getsockname()[0]
    except OSError:
        return ""


def lan_info():
    """Adresse à utiliser sur le réseau local et ports du jeu (affichés dans le panneau et lus
    par le portail MCIE Dedicated Server Volume 1 via ports.json)."""
    L = load_launch().get("launch") or {}
    info = {"ip": local_ip(), "ports": [
        {"proto": "udp", "port": int(L.get("port", 7777)), "role": "jeu"},
        {"proto": "udp", "port": int(L.get("port", 7777)) + 1, "role": "jeu (+1)"},
        {"proto": "udp", "port": int(L.get("queryPort", 27015)), "role": "requêtes Steam (liste LAN)"},
    ]}
    try:
        DATA.mkdir(parents=True, exist_ok=True)
        p = DATA / "ports.json"
        p.write_text(json.dumps(info, ensure_ascii=False), "utf-8")
        p.chmod(0o644)
    except OSError:
        pass
    return info


def effective_args(args):
    """Arguments réellement passés au serveur.

    ARK réécrit GameUserSettings.ini à chaque arrêt et peut ignorer certaines valeurs du
    fichier : le nom (SessionName) et le nombre de joueurs (MaxPlayers) sont donc aussi
    passés sur la ligne de commande, qui est prioritaire (comme le fait arkmanager).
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
    # Adresse d'écoute : uniquement si elle est choisie dans l'onglet Lancement (MultiHome).
    # La fixer automatiquement empêchait le serveur d'apparaître dans l'onglet « réseau local » du jeu.
    mh = next((x.split("=", 1)[1] for x in keep if re.match(r"(?i)MultiHome=", x)), "")
    if mh and not any(a.upper().startswith("-MULTIHOME=") for a in args):
        args.append("-MULTIHOME=" + mh)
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
    pw = ini_get(read_text(cfg_dir() / FILES["gus"]), "ServerAdminPassword") or \
        ini_get(ref_or_live(FILES["gus"]), "ServerAdminPassword")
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
REF = DATA / "config"  # copie de référence : ce que le panneau a enregistré en dernier


def ref_or_live(name):
    """Contenu de référence d'un fichier (copie du panneau), sinon celui du serveur."""
    r = REF / name
    return read_text(r) if r.is_file() else read_text(cfg_dir() / name)


def write_configs(gus, game, pending=False):
    """Écrit la configuration dans le dossier du serveur ET dans la copie de référence du panneau.

    ARK réécrit GameUserSettings.ini et Game.ini avec ses propres valeurs quand il s'arrête :
    sans copie de référence, un réglage enregistré pouvait donc revenir à sa valeur par défaut au
    redémarrage. La copie de référence est réappliquée avant CHAQUE démarrage (prepare_start)."""
    cfg_dir().mkdir(parents=True, exist_ok=True)
    REF.mkdir(parents=True, exist_ok=True)
    backup = backup_configs()
    for name, text in ((FILES["gus"], gus), (FILES["game"], game)):
        text = text.replace("\r\n", "\n")
        (REF / name).write_text(text, "utf-8")
        (cfg_dir() / name).write_text(text, "utf-8")
    shutil.rmtree(PENDING, ignore_errors=True)  # remplacé par la copie de référence
    return backup


def ensure_steam(appid, appid_dir, extra_dirs=()):
    """Corrige les messages Steam au démarrage (« [S_API FAIL] SteamAPI_Init() failed »,
    « steamclient.so: cannot open shared object file », « no appID found ») : sans eux, le serveur
    ne s'authentifie pas auprès de Steam (liste des serveurs, LAN, identité des joueurs).
    - steam_appid.txt à côté de l'exécutable ;
    - ~/.steam/sdk64 et ~/.steam/sdk32 -> steamclient.so de SteamCMD (ou celui livré avec le jeu)."""
    done = []
    try:
        f = Path(appid_dir) / "steam_appid.txt"
        if Path(appid_dir).is_dir() and (not f.is_file() or f.read_text().strip() != str(appid)):
            f.write_text(f"{appid}\n")
            done.append("steam_appid.txt")
    except OSError:
        pass
    home = Path(os.environ.get("HOME") or Path.home())
    roots = [home / ".local/share/Steam/steamcmd", home / ".steam/steamcmd", home / ".steam/steam",
             home / "Steam", home / ".local/share/Steam", Path("/usr/lib/games/steam")] + [Path(d) for d in extra_dirs]
    for arch, sub in (("sdk64", "linux64"), ("sdk32", "linux32")):
        dst = home / ".steam" / arch / "steamclient.so"
        if dst.is_file():
            continue
        src = next((r / sub / "steamclient.so" for r in roots if (r / sub / "steamclient.so").is_file()), None)
        if src is None and arch == "sdk64":
            src = next((Path(d) / "steamclient.so" for d in extra_dirs if (Path(d) / "steamclient.so").is_file()), None)
        if src is None:
            continue
        try:
            dst.parent.mkdir(parents=True, exist_ok=True)
            if dst.is_symlink():
                dst.unlink()
            dst.symlink_to(src)
            done.append(f"~/.steam/{arch}/steamclient.so")
        except OSError:
            pass
    return done


def saves_dir():
    alt = (load_launch().get("launch") or {}).get("altSaveDir", "").strip()
    base = ark_dir() / "ShooterGame" / "Saved"
    return base / (alt if alt else "SavedArks")


def snapshot_saves(keep=5):
    """Copie de sécurité des sauvegardes du monde et des personnages (.ark, .arkprofile,
    .arktribe) avant chaque démarrage : un arrêt brutal ne peut plus faire perdre les personnages."""
    src = saves_dir()
    if not src.is_dir() or not any(src.iterdir()):
        return None
    ts = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
    root = DATA / "sauvegardes-monde"
    dest = root / ts
    try:
        shutil.copytree(src, dest, ignore=shutil.ignore_patterns("*.tmp", "*Backup*", "*.bak"))
    except OSError:
        shutil.rmtree(dest, ignore_errors=True)
        return None
    for old in sorted(p for p in root.iterdir() if p.is_dir())[:-keep]:
        shutil.rmtree(old, ignore_errors=True)
    return ts


def before_stop():
    """Lancé par systemd AVANT l'arrêt du serveur (ExecStop), quel que soit le moyen utilisé
    (panneau, portail, extinction de la machine) : enregistre le monde et les personnages."""
    try:
        out = rcon("saveworld", timeout=15)
        time.sleep(8)
        return "Monde enregistré" + (f" ({out})" if out else "")
    except Exception as e:  # serveur déjà arrêté, RCON désactivé…
        return f"Enregistrement par RCON impossible : {e}"


def prepare_start():
    """Lancé par systemd juste avant chaque démarrage (ExecStartPre), quel que soit le moyen
    utilisé (panneau, portail, redémarrage de la machine, commande systemctl).
    Réapplique la configuration de référence, puis régénère start.sh."""
    cfg_dir().mkdir(parents=True, exist_ok=True)
    # ancienne version : réglages « en attente »
    if PENDING.is_dir():
        REF.mkdir(parents=True, exist_ok=True)
        for name in FILES.values():
            if (PENDING / name).exists():
                shutil.copy2(PENDING / name, REF / name)
        shutil.rmtree(PENDING, ignore_errors=True)
    applied = []
    if REF.is_dir():
        for name in FILES.values():
            r = REF / name
            if r.is_file():
                live = cfg_dir() / name
                if read_text(live) != read_text(r):
                    shutil.copy2(r, live)
                    applied.append(name)
    else:
        # première fois : la configuration actuelle devient la référence
        REF.mkdir(parents=True, exist_ok=True)
        for name in FILES.values():
            if (cfg_dir() / name).is_file():
                shutil.copy2(cfg_dir() / name, REF / name)
    try:
        ensure_steam(346110, ark_dir() / "ShooterGame" / "Binaries" / "Linux",
                     [ark_dir() / "Engine" / "Binaries" / "ThirdParty" / "SteamCMD" / "Linux"])
    except Exception:
        pass
    try:
        lan_info()
        snapshot_saves()
    except Exception:
        pass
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
                    "product": PRODUCT, "system": sysinfo(), "install": install_info(), "lan": lan_info(),
                })
            if path == "/api/config":
                return self._send(200, {
                    "gus": ref_or_live(FILES["gus"]),
                    "game": ref_or_live(FILES["game"]),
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
                        prepare_start()
                        rc, out = systemctl("start")
                        if rc != 0:
                            raise RuntimeError("Fichiers enregistrés, mais démarrage impossible : " + out)
                        msg = "Enregistré et serveur " + ("redémarré" if was else "démarré")
                    else:
                        running = is_running()
                        backup = write_configs(gus, game)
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


def main():
    ap = argparse.ArgumentParser(description=PRODUCT)
    ap.add_argument("--setup", action="store_true", help="configuration initiale")
    ap.add_argument("--set-password", action="store_true", help="changer le mot de passe")
    ap.add_argument("--password-stdin", action="store_true", help="lire le mot de passe sur l'entrée standard")
    ap.add_argument("--ark-dir")
    ap.add_argument("--steamcmd")
    ap.add_argument("--port", type=int)
    ap.add_argument("--user")
    ap.add_argument("--before-stop", action="store_true",
                    help="avant chaque arrêt : enregistre le monde (RCON saveworld)")
    ap.add_argument("--prepare-start", action="store_true",
                    help="avant chaque démarrage : réapplique la configuration en attente et régénère start.sh")
    a = ap.parse_args()

    if a.before_stop:
        print(before_stop())
        return
    if a.prepare_start:
        applied = prepare_start()
        print(("Réglages du panneau réappliqués : " + ", ".join(applied)) if applied else "Réglages à jour.")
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
