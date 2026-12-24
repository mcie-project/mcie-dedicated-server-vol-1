#!/usr/bin/env python3
"""MCIE Dedicated Server Volume 1 — portail d'administration (port 6090).

Réunit les trois serveurs dédiés de la solution :
  ARK: Survival Evolved (panneau 9090), 7 Days to Die (panneau 8090), GTA RP / FiveM (panneau 7090).
Chaque serveur se démarre, s'arrête et se règle indépendamment ; le portail montre l'état de
chacun, la mémoire utilisée, et calcule la configuration nécessaire pour les faire tourner
en même temps. Python 3 standard uniquement.
"""
import argparse
import base64
import getpass
import hashlib
import hmac
import json
import os
import secrets
import shutil
import socket
import subprocess
import sys
import threading
import time
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

PRODUCT = "MCIE Dedicated Server Volume 1"
VERSION = "2.0.1"
HERE = Path(__file__).resolve().parent
CONF_PATH = Path(os.environ.get("MCIE_DS_CONF", "/etc/mcie-ds/portail.json"))
INSTALL_CONF = Path(os.environ.get("MCIE_DS_INSTALL", "/etc/mcie-ds/install.conf"))
UNIT_DIR = Path(os.environ.get("MCIE_DS_UNITS", "/etc/systemd/system"))
SYSTEMCTL = shutil.which("systemctl") or "/usr/bin/systemctl"

SERVERS = {
    "ark": {
        "nom": "ARK: Survival Evolved", "service": "ark-server", "panneau": "mcie-ark-panel",
        "port_panneau": 9090, "ports_jeu": "7777/UDP, 7778/UDP, 27015/UDP",
        "local": "27020/TCP (RCON)", "plateformes": "PC (Steam, Epic Games)",
        "conf": "/etc/mcie-ark/install.conf", "ports_json": "/var/lib/mcie-ark/ports.json",
    },
    "7d2d": {
        "nom": "7 Days to Die", "service": "7dtd-server", "panneau": "mcie-7d2d-panel",
        "port_panneau": 8090, "ports_jeu": "26900/TCP+UDP, 26901-26903/UDP",
        "local": "8081/TCP (telnet)", "plateformes": "PC Steam (PS5 / Xbox Series : 8 joueurs max.)",
        "conf": "/etc/mcie-7d2d/install.conf", "ports_json": "/var/lib/mcie-7d2d/ports.json",
    },
    "gtarp": {
        "nom": "GTA RP (FiveM)", "service": "mcie-fivem", "panneau": "mcie-gtarp-panel",
        "port_panneau": 7090, "ports_jeu": "30120/TCP+UDP",
        "local": "40120/TCP (txAdmin)", "plateformes": "PC (GTA V pour PC + FiveM)",
        "conf": "/etc/mcie-gtarp/install.conf", "ports_json": "/var/lib/mcie-gtarp/ports.json",
    },
}
ACTIONS = {"start", "stop", "restart", "enable", "disable"}

DEFAULT_CONF = {"listen": "0.0.0.0", "port": 6090, "salt": "", "password_hash": ""}


# ---------------------------------------------------------------- configuration, mot de passe
def load_conf():
    c = dict(DEFAULT_CONF)
    try:
        c.update(json.loads(CONF_PATH.read_text()))
    except (OSError, ValueError):
        pass
    return c


def save_conf(c):
    CONF_PATH.parent.mkdir(parents=True, exist_ok=True)
    tmp = CONF_PATH.with_suffix(".tmp")
    tmp.write_text(json.dumps(c, indent=2))
    os.chmod(tmp, 0o600)
    tmp.replace(CONF_PATH)


def hash_pw(pw, salt):
    return hashlib.pbkdf2_hmac("sha256", pw.encode(), bytes.fromhex(salt), 200_000).hex()


def ask_password(from_stdin):
    if from_stdin:
        pw = sys.stdin.readline().rstrip("\n")
    else:
        pw = getpass.getpass("Mot de passe du portail (utilisateur admin) : ")
        if pw != getpass.getpass("Confirmez : "):
            sys.exit("Les mots de passe ne correspondent pas.")
    if len(pw) < 6:
        sys.exit("Mot de passe trop court (6 caractères minimum).")
    return pw


