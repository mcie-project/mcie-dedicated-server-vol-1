#!/usr/bin/env bash
# ============================================================================
#  MCIE GTA RP Manager — installation / mise à jour sur Debian 13 (Trixie)
#  Serveur GTA RP FiveM : FXServer + txAdmin + MariaDB + panneau web MCIE
#  https://github.com/mcie-project/mcie-gtarp-manager
#
#  sudo sh install.sh                                  # panneau seul (installation ou mise à jour)
#  sudo sh install.sh --with-server                    # + MariaDB + FXServer/txAdmin (15 joueurs, ESX)
#  sudo sh install.sh --with-server --players 15 --framework qbcore --license cfxk_xxx --start
#
#  Relancer le script met toujours à jour une installation existante
#  (configuration, mots de passe, base de données et sauvegardes conservés).
# ============================================================================
[ -n "${BASH_VERSION:-}" ] || exec bash "$0" "$@"   # « sudo sh install.sh » fonctionne aussi
set -euo pipefail

PRODUCT="MCIE GTA RP Manager"
VERSION="1.0.5"
SRC="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
APP_DIR=/opt/mcie-gtarp-manager
CONF_DIR=/etc/mcie-gtarp
DATA_DIR=/var/lib/mcie-gtarp
GAME_USER=fivem
GAME_HOME=/home/$GAME_USER
FX_DIR=$GAME_HOME/fxserver
TXDATA=$GAME_HOME/txData
SERVICE=mcie-fivem
PANEL_SERVICE=mcie-gtarp-panel
TXPORT=40120

WITH_SERVER=0; PLAYERS=""; FRAMEWORK=""; LICENSE=""; PORT=7090; PW_STDIN=0; START=0; ASSUME_YES=0
usage() { sed -n '2,14p' "$0" | sed 's/^# \{0,1\}//'; exit 0; }
while [[ $# -gt 0 ]]; do
  case "$1" in
    --with-server) WITH_SERVER=1 ;;
    --players) PLAYERS="$2"; shift ;;
    --framework) FRAMEWORK="$2"; shift ;;
    --license) LICENSE="$2"; shift ;;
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
[[ "$(dpkg --print-architecture)" == "amd64" ]] || die "FXServer pour Linux n'existe qu'en 64 bits (amd64)."
# lu dans un sous-shell : /etc/os-release définit aussi VERSION
read -r OS_ID OS_VER < <(. /etc/os-release; echo "${ID:-?} ${VERSION_ID:-?}")
OS_NAME=$(. /etc/os-release; echo "${PRETTY_NAME:-inconnu}")
if [[ "$OS_ID" != "debian" || "$OS_VER" != "13" ]]; then
  warn "Système détecté : $OS_NAME. Ce projet est prévu pour Debian 13."
  [[ $ASSUME_YES -eq 1 ]] || { read -rp "  Continuer quand même ? [o/N] " r; [[ "$r" =~ ^[oOyY]$ ]] || exit 1; }
fi

# shellcheck disable=SC1091
[[ -f $CONF_DIR/install.conf ]] && . "$CONF_DIR/install.conf" || true
PLAYERS="${PLAYERS:-${MCIE_PLAYERS:-15}}"
FRAMEWORK="${FRAMEWORK:-${MCIE_FRAMEWORK:-esx}}"
[[ "$PLAYERS" =~ ^[0-9]+$ ]] && (( PLAYERS >= 1 && PLAYERS <= 2048 )) || die "Nombre de joueurs invalide : $PLAYERS"
case "$FRAMEWORK" in esx|qbcore) ;; *) die "Base RP inconnue : $FRAMEWORK (esx ou qbcore)";; esac
FWNAME="ESX Legacy"; [[ $FRAMEWORK == qbcore ]] && FWNAME="QBCore"

