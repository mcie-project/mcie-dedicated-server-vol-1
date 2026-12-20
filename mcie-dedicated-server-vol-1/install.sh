#!/usr/bin/env bash
# ============================================================================
#  MCIE Dedicated Server Volume 1 — installation / mise à jour sur Debian 13
#  Trois serveurs de jeu dédiés, indépendants, sur la même machine :
#    • ARK: Survival Evolved   (panneau 9090)
#    • 7 Days to Die           (panneau 8090)
#    • GTA RP / FiveM          (panneau 7090)
#  + le portail d'administration commun (port 6090).
#  https://github.com/mcie-project/mcie-dedicated-server-vol-1
#
#  sudo sh install.sh                                   # questions, puis installation
#  sudo sh install.sh --servers ark,7d2d,gtarp --yes --start
#  sudo sh install.sh --servers gtarp --gtarp-players 32 --framework qbcore
#  sudo sh install.sh --panels-only                     # mise à jour des panneaux et du portail seulement
#
#  Options : --servers LISTE (ark, 7d2d, gtarp ; « all » = les trois)
#            --ark-players N --ark-map CARTE
#            --7d2d-players N --7d2d-world MONDE --crossplay|--no-crossplay
#            --gtarp-players N --framework esx|qbcore --license CLÉ
#            --port 6090 --password-stdin --yes --start --panels-only
#
#  Relancer le script met à jour une installation existante. Pour AJOUTER un
#  serveur plus tard : sudo sh install.sh --servers <nom>.
# ============================================================================
[ -n "${BASH_VERSION:-}" ] || exec bash "$0" "$@"   # « sudo sh install.sh » fonctionne aussi
set -euo pipefail

PRODUCT="MCIE Dedicated Server Volume 1"
VERSION="1.0.3"
SRC="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
APP_DIR=/opt/mcie-dedicated-server-vol-1
INSTALLER_DIR=/opt/mcie-ds-installer
CONF_DIR=/etc/mcie-ds
PORTAL_USER=mcie-portail
PORTAL_SERVICE=mcie-ds-portail

SERVERS=""; PORT=6090; PW_STDIN=0; ASSUME_YES=0; START=0; PANELS_ONLY=0
ARK_PLAYERS=""; ARK_MAP=""; SD_PLAYERS=""; SD_WORLD=""; SD_XP=""
GTA_PLAYERS=""; FRAMEWORK=""; LICENSE=""
usage() { sed -n '2,24p' "$0" | sed 's/^# \{0,1\}//'; exit 0; }
while [[ $# -gt 0 ]]; do
  case "$1" in
    --servers) SERVERS="$2"; shift ;;
    --ark-players) ARK_PLAYERS="$2"; shift ;;
    --ark-map) ARK_MAP="$2"; shift ;;
    --7d2d-players) SD_PLAYERS="$2"; shift ;;
    --7d2d-world) SD_WORLD="$2"; shift ;;
    --crossplay) SD_XP=1 ;;
    --no-crossplay) SD_XP=0 ;;
    --gtarp-players) GTA_PLAYERS="$2"; shift ;;
    --framework) FRAMEWORK="$2"; shift ;;
    --license) LICENSE="$2"; shift ;;
    --port) PORT="$2"; shift ;;
    --password-stdin) PW_STDIN=1 ;;
    --start) START=1 ;;
    --panels-only) PANELS_ONLY=1 ;;
    -y|--yes) ASSUME_YES=1 ;;
    -h|--help) usage ;;
    *) echo "Option inconnue : $1"; usage ;;
  esac
  shift
done

c_ok=$'\e[32m'; c_warn=$'\e[33m'; c_err=$'\e[31m'; c_b=$'\e[1m'; c_y=$'\e[1;33m'; c_0=$'\e[0m'
say()  { echo "${c_b}==>${c_0} $*"; }
ok()   { echo "  ${c_ok}✔${c_0} $*"; }
warn() { echo "  ${c_warn}⚠${c_0} $*"; }
die()  { echo "  ${c_err}✖ $*${c_0}" >&2; exit 1; }

