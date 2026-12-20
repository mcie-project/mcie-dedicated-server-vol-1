#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
MCIE GTA RP Manager — panneau web de gestion d'un serveur GTA RP (FiveM / FXServer + txAdmin + MariaDB)
sous Debian 13. Aucune dépendance : Python 3.9+ et sa bibliothèque standard uniquement.

  python3 app.py --setup            # première configuration (mot de passe)
  python3 app.py --set-password     # changer le mot de passe
  python3 app.py                    # lancer le panneau
"""
import argparse
import base64
import datetime
import getpass
import gzip
import hashlib
import hmac
import io
import json
import os
import re
import secrets
import shutil
import socket
import subprocess
import sys
import tarfile
import threading
import time
import urllib.request
import zipfile
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

VERSION = "1.0.5"
PRODUCT = "MCIE GTA RP Manager"
BASE = Path(__file__).resolve().parent
DATA = Path(os.environ.get("MCIE_GTARP_DATA", "/var/lib/mcie-gtarp"))
CONF_PATH = Path(os.environ.get("MCIE_GTARP_CONF", "/etc/mcie-gtarp/panel.json"))
ETC = CONF_PATH.parent
INSTALL_CONF = ETC / "install.conf"
DB_CONF = ETC / "db.conf"
CHANGELOG_API = "https://changelogs-live.fivem.net/api/changelog/versions/linux/server"
ARTIFACTS_PAGE = "https://runtime.fivem.net/artifacts/fivem/build_proot_linux/master/"

DEFAULT_CONF = {
    "listen": "0.0.0.0",
    "port": 7090,
    "user": "admin",
    "password_hash": "",
    "salt": "",
    "fx_dir": "/home/fivem/fxserver",
    "txdata": "/home/fivem/txData",
    "cfg_path": "",            # vide = détecté automatiquement (configuration de txAdmin)
    "service": "mcie-fivem",
    "use_sudo": True,
    "txadmin_port": 40120,
}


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


def read_kv(path):
    res = {}
    try:
        for line in Path(path).read_text("utf-8").splitlines():
            if "=" in line and not line.lstrip().startswith("#"):
                k, v = line.split("=", 1)
                res[k.strip()] = v.strip().strip('"').strip("'")
    except OSError:
        pass
    return res


def read_text(p):
    try:
        return Path(p).read_text("utf-8", errors="replace")
    except (FileNotFoundError, IsADirectoryError, PermissionError):
        return ""


def tail(p, max_bytes=80_000, lines=300):
    try:
        with open(p, "rb") as f:
            f.seek(0, 2)
            f.seek(max(0, f.tell() - max_bytes))
            data = f.read().decode("utf-8", errors="replace")
        return "\n".join(data.splitlines()[-lines:])
    except (FileNotFoundError, PermissionError):
        return ""


# ---------------------------------------------------------------- emplacement du server.cfg
def _find_key(obj, key):
    if isinstance(obj, dict):
        for k, v in obj.items():
            if k == key and isinstance(v, str):
                return v
            r = _find_key(v, key)
            if r:
                return r
    elif isinstance(obj, list):
        for v in obj:
            r = _find_key(v, key)
            if r:
                return r
    return None


def cfg_path():
    """Le server.cfg utilisé par txAdmin (après le déploiement de la recette ESX ou QBCore)."""
    if CONF.get("cfg_path"):
        return Path(CONF["cfg_path"])
    tx = Path(CONF["txdata"])
    for prof in [tx / "default"] + sorted(p for p in tx.glob("*") if p.is_dir()):
        cfgjson = prof / "config.json"
        if cfgjson.is_file():
            try:
                j = json.loads(cfgjson.read_text("utf-8"))
            except ValueError:
                continue
            data_path = _find_key(j, "dataPath")
            cfg_name = _find_key(j, "cfgPath") or "server.cfg"
            if data_path:
                p = Path(cfg_name)
                return p if p.is_absolute() else Path(data_path) / cfg_name
    cands = sorted(tx.glob("*.base/server.cfg"), key=lambda p: p.stat().st_mtime, reverse=True)
    return cands[0] if cands else None


def resources_dir():
    c = cfg_path()
    return c.parent / "resources" if c else None


# ---------------------------------------------------------------- server.cfg (côté serveur)
def cfg_get(text, key):
    for line in text.splitlines():
        t = line.strip()
        if not t or t.startswith("#"):
            continue
        parts = t.split(None, 2)
        if parts[0].lower() in ("set", "sets", "setr") and len(parts) >= 3 and parts[1].lower() == key.lower():
            return parts[2].strip().strip('"')
        if parts[0].lower() == key.lower() and len(parts) >= 2:
            return t.split(None, 1)[1].strip().strip('"')
    return None


def cfg_set(text, key, value, kind="raw"):
    """Modifie (ou ajoute) une directive : raw = « sv_maxclients 15 », set/sets/setr = « sets clé "valeur" »."""
    val = str(value)
    quoted = val if re.fullmatch(r"[\w.:/-]+", val) else '"' + val.replace('"', "'") + '"'
    lines = text.splitlines()
    for i, line in enumerate(lines):
        t = line.strip()
        if not t or t.startswith("#"):
            continue
        parts = t.split(None, 2)
        if parts[0].lower() in ("set", "sets", "setr") and len(parts) >= 2 and parts[1].lower() == key.lower():
            lines[i] = f"{parts[0]} {parts[1]} {quoted}"
            return "\n".join(lines) + "\n"
        if parts[0].lower() == key.lower():
            lines[i] = f"{parts[0]} {quoted}"
            return "\n".join(lines) + "\n"
    new = f"{key} {quoted}" if kind == "raw" else f"{kind} {key} {quoted}"
    return "\n".join(lines + [new]) + "\n"


RECIPE_HINTS = ("esx", "qbcore", "qb-core", "qbox", "legacy", "txadmin", "recipe", "cfx.re", "fivem server")


def sync_project_name(text, old_text=""):
    """La liste des serveurs FiveM affiche d'abord sv_projectName (puis sv_projectDesc), pas
    sv_hostname. La recette ESX/QBCore y met son propre nom : on y recopie donc le nom du
    serveur tant que le titre n'a pas été personnalisé (vide, nom de la recette, ou égal à
    l'ancien nom du serveur)."""
    host = cfg_get(text, "sv_hostname")
    if not host:
        return text
    pn = cfg_get(text, "sv_projectName") or ""
    old_host = cfg_get(old_text, "sv_hostname") if old_text else None
    if not pn or any(h in pn.lower() for h in RECIPE_HINTS) or (old_host and pn == old_host):
        text = cfg_set(text, "sv_projectName", host, "sets")
    desc = cfg_get(text, "sv_projectDesc") or ""
    if not desc or any(h in desc.lower() for h in RECIPE_HINTS):
        text = cfg_set(text, "sv_projectDesc", "Serveur roleplay MCIE", "sets")
    return text