# ---------------------------------------------------------------------------
# Besoins (mêmes formules que le panneau et l'installeur de l'ISO)
#   minimum   = 2 Go (FXServer + txAdmin + base RP + MariaDB) + joueurs × 0,1 Go + 1 Go (Debian)
#   conseillé = max(4, (2 + joueurs × 0,2 + 1) × 1,25)
# ---------------------------------------------------------------------------
RAM_MIN=$(awk -v p="$PLAYERS" 'BEGIN{printf "%.1f", 2+p*0.1+1}')
RAM_REC=$(awk -v p="$PLAYERS" 'BEGIN{r=(2+p*0.2+1)*1.25; if(r<4)r=4; printf "%.1f", r}')
RAM_HAVE=$(awk '/MemTotal/{printf "%.1f", $2/1048576}' /proc/meminfo)
CPUS=$(nproc)
DISK_FREE=$(df -BG --output=avail / | tail -1 | tr -dc '0-9')

echo
echo "${c_b}══════════════════════════════════════════════════════════════${c_0}"
echo "${c_b}   $PRODUCT $VERSION — installation sur Debian 13${c_0}"
echo "${c_b}══════════════════════════════════════════════════════════════${c_0}"
cat <<EOF

  Configuration visée : $PLAYERS joueurs, base RP $FWNAME.

  Mémoire (RAM) : FXServer + txAdmin + base RP + MariaDB ≈ 2 Go, chaque joueur
  ajoute 100 à 200 Mo, chaque script ajouté 20 à 30 Mo, Debian ≈ 1 Go.
    • minimum pour lancer le serveur : $RAM_MIN Go
    • conseillé (+25 %, 4 Go mini)   : $RAM_REC Go
    • cette machine                  : $RAM_HAVE Go

  Processeur : 2 cœurs minimum, 4 conseillés à fréquence élevée (ce serveur : $CPUS).
  Disque     : 40 Go minimum, 60 Go conseillés sur SSD (libre : ${DISK_FREE} Go).
  Joueurs    : FiveM sur PC avec GTA V pour PC. Les consoles ne peuvent pas rejoindre.
  Places     : jusqu'à 48 avec la clé gratuite ; au-delà, abonnement Cfx.re.

EOF
if awk -v h="$RAM_HAVE" -v m="$RAM_MIN" 'BEGIN{exit !(h<m)}'; then
  warn "RAM insuffisante pour $PLAYERS joueurs : réduisez le nombre de joueurs ou ajoutez de la mémoire."
elif awk -v h="$RAM_HAVE" -v r="$RAM_REC" 'BEGIN{exit !(h<r)}'; then
  warn "La RAM permet de lancer le serveur, mais sans marge pour les scripts ajoutés."
else
  ok "La RAM de cette machine est suffisante."
fi
if [[ $WITH_SERVER -eq 1 && ${DISK_FREE:-0} -lt 15 ]]; then
  die "Espace disque insuffisant (${DISK_FREE} Go libres, 15 Go nécessaires)."
fi
if [[ $ASSUME_YES -eq 0 ]]; then
  read -rp "  Poursuivre l'installation ? [O/n] " r; [[ -z "$r" || "$r" =~ ^[oOyY]$ ]] || exit 1
fi

# ---------------------------------------------------------------------------
say "Paquets de base"
export DEBIAN_FRONTEND=noninteractive
apt-get update -qq
PKGS=(python3 sudo curl ca-certificates procps xz-utils tar)
[[ $WITH_SERVER -eq 1 ]] && PKGS+=(mariadb-server mariadb-client)
apt-get install -y -qq "${PKGS[@]}" >/dev/null
ok "${PKGS[*]}"

say "Utilisateur système « $GAME_USER »"
if ! id "$GAME_USER" &>/dev/null; then useradd -m -s /bin/bash "$GAME_USER"; ok "créé"; else ok "déjà présent"; fi
usermod -aG systemd-journal "$GAME_USER"
install -d -o "$GAME_USER" -g "$GAME_USER" "$FX_DIR" "$TXDATA" "$DATA_DIR"
install -d -m 750 -o root -g "$GAME_USER" "$CONF_DIR"