[[ $EUID -eq 0 ]] || die "Lancez ce script en root : sudo sh install.sh"
[[ "$(dpkg --print-architecture)" == "amd64" ]] || die "Seule l'architecture amd64 (64 bits) est prise en charge."
read -r OS_ID OS_VER < <(. /etc/os-release; echo "${ID:-?} ${VERSION_ID:-?}")
OS_NAME=$(. /etc/os-release; echo "${PRETTY_NAME:-inconnu}")
if [[ "$OS_ID" != "debian" || "$OS_VER" != "13" ]]; then
  warn "Système détecté : $OS_NAME. Ce projet est prévu pour Debian 13."
  [[ $ASSUME_YES -eq 1 ]] || { read -rp "  Continuer quand même ? [o/N] " r; [[ "$r" =~ ^[oOyY]$ ]] || exit 1; }
fi

# Choix précédents (installation depuis l'ISO, ou installation précédente)
# shellcheck disable=SC1091
[[ -f $CONF_DIR/install.conf ]] && . "$CONF_DIR/install.conf" || true
ARK_PLAYERS=${ARK_PLAYERS:-${MCIE_ARK_PLAYERS:-20}}
ARK_MAP=${ARK_MAP:-${MCIE_ARK_DETAIL:-TheIsland}}
SD_PLAYERS=${SD_PLAYERS:-${MCIE_7D2D_PLAYERS:-20}}
SD_WORLD=${SD_WORLD:-${MCIE_7D2D_DETAIL:-Navezgane}}
SD_XP=${SD_XP:-${MCIE_7D2D_CROSSPLAY:-0}}
GTA_PLAYERS=${GTA_PLAYERS:-${MCIE_GTARP_PLAYERS:-20}}
FRAMEWORK=${FRAMEWORK:-${MCIE_GTARP_DETAIL:-esx}}
INSTALLED=""
for s in ark 7d2d gtarp; do
  case $s in ark) u=ark-server;; 7d2d) u=7dtd-server;; gtarp) u=mcie-fivem;; esac
  [[ -f /etc/systemd/system/$u.service ]] && INSTALLED="$INSTALLED $s"
done
INSTALLED=${INSTALLED# }

if [[ -z "$SERVERS" ]]; then
  if [[ -n "${MCIE_SERVERS:-}" ]]; then SERVERS=$MCIE_SERVERS
  elif [[ $PANELS_ONLY -eq 1 || $ASSUME_YES -eq 1 ]]; then SERVERS=${INSTALLED:-ark,7d2d,gtarp}
  else
    echo
    echo "  Serveurs à installer : 1 = ARK: Survival Evolved, 2 = 7 Days to Die, 3 = GTA RP"
    read -rp "  Votre choix (ex. : 1 3, Entrée = les trois) : " r
    SERVERS=""
    [[ -z "$r" ]] && SERVERS="ark,7d2d,gtarp"
    [[ "$r" == *1* ]] && SERVERS="$SERVERS,ark"
    [[ "$r" == *2* ]] && SERVERS="$SERVERS,7d2d"
    [[ "$r" == *3* ]] && SERVERS="$SERVERS,gtarp"
  fi
fi
[[ "$SERVERS" == all ]] && SERVERS="ark,7d2d,gtarp"
SERVERS=$(echo "$SERVERS" | tr ' ' ',' | tr ',' '\n' | grep -E '^(ark|7d2d|gtarp)$' | sort -u | tr '\n' ' ' || true)
SERVERS=${SERVERS% }
[[ -n "$SERVERS" ]] || die "Aucun serveur choisi (ark, 7d2d, gtarp)."
# serveurs déjà présents : toujours mis à jour avec la solution
ALL=$(printf '%s\n' $SERVERS $INSTALLED | sort -u | tr '\n' ' '); ALL=${ALL% }
has() { [[ " $ALL " == *" $1 "* ]]; }
new() { [[ " $SERVERS " == *" $1 "* ]]; }

[[ "$ARK_PLAYERS" =~ ^[0-9]+$ ]] && (( ARK_PLAYERS >= 1 && ARK_PLAYERS <= 255 )) || die "ARK : nombre de joueurs invalide ($ARK_PLAYERS)"
[[ "$SD_PLAYERS" =~ ^[0-9]+$ ]] && (( SD_PLAYERS >= 1 && SD_PLAYERS <= 100 )) || die "7 Days to Die : nombre de joueurs invalide ($SD_PLAYERS)"
[[ "$GTA_PLAYERS" =~ ^[0-9]+$ ]] && (( GTA_PLAYERS >= 1 && GTA_PLAYERS <= 2048 )) || die "GTA RP : nombre de joueurs invalide ($GTA_PLAYERS)"
case "$FRAMEWORK" in esx|qbcore) ;; *) die "Base RP inconnue : $FRAMEWORK (esx ou qbcore)";; esac
if [[ $SD_XP == 1 ]] && (( SD_PLAYERS > 8 )); then
  warn "Cross-play PS5/Xbox Series : 8 joueurs maximum. 7 Days to Die passe à 8 joueurs."
  SD_PLAYERS=8