def apply_mcie_defaults():
    """Une seule fois après le déploiement de la recette : 15 joueurs (ou le choix fait à l'installation),
    nom du serveur, langue. Ensuite, tout se règle dans le panneau."""
    c = cfg_path()
    flag = DATA / "cfg-initialise"
    if not c or not c.is_file() or flag.exists():
        return
    inst = read_kv(INSTALL_CONF)
    players = inst.get("MCIE_PLAYERS", "15")
    try:
        text = read_text(c)
        backup_cfg()
        text = cfg_set(text, "sv_maxclients", players)
        if not cfg_get(text, "sv_hostname") or "txAdmin" in (cfg_get(text, "sv_hostname") or "") or "Recipe" in (cfg_get(text, "sv_hostname") or ""):
            text = cfg_set(text, "sv_hostname", "MCIE GTA RP")
        text = cfg_set(text, "locale", "fr-FR", "sets")
        text = sync_project_name(text)
        if int(players) >= 32 and not cfg_get(text, "onesync"):
            text = cfg_set(text, "onesync", "on", "set")
        c.write_text(text, "utf-8")
        DATA.mkdir(parents=True, exist_ok=True)
        flag.write_text(datetime.datetime.now().isoformat(), "utf-8")
    except OSError:
        pass


# ---------------------------------------------------------------- système
def run(cmd, timeout=60, env=None):
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, env=env)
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
        du = shutil.disk_usage(CONF["fx_dir"] if Path(CONF["fx_dir"]).exists() else "/")
        info["diskTotal"], info["diskFree"] = du.total, du.free
    except OSError:
        pass
    try:
        info["load"] = os.getloadavg()[0]
    except OSError:
        pass
    for svc, key in ((CONF["service"], "gameMemory"), ("mariadb", "dbMemory")):
        rc, out = run(["systemctl", "show", "-p", "MemoryCurrent", "--value", svc], 5)
        if rc == 0 and out.strip().isdigit():
            info[key] = int(out.strip())
    return info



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