CONF = load_conf()


# ---------------------------------------------------------------- état du système
def read_kv(path):
    out = {}
    try:
        for line in Path(path).read_text().splitlines():
            if "=" in line and not line.lstrip().startswith("#"):
                k, v = line.split("=", 1)
                out[k.strip()] = v.strip().strip('"')
    except OSError:
        pass
    return out


def run(args, timeout=10):
    try:
        p = subprocess.run(args, capture_output=True, text=True, timeout=timeout)
        return p.returncode, (p.stdout + p.stderr).strip()
    except (OSError, subprocess.TimeoutExpired) as e:
        return 1, str(e)


def unit_state(unit):
    rc, out = run([SYSTEMCTL, "show", unit, "-p", "ActiveState", "-p", "UnitFileState",
                   "-p", "MemoryCurrent", "-p", "ActiveEnterTimestampMonotonic", "--no-pager"])
    st = {"actif": False, "auto": False, "memoire": 0, "depuis": 0}
    if rc != 0:
        return st
    kv = dict(line.split("=", 1) for line in out.splitlines() if "=" in line)
    st["etat"] = kv.get("ActiveState", "inconnu")
    st["actif"] = kv.get("ActiveState") == "active"
    st["auto"] = kv.get("UnitFileState") == "enabled"
    mem = kv.get("MemoryCurrent", "")
    st["memoire"] = int(mem) if mem.isdigit() else 0
    ts = kv.get("ActiveEnterTimestampMonotonic", "0")
    if st["actif"] and ts.isdigit() and int(ts) > 0:
        try:
            up = float(Path("/proc/uptime").read_text().split()[0])
            st["depuis"] = max(0, int(up - int(ts) / 1e6))
        except (OSError, ValueError):
            pass
    return st


def host_info():
    mem = {}
    try:
        for line in Path("/proc/meminfo").read_text().splitlines():
            k, v = line.split(":", 1)
            mem[k] = int(v.split()[0]) * 1024
    except OSError:
        pass
    du = shutil.disk_usage("/")
    try:
        load = os.getloadavg()
    except OSError:
        load = (0, 0, 0)
    return {
        "ram_totale": mem.get("MemTotal", 0), "ram_dispo": mem.get("MemAvailable", 0),
        "swap_total": mem.get("SwapTotal", 0), "swap_libre": mem.get("SwapFree", 0),
        "disque_total": du.total, "disque_libre": du.free,
        "coeurs": os.cpu_count() or 1, "charge": [round(x, 2) for x in load],
        "nom": os.uname().nodename,
    }


def status():
    inst = read_kv(INSTALL_CONF)
    out = {"produit": PRODUCT, "version": VERSION, "machine": host_info(), "serveurs": []}
    for key, s in SERVERS.items():
        installe = (UNIT_DIR / f"{s['service']}.service").exists()
        d = {"id": key, "nom": s["nom"], "installe": installe, "port_panneau": s["port_panneau"],
             "ports_jeu": s["ports_jeu"], "local": s["local"], "plateformes": s["plateformes"]}
        if installe:
            d["jeu"] = unit_state(s["service"])
            d["panneau"] = unit_state(s["panneau"])
            c = read_kv(s["conf"])          # lisible seulement si les droits le permettent
            k = key.upper()
            d["joueurs"] = inst.get(f"MCIE_{k}_PLAYERS") or c.get("MCIE_PLAYERS", "")
            d["detail"] = (inst.get(f"MCIE_{k}_DETAIL") or c.get("MCIE_MAP") or c.get("MCIE_WORLD")
                           or c.get("MCIE_FRAMEWORK", ""))
        out["serveurs"].append(d)
    return out


# ports attendus par serveur : (protocole, port)
EXPECTED = {
    "ark": [("udp", 7777), ("udp", 7778), ("udp", 27015)],
    "7d2d": [("tcp", 26900), ("udp", 26900), ("udp", 26901), ("udp", 26902)],
    "gtarp": [("tcp", 30120), ("udp", 30120)],
}
_PUBLIC = {"ip": "", "t": 0.0}