fi

# ---------------------------------------------------------------------------
# Configuration nécessaire pour faire tourner les serveurs choisis EN MÊME TEMPS
#   ARK   : carte + joueurs × 0,10 à 0,15 Go
#   7D2D  : monde + joueurs × 0,2 à 0,4 Go
#   GTA RP: 2 Go + joueurs × 0,1 à 0,2 Go
#   + Debian 1 Go (une seule fois) ; conseillé = × 1,25 (8 Go mini avec 7D2D, 4 Go sinon)
# ---------------------------------------------------------------------------
ark_base() { case "$1" in TheIsland) echo 4.5;; TheCenter|ScorchedEarth_P|Aberration_P|Extinction|Valguero_P) echo 4;;
  Ragnarok|Fjordur) echo 5;; Genesis) echo 6;; CrystalIsles) echo 6.5;; LostIsland) echo 7;; Gen2) echo 12.5;; *) echo 6;; esac; }
sd_base() { case "$1" in Navezgane|RWG:6144) echo 4;; RWG:8192) echo 5;; *) echo 6;; esac; }
read -r RAM_MIN RAM_REC N CPU_MIN CPU_REC DISK_MIN DISK_REC < <(awk \
  -v a="$(has ark && echo 1 || echo 0)" -v ab="$(ark_base "$ARK_MAP")" -v ap="$ARK_PLAYERS" \
  -v s="$(has 7d2d && echo 1 || echo 0)" -v sb="$(sd_base "$SD_WORLD")" -v sp="$SD_PLAYERS" \
  -v g="$(has gtarp && echo 1 || echo 0)" -v gp="$GTA_PLAYERS" 'BEGIN{
  mn=1; rc=1; n=0; c=0; dm=10; dr=10
  if(a){mn+=ab+ap*0.10; rc+=ab+ap*0.15; n++; c+=2; dm+=30; dr+=50}
  if(s){mn+=sb+sp*0.2;  rc+=sb+sp*0.4;  n++; c+=4; dm+=50; dr+=90}
  if(g){mn+=2+gp*0.1;   rc+=2+gp*0.2;   n++; c+=2; dm+=30; dr+=50}
  rc*=1.25; m8=s?8:4; if(rc<m8) rc=m8
  printf "%.1f %.1f %d %d %d %d %d\n", mn, rc, n, c, c+2, dm, dr }')
RAM_HAVE=$(awk '/MemTotal/{printf "%.1f", $2/1048576}' /proc/meminfo)
DISK_FREE=$(df -BG --output=avail / | tail -1 | tr -dc '0-9')