def wait_network(max_wait=120, host="runtime.fivem.net"):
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


PROBLEMS_GTA = [
    (r"sv_licenseKey|invalid license key|license key.*(invalid|not valid|missing)",
     "Clé de licence Cfx.re absente ou refusée (sv_licenseKey) : créez-la sur portal.cfx.re avec l'adresse "
     "IP publique du serveur, puis saisissez-la dans txAdmin."),
    (r"(could not|couldn't|failed to) (resolve|connect to|reach).*(cfx|fivem|keymaster)|heartbeat.*fail",
     "Le serveur n'a pas pu joindre Cfx.re au démarrage : vérifiez Internet et le DNS, puis redémarrez-le."),
    (r"Address already in use|could not bind|failed to bind",
     "Le port 30120 est déjà utilisé par un autre programme."),
    (r"(too many|more than).*(slots|clients).*|Element Club|sv_maxclients.*(exceed|limit)",
     "Trop de places (sv_maxclients) pour une licence gratuite : 48 maximum sans abonnement Cfx.re."),
]


def game_ports():
    c = cfg_path()
    text = read_text(c) if c else ""
    m = re.search(r":(\d+)", cfg_get(text, "endpoint_add_udp") or cfg_get(text, "endpoint_add_tcp") or "")
    p = int(m.group(1)) if m else 30120
    return [("tcp", p), ("udp", p)]


def net_diag():
    _, journal = run(["journalctl", "-u", CONF["service"], "-n", "600", "--no-pager", "-o", "cat"], 15)
    m = list(re.finditer(r"(?m)^.*(Started|Démarr).*$", journal))
    return net_status(game_ports(), journal[m[-1].start():] if m else journal, PROBLEMS_GTA,
                      "txAdmin tourne, mais le serveur FiveM n'écoute pas encore sur le port du jeu : terminez "
                      "l'assistant txAdmin (onglet Démarrage) ou cliquez sur « Start Server » dans txAdmin. "
                      "Tant que ce port est fermé, les joueurs obtiennent « délai dépassé ».")


def prepare_start():
    """Lancé par systemd avant chaque démarrage (ExecStartPre) : attend que le réseau soit prêt,
    pour que FXServer valide sa clé auprès de Cfx.re (sinon, connexion des joueurs refusée)."""
    wait_network()


def artifact_build():
    v = read_text(DATA / "artifact-version").strip()
    if v:
        return v
    m = re.search(r"(\d{4,6})", read_text(Path(CONF["fx_dir"]) / "alpine" / "opt" / "cfx-server" / "citizen" / "version.txt"))
    return m.group(1) if m else ""