def local_ip():
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.connect(("192.0.2.1", 9))
            return s.getsockname()[0]
    except OSError:
        return ""


def public_ip():
    """Adresse publique, cherchée en tâche de fond : le diagnostic s'affiche tout de suite,
    même sans Internet (avant : jusqu'à 8 s d'attente, ou « Diagnostic indisponible »)."""
    if time.time() - _PUBLIC["t"] > 600 and not _PUBLIC.get("busy"):
        _PUBLIC["busy"] = True
        threading.Thread(target=_fetch_public_ip, daemon=True).start()
    return _PUBLIC["ip"]


def _fetch_public_ip():
    try:
        _fetch_public_ip_now()
    finally:
        _PUBLIC["busy"] = False
        _PUBLIC["t"] = time.time() if _PUBLIC["ip"] else time.time() - 540  # nouvel essai dans 1 min


def _fetch_public_ip_now():
    for url in ("https://api.ipify.org", "https://ifconfig.me/ip"):
        try:
            with urllib.request.urlopen(url, timeout=4) as r:
                ip = r.read(64).decode().strip()
            if ip.count(".") == 3:
                _PUBLIC.update(ip=ip, t=time.time())
                return ip
        except (OSError, ValueError):
            continue
    return ""


def listening():
    rc, out = run(["ss", "-H", "-lntu"])
    res = set()
    if rc == 0:
        for line in out.splitlines():
            f = line.split()
            if len(f) >= 5:
                try:
                    res.add((f[0], int(f[4].rsplit(":", 1)[1])))
                except ValueError:
                    pass
    return res


def game_ports(key):
    """Ports réellement utilisés : ceux publiés par le panneau du serveur (ports.json, mis à jour
    à chaque démarrage et à chaque ouverture du panneau), sinon les ports par défaut."""
    try:
        j = json.loads(Path(SERVERS[key]["ports_json"]).read_text("utf-8"))
        ports = [(p["proto"].lower(), int(p["port"])) for p in j.get("ports", [])]
        if ports:
            return ports
    except (OSError, ValueError, KeyError, TypeError):
        pass
    return EXPECTED[key]


CONNECT = {
    "ark": "ARK : onglet LAN de la liste des serveurs, ou console (Tab) : open {ip}:{port}",
    "7d2d": "7 Days to Die : Rejoindre une partie › LAN, ou « Se connecter à l'IP » {ip} port {port}",
    "gtarp": "FiveM : touche F8 puis connect {ip}:{port}",
}


def network():
    lst = listening()
    ip = local_ip()
    out = {"ip_locale": ip, "ip_publique": public_ip(), "serveurs": []}
    for key in EXPECTED:
        s = SERVERS[key]
        if not (UNIT_DIR / f"{s['service']}.service").exists():
            continue
        ports = game_ports(key)
        out["serveurs"].append({"id": key, "nom": s["nom"], "actif": unit_state(s["service"])["actif"],
                                "lan": CONNECT[key].format(ip=ip or "IP", port=ports[0][1]),
                                "ports": [{"proto": pr.upper(), "port": po,
                                           "ouvert": (pr, po) in lst or (pr == "udp" and ("udp", po) in lst)}
                                          for pr, po in ports]})
    return out


def server_action(key, action):
    if key not in SERVERS or action not in ACTIONS:
        return False, "Action inconnue."
    s = SERVERS[key]
    if not (UNIT_DIR / f"{s['service']}.service").exists():
        return False, f"{s['nom']} n'est pas installé sur cette machine."
    rc, out = run(["sudo", "-n", SYSTEMCTL, action, s["service"]], timeout=120)
    if rc != 0:
        return False, out or "La commande a échoué."
    msg = {"start": "démarré", "stop": "arrêté", "restart": "redémarré",
           "enable": "démarrera automatiquement avec la machine",
           "disable": "ne démarrera plus automatiquement"}[action]
    return True, f"{s['nom']} : {msg}."