echo
echo "${c_y}══════════════════════════════════════════════════════════════${c_0}"
echo "${c_y}   $PRODUCT $VERSION — Debian 13${c_0}"
echo "${c_y}══════════════════════════════════════════════════════════════${c_0}"
echo
has ark   && echo "  • ARK: Survival Evolved : $ARK_PLAYERS joueurs, carte $ARK_MAP$(new ark || echo '  (déjà installé : mise à jour)')"
has 7d2d  && echo "  • 7 Days to Die         : $SD_PLAYERS joueurs, monde $SD_WORLD, cross-play $([[ $SD_XP == 1 ]] && echo oui || echo non)$(new 7d2d || echo '  (déjà installé : mise à jour)')"
has gtarp && echo "  • GTA RP (FiveM)        : $GTA_PLAYERS joueurs, base $([[ $FRAMEWORK == qbcore ]] && echo QBCore || echo 'ESX Legacy')$(new gtarp || echo '  (déjà installé : mise à jour)')"
cat <<EOF

  Pour faire tourner ces $N serveur(s) EN MÊME TEMPS :
    • mémoire (RAM) : $RAM_MIN Go minimum, $RAM_REC Go conseillés   (cette machine : $RAM_HAVE Go)
    • processeur    : $CPU_MIN cœurs minimum, $CPU_REC conseillés, fréquence élevée   (cette machine : $(nproc))
    • disque        : $DISK_MIN Go minimum, $DISK_REC Go conseillés sur SSD   (libre : ${DISK_FREE} Go)
  Un serveur arrêté ne consomme pas de mémoire : avec moins de RAM, faites
  tourner les serveurs l'un après l'autre (portail, port $PORT).

EOF
if awk -v h="$RAM_HAVE" -v m="$RAM_MIN" 'BEGIN{exit !(h<m)}'; then
  warn "RAM insuffisante pour faire tourner ces serveurs en même temps."
elif awk -v h="$RAM_HAVE" -v r="$RAM_REC" 'BEGIN{exit !(h<r*0.95)}'; then
  warn "La RAM permet de lancer ces serveurs ensemble, mais sans marge."
else
  ok "La RAM de cette machine est suffisante pour ces serveurs en même temps."
fi
if [[ $ASSUME_YES -eq 0 ]]; then
  read -rp "  Poursuivre l'installation ? [O/n] " r; [[ -z "$r" || "$r" =~ ^[oOyY]$ ]] || exit 1
fi

# ---------------------------------------------------------------------------
say "Mot de passe d'administration (portail $PORT et panneaux des serveurs)"
PW=""
if [[ -f $CONF_DIR/portail.json ]] && grep -q '"password_hash": "[0-9a-f]' "$CONF_DIR/portail.json"; then
  [[ $PW_STDIN -eq 1 ]] && IFS= read -r PW || true
  [[ -n "$PW" ]] && ok "mot de passe reçu" || ok "mots de passe existants conservés"
elif [[ $PW_STDIN -eq 1 ]]; then
  IFS= read -r PW