def txadmin_pin():
    """Le code PIN affiché par txAdmin au premier démarrage (journal du service)."""
    rc, out = run(["journalctl", "-u", CONF["service"], "-n", "400", "--no-pager", "-o", "cat"], 15)
    lines = out.splitlines()
    pin = None
    for i, line in enumerate(lines):
        if "PIN" not in line.upper():
            continue
        m = re.search(r"\b(\d{4})\b", line)
        if m:
            pin = m.group(1)
            continue
        for nxt in lines[i + 1:i + 6]:      # le PIN est souvent affiché seul, dans un cadre, sous le message
            m = re.search(r"^[\W_]*(\d{4})[\W_]*$", nxt.strip())
            if m:
                pin = m.group(1)
                break
    return pin


# ---------------------------------------------------------------- copies de sécurité du server.cfg
def backup_cfg():
    c = cfg_path()
    if not c or not c.is_file():
        return None
    ts = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
    root = DATA / "backups"
    root.mkdir(parents=True, exist_ok=True)
    shutil.copy2(c, root / f"{ts}.cfg")
    for old in sorted(root.glob("*.cfg"))[:-40]:
        old.unlink(missing_ok=True)
    return ts


def list_backups():
    root = DATA / "backups"
    return sorted((p.stem for p in root.glob("*.cfg")), reverse=True) if root.exists() else []


# ---------------------------------------------------------------- ressources
def safe_name(name):
    if not re.fullmatch(r"[\w .()+\[\]-]{1,100}", name or "") or name.startswith(".") or ".." in name:
        raise ValueError("Nom de ressource invalide")
    return name


def list_resources():
    """Toutes les ressources présentes (dossiers contenant fxmanifest.lua ou __resource.lua)."""
    rd = resources_dir()
    res = []
    if not rd or not rd.is_dir():
        return res
    for man in list(rd.rglob("fxmanifest.lua")) + list(rd.rglob("__resource.lua")):
        d = man.parent
        rel = d.relative_to(rd).as_posix()
        if "/node_modules/" in "/" + rel + "/":
            continue
        cat = rel.split("/")[0] if rel.startswith("[") else ""
        info = {"name": d.name, "path": rel, "category": cat, "description": "", "version": ""}
        txt = read_text(man)
        for k in ("description", "version", "author"):
            m = re.search(rf"^\s*{k}\s+['\"](.+?)['\"]", txt, re.M)
            if m:
                info[k] = m.group(1)
        res.append(info)
    return sorted(res, key=lambda r: (r["category"], r["name"].lower()))


def install_resource_zip(data):
    rd = resources_dir()
    if not rd:
        raise ValueError("Le serveur n'est pas encore déployé (recette txAdmin) : aucun dossier resources/")
    try:
        zf = zipfile.ZipFile(io.BytesIO(data))
    except zipfile.BadZipFile:
        raise ValueError("Archive .zip invalide")
    names = zf.namelist()
    mans = [n for n in names if n.endswith("fxmanifest.lua") or n.endswith("__resource.lua")]
    if not mans:
        raise ValueError("Aucun fxmanifest.lua dans l'archive : ce n'est pas une ressource FiveM")
    dest_root = rd / "[mcie]"
    dest_root.mkdir(parents=True, exist_ok=True)
    installed = []
    for man in mans:
        parts = man.split("/")
        prefix = "/".join(parts[:-1])
        folder = safe_name(re.sub(r"[^\w .()+-]", "_", parts[-2] if len(parts) >= 2 else "ressource-" + secrets.token_hex(3)))
        dest = dest_root / folder
        members = [n for n in names if (not prefix or n.startswith(prefix + "/")) and not n.endswith("/")]
        for n in members:
            rel = n[len(prefix) + 1:] if prefix else n
            target = (dest / rel).resolve()
            if not rel or not str(target).startswith(str(dest.resolve()) + os.sep):
                raise ValueError("Chemin dangereux dans l'archive")
        if dest.exists():
            shutil.rmtree(dest)
        for n in members:
            rel = n[len(prefix) + 1:] if prefix else n
            t = dest / rel
            t.parent.mkdir(parents=True, exist_ok=True)
            with zf.open(n) as src, open(t, "wb") as out:
                shutil.copyfileobj(src, out)
        installed.append(folder)
    return installed


