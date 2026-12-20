#!/usr/bin/env bash
# ============================================================================
#  MCIE ARK Server Manager — installation / mise à jour sur Debian 13 (Trixie)
#  https://github.com/mcie-project/mcie-ark-server-manager
#
#  sudo sh install.sh                       # panneau seul (installation ou mise à jour)
#  sudo sh install.sh --with-ark            # panneau + SteamCMD + serveur ARK (~18 Go)
#  sudo sh install.sh --with-ark --players 30 --map TheIsland
#
#  Relancer le script met toujours à jour une installation existante
#  (configuration, mot de passe et sauvegardes conservés).
# ============================================================================
[ -n "${BASH_VERSION:-}" ] || exec bash "$0" "$@"   # « sudo sh install.sh » fonctionne aussi
set -euo pipefail

PRODUCT="MCIE ARK Server Manager"
VERSION="1.0.7"
SRC="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
APP_DIR=/opt/mcie-ark-server-manager
CONF_DIR=/etc/mcie-ark
DATA_DIR=/var/lib/mcie-ark
ARK_USER=ark
ARK_HOME=/home/$ARK_USER
ARK_DIR=$ARK_HOME/arkserver
SERVICE=ark-server
PANEL_SERVICE=mcie-ark-panel

WITH_ARK=0; PLAYERS=""; MAP=""; PORT=9090; PW_STDIN=0; START=0; ASSUME_YES=0

usage() { sed -n '2,13p' "$0" | sed 's/^# \{0,1\}//'; exit 0; }
while [[ $# -gt 0 ]]; do
  case "$1" in
    --with-ark) WITH_ARK=1 ;;
    --players) PLAYERS="$2"; shift ;;
    --map) MAP="$2"; shift ;;
    --port) PORT="$2"; shift ;;
    --password-stdin) PW_STDIN=1 ;;
    --start) START=1 ;;
    -y|--yes) ASSUME_YES=1 ;;
    -h|--help) usage ;;
    *) echo "Option inconnue : $1"; usage ;;
  esac
  shift
done

c_ok=$'\e[32m'; c_warn=$'\e[33m'; c_err=$'\e[31m'; c_b=$'\e[1m'; c_0=$'\e[0m'
say()  { echo "${c_b}==>${c_0} $*"; }
ok()   { echo "  ${c_ok}✔${c_0} $*"; }
warn() { echo "  ${c_warn}⚠${c_0} $*"; }
die()  { echo "  ${c_err}✖ $*${c_0}" >&2; exit 1; }

[[ $EUID -eq 0 ]] || die "Lancez ce script en root : sudo sh install.sh"
[[ "$(dpkg --print-architecture)" == "amd64" ]] || die "Seule l'architecture amd64 (64 bits) est prise en charge par le serveur ARK."
# lu dans un sous-shell : /etc/os-release définit aussi VERSION
read -r OS_ID OS_VER < <(. /etc/os-release; echo "${ID:-?} ${VERSION_ID:-?}")
OS_NAME=$(. /etc/os-release; echo "${PRETTY_NAME:-inconnu}")
if [[ "$OS_ID" != "debian" || "$OS_VER" != "13" ]]; then
  warn "Système détecté : $OS_NAME. Ce projet est prévu pour Debian 13."
  [[ $ASSUME_YES -eq 1 ]] || { read -rp "  Continuer quand même ? [o/N] " r; [[ "$r" =~ ^[oOyY]$ ]] || exit 1; }
fi

# Valeurs mémorisées lors de l'installation par l'ISO ou d'une installation précédente
[[ -f $CONF_DIR/install.conf ]] && . "$CONF_DIR/install.conf" || true
PLAYERS="${PLAYERS:-${MCIE_PLAYERS:-30}}"
MAP="${MAP:-${MCIE_MAP:-TheIsland}}"
[[ "$PLAYERS" =~ ^[0-9]+$ ]] && (( PLAYERS >= 1 && PLAYERS <= 255 )) || die "Nombre de joueurs invalide : $PLAYERS"