else
  while true; do
    read -rsp "  Mot de passe (utilisateur « admin », 6 caractères min.) : " PW; echo
    read -rsp "  Confirmez : " PW2; echo
    [[ "$PW" == "$PW2" && ${#PW} -ge 6 ]] && break
    warn "Les mots de passe ne correspondent pas ou sont trop courts."
  done
  unset PW2
fi
# un serveur ajouté a besoin d'un mot de passe pour son panneau
NEWONES=""; for s in $SERVERS; do [[ " $INSTALLED " == *" $s "* ]] || NEWONES="$NEWONES $s"; done
if [[ -z "$PW" && -n "$NEWONES" ]]; then
  [[ $ASSUME_YES -eq 1 && ! -t 0 ]] && die "Nouveau serveur ($NEWONES ) : donnez le mot de passe avec --password-stdin."
  while true; do
    read -rsp "  Mot de passe pour le panneau du nouveau serveur ($NEWONES ) : " PW; echo
    read -rsp "  Confirmez : " PW2; echo
    [[ "$PW" == "$PW2" && ${#PW} -ge 6 ]] && break
    warn "Les mots de passe ne correspondent pas ou sont trop courts."
  done
  unset PW2
fi
if [[ -n "$PW" && ${#PW} -lt 6 ]]; then die "Mot de passe trop court (6 caractères minimum)."; fi

# ---------------------------------------------------------------------------
say "Copie de la solution dans $INSTALLER_DIR"
if [[ "$SRC" != "$INSTALLER_DIR" ]]; then
  install -d "$INSTALLER_DIR"
  cp -a "$SRC/." "$INSTALLER_DIR/"
fi
chmod 755 "$INSTALLER_DIR/install.sh" "$INSTALLER_DIR"/serveurs/*/install.sh
ok "fait (pour ajouter un serveur plus tard : sudo sh $INSTALLER_DIR/install.sh --servers <nom>)"

# Chaque serveur s'installe avec son propre installeur ; une erreur n'arrête pas les autres.
RESULTS=()
run_sub() { # $1 = nom affiché, $2 = dossier, reste = options
  local name="$1" dir="$2"; shift 2
  echo
  echo "${c_y}────────── $name ──────────${c_0}"
  local args=("$@" --yes)
  [[ -n "$PW" ]] && args+=(--password-stdin)
  local rc=0
  if [[ -n "$PW" ]]; then
    printf '%s\n' "$PW" | bash "$INSTALLER_DIR/serveurs/$dir/install.sh" "${args[@]}" || rc=$?
  else
    bash "$INSTALLER_DIR/serveurs/$dir/install.sh" "${args[@]}" </dev/null || rc=$?
  fi
  if [[ $rc -eq 0 ]]; then RESULTS+=("✔ $name"); else RESULTS+=("✖ $name (erreur $rc : voir ci-dessus)"); fi
}
STARTFLAG=(); [[ $START -eq 1 ]] && STARTFLAG=(--start)
if has ark; then
  A=(--players "$ARK_PLAYERS" --map "$ARK_MAP"); [[ $PANELS_ONLY -eq 0 ]] && A=(--with-ark "${A[@]}" "${STARTFLAG[@]}")
  run_sub "ARK: Survival Evolved" mcie-ark-server-manager "${A[@]}"
fi
if has 7d2d; then
  XPF=--no-crossplay; [[ $SD_XP == 1 ]] && XPF=--crossplay
  A=(--players "$SD_PLAYERS" --world "$SD_WORLD" "$XPF"); [[ $PANELS_ONLY -eq 0 ]] && A=(--with-game "${A[@]}" "${STARTFLAG[@]}")
  run_sub "7 Days to Die" mcie-7d2d-manager "${A[@]}"
fi
if has gtarp; then
  A=(--players "$GTA_PLAYERS" --framework "$FRAMEWORK"); [[ -n "$LICENSE" ]] && A+=(--license "$LICENSE")
  [[ $PANELS_ONLY -eq 0 ]] && A=(--with-server "${A[@]}" "${STARTFLAG[@]}")
  run_sub "GTA RP (FiveM)" mcie-gtarp-manager "${A[@]}"
fi

# ---------------------------------------------------------------------------
echo
say "Portail d'administration (port $PORT)"
id "$PORTAL_USER" &>/dev/null || useradd -r -M -d /nonexistent -s /usr/sbin/nologin "$PORTAL_USER"
usermod -aG systemd-journal "$PORTAL_USER" 2>/dev/null || true
install -d "$APP_DIR/portail/assets"
install -m 644 "$INSTALLER_DIR/portail/app.py" "$INSTALLER_DIR/portail/index.html" "$APP_DIR/portail/"
install -m 644 "$INSTALLER_DIR"/portail/assets/* "$APP_DIR/portail/assets/"
echo "$VERSION" > "$APP_DIR/VERSION"
install -d -m 750 -o root -g "$PORTAL_USER" "$CONF_DIR"
PENV=(env MCIE_DS_CONF="$CONF_DIR/portail.json" MCIE_DS_INSTALL="$CONF_DIR/install.conf")
if [[ -n "$PW" ]] && ! grep -qs '"password_hash": "[0-9a-f]' "$CONF_DIR/portail.json"; then
  printf '%s\n' "$PW" | "${PENV[@]}" python3 "$APP_DIR/portail/app.py" --setup --port "$PORT" --password-stdin >/dev/null
else
  "${PENV[@]}" python3 "$APP_DIR/portail/app.py" --setup --port "$PORT" >/dev/null </dev/null
fi
chown "$PORTAL_USER:$PORTAL_USER" "$CONF_DIR/portail.json"; chmod 600 "$CONF_DIR/portail.json"
unset PW
ok "portail installé"

{
  echo "# $PRODUCT — serveurs de la solution (relu par install.sh et le portail)"
  echo "MCIE_SERVERS=\"${ALL// /,}\""
  echo "MCIE_ARK_PLAYERS=$ARK_PLAYERS"
  echo "MCIE_ARK_DETAIL=$ARK_MAP"
  echo "MCIE_7D2D_PLAYERS=$SD_PLAYERS"
  echo "MCIE_7D2D_DETAIL=$SD_WORLD"
  echo "MCIE_7D2D_CROSSPLAY=$SD_XP"
  echo "MCIE_GTARP_PLAYERS=$GTA_PLAYERS"
  echo "MCIE_GTARP_DETAIL=$FRAMEWORK"
  echo "MCIE_VERSION=$VERSION"
} > "$CONF_DIR/install.conf"
chown root:"$PORTAL_USER" "$CONF_DIR/install.conf"; chmod 640 "$CONF_DIR/install.conf"

SYSTEMCTL=$(command -v systemctl)
{
  echo "# $PRODUCT : le portail peut démarrer, arrêter, redémarrer et (dés)activer au démarrage les trois serveurs de jeu"
  for u in ark-server 7dtd-server mcie-fivem; do
    for a in start stop restart enable disable; do
      echo "$PORTAL_USER ALL=(root) NOPASSWD: $SYSTEMCTL $a $u"
    done
  done
} > /etc/sudoers.d/mcie-ds-portail
chmod 440 /etc/sudoers.d/mcie-ds-portail
visudo -cf /etc/sudoers.d/mcie-ds-portail >/dev/null || { rm -f /etc/sudoers.d/mcie-ds-portail; die "règle sudo invalide"; }

cat > /etc/systemd/system/$PORTAL_SERVICE.service <<EOF
[Unit]
Description=$PRODUCT (portail d'administration, port $PORT)
After=network-online.target
Wants=network-online.target

[Service]
Type=simple
User=$PORTAL_USER
Group=$PORTAL_USER
Environment=MCIE_DS_CONF=$CONF_DIR/portail.json
Environment=MCIE_DS_INSTALL=$CONF_DIR/install.conf
ExecStart=/usr/bin/python3 $APP_DIR/portail/app.py
Restart=always
RestartSec=3

[Install]
WantedBy=multi-user.target
EOF
systemctl daemon-reload
systemctl enable -q $PORTAL_SERVICE
systemctl restart $PORTAL_SERVICE
ok "portail démarré ($PORTAL_SERVICE)"

IP=$(hostname -I 2>/dev/null | awk '{print $1}')
{
  echo
  echo "  \\e[1;33mMCIE Dedicated Server Volume 1\\e[0m — Debian 13 (\\l)"
  echo "  Administration : \\e[1mhttp://${IP:-<adresse-ip>}:$PORT\\e[0m   (utilisateur : admin)"
  has ark   && echo "  ARK: Survival Evolved : http://${IP:-<adresse-ip>}:9090"
  has 7d2d  && echo "  7 Days to Die         : http://${IP:-<adresse-ip>}:8090"
  has gtarp && echo "  GTA RP (FiveM)        : http://${IP:-<adresse-ip>}:7090   txAdmin : http://${IP:-<adresse-ip>}:40120"
  echo
} > /etc/issue

echo
echo "${c_ok}${c_b}Installation terminée.${c_0}"
for r in "${RESULTS[@]}"; do echo "  $r"; done
echo
echo "  Administration (les trois serveurs) : http://${IP:-<adresse-ip>}:$PORT   (utilisateur « admin »)"
has ark   && echo "  ARK: Survival Evolved : panneau http://${IP:-<adresse-ip>}:9090 — box : 7777/UDP, 7778/UDP, 27015/UDP"
has 7d2d  && echo "  7 Days to Die         : panneau http://${IP:-<adresse-ip>}:8090 — box : 26900/TCP+UDP, 26901-26903/UDP"
has gtarp && echo "  GTA RP (FiveM)        : panneau http://${IP:-<adresse-ip>}:7090 — box : 30120/TCP+UDP (puis onglet Démarrage)"
echo
echo "  Ne pas ouvrir sur Internet : $PORT, 9090, 8090, 7090, 40120, 27020, 8081, 3306."
echo
for r in "${RESULTS[@]}"; do [[ $r == ✖* ]] && exit 1; done
exit 0