say "Panneau web"
UPDATE_MODE=0; [[ -d $APP_DIR ]] && UPDATE_MODE=1
install -d "$APP_DIR" "$APP_DIR/assets"
install -m 644 "$SRC/panel/app.py" "$SRC/panel/index.html" "$APP_DIR/"
install -m 644 "$SRC"/panel/assets/* "$APP_DIR/assets/"
echo "$VERSION" > "$APP_DIR/VERSION"
[[ $UPDATE_MODE -eq 1 ]] && ok "mis à jour en version $VERSION" || ok "installé dans $APP_DIR"

PANEL_ENV=(env MCIE_GTARP_CONF="$CONF_DIR/panel.json" MCIE_GTARP_DATA="$DATA_DIR")
panel() { runuser -u "$GAME_USER" -- "${PANEL_ENV[@]}" python3 "$APP_DIR/app.py" "$@"; }
chown "$GAME_USER" "$CONF_DIR"
if [[ -f $CONF_DIR/panel.json ]] && grep -q '"password_hash": "[0-9a-f]' "$CONF_DIR/panel.json"; then
  panel --setup --port "$PORT" >/dev/null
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
  printf '%s\n' "$PANEL_PW" | panel --setup --port "$PORT" --password-stdin >/dev/null
  unset PANEL_PW PW2
  ok "mot de passe enregistré"
fi
chown root:"$GAME_USER" "$CONF_DIR"; chmod 770 "$CONF_DIR"

cat > "$CONF_DIR/install.conf" <<EOF
# Choix faits à l'installation (relus par install.sh et affichés dans le panneau)
MCIE_PLAYERS=$PLAYERS
MCIE_FRAMEWORK=$FRAMEWORK
MCIE_VERSION=$VERSION
EOF

# ---------------------------------------------------------------------------
if [[ $WITH_SERVER -eq 1 ]]; then
  say "MariaDB (base de données des personnages, inventaires, véhicules…)"
  systemctl enable -q --now mariadb
  if [[ ! -f $CONF_DIR/db.conf ]]; then
    DB_PW=$(tr -dc 'A-Za-z0-9' </dev/urandom | head -c 24 || true)
    mariadb -u root <<SQL
CREATE DATABASE IF NOT EXISTS mcie_rp CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
CREATE USER IF NOT EXISTS 'fivem'@'localhost' IDENTIFIED BY '$DB_PW';
CREATE USER IF NOT EXISTS 'fivem'@'127.0.0.1' IDENTIFIED BY '$DB_PW';
ALTER USER 'fivem'@'localhost' IDENTIFIED BY '$DB_PW';
ALTER USER 'fivem'@'127.0.0.1' IDENTIFIED BY '$DB_PW';
GRANT ALL PRIVILEGES ON mcie_rp.* TO 'fivem'@'localhost';
GRANT ALL PRIVILEGES ON mcie_rp.* TO 'fivem'@'127.0.0.1';
FLUSH PRIVILEGES;
SQL
    cat > "$CONF_DIR/db.conf" <<EOF
DB_HOST=127.0.0.1
DB_PORT=3306
DB_NAME=mcie_rp
DB_USER=fivem
DB_PASSWORD=$DB_PW
EOF
    unset DB_PW
    ok "base mcie_rp et utilisateur fivem créés"
  else
    ok "base de données existante conservée"
  fi
  chown root:"$GAME_USER" "$CONF_DIR/db.conf"; chmod 640 "$CONF_DIR/db.conf"

  say "FXServer + txAdmin (version recommandée par Cfx.re)"
  if [[ ! -x $FX_DIR/run.sh ]]; then
    BUILD=""; URL=""
    if [[ -n "${MCIE_FX_URL:-}" ]]; then BUILD=${MCIE_FX_BUILD:-manuel}; URL=$MCIE_FX_URL
    else read -r BUILD URL < <(panel --latest-artifact 2>>"$DATA_DIR/update.log") || true; fi
    [[ -n "$URL" ]] || die "Impossible de trouver la version de FXServer (runtime.fivem.net injoignable ?). Vérifiez la connexion Internet puis relancez."
    echo "    version $BUILD"
    runuser -u "$GAME_USER" -- curl -fL --retry 3 -sS "$URL" -o "$GAME_HOME/fx.tar.xz" || die "Téléchargement de FXServer impossible : $URL"
    runuser -u "$GAME_USER" -- tar -xJf "$GAME_HOME/fx.tar.xz" -C "$FX_DIR"
    rm -f "$GAME_HOME/fx.tar.xz"
    echo "$BUILD" > "$DATA_DIR/artifact-version"
    [[ -x $FX_DIR/run.sh ]] || die "FXServer n'a pas pu être installé (run.sh absent)."
    ok "FXServer $BUILD installé dans $FX_DIR"
  else
    ok "FXServer déjà installé (mise à jour : panneau › Tableau de bord)"
  fi

  # Valeurs proposées par défaut dans l'assistant txAdmin (recette ESX / QBCore)
  # shellcheck disable=SC1091
  . "$CONF_DIR/db.conf"
  {
    echo "TXHOST_DATA_PATH=$TXDATA"
    echo "TXHOST_TXA_PORT=$TXPORT"
    echo "TXHOST_DEFAULT_DBHOST=$DB_HOST"
    echo "TXHOST_DEFAULT_DBPORT=$DB_PORT"
    echo "TXHOST_DEFAULT_DBUSER=$DB_USER"
    echo "TXHOST_DEFAULT_DBPASS=$DB_PASSWORD"
    echo "TXHOST_DEFAULT_DBNAME=$DB_NAME"
  } > "$CONF_DIR/txadmin.env"
  # clé de licence : donnée maintenant, ou gardée d'une installation précédente
  if [[ -n "$LICENSE" ]]; then echo "TXHOST_DEFAULT_CFXKEY=$LICENSE" > "$CONF_DIR/txadmin.env.cle"; fi
  if [[ -f $CONF_DIR/txadmin.env.cle ]]; then cat "$CONF_DIR/txadmin.env.cle" >> "$CONF_DIR/txadmin.env"; fi
  chown root:"$GAME_USER" "$CONF_DIR"/txadmin.env*; chmod 640 "$CONF_DIR"/txadmin.env*
  ok "assistant txAdmin prérempli (base de données${LICENSE:+ et clé de licence})"
fi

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
  for P in 30120/tcp 30120/udp; do ufw allow "$P" >/dev/null; done; ok "ports ouverts dans ufw : 30120/tcp 30120/udp"
elif command -v firewall-cmd >/dev/null 2>&1 && firewall-cmd --state >/dev/null 2>&1; then
  for P in 30120/tcp 30120/udp; do firewall-cmd -q --permanent --add-port="${P/:/-}"; done; firewall-cmd -q --reload
  ok "ports ouverts dans firewalld : 30120/tcp 30120/udp"
elif command -v nft >/dev/null 2>&1 && nft list ruleset 2>/dev/null | grep -qE "hook input.*policy drop"; then
  warn "Pare-feu nftables actif (politique « drop ») : ouvrez les ports 30120/tcp 30120/udp, sinon « délai dépassé »."
else
  ok "aucun pare-feu actif sur cette machine"
fi

cat > /usr/local/sbin/mcie-diagnostic-gtarp <<EOF
#!/bin/sh
# $PRODUCT : diagnostic de connexion des joueurs (« délai dépassé »)
exec runuser -u $GAME_USER -- env MCIE_GTARP_CONF=$CONF_DIR/panel.json MCIE_GTARP_DATA=$DATA_DIR python3 $APP_DIR/app.py --diagnostic
EOF
chmod 755 /usr/local/sbin/mcie-diagnostic-gtarp
ok "diagnostic : sudo mcie-diagnostic-gtarp"
# ---------------------------------------------------------------------------
say "Services systemd"
SYSTEMCTL=$(command -v systemctl)
cat > /etc/systemd/system/$SERVICE.service <<EOF
[Unit]
Description=Serveur GTA RP FiveM — FXServer + txAdmin ($PRODUCT)
After=network-online.target mariadb.service
Wants=network-online.target

[Service]
Type=simple
User=$GAME_USER
Group=$GAME_USER
WorkingDirectory=$GAME_HOME
EnvironmentFile=-$CONF_DIR/txadmin.env
Environment=MCIE_GTARP_CONF=$CONF_DIR/panel.json
Environment=MCIE_GTARP_DATA=$DATA_DIR
# avant chaque démarrage : attend le réseau (validation de la clé auprès de Cfx.re)
ExecStartPre=/usr/bin/python3 $APP_DIR/app.py --prepare-start
ExecStart=$FX_DIR/run.sh
LimitNOFILE=100000
Restart=on-failure
TimeoutStartSec=300
RestartSec=15
TimeoutStopSec=60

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
Environment=MCIE_GTARP_CONF=$CONF_DIR/panel.json
Environment=MCIE_GTARP_DATA=$DATA_DIR
ExecStart=/usr/bin/python3 $APP_DIR/app.py
Restart=always
RestartSec=3

[Install]
WantedBy=multi-user.target
EOF
cat > /etc/sudoers.d/mcie-gtarp <<EOF
# $PRODUCT : le panneau peut uniquement démarrer/arrêter/redémarrer le serveur FiveM
$GAME_USER ALL=(root) NOPASSWD: $SYSTEMCTL start $SERVICE, $SYSTEMCTL stop $SERVICE, $SYSTEMCTL restart $SERVICE
EOF
chmod 440 /etc/sudoers.d/mcie-gtarp
visudo -cf /etc/sudoers.d/mcie-gtarp >/dev/null || { rm -f /etc/sudoers.d/mcie-gtarp; die "règle sudo invalide"; }

chown -R "$GAME_USER:$GAME_USER" "$DATA_DIR"
systemctl daemon-reload
systemctl enable -q $PANEL_SERVICE
systemctl restart $PANEL_SERVICE
ok "panneau démarré ($PANEL_SERVICE)"
if [[ -x $FX_DIR/run.sh ]]; then
  systemctl enable -q $SERVICE
  ok "FXServer + txAdmin démarreront automatiquement avec la machine"
  if [[ $START -eq 1 ]]; then systemctl restart $SERVICE; ok "FXServer + txAdmin démarrés"; fi
fi

IP=$(hostname -I 2>/dev/null | awk '{print $1}')
cat > /etc/issue <<EOF

  \e[1;35mMCIE GTA RP Manager\e[0m — Debian 13 (\l)
  Panneau web : \e[1mhttp://${IP:-<adresse-ip>}:$PORT\e[0m   (utilisateur : admin)
  txAdmin     : \e[1mhttp://${IP:-<adresse-ip>}:$TXPORT\e[0m

EOF
echo
echo "${c_ok}${c_b}Installation terminée.${c_0}"
cat <<EOF

  Panneau MCIE  : http://${IP:-<adresse-ip>}:$PORT   (utilisateur « admin »)
  txAdmin       : http://${IP:-<adresse-ip>}:$TXPORT  (assistant : onglet « Démarrage » du panneau)
  Base RP       : $FWNAME, $PLAYERS joueurs (réglables dans le panneau, onglet Serveur)

  Port à rediriger sur votre box vers ${IP:-ce serveur} : 30120/TCP et 30120/UDP.
  Ne pas ouvrir sur Internet : $PORT/TCP (panneau), $TXPORT/TCP (txAdmin), 3306 (MariaDB).

  « Délai dépassé » en se connectant ? Diagnostic : panneau › Tableau de bord ›
  « Connexion des joueurs », ou en console : sudo mcie-diagnostic-gtarp
EOF