# ---------------------------------------------------------------------------
# Besoins en ressources (mêmes formules que le panneau et l'installeur de l'ISO)
#   minimum   = carte + joueurs × 0,10 Go + 1 Go (Debian)
#   conseillé = (carte + joueurs × 0,15 Go + 1 Go) × 1,25
# ---------------------------------------------------------------------------
map_base() {
  case "$1" in
    TheIsland) echo 4.5 ;; TheCenter|ScorchedEarth_P|Aberration_P|Extinction|Valguero_P) echo 4 ;;
    Ragnarok|Fjordur) echo 5 ;; Genesis) echo 6 ;; CrystalIsles) echo 6.5 ;; LostIsland) echo 7 ;;
    Gen2) echo 12.5 ;; *) echo 6 ;;
  esac
}
BASE=$(map_base "$MAP")
RAM_MIN=$(awk -v b="$BASE" -v p="$PLAYERS" 'BEGIN{printf "%.1f", b+p*0.10+1}')
RAM_REC=$(awk -v b="$BASE" -v p="$PLAYERS" 'BEGIN{printf "%.1f", (b+p*0.15+1)*1.25}')
RAM_HAVE=$(awk '/MemTotal/{printf "%.1f", $2/1048576}' /proc/meminfo)
CPUS=$(nproc)
DISK_FREE=$(df -BG --output=avail / | tail -1 | tr -dc '0-9')

echo
echo "${c_b}══════════════════════════════════════════════════════════════${c_0}"
echo "${c_b}   $PRODUCT $VERSION — installation sur Debian 13${c_0}"
echo "${c_b}══════════════════════════════════════════════════════════════${c_0}"
cat <<EOF

  Configuration visée : carte $MAP, $PLAYERS joueurs connectés en même temps.

  Mémoire (RAM) : la carte seule occupe ≈ $BASE Go, chaque joueur ajoute
  50 à 150 Mo, chaque mod ≈ 300 Mo, Debian ≈ 1 Go.
    • minimum pour lancer le jeu : $RAM_MIN Go
    • conseillé (+25 % de marge) : $RAM_REC Go
    • cette machine              : $RAM_HAVE Go

  Processeur : 2 cœurs minimum, 4 conseillés (ce serveur : $CPUS).
  Disque     : 40 Go minimum, 60 Go conseillés sur SSD (libre : ${DISK_FREE} Go).
  Plateformes: PC Steam et PC Epic Games (cross-play). Xbox, PlayStation et
               Switch ne peuvent pas rejoindre un serveur ARK: Survival Evolved
               hébergé sous Linux.

EOF
if awk -v h="$RAM_HAVE" -v m="$RAM_MIN" 'BEGIN{exit !(h<m)}'; then
  warn "RAM insuffisante pour $PLAYERS joueurs : réduisez le nombre de joueurs ou ajoutez de la mémoire."
  warn "Un fichier d'échange (swap) permet de démarrer, mais le jeu sera plus lent."
elif awk -v h="$RAM_HAVE" -v r="$RAM_REC" 'BEGIN{exit !(h<r)}'; then
  warn "La RAM permet de lancer le jeu, mais sans marge pour la croissance du monde."
else
  ok "La RAM de cette machine est suffisante."
fi
if [[ $WITH_ARK -eq 1 && ${DISK_FREE:-0} -lt 30 ]]; then
  die "Espace disque insuffisant (${DISK_FREE} Go libres, 30 Go nécessaires pour télécharger ARK)."
fi
if [[ $ASSUME_YES -eq 0 ]]; then
  read -rp "  Poursuivre l'installation ? [O/n] " r; [[ -z "$r" || "$r" =~ ^[oOyY]$ ]] || exit 1
fi

# ---------------------------------------------------------------------------
say "Paquets de base"
export DEBIAN_FRONTEND=noninteractive
apt-get update -qq
apt-get install -y -qq python3 sudo curl ca-certificates procps >/dev/null
ok "python3, sudo, curl"

say "Utilisateur système « $ARK_USER »"
if ! id "$ARK_USER" &>/dev/null; then
  useradd -m -s /bin/bash "$ARK_USER"; ok "créé"
else
  ok "déjà présent"
fi
usermod -aG systemd-journal "$ARK_USER"
install -d -o "$ARK_USER" -g "$ARK_USER" "$ARK_DIR" "$DATA_DIR"
install -d -m 750 -o "$ARK_USER" -g "$ARK_USER" "$CONF_DIR"

