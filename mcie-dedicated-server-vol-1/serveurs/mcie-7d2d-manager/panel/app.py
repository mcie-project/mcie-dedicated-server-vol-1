#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
MCIE 7D2D Manager — panneau web de configuration d'un serveur dédié 7 Days to Die (Debian 13).
Aucune dépendance : Python 3.9+ et sa bibliothèque standard uniquement.

  python3 app.py --setup --server-dir /home/sdtd/server   # première configuration
  python3 app.py --set-password                           # changer le mot de passe
  python3 app.py                                          # lancer le panneau
"""
import argparse
import base64
import datetime
import getpass
import hashlib
import hmac
import io
import json
import os
import re
import secrets
import shlex
import shutil
import socket
import subprocess
import sys
import threading
import time
import xml.etree.ElementTree as ET
import zipfile
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

VERSION = "1.0.7"
PRODUCT = "MCIE 7D2D Manager"
APPID = "294420"
BASE = Path(__file__).resolve().parent
DATA = Path(os.environ.get("MCIE_7D2D_DATA", "/var/lib/mcie-7d2d"))
CONF_PATH = Path(os.environ.get("MCIE_7D2D_CONF", "/etc/mcie-7d2d/panel.json"))
INSTALL_CONF = Path("/etc/mcie-7d2d/install.conf")
LAUNCH_PATH = DATA / "launch.json"

DEFAULT_CONF = {
    "listen": "0.0.0.0",
    "port": 8090,
    "user": "admin",
    "password_hash": "",
    "salt": "",
    "server_dir": "/home/sdtd/server",
    "config_file": "/home/sdtd/serverconfig.xml",
    "log_dir": "/home/sdtd/logs",
    "user_data": "/home/sdtd/.local/share/7DaysToDie",
    "steamcmd": "/usr/games/steamcmd",
    "service": "7dtd-server",
    "use_sudo": True,
}
DEFAULT_LAUNCH = {"branch": "", "extra": ""}


# ---------------------------------------------------------------- configuration
def load_conf():
    c = dict(DEFAULT_CONF)
    if CONF_PATH.exists():
        c.update(json.loads(CONF_PATH.read_text("utf-8")))
    return c


def save_conf(c):
    CONF_PATH.parent.mkdir(parents=True, exist_ok=True)
    CONF_PATH.write_text(json.dumps(c, indent=2), "utf-8")
    os.chmod(CONF_PATH, 0o600)


def hash_pw(pw, salt_hex):
    return hashlib.pbkdf2_hmac("sha256", pw.encode("utf-8"), bytes.fromhex(salt_hex), 200_000).hex()


CONF = load_conf()
AUTH_CACHE = set()
UPDATE = {"running": False}
LOCK = threading.Lock()


def server_dir():
    return Path(CONF["server_dir"])


def config_file():
    return Path(CONF["config_file"])


def log_file():
    return Path(CONF["log_dir"]) / "output_log.txt"


def mods_dir():
    return server_dir() / "Mods"


def mods_off_dir():
    return server_dir() / "Mods-disabled"


def read_text(p):
    try:
        return Path(p).read_text("utf-8", errors="replace")
    except FileNotFoundError:
        return ""


def tail(p, max_bytes=80_000, lines=300):
    try:
        with open(p, "rb") as f:
            f.seek(0, 2)
            f.seek(max(0, f.tell() - max_bytes))
            data = f.read().decode("utf-8", errors="replace")
        return "\n".join(data.splitlines()[-lines:])
    except FileNotFoundError:
        return ""


# ---------------------------------------------------------------- serverconfig.xml
PROP_RE = r'(<property\s+name="{name}"\s+value=")([^"]*)("\s*/>)'


def get_prop(xml, name):
    m = re.search(PROP_RE.format(name=re.escape(name)), xml, re.I)
    return m.group(2) if m else None


def set_props(xml, values):
    """Modifie ou ajoute des <property> sans toucher au reste du fichier (commentaires conservés)."""
    for name, value in values.items():
        v = str(value).replace("&", "&amp;").replace('"', "&quot;").replace("<", "&lt;")
        pat = re.compile(PROP_RE.format(name=re.escape(name)), re.I)
        if pat.search(xml):
            xml = pat.sub(lambda m: m.group(1) + v + m.group(3), xml, count=1)
        else:
            line = f'\t<property name="{name}" value="{v}" />\n'
            xml = re.sub(r"</ServerSettings>", line + "</ServerSettings>", xml, count=1) if "</ServerSettings>" in xml \
                else f'<?xml version="1.0"?>\n<ServerSettings>\n{line}</ServerSettings>\n'
    return xml


def validate_xml(text):
    try:
        root = ET.fromstring(text.encode("utf-8"))
    except ET.ParseError as e:
        raise ValueError(f"XML invalide : {e}")
    if root.tag != "ServerSettings":
        raise ValueError("La racine du fichier doit être <ServerSettings>")


# ---------------------------------------------------------------- système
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


def sysinfo():
    info = {"cpus": os.cpu_count() or 1}
    try:
        mem = {}
        for line in open("/proc/meminfo"):
            k, v = line.split(":", 1)
            mem[k] = int(v.split()[0]) * 1024
        info.update(ramTotal=mem.get("MemTotal", 0), ramAvailable=mem.get("MemAvailable", 0),
                    swapTotal=mem.get("SwapTotal", 0))
    except OSError:
        pass
    try:
        du = shutil.disk_usage(server_dir() if server_dir().exists() else Path("/"))
        info["diskTotal"], info["diskFree"] = du.total, du.free
    except OSError:
        pass
    try:
        info["load"] = os.getloadavg()[0]
    except OSError:
        pass
    rc, out = run(["systemctl", "show", "-p", "MemoryCurrent", "--value", CONF["service"]], 5)
    if rc == 0 and out.strip().isdigit():
        info["gameMemory"] = int(out.strip())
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


PROBLEMS_7D2D = [
    (r"SteamAPI_Init\(\) failed|\[S_API FAIL\]|steamclient\.so.*(not found|cannot open)",
     "Steam ne s'est pas initialisé (steamclient.so introuvable) : les joueurs Steam ne peuvent pas entrer. "
     "Redémarrez le serveur : le panneau répare ce fichier avant chaque démarrage."),
    (r"\[EOS\].*(login failed|failed to (log ?in|create|connect)|EOS_InvalidAuth|EOS_TimedOut|EOS_NoConnection)",
     "La connexion aux services Epic Online Services (EOS) a échoué au démarrage du serveur : "
     "vérifiez Internet et le DNS de la machine, puis redémarrez le serveur."),
    (r"Address already in use|could not bind|failed to bind",
     "Un port du jeu est déjà utilisé par un autre programme (deux serveurs sur le même port ?)."),
]


def game_ports():
    xml = read_text(config_file())
    try:
        p = int(get_prop(xml, "ServerPort") or 26900)
    except ValueError:
        p = 26900
    return [("tcp", p), ("udp", p)]


def net_diag():
    return net_status(game_ports(), tail(log_file(), 400_000, 4000), PROBLEMS_7D2D,
                      "Le serveur démarre encore (chargement ou génération du monde : jusqu'à 20 minutes) : "
                      "le port du jeu s'ouvre à la fin. Une connexion avant donne « délai dépassé ».")


# ---------------------------------------------------------------- lancement
def load_launch():
    try:
        return {**DEFAULT_LAUNCH, **json.loads(LAUNCH_PATH.read_text("utf-8"))}
    except (OSError, ValueError):
        return dict(DEFAULT_LAUNCH)


def write_start_script(launch=None):
    launch = launch or load_launch()
    extra = shlex.split(launch.get("extra", "")) if launch.get("extra") else []
    for a in extra:
        if any(ch in a for ch in "\n\r\0"):
            raise ValueError("Caractère interdit dans les paramètres")
    log = log_file()
    args = ["-logfile", str(log), "-quit", "-batchmode", "-nographics",
            f"-configfile={config_file()}", "-dedicated"] + extra
    script = (
        "#!/bin/sh\n"
        "# Généré par MCIE 7D2D Manager — modifiez plutôt l'onglet « Lancement » du panneau.\n"
        f"mkdir -p {shlex.quote(str(log.parent))}\n"
        f"[ -f {shlex.quote(str(log))} ] && mv -f {shlex.quote(str(log))} {shlex.quote(str(log) + '.1')}\n"
        f"cd {shlex.quote(str(server_dir()))} || exit 1\n"
        "export LD_LIBRARY_PATH=.\n"
        "exec ./7DaysToDieServer.x86_64 " + " ".join(shlex.quote(a) for a in args) + "\n"
    )
    DATA.mkdir(parents=True, exist_ok=True)
    p = DATA / "start.sh"
    p.write_text(script, "utf-8")
    p.chmod(0o755)


def save_launch(obj):
    launch = {"branch": str(obj.get("branch", "")).strip(), "extra": str(obj.get("extra", "")).strip()}
    if launch["branch"] and not re.fullmatch(r"[\w.-]{1,64}", launch["branch"]):
        raise ValueError("Nom de branche invalide")
    write_start_script(launch)
    LAUNCH_PATH.write_text(json.dumps(launch, indent=2, ensure_ascii=False), "utf-8")


# ---------------------------------------------------------------- console telnet
def telnet(command, timeout=6):
    xml = read_text(config_file())
    if (get_prop(xml, "TelnetEnabled") or "true").lower() != "true":
        raise RuntimeError("La console telnet est désactivée (onglet Administration)")
    port = int(get_prop(xml, "TelnetPort") or 8081)
    pw = get_prop(xml, "TelnetPassword") or ""
    with socket.create_connection(("127.0.0.1", port), timeout=timeout) as s:
        s.settimeout(1.2)

        def read_until(markers, limit):
            buf, end = b"", time.time() + limit
            while time.time() < end:
                try:
                    chunk = s.recv(65536)
                except socket.timeout:
                    if not markers:
                        break
                    continue
                if not chunk:
                    break
                buf += chunk
                low = buf.lower()
                if markers and any(m in low for m in markers):
                    break
            return buf.decode("utf-8", errors="replace")

        head = read_until([b"password:", b"press 'help'", b"logon successful"], 3)
        if "password" in head.lower():
            if not pw:
                raise RuntimeError("Mot de passe telnet requis mais non défini")
            s.sendall(pw.encode() + b"\r\n")
            res = read_until([b"logon successful", b"password incorrect"], 4)
            if "incorrect" in res.lower():
                raise RuntimeError("Mot de passe telnet refusé")
            read_until([], 0.5)
        s.sendall(command.encode("utf-8") + b"\r\n")
        out = read_until([], 4)
        try:
            s.sendall(b"exit\r\n")
        except OSError:
            pass
    lines = [ln for ln in out.replace("\r", "").split("\n") if ln.strip()]
    return "\n".join(lines)


def graceful_stop():
    if not is_running():
        return "déjà arrêté"
    try:
        telnet("saveworld")
        time.sleep(2)
        telnet("shutdown")
        for _ in range(45):
            time.sleep(2)
            if not is_running():
                return "arrêté"
    except Exception:
        pass
    rc, out = systemctl("stop")
    if rc != 0:
        raise RuntimeError("Arrêt impossible : " + out)
    return "arrêté"


# ---------------------------------------------------------------- mods
def mod_info(path):
    info = {"folder": path.name, "name": path.name, "version": "", "author": "", "description": ""}
    mi = path / "ModInfo.xml"
    if mi.exists():
        try:
            root = ET.parse(mi).getroot()
            for el in root.iter():
                key = el.tag.lower()
                val = el.get("value")
                if val is None:
                    continue
                if key in ("name", "displayname") and (key == "displayname" or info["name"] == path.name):
                    info["name"] = val
                elif key in ("version", "author", "description"):
                    info[key] = val
        except ET.ParseError:
            pass
    return info


def list_mods():
    res = []
    for d, enabled in ((mods_dir(), True), (mods_off_dir(), False)):
        if d.is_dir():
            for p in sorted(d.iterdir()):
                if p.is_dir():
                    res.append({**mod_info(p), "enabled": enabled})
    return res


def safe_mod_name(name):
    if not re.fullmatch(r"[\w .()+-]{1,100}", name or "") or name.startswith("."):
        raise ValueError("Nom de mod invalide")
    return name


def mod_action(action, folder):
    folder = safe_mod_name(folder)
    on, off = mods_dir() / folder, mods_off_dir() / folder
    if action == "enable":
        mods_dir().mkdir(exist_ok=True)
        off.rename(on)
    elif action == "disable":
        mods_off_dir().mkdir(exist_ok=True)
        on.rename(off)
    elif action == "delete":
        target = on if on.exists() else off
        if not target.is_dir():
            raise ValueError("Mod introuvable")
        shutil.rmtree(target)
    else:
        raise ValueError("Action inconnue")


def install_mod_zip(data):
    """Installe un mod depuis une archive .zip (dossier contenant ModInfo.xml)."""
    try:
        zf = zipfile.ZipFile(io.BytesIO(data))
    except zipfile.BadZipFile:
        raise ValueError("Archive .zip invalide")
    names = zf.namelist()
    infos = [n for n in names if n.lower().endswith("modinfo.xml")]
    if not infos:
        raise ValueError("Aucun fichier ModInfo.xml dans l'archive")
    installed = []
    mods_dir().mkdir(exist_ok=True)
    for info in infos:
        parts = info.split("/")
        prefix = "/".join(parts[:-1])
        folder = parts[-2] if len(parts) >= 2 else "mod-" + secrets.token_hex(3)
        folder = safe_mod_name(re.sub(r"[^\w .()+-]", "_", folder))
        dest = mods_dir() / folder
        if dest.exists():
            shutil.rmtree(dest)
        members = [n for n in names if (not prefix or n.startswith(prefix + "/")) and not n.endswith("/")]
        for n in members:  # vérification complète avant toute écriture
            rel = n[len(prefix) + 1:] if prefix else n
            target = (dest / rel).resolve()
            if not rel or not str(target).startswith(str(dest.resolve()) + os.sep):
                raise ValueError("Chemin dangereux dans l'archive")
        for n in members:
            rel = n[len(prefix) + 1:] if prefix else n
            target = dest / rel
            target.parent.mkdir(parents=True, exist_ok=True)
            with zf.open(n) as src, open(target, "wb") as out:
                shutil.copyfileobj(src, out)
        installed.append(folder)
    return installed


# ---------------------------------------------------------------- sauvegardes / mise à jour
def backup_config():
    src = config_file()
    if not src.exists():
        return None
    ts = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
    root = DATA / "backups"
    root.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src, root / f"{ts}.xml")
    for old in sorted(root.glob("*.xml"))[:-40]:
        old.unlink(missing_ok=True)
    return ts


def list_backups():
    root = DATA / "backups"
    return sorted((p.stem for p in root.glob("*.xml")), reverse=True) if root.exists() else []


def list_worlds():
    res = ["Navezgane", "RWG"]
    gw = Path(CONF["user_data"]) / "GeneratedWorlds"
    if gw.is_dir():
        res += sorted(p.name for p in gw.iterdir() if p.is_dir())
    return res


def do_update():
    log = DATA / "update.log"
    branch = load_launch().get("branch")
    cmd = [CONF["steamcmd"], "+force_install_dir", str(server_dir()), "+login", "anonymous",
           "+app_update", APPID] + (["-beta", branch] if branch else []) + ["validate", "+quit"]
    try:
        with open(log, "w", encoding="utf-8") as f:
            f.write(f"=== Mise à jour 7 Days to Die ({APPID}{' — branche ' + branch if branch else ''}) — "
                    f"{datetime.datetime.now():%d/%m/%Y %H:%M} ===\n")
            f.flush()
            p = subprocess.Popen(cmd, stdout=f, stderr=subprocess.STDOUT)
            p.wait()
            f.write(f"\n=== Terminé (code {p.returncode}) ===\n")
    except Exception as e:
        with open(log, "a", encoding="utf-8") as f:
            f.write(f"\nERREUR : {e}\n")
    finally:
        UPDATE["running"] = False


# ---------------------------------------------------------------- HTTP
class Handler(BaseHTTPRequestHandler):
    server_version = "MCIE-7D2D/" + VERSION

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
        self.send_header("WWW-Authenticate", 'Basic realm="MCIE 7D2D Manager", charset="UTF-8"')
        self.send_header("Content-Length", "0")
        self.end_headers()

    def _body(self):
        n = int(self.headers.get("Content-Length") or 0)
        if n > 120_000_000:
            raise ValueError("Requête trop volumineuse (100 Mo maximum)")
        return json.loads(self.rfile.read(n).decode("utf-8") or "{}")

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
                exe = server_dir() / "7DaysToDieServer.x86_64"
                return self._send(200, {
                    "version": VERSION, "product": PRODUCT, "state": service_state(), "installed": exe.exists(),
                    "serverDir": str(server_dir()), "configFile": str(config_file()),
                    "userData": CONF["user_data"], "updating": UPDATE["running"], "service": CONF["service"],
                    "system": sysinfo(), "install": install_info(), "net": net_diag(),
                })
            if path == "/api/config":
                return self._send(200, {"xml": read_text(config_file()), "path": str(config_file()),
                                        "worlds": list_worlds()})
            if path == "/api/launch":
                return self._send(200, load_launch())
            if path == "/api/mods":
                return self._send(200, {"mods": list_mods(), "path": str(mods_dir())})
            if path == "/api/logs":
                rc, journal = run(["journalctl", "-u", CONF["service"], "-n", "150", "--no-pager", "-o", "short-iso"], 15)
                return self._send(200, {"game": tail(log_file()), "journal": journal, "update": tail(DATA / "update.log")})
            if path == "/api/backups":
                return self._send(200, {"backups": list_backups()})
            return self._send(404, {"error": "Introuvable"})
        except Exception as e:
            return self._send(500, {"error": str(e)})

    def do_POST(self):
        if not self._authorized():
            return self._deny()
        if self.headers.get("X-MCIE-Panel") != "1":
            return self._send(403, {"error": "En-tête manquant"})
        path = urlparse(self.path).path
        try:
            body = self._body()
            if path == "/api/config":
                xml = body.get("xml")
                if not isinstance(xml, str):
                    raise ValueError("Contenu XML manquant")
                validate_xml(xml)
                with LOCK:
                    was = is_running()
                    if body.get("restart"):
                        graceful_stop()
                    backup = backup_config()
                    config_file().parent.mkdir(parents=True, exist_ok=True)
                    config_file().write_text(xml, "utf-8")
                    msg = "Enregistré"
                    if body.get("restart"):
                        rc, out = systemctl("start")
                        if rc != 0:
                            raise RuntimeError("Fichier enregistré, mais démarrage impossible : " + out)
                        msg = "Enregistré et serveur " + ("redémarré" if was else "démarré")
                    elif was:
                        msg = "Enregistré — redémarrez le serveur pour appliquer"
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
            if path == "/api/console":
                cmd = str(body.get("command", "")).strip()
                if not cmd or "\n" in cmd or "\r" in cmd:
                    raise ValueError("Commande vide ou invalide")
                return self._send(200, {"ok": True, "output": telnet(cmd)})
            if path == "/api/mods":
                if body.get("action") == "upload":
                    data = base64.b64decode(body.get("data", ""))
                    names = install_mod_zip(data)
                    return self._send(200, {"ok": True, "message": "Mod installé : " + ", ".join(names)})
                mod_action(body.get("action"), body.get("folder"))
                return self._send(200, {"ok": True, "message": "Fait — redémarrez le serveur pour appliquer"})
            if path == "/api/backups/restore":
                name = str(body.get("name", ""))
                if not re.fullmatch(r"\d{8}-\d{6}", name):
                    raise ValueError("Sauvegarde invalide")
                return self._send(200, {"xml": read_text(DATA / "backups" / f"{name}.xml")})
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


def prepare_start():
    """Lancé par systemd avant chaque démarrage (ExecStartPre) :
    - vérifie que serverconfig.xml est valide (sinon, reprend la dernière sauvegarde valide,
      pour que le serveur ne démarre pas avec les réglages par défaut « My Game Host ») ;
    - recopie la configuration dans le dossier du serveur (serverconfig.xml) ;
    - régénère start.sh ;
    - attend que le réseau soit prêt et vérifie steamclient.so (sinon « délai dépassé »)."""
    cfg = config_file()
    msgs = []
    wait_network()
    for f in ensure_steamclient(fallback=[server_dir() / "steamclient.so"],
                                targets=[server_dir() / "7DaysToDieServer_Data" / "Plugins" / "x86_64" / "steamclient.so"]):
        msgs.append(f"steamclient.so installé : {f}")
    try:
        validate_xml(read_text(cfg))
    except ValueError as e:
        msgs.append(f"serverconfig.xml invalide ({e})")
        for name in list_backups():
            b = DATA / "backups" / f"{name}.xml"
            try:
                validate_xml(read_text(b))
            except ValueError:
                continue
            shutil.copy2(b, cfg)
            msgs.append(f"sauvegarde {name} reprise")
            break
    try:
        dst = server_dir() / "serverconfig.xml"
        if server_dir().is_dir() and cfg.resolve() != dst.resolve() and cfg.is_file():
            shutil.copy2(cfg, dst)
    except OSError as e:
        msgs.append(f"copie dans le dossier du serveur impossible : {e}")
    write_start_script()
    return msgs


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
    ap.add_argument("--password-stdin", action="store_true")
    ap.add_argument("--server-dir")
    ap.add_argument("--config-file")
    ap.add_argument("--port", type=int)
    ap.add_argument("--set-prop", nargs=2, action="append", metavar=("NOM", "VALEUR"),
                    help="modifie une propriété du serverconfig.xml")
    ap.add_argument("--write-start", action="store_true", help="régénère start.sh")
    ap.add_argument("--diagnostic", action="store_true", help="diagnostic de connexion des joueurs (« délai dépassé »)")
    ap.add_argument("--prepare-start", action="store_true",
                    help="avant chaque démarrage : vérifie et recopie serverconfig.xml, régénère start.sh")
    a = ap.parse_args()

    if a.prepare_start:
        for m in prepare_start():
            print(m)
        print("Prêt : " + str(config_file()))
        return

    if a.set_prop:
        p = config_file()
        p.write_text(set_props(read_text(p), dict(a.set_prop)), "utf-8")
        return
    if a.diagnostic:
        print_diag(net_diag())
        return
    if a.write_start:
        write_start_script()
        return
    if a.setup or a.set_password:
        for k, v in (("server_dir", a.server_dir), ("config_file", a.config_file), ("port", a.port)):
            if v:
                CONF[k] = v
        if a.set_password or not CONF["password_hash"]:
            CONF["salt"] = secrets.token_hex(16)
            CONF["password_hash"] = hash_pw(ask_password(a.password_stdin), CONF["salt"])
        save_conf(CONF)
        DATA.mkdir(parents=True, exist_ok=True)
        if not (DATA / "start.sh").exists():
            write_start_script()
        print("Configuration enregistrée dans", CONF_PATH)
        return

    if not CONF["password_hash"]:
        sys.exit("Aucun mot de passe défini. Lancez : python3 app.py --setup")
    DATA.mkdir(parents=True, exist_ok=True)
    if not (DATA / "start.sh").exists():
        write_start_script()
    srv = ThreadingHTTPServer((CONF["listen"], int(CONF["port"])), Handler)
    print(f"{PRODUCT} {VERSION} — http://{CONF['listen']}:{CONF['port']}/  (serveur : {server_dir()})", flush=True)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