# ---------------------------------------------------------------- serveur HTTP
class Handler(BaseHTTPRequestHandler):
    server_version = "MCIE-Portail"

    def log_message(self, fmt, *args):
        sys.stderr.write("%s %s\n" % (self.address_string(), fmt % args))

    def auth_ok(self):
        h = self.headers.get("Authorization", "")
        if not h.startswith("Basic "):
            return False
        try:
            user, pw = base64.b64decode(h[6:]).decode().split(":", 1)
        except (ValueError, UnicodeDecodeError):
            return False
        if user != "admin" or not CONF["password_hash"]:
            return False
        return hmac.compare_digest(hash_pw(pw, CONF["salt"]), CONF["password_hash"])

    def send(self, code, body, ctype="application/json; charset=utf-8"):
        if isinstance(body, (dict, list)):
            body = json.dumps(body, ensure_ascii=False)
        if isinstance(body, str):
            body = body.encode()
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("Referrer-Policy", "no-referrer")
        self.end_headers()
        self.wfile.write(body)

    def deny(self):
        self.send_response(401)
        self.send_header("WWW-Authenticate", 'Basic realm="MCIE Dedicated Server", charset="UTF-8"')
        self.send_header("Content-Length", "0")
        self.end_headers()

    def do_GET(self):
        if not self.auth_ok():
            return self.deny()
        path = self.path.split("?", 1)[0]
        if path in ("/", "/index.html"):
            return self.send(200, (HERE / "index.html").read_bytes(), "text/html; charset=utf-8")
        if path.startswith("/assets/"):
            f = (HERE / path.lstrip("/")).resolve()
            if f.is_file() and HERE / "assets" in f.parents:
                ct = {".jpg": "image/jpeg", ".png": "image/png", ".svg": "image/svg+xml"}.get(f.suffix, "application/octet-stream")
                return self.send(200, f.read_bytes(), ct)
            return self.send(404, {"erreur": "introuvable"})
        if path == "/api/status":
            return self.send(200, status())
        if path == "/api/reseau":
            return self.send(200, network())
        return self.send(404, {"erreur": "introuvable"})

    def do_POST(self):
        if not self.auth_ok():
            return self.deny()
        if self.headers.get("X-MCIE-Portail") != "1":
            return self.send(403, {"erreur": "requête refusée"})
        try:
            n = min(int(self.headers.get("Content-Length", "0")), 10_000)
            data = json.loads(self.rfile.read(n) or b"{}")
        except ValueError:
            return self.send(400, {"erreur": "JSON invalide"})
        if self.path == "/api/serveur":
            ok, msg = server_action(str(data.get("id", "")), str(data.get("action", "")))
            return self.send(200 if ok else 400, {"ok": ok, "message": msg})
        return self.send(404, {"erreur": "introuvable"})


def main():
    ap = argparse.ArgumentParser(description=PRODUCT + " — portail")
    ap.add_argument("--setup", action="store_true", help="écrit la configuration (et le mot de passe s'il manque)")
    ap.add_argument("--set-password", action="store_true", help="change le mot de passe du portail")
    ap.add_argument("--password-stdin", action="store_true")
    ap.add_argument("--port", type=int)
    ap.add_argument("--status", action="store_true", help="affiche l'état des serveurs (JSON)")
    a = ap.parse_args()

    if a.status:
        print(json.dumps(status(), ensure_ascii=False, indent=2))
        return
    if a.setup or a.set_password:
        if a.port:
            CONF["port"] = a.port
        if a.set_password or not CONF["password_hash"]:
            CONF["salt"] = secrets.token_hex(16)
            CONF["password_hash"] = hash_pw(ask_password(a.password_stdin), CONF["salt"])
        save_conf(CONF)
        print("Configuration enregistrée dans", CONF_PATH)
        return
    if not CONF["password_hash"]:
        sys.exit("Aucun mot de passe défini. Lancez : python3 app.py --setup")
    srv = ThreadingHTTPServer((CONF["listen"], int(CONF["port"])), Handler)
    print(f"{PRODUCT} {VERSION} — portail sur http://{CONF['listen']}:{CONF['port']}/", flush=True)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
