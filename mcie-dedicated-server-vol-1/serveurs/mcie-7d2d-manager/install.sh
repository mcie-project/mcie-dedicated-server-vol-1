#!/usr/bin/env bash
# ============================================================================
#  MCIE 7D2D Manager — installation / mise à jour sur Debian 13 (Trixie)
#  https://github.com/mcie-project/mcie-7d2d-manager
#
#  sudo sh install.sh                              # panneau seul (installation ou mise à jour)
#  sudo sh install.sh --with-game                  # panneau + SteamCMD + serveur 7 Days to Die
#  sudo sh install.sh --with-game --players 8 --world RWG:8192 --crossplay
#
#  Relancer le script met toujours à jour une installation existante
#  (configuration, mot de passe et sauvegardes conservés).
# ============================================================================
[ -n "${BASH_VERSION:-}" ] || exec bash "$0" "$@"   # « sudo sh install.sh » fonctionne aussi
set -euo pipefail

PRODUCT="MCIE 7D2D Manager"
VERSION="1.0.7"
SRC="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
APP_DIR=/opt/mcie-7d2d-manager
CONF_DIR=/etc/mcie-7d2d
DATA_DIR=/var/lib/mcie-7d2d
GAME_USER=sdtd
GAME_HOME=/home/$GAME_USER
GAME_DIR=$GAME_HOME/server
CONFIG_XML=$GAME_HOME/serverconfig.xml
SERVICE=7dtd-server
PANEL_SERVICE=mcie-7d2d-panel
APPID=294420

WITH_GAME=0; PLAYERS=""; WORLD=""; CROSSPLAY=""; PORT=8090; PW_STDIN=0; START=0; ASSUME_YES=0
usage() { sed -n '2,13p' "$0" | sed 's/^# \{0,1\}//'; exit 0; }
while [[ $# -gt 0 ]]; do
  case "$1" in
    --with-game) WITH_GAME=1 ;;
    --players) PLAYERS="$2"; shift ;;
    --world) WORLD="$2"; shift ;;
    --crossplay) CROSSPLAY=1 ;;
    --no-crossplay) CROSSPLAY=0 ;;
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
[[ "$(dpkg --print-architecture)" == "amd64" ]] || die "Seule l'architecture amd64 (64 bits) est prise en charge."
# lu dans un sous-shell : /etc/os-release définit aussi VERSION
read -r OS_ID OS_VER < <(. /etc/os-release; echo "${ID:-?} ${VERSION_ID:-?}")
OS_NAME=$(. /etc/os-release; echo "${PRETTY_NAME:-inconnu}")
if [[ "$OS_ID" != "debian" || "$OS_VER" != "13" ]]; then
  warn "Système détecté : $OS_NAME. Ce projet est prévu pour Debian 13."
  [[ $ASSUME_YES -eq 1 ]] || { read -rp "  Continuer quand même ? [o/N] " r; [[ "$r" =~ ^[oOyY]$ ]] || exit 1; }
fi

# shellcheck disable=SC1091
[[ -f $CONF_DIR/install.conf ]] && . "$CONF_DIR/install.conf" || true
PLAYERS="${PLAYERS:-${MCIE_PLAYERS:-8}}"
WORLD="${WORLD:-${MCIE_WORLD:-Navezgane}}"
CROSSPLAY="${CROSSPLAY:-${MCIE_CROSSPLAY:-0}}"
[[ "$PLAYERS" =~ ^[0-9]+$ ]] && (( PLAYERS >= 1 && PLAYERS <= 100 )) || die "Nombre de joueurs invalide : $PLAYERS"
case "$WORLD" in Navezgane|RWG:6144|RWG:8192|RWG:10240) ;; *) die "Monde invalide : $WORLD (Navezgane, RWG:6144, RWG:8192 ou RWG:10240)";; esac
if [[ $CROSSPLAY == 1 ]]; then
  (( PLAYERS > 8 )) && { warn "Cross-play consoles : 8 joueurs maximum, valeur ramenée à 8."; PLAYERS=8; }
  [[ $WORLD == RWG:10240 ]] && { warn "Cross-play consoles : monde 8K maximum, valeur ramenée à RWG:8192."; WORLD=RWG:8192; }
fi