# ---------------------------------------------------------------- base de données
def db_info(with_password=False):
    d = read_kv(DB_CONF)
    info = {"host": d.get("DB_HOST", "127.0.0.1"), "port": d.get("DB_PORT", "3306"),
            "name": d.get("DB_NAME", ""), "user": d.get("DB_USER", "")}
    if with_password:
        info["password"] = d.get("DB_PASSWORD", "")
    if info["user"]:
        info["connection"] = f"mysql://{info['user']}:{'***' if not with_password else d.get('DB_PASSWORD','')}@{info['host']}/{info['name']}?charset=utf8mb4"
    return info


def db_backup():
    d = read_kv(DB_CONF)
    if not d.get("DB_NAME"):
        raise RuntimeError("Base de données non configurée")
    ts = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
    root = DATA / "db-backups"
    root.mkdir(parents=True, exist_ok=True)
    out = root / f"{d['DB_NAME']}-{ts}.sql.gz"
    env = dict(os.environ, MYSQL_PWD=d.get("DB_PASSWORD", ""))
    dump = shutil.which("mariadb-dump") or shutil.which("mysqldump") or "mariadb-dump"
    p = subprocess.run([dump, "-h", d.get("DB_HOST", "127.0.0.1"), "-u", d.get("DB_USER", ""),
                        "--single-transaction", "--routines", d["DB_NAME"]],
                       capture_output=True, env=env, timeout=600)
    if p.returncode != 0:
        raise RuntimeError("Sauvegarde impossible : " + p.stderr.decode("utf-8", "replace")[-300:])
    with gzip.open(out, "wb") as f:
        f.write(p.stdout)
    for old in sorted(root.glob("*.sql.gz"))[:-20]:
        old.unlink(missing_ok=True)
    return out.name


def db_backups():
    root = DATA / "db-backups"
    if not root.exists():
        return []
    return [{"name": p.name, "size": p.stat().st_size} for p in sorted(root.glob("*.sql.gz"), reverse=True)]


# ---------------------------------------------------------------- mise à jour de FXServer
def latest_artifact():
    try:
        with urllib.request.urlopen(CHANGELOG_API, timeout=20) as r:
            j = json.loads(r.read())
        if j.get("recommended_download"):
            return str(j.get("recommended")), j["recommended_download"]
    except Exception:
        pass
    with urllib.request.urlopen(ARTIFACTS_PAGE, timeout=20) as r:
        html = r.read().decode("utf-8", "replace")
    m = re.search(r'LATEST RECOMMENDED.*?href="\.?/?(\d+-[0-9a-f]+)/fx\.tar\.xz"', html, re.S) \
        or re.search(r'href="\.?/?(\d+-[0-9a-f]+)/fx\.tar\.xz"', html)
    if not m:
        raise RuntimeError("Version recommandée de FXServer introuvable")
    return m.group(1).split("-")[0], ARTIFACTS_PAGE + m.group(1) + "/fx.tar.xz"


def do_update():
    log = DATA / "update.log"
    fx = Path(CONF["fx_dir"])
    try:
        with open(log, "w", encoding="utf-8") as f:
            f.write(f"=== Mise à jour de FXServer — {datetime.datetime.now():%d/%m/%Y %H:%M} ===\n")
            build, url = latest_artifact()
            f.write(f"Version recommandée : {build}\n{url}\n")
            f.flush()
            tmp = DATA / "fx.tar.xz"
            with urllib.request.urlopen(url, timeout=600) as r, open(tmp, "wb") as out:
                shutil.copyfileobj(r, out)
            f.write(f"Téléchargé : {tmp.stat().st_size // 1048576} Mo\n")
            new = fx.parent / (fx.name + ".nouveau")
            if new.exists():
                shutil.rmtree(new)
            new.mkdir(parents=True)
            with tarfile.open(tmp, "r:xz") as t:
                t.extractall(new, filter="tar") if sys.version_info >= (3, 12) else t.extractall(new)
            old = fx.parent / (fx.name + ".ancien")
            if old.exists():
                shutil.rmtree(old)
            if fx.exists():
                fx.rename(old)
            new.rename(fx)
            tmp.unlink(missing_ok=True)
            (DATA / "artifact-version").write_text(build, "utf-8")
            f.write(f"\n=== Terminé : FXServer {build} installé (ancienne version gardée dans {old}) ===\n")
    except Exception as e:
        with open(log, "a", encoding="utf-8") as f:
            f.write(f"\nERREUR : {e}\n")
    finally:
        UPDATE["running"] = False