say "Panneau web"
UPDATE_MODE=0; [[ -d $APP_DIR ]] && UPDATE_MODE=1
install -d "$APP_DIR" "$APP_DIR/assets"
install -m 644 "$SRC/panel/app.py" "$SRC/panel/index.html" "$APP_DIR/"
install -m 644 "$SRC"/panel/assets/* "$APP_DIR/assets/"
echo "$VERSION" > "$APP_DIR/VERSION"
[[ $UPDATE_MODE -eq 1 ]] && ok "mis à jour en version $VERSION" || ok "installé dans $APP_DIR"

export MCIE_ARK_CONF=$CONF_DIR/panel.json MCIE_ARK_DATA=$DATA_DIR
if [[ -f $CONF_DIR/panel.json ]] && grep -q '"password_hash": "[0-9a-f]' "$CONF_DIR/panel.json"; then
  ok "mot de passe du panneau conservé"
  runuser -u "$ARK_USER" -- env MCIE_ARK_CONF="$MCIE_ARK_CONF" MCIE_ARK_DATA="$MCIE_ARK_DATA" \
    python3 "$APP_DIR/app.py" --setup --ark-dir "$ARK_DIR" --port "$PORT" >/dev/null
else
  if [[ $PW_STDIN -eq 1 ]]; then
    IFS= read -r PANEL_PW
  else
    while true; do
      read -rsp "  Mot de passe du panneau (utilisateur « admin », 6 caractères min.) : " PANEL_PW; echo
      read -rsp "  Confirmez : " PW2; echo
      [[ "$PANEL_PW" == "$PW2" && ${#PANEL_PW} -ge 6 ]] && break
      warn "Les mots de passe ne correspondent pas ou sont trop courts."
    done
  fi
  printf '%s\n' "$PANEL_PW" | runuser -u "$ARK_USER" -- env MCIE_ARK_CONF="$MCIE_ARK_CONF" MCIE_ARK_DATA="$MCIE_ARK_DATA" \
    python3 "$APP_DIR/app.py" --setup --ark-dir "$ARK_DIR" --port "$PORT" --password-stdin >/dev/null
  unset PANEL_PW PW2
  ok "mot de passe enregistré"
fi

cat > "$CONF_DIR/install.conf" <<EOF
# Choix faits à l'installation (relus par install.sh et affichés dans le panneau)
MCIE_PLAYERS=$PLAYERS
MCIE_MAP=$MAP
MCIE_VERSION=$VERSION
EOF
chown "$ARK_USER:$ARK_USER" "$CONF_DIR/install.conf"

# ---------------------------------------------------------------------------
if [[ $WITH_ARK -eq 1 ]]; then
  say "SteamCMD (dépôts contrib/non-free et architecture i386)"
  if [[ -f /etc/apt/sources.list.d/debian.sources ]]; then
    sed -i -E '/^Components:/ { /contrib/! s/$/ contrib/; /non-free( |$)/! s/$/ non-free/ }' /etc/apt/sources.list.d/debian.sources
  fi
  if [[ -f /etc/apt/sources.list ]] && grep -qE '^deb .*debian' /etc/apt/sources.list; then
    sed -i -E '/^deb .*debian/ { / contrib/! s/$/ contrib/; / non-free( |$)/! s/$/ non-free/ }' /etc/apt/sources.list
  fi
  dpkg --add-architecture i386
  echo "steam steam/question select I AGREE" | debconf-set-selections
  echo "steam steam/license note ''" | debconf-set-selections
  apt-get update -qq
  apt-get install -y -qq steamcmd >/dev/null
  ok "SteamCMD installé"

  say "Téléchargement du serveur ARK: Survival Evolved (≈ 18 Go, 20 à 60 min selon la connexion)"
  for attempt in 1 2 3; do
    if runuser -u "$ARK_USER" -- /usr/games/steamcmd +force_install_dir "$ARK_DIR" +login anonymous \
         +app_update 376030 validate +quit; then
      [[ -x $ARK_DIR/ShooterGame/Binaries/Linux/ShooterGameServer ]] && break
    fi
    warn "Tentative $attempt échouée, nouvel essai…"; sleep 5
  done
  [[ -x $ARK_DIR/ShooterGame/Binaries/Linux/ShooterGameServer ]] || \
    die "Le téléchargement a échoué. Relancez : sudo sh install.sh --with-ark (ou le bouton « Mettre à jour » du panneau)"
  ok "serveur ARK installé dans $ARK_DIR"
fi

# ---------------------------------------------------------------------------
say "Configuration initiale du jeu"
CFG=$ARK_DIR/ShooterGame/Saved/Config/LinuxServer
install -d -o "$ARK_USER" -g "$ARK_USER" "$CFG"
if [[ ! -s $CFG/GameUserSettings.ini ]]; then
  ADMIN_PW=$(tr -dc 'A-Za-z0-9' </dev/urandom | head -c 14 || true)
  cat > "$CFG/GameUserSettings.ini" <<EOF
[ServerSettings]
ServerAdminPassword=$ADMIN_PW
RCONEnabled=True
AutoSavePeriodMinutes=15

[SessionSettings]
SessionName=MCIE ARK Server

[/Script/Engine.GameSession]
MaxPlayers=$PLAYERS

[MessageOfTheDay]
Message=Bienvenue sur le serveur MCIE ARK !
Duration=20
EOF
  touch "$CFG/Game.ini"
  chown "$ARK_USER:$ARK_USER" "$CFG/GameUserSettings.ini" "$CFG/Game.ini"
  echo "ADMIN_PASSWORD_INITIAL=$ADMIN_PW" > "$CONF_DIR/admin-password.txt"
  chmod 600 "$CONF_DIR/admin-password.txt"
  ok "GameUserSettings.ini créé ($PLAYERS joueurs, mot de passe admin dans $CONF_DIR/admin-password.txt)"
else
  ok "configuration existante conservée"
fi

if [[ ! -f $DATA_DIR/launch.json ]]; then
  cat > "$DATA_DIR/launch.json" <<EOF
{
  "launch": {"map": "$MAP", "customMap": "", "port": 7777, "queryPort": 27015, "rcon": true, "rconPort": 27020,
             "multihome": "", "altSaveDir": "", "noBattlEye": true, "crossplay": false, "clusterId": "", "clusterDir": "",
             "noTransferFromFiltering": false, "forceCaveFlyers": false, "automanagedmods": false, "gameLog": false, "extra": ""},
  "args": ["$MAP?listen?Port=7777?QueryPort=27015?RCONEnabled=True?RCONPort=27020", "-server", "-log", "-NoBattlEye"]
}
EOF
  rm -f "$DATA_DIR/start.sh"
fi
chown -R "$ARK_USER:$ARK_USER" "$DATA_DIR" "$CONF_DIR"
# régénère start.sh si besoin
runuser -u "$ARK_USER" -- env MCIE_ARK_CONF="$CONF_DIR/panel.json" MCIE_ARK_DATA="$DATA_DIR" \
  python3 -c "import sys; sys.path.insert(0,'$APP_DIR'); import app; import json; app.write_start_script(app.load_launch()['args'])"

# ---------------------------------------------------------------------------
say "Réseau et pare-feu (connexion des joueurs)"
# Adresse fixe : « allow-hotplug » laisse systemd démarrer le jeu avant que la carte réseau
# soit configurée ; le jeu ne joint alors pas ses services en ligne et les joueurs
# obtiennent « délai dépassé ». « auto » fait attendre le réseau au démarrage.
if [[ -f /etc/network/interfaces ]]; then
  for IFC in $(awk '$1=="iface" && $4=="static"{print $2}' /etc/network/interfaces); do
    if grep -qE "^allow-hotplug[[:space:]]+$IFC([[:space:]]|$)" /etc/network/interfaces; then
      cp -a /etc/network/interfaces "/etc/network/interfaces.avant-mcie-$(date +%Y%m%d-%H%M%S)"
      sed -i -E "s/^allow-hotplug[[:space:]]+$IFC([[:space:]]|$)/auto $IFC\1/" /etc/network/interfaces
      ok "carte $IFC (adresse fixe) : attendue au démarrage (auto)"
    fi
  done
fi
systemctl enable -q ifupdown-wait-online.service 2>/dev/null || true
# Pare-feu : ouvre les ports du jeu s'il y en a un actif (Debian n'en installe pas par défaut)
if command -v ufw >/dev/null 2>&1 && ufw status 2>/dev/null | grep -q "Status: active"; then
  for P in 7777:7778/udp 27015/udp; do ufw allow "$P" >/dev/null; done; ok "ports ouverts dans ufw : 7777:7778/udp 27015/udp"
elif command -v firewall-cmd >/dev/null 2>&1 && firewall-cmd --state >/dev/null 2>&1; then
  for P in 7777:7778/udp 27015/udp; do firewall-cmd -q --permanent --add-port="${P/:/-}"; done; firewall-cmd -q --reload
  ok "ports ouverts dans firewalld : 7777:7778/udp 27015/udp"
elif command -v nft >/dev/null 2>&1 && nft list ruleset 2>/dev/null | grep -qE "hook input.*policy drop"; then
  warn "Pare-feu nftables actif (politique « drop ») : ouvrez les ports 7777:7778/udp 27015/udp, sinon « délai dépassé »."
else
  ok "aucun pare-feu actif sur cette machine"
fi

cat > /usr/local/sbin/mcie-diagnostic-ark <<EOF
#!/bin/sh
# $PRODUCT : diagnostic de connexion des joueurs (« délai dépassé »)
exec runuser -u $ARK_USER -- env MCIE_ARK_CONF=$CONF_DIR/panel.json MCIE_ARK_DATA=$DATA_DIR python3 $APP_DIR/app.py --diagnostic
EOF
chmod 755 /usr/local/sbin/mcie-diagnostic-ark
ok "diagnostic : sudo mcie-diagnostic-ark"
# ---------------------------------------------------------------------------
say "Services systemd"
SYSTEMCTL=$(command -v systemctl)
cat > /etc/systemd/system/$SERVICE.service <<EOF
[Unit]
Description=Serveur ARK: Survival Evolved ($PRODUCT)
After=network-online.target
Wants=network-online.target

[Service]
Type=simple
User=$ARK_USER
Group=$ARK_USER
Environment=MCIE_ARK_CONF=$CONF_DIR/panel.json
Environment=MCIE_ARK_DATA=$DATA_DIR
# avant chaque démarrage : réapplique les réglages du panneau (ARK réécrit ses fichiers à l'arrêt)
# et passe le nom, le nombre de joueurs et l'adresse d'écoute sur la ligne de commande
ExecStartPre=/usr/bin/python3 $APP_DIR/app.py --prepare-start
ExecStart=$DATA_DIR/start.sh
LimitNOFILE=100000
Restart=on-failure
TimeoutStartSec=300
RestartSec=20
KillSignal=SIGINT
TimeoutStopSec=180
Nice=-5

[Install]
WantedBy=multi-user.target
EOF

cat > /etc/systemd/system/$PANEL_SERVICE.service <<EOF
[Unit]
Description=$PRODUCT (panneau web)
After=network-online.target
Wants=network-online.target

[Service]
Type=simple
User=$ARK_USER
Group=$ARK_USER
Environment=MCIE_ARK_CONF=$CONF_DIR/panel.json
Environment=MCIE_ARK_DATA=$DATA_DIR
ExecStart=/usr/bin/python3 $APP_DIR/app.py
Restart=always
RestartSec=3

[Install]
WantedBy=multi-user.target
EOF

cat > /etc/sudoers.d/mcie-ark <<EOF
# $PRODUCT : le panneau peut uniquement démarrer/arrêter le serveur ARK
$ARK_USER ALL=(root) NOPASSWD: $SYSTEMCTL start $SERVICE, $SYSTEMCTL stop $SERVICE, $SYSTEMCTL restart $SERVICE
EOF
chmod 440 /etc/sudoers.d/mcie-ark
visudo -cf /etc/sudoers.d/mcie-ark >/dev/null || { rm -f /etc/sudoers.d/mcie-ark; die "règle sudo invalide"; }

# limites système conseillées pour ARK
cat > /etc/sysctl.d/90-mcie-ark.conf <<EOF
fs.file-max=100000
vm.max_map_count=262144
EOF
sysctl -q --system || true

systemctl daemon-reload
systemctl enable -q $PANEL_SERVICE
systemctl restart $PANEL_SERVICE
ok "panneau démarré ($PANEL_SERVICE)"
if [[ -x $ARK_DIR/ShooterGame/Binaries/Linux/ShooterGameServer ]]; then
  systemctl enable -q $SERVICE
  ok "le serveur ARK démarrera automatiquement avec la machine"
  if [[ $START -eq 1 ]]; then systemctl start $SERVICE; ok "serveur ARK démarré (premier lancement : 2 à 5 minutes)"; fi
fi

# ---------------------------------------------------------------------------
IP=$(hostname -I 2>/dev/null | awk '{print $1}')
cat > /etc/issue <<EOF

  \e[1;33mMCIE ARK Server Manager\e[0m — Debian 13 (\l)
  Panneau web : \e[1mhttp://${IP:-<adresse-ip>}:$PORT\e[0m   (utilisateur : admin)

EOF
echo
echo "${c_ok}${c_b}Installation terminée.${c_0}"
cat <<EOF

  Panneau web   : http://${IP:-<adresse-ip>}:$PORT   (utilisateur « admin »)
  Serveur ARK   : $ARK_DIR
  Configuration : $CFG

  Ports à rediriger sur votre box vers ${IP:-ce serveur} :
    7777/UDP et 7778/UDP (jeu), 27015/UDP (liste des serveurs Steam).
  Ne pas ouvrir sur Internet : $PORT/TCP (panneau) et 27020/TCP (RCON).

  « Délai dépassé » en se connectant ? Diagnostic : panneau › Tableau de bord ›
  « Connexion des joueurs », ou en console : sudo mcie-diagnostic-ark
EOF