# ---------------------------------------------------------------------------
# Besoins (mêmes formules que le panneau et l'installeur de l'ISO)
#   minimum   = monde + joueurs × 0,2 Go + 1 Go (Debian)
#   conseillé = max(8, (monde + joueurs × 0,4 Go + 1 Go) × 1,25)
# ---------------------------------------------------------------------------
case "$WORLD" in Navezgane|RWG:6144) BASE=4 ;; RWG:8192) BASE=5 ;; RWG:10240) BASE=6 ;; esac
RAM_MIN=$(awk -v b="$BASE" -v p="$PLAYERS" 'BEGIN{printf "%.1f", b+p*0.2+1}')
RAM_REC=$(awk -v b="$BASE" -v p="$PLAYERS" 'BEGIN{r=(b+p*0.4+1)*1.25; if(r<8)r=8; printf "%.1f", r}')
RAM_HAVE=$(awk '/MemTotal/{printf "%.1f", $2/1048576}' /proc/meminfo)
CPUS=$(nproc)
DISK_FREE=$(df -BG --output=avail / | tail -1 | tr -dc '0-9')

echo
echo "${c_b}══════════════════════════════════════════════════════════════${c_0}"
echo "${c_b}   $PRODUCT $VERSION — installation sur Debian 13${c_0}"
echo "${c_b}══════════════════════════════════════════════════════════════${c_0}"
cat <<EOF

  Configuration visée : monde $WORLD, $PLAYERS joueurs, cross-play consoles : $([[ $CROSSPLAY == 1 ]] && echo oui || echo non).

  Mémoire (RAM) : le monde occupe ≈ $BASE Go, chaque joueur ajoute 200 à 400 Mo
  (sa zone de carte et ses zombies pendant la lune de sang), Debian ≈ 1 Go.
    • minimum pour lancer le jeu : $RAM_MIN Go
    • conseillé (+25 %, 8 Go mini): $RAM_REC Go
    • cette machine              : $RAM_HAVE Go

  Processeur : 4 cœurs minimum, fréquence élevée conseillée (ce serveur : $CPUS).
  Disque     : 60 Go minimum, 100 Go conseillés sur SSD (libre : ${DISK_FREE} Go).
  Plateformes: PC Steam ; PS5 et Xbox Series X|S si le cross-play est activé
               (8 joueurs max, EAC actif, aucun mod, monde 8K max).
               PS4, Xbox One et Switch : non.

EOF
if awk -v h="$RAM_HAVE" -v m="$RAM_MIN" 'BEGIN{exit !(h<m)}'; then
  warn "RAM insuffisante pour $PLAYERS joueurs : réduisez le nombre de joueurs ou la taille du monde."
elif awk -v h="$RAM_HAVE" -v r="$RAM_REC" 'BEGIN{exit !(h<r)}'; then
  warn "La RAM permet de lancer le jeu, mais sans marge pour la lune de sang."
else
  ok "La RAM de cette machine est suffisante."
fi
(( CPUS < 4 )) && warn "Moins de 4 cœurs : la lune de sang risque de ralentir le serveur."
if [[ $WITH_GAME -eq 1 && ${DISK_FREE:-0} -lt 30 ]]; then
  die "Espace disque insuffisant (${DISK_FREE} Go libres, 30 Go nécessaires)."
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

say "Utilisateur système « $GAME_USER »"
if ! id "$GAME_USER" &>/dev/null; then useradd -m -s /bin/bash "$GAME_USER"; ok "créé"; else ok "déjà présent"; fi
usermod -aG systemd-journal "$GAME_USER"
install -d -o "$GAME_USER" -g "$GAME_USER" "$GAME_DIR" "$GAME_HOME/logs" "$DATA_DIR"
install -d -m 750 -o "$GAME_USER" -g "$GAME_USER" "$CONF_DIR"