# ---------------------------------------------------------------- HTTP
class Handler(BaseHTTPRequestHandler):
    server_version = "MCIE-GTARP/" + VERSION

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

    def _send(self, code, body, ctype="application/json; charset=utf-8", extra=None):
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
        for k, v in (extra or {}).items():
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(body)

    def _deny(self):
        self.send_response(401)
        self.send_header("WWW-Authenticate", 'Basic realm="MCIE GTA RP Manager", charset="UTF-8"')
        self.send_header("Content-Length", "0")
        self.end_headers()

    def _body(self):
        n = int(self.headers.get("Content-Length") or 0)
        if n > 220_000_000:
            raise ValueError("Requête trop volumineuse (150 Mo maximum)")
        return json.loads(self.rfile.read(n).decode("utf-8") or "{}")

    def do_GET(self):
        if not self._authorized():
            return self._deny()
        u = urlparse(self.path)
        path = u.path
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
                apply_mcie_defaults()
                c = cfg_path()
                fx = Path(CONF["fx_dir"])
                return self._send(200, {
                    "version": VERSION, "product": PRODUCT, "state": service_state(),
                    "installed": (fx / "run.sh").exists(), "deployed": bool(c and c.is_file()),
                    "cfgPath": str(c) if c else "", "fxDir": str(fx), "txData": CONF["txdata"],
                    "build": artifact_build(), "updating": UPDATE["running"], "service": CONF["service"],
                    "txadminPort": CONF["txadmin_port"], "pin": txadmin_pin() if is_running() else None,
                    "system": sysinfo(), "install": read_kv(INSTALL_CONF), "db": db_info(), "net": net_diag(),
                })
            if path == "/api/config":
                c = cfg_path()
                return self._send(200, {"cfg": read_text(c) if c else "", "path": str(c) if c else ""})
            if path == "/api/resources":
                return self._send(200, {"resources": list_resources(), "path": str(resources_dir() or "")})
            if path == "/api/db":
                return self._send(200, {"db": db_info(with_password=True), "backups": db_backups()})
            if path == "/api/db/download":
                name = (u.query.split("name=", 1) + [""])[1]
                if not re.fullmatch(r"[\w.-]+\.sql\.gz", name):
                    raise ValueError("Nom invalide")
                f = DATA / "db-backups" / name
                return self._send(200, f.read_bytes(), "application/gzip",
                                  {"Content-Disposition": f'attachment; filename="{name}"'})
            if path == "/api/logs":
                rc, journal = run(["journalctl", "-u", CONF["service"], "-n", "200", "--no-pager", "-o", "short-iso"], 15)
                txlogs = sorted(Path(CONF["txdata"]).glob("*/logs/*.log"), key=lambda p: p.stat().st_mtime, reverse=True)
                return self._send(200, {"journal": journal, "txadmin": tail(txlogs[0]) if txlogs else "",
                                        "update": tail(DATA / "update.log")})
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
                c = cfg_path()
                if not c:
                    raise ValueError("Le serveur n'est pas encore déployé : terminez d'abord l'assistant txAdmin (onglet Démarrage)")
                text = body.get("cfg")
                if not isinstance(text, str) or len(text) > 2_000_000:
                    raise ValueError("Contenu invalide")
                with LOCK:
                    was = is_running()
                    old = read_text(c)
                    backup = backup_cfg()
                    text = sync_project_name(text.replace("\r\n", "\n"), old)
                    c.write_text(text, "utf-8")
                    msg = "Enregistré"
                    if body.get("restart"):
                        rc, out = systemctl("restart")
                        if rc != 0:
                            raise RuntimeError("Enregistré, mais redémarrage impossible : " + out)
                        msg = "Enregistré et serveur " + ("redémarré" if was else "démarré")
                    elif was:
                        msg = "Enregistré — redémarrez le serveur pour appliquer"
                return self._send(200, {"ok": True, "message": msg, "backup": backup})
            if path == "/api/server":
                action = body.get("action")
                with LOCK:
                    if action in ("start", "stop", "restart"):
                        if action != "stop" and UPDATE["running"]:
                            raise RuntimeError("Mise à jour en cours")
                        rc, out = systemctl(action)
                    elif action == "update":
                        if is_running():
                            raise RuntimeError("Arrêtez le serveur avant de mettre à jour FXServer")
                        if UPDATE["running"]:
                            raise RuntimeError("Mise à jour déjà en cours")
                        UPDATE["running"] = True
                        threading.Thread(target=do_update, daemon=True).start()
                        return self._send(200, {"ok": True, "message": "Mise à jour de FXServer lancée (voir Journaux)"})
                    else:
                        raise ValueError("Action inconnue")
                if rc != 0:
                    raise RuntimeError(out or "Échec de la commande systemctl")
                return self._send(200, {"ok": True, "message": "Commande envoyée"})
            if path == "/api/resources":
                if body.get("action") == "upload":
                    names = install_resource_zip(base64.b64decode(body.get("data", "")))
                    return self._send(200, {"ok": True, "installed": names,
                                            "message": "Ressource installée dans resources/[mcie] : " + ", ".join(names)})
                raise ValueError("Action inconnue")
            if path == "/api/db/backup":
                return self._send(200, {"ok": True, "message": "Sauvegarde créée : " + db_backup()})
            if path == "/api/backups/restore":
                name = str(body.get("name", ""))
                if not re.fullmatch(r"\d{8}-\d{6}", name):
                    raise ValueError("Copie invalide")
                return self._send(200, {"cfg": read_text(DATA / "backups" / f"{name}.cfg")})
            return self._send(404, {"error": "Introuvable"})
        except (ConnectionError, socket.timeout) as e:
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
    ap.add_argument("--setup", action="store_true")
    ap.add_argument("--set-password", action="store_true")
    ap.add_argument("--password-stdin", action="store_true")
    ap.add_argument("--port", type=int)
    ap.add_argument("--latest-artifact", action="store_true", help="affiche la version recommandée de FXServer et son adresse")
    ap.add_argument("--prepare-start", action="store_true", help="avant chaque démarrage : attend que le réseau soit prêt")
    ap.add_argument("--diagnostic", action="store_true", help="diagnostic de connexion des joueurs (« délai dépassé »)")
    a = ap.parse_args()

    if a.prepare_start:
        prepare_start()
        return
    if a.diagnostic:
        print_diag(net_diag())
        return
    if a.latest_artifact:
        build, url = latest_artifact()
        print(build, url)
        return
    if a.setup or a.set_password:
        if a.port:
            CONF["port"] = a.port
        if a.set_password or not CONF["password_hash"]:
            CONF["salt"] = secrets.token_hex(16)
            CONF["password_hash"] = hash_pw(ask_password(a.password_stdin), CONF["salt"])
        save_conf(CONF)
        DATA.mkdir(parents=True, exist_ok=True)
        print("Configuration enregistrée dans", CONF_PATH)
        return

    if not CONF["password_hash"]:
        sys.exit("Aucun mot de passe défini. Lancez : python3 app.py --setup")
    DATA.mkdir(parents=True, exist_ok=True)
    srv = ThreadingHTTPServer((CONF["listen"], int(CONF["port"])), Handler)
    print(f"{PRODUCT} {VERSION} — http://{CONF['listen']}:{CONF['port']}/", flush=True)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