say "Panneau web"
UPDATE_MODE=0; [[ -d $APP_DIR ]] && UPDATE_MODE=1
install -d "$APP_DIR" "$APP_DIR/assets"
install -m 644 "$SRC/panel/app.py" "$SRC/panel/index.html" "$APP_DIR/"
install -m 644 "$SRC"/panel/assets/* "$APP_DIR/assets/"
echo "$VERSION" > "$APP_DIR/VERSION"
[[ $UPDATE_MODE -eq 1 ]] && ok "mis à jour en version $VERSION" || ok "installé dans $APP_DIR"

PANEL_ENV=(env MCIE_7D2D_CONF="$CONF_DIR/panel.json" MCIE_7D2D_DATA="$DATA_DIR")
panel() { runuser -u "$GAME_USER" -- "${PANEL_ENV[@]}" python3 "$APP_DIR/app.py" "$@"; }
if [[ -f $CONF_DIR/panel.json ]] && grep -q '"password_hash": "[0-9a-f]' "$CONF_DIR/panel.json"; then
  panel --setup --server-dir "$GAME_DIR" --config-file "$CONFIG_XML" --port "$PORT" >/dev/null
  ok "mot de passe du panneau conservé"
else
  if [[ $PW_STDIN -eq 1 ]]; then IFS= read -r PANEL_PW; else
    while true; do
      read -rsp "  Mot de passe du panneau (utilisateur « admin », 6 caractères min.) : " PANEL_PW; echo
      read -rsp "  Confirmez : " PW2; echo
      [[ "$PANEL_PW" == "$PW2" && ${#PANEL_PW} -ge 6 ]] && break
      warn "Les mots de passe ne correspondent pas ou sont trop courts."
    done
  fi
  printf '%s\n' "$PANEL_PW" | panel --setup --server-dir "$GAME_DIR" --config-file "$CONFIG_XML" --port "$PORT" --password-stdin >/dev/null
  unset PANEL_PW PW2
  ok "mot de passe enregistré"
fi

cat > "$CONF_DIR/install.conf" <<EOF
# Choix faits à l'installation (relus par install.sh et affichés dans le panneau)
MCIE_PLAYERS=$PLAYERS
MCIE_WORLD=$WORLD
MCIE_CROSSPLAY=$CROSSPLAY
MCIE_VERSION=$VERSION
EOF

# ---------------------------------------------------------------------------
if [[ $WITH_GAME -eq 1 ]]; then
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

  say "Téléchargement du serveur 7 Days to Die (plusieurs Go, 10 à 40 min selon la connexion)"
  for attempt in 1 2 3; do
    if runuser -u "$GAME_USER" -- /usr/games/steamcmd +force_install_dir "$GAME_DIR" +login anonymous \
         +app_update $APPID validate +quit; then
      [[ -x $GAME_DIR/7DaysToDieServer.x86_64 ]] && break
    fi
    warn "Tentative $attempt échouée, nouvel essai…"; sleep 5
  done
  [[ -x $GAME_DIR/7DaysToDieServer.x86_64 ]] || \
    die "Le téléchargement a échoué. Relancez : sudo sh install.sh --with-game (ou le bouton « Mettre à jour » du panneau)"
  ok "serveur 7 Days to Die installé dans $GAME_DIR"
fi

# ---------------------------------------------------------------------------
say "Configuration du jeu"
if [[ ! -s $CONFIG_XML ]]; then
  if [[ -f $GAME_DIR/serverconfig.xml ]]; then
    cp "$GAME_DIR/serverconfig.xml" "$CONFIG_XML"
  else
    printf '<?xml version="1.0"?>\n<ServerSettings>\n</ServerSettings>\n' > "$CONFIG_XML"
  fi
  chown "$GAME_USER:$GAME_USER" "$CONFIG_XML"
  TELNET_PW=$(tr -dc 'A-Za-z0-9' </dev/urandom | head -c 14 || true)
  if [[ $WORLD == Navezgane ]]; then GW=Navezgane; WS=6144; else GW=RWG; WS=${WORLD#RWG:}; fi
  XP=false; [[ $CROSSPLAY == 1 ]] && XP=true
  panel --set-prop ServerName "MCIE 7D2D Server" --set-prop ServerDescription "Serveur 7 Days to Die — MCIE" \
        --set-prop ServerMaxPlayerCount "$PLAYERS" --set-prop GameWorld "$GW" --set-prop WorldGenSize "$WS" \
        --set-prop WorldGenSeed "MCIE" --set-prop GameName "MCIE" --set-prop Region "Europe" --set-prop Language "French" \
        --set-prop TelnetEnabled true --set-prop TelnetPort 8081 --set-prop TelnetPassword "$TELNET_PW" \
        --set-prop EACEnabled true --set-prop ServerAllowCrossplay "$XP" --set-prop IgnoreEOSSanctions false \
        --set-prop WebDashboardEnabled false
  echo "TELNET_PASSWORD_INITIAL=$TELNET_PW" > "$CONF_DIR/telnet-password.txt"
  chmod 600 "$CONF_DIR/telnet-password.txt"
  ok "serverconfig.xml créé ($PLAYERS joueurs, monde $WORLD, cross-play $XP)"
else
  ok "configuration existante conservée ($CONFIG_XML)"
fi
chown -R "$GAME_USER:$GAME_USER" "$DATA_DIR" "$CONF_DIR" "$GAME_HOME/logs"
panel --write-start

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
  for P in 26900/tcp 26900:26903/udp; do ufw allow "$P" >/dev/null; done; ok "ports ouverts dans ufw : 26900/tcp 26900:26903/udp"
elif command -v firewall-cmd >/dev/null 2>&1 && firewall-cmd --state >/dev/null 2>&1; then
  for P in 26900/tcp 26900:26903/udp; do firewall-cmd -q --permanent --add-port="${P/:/-}"; done; firewall-cmd -q --reload
  ok "ports ouverts dans firewalld : 26900/tcp 26900:26903/udp"
elif command -v nft >/dev/null 2>&1 && nft list ruleset 2>/dev/null | grep -qE "hook input.*policy drop"; then
  warn "Pare-feu nftables actif (politique « drop ») : ouvrez les ports 26900/tcp 26900:26903/udp, sinon « délai dépassé »."
else
  ok "aucun pare-feu actif sur cette machine"
fi

cat > /usr/local/sbin/mcie-diagnostic-7d2d <<EOF
#!/bin/sh
# $PRODUCT : diagnostic de connexion des joueurs (« délai dépassé »)
exec runuser -u $GAME_USER -- env MCIE_7D2D_CONF=$CONF_DIR/panel.json MCIE_7D2D_DATA=$DATA_DIR python3 $APP_DIR/app.py --diagnostic
EOF
chmod 755 /usr/local/sbin/mcie-diagnostic-7d2d
ok "diagnostic : sudo mcie-diagnostic-7d2d"
# ---------------------------------------------------------------------------
say "Services systemd"
SYSTEMCTL=$(command -v systemctl)
cat > /etc/systemd/system/$SERVICE.service <<EOF
[Unit]
Description=Serveur 7 Days to Die ($PRODUCT)
After=network-online.target
Wants=network-online.target

[Service]
Type=simple
User=$GAME_USER
Group=$GAME_USER
Environment=MCIE_7D2D_CONF=$CONF_DIR/panel.json
Environment=MCIE_7D2D_DATA=$DATA_DIR
# avant chaque démarrage : vérifie serverconfig.xml (nom, joueurs…), le recopie et régénère start.sh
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
User=$GAME_USER
Group=$GAME_USER
Environment=MCIE_7D2D_CONF=$CONF_DIR/panel.json
Environment=MCIE_7D2D_DATA=$DATA_DIR
ExecStart=/usr/bin/python3 $APP_DIR/app.py
Restart=always
RestartSec=3

[Install]
WantedBy=multi-user.target
EOF
cat > /etc/sudoers.d/mcie-7d2d <<EOF
# $PRODUCT : le panneau peut uniquement démarrer/arrêter le serveur 7 Days to Die
$GAME_USER ALL=(root) NOPASSWD: $SYSTEMCTL start $SERVICE, $SYSTEMCTL stop $SERVICE, $SYSTEMCTL restart $SERVICE
EOF
chmod 440 /etc/sudoers.d/mcie-7d2d
visudo -cf /etc/sudoers.d/mcie-7d2d >/dev/null || { rm -f /etc/sudoers.d/mcie-7d2d; die "règle sudo invalide"; }
cat > /etc/sysctl.d/90-mcie-7d2d.conf <<EOF
fs.file-max=100000
vm.max_map_count=262144
EOF
sysctl -q --system || true

systemctl daemon-reload
systemctl enable -q $PANEL_SERVICE
systemctl restart $PANEL_SERVICE
ok "panneau démarré ($PANEL_SERVICE)"
if [[ -x $GAME_DIR/7DaysToDieServer.x86_64 ]]; then
  systemctl enable -q $SERVICE
  ok "le serveur 7 Days to Die démarrera automatiquement avec la machine"
  if [[ $START -eq 1 ]]; then
    systemctl start $SERVICE
    ok "serveur démarré (premier lancement : 2 à 10 minutes, plus pour générer un monde aléatoire)"
  fi
fi

IP=$(hostname -I 2>/dev/null | awk '{print $1}')
cat > /etc/issue <<EOF

  \e[1;31mMCIE 7D2D Manager\e[0m — Debian 13 (\l)
  Panneau web : \e[1mhttp://${IP:-<adresse-ip>}:$PORT\e[0m   (utilisateur : admin)

EOF
echo
echo "${c_ok}${c_b}Installation terminée.${c_0}"
cat <<EOF

  Panneau web   : http://${IP:-<adresse-ip>}:$PORT   (utilisateur « admin »)
  Jeu           : $GAME_DIR
  Configuration : $CONFIG_XML
  Sauvegardes   : $GAME_HOME/.local/share/7DaysToDie/Saves

  Ports à rediriger sur votre box vers ${IP:-ce serveur} :
    26900/TCP, 26900/UDP et 26901-26903/UDP.
  Ne pas ouvrir sur Internet : $PORT/TCP (panneau), 8081/TCP (telnet), 8080/TCP.

  « Délai dépassé » en se connectant ? Diagnostic : panneau › Tableau de bord ›
  « Connexion des joueurs », ou en console : sudo mcie-diagnostic-7d2d
EOF
