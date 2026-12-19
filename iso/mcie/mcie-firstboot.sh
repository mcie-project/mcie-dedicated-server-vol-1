#!/usr/bin/env bash
# ============================================================================
#  MCIE Dedicated Server Volume 1 — assistant du premier démarrage (console tty1)
#  Installe les serveurs choisis (ARK: Survival Evolved, 7 Days to Die, GTA RP),
#  leurs panneaux web et le portail d'administration commun (port 6090).
# ============================================================================
set -uo pipefail
export NEWT_COLORS='root=,black window=,black border=yellow,black title=yellow,black textbox=white,black button=black,yellow actbutton=black,yellow entry=white,black checkbox=white,black actlistbox=black,yellow listbox=white,black'
export TERM=linux
SRC=/opt/mcie-ds-installer
CONF=/etc/mcie-ds/install.conf
LOG=/var/log/mcie-ds-install.log
T="MCIE Dedicated Server Volume 1"
W=76

chvt 1 2>/dev/null || true
clear
# --- Clavier : le même que pendant l'installation (AZERTY français par défaut)
kbd_apply() { setupcon --force --save >/dev/null 2>&1 || setupcon >/dev/null 2>&1 || true; }
kbd_name() {
  local l v
  l=$(sed -n 's/^XKBLAYOUT="\{0,1\}\([^"]*\)"\{0,1\}/\1/p' /etc/default/keyboard 2>/dev/null | head -n1)
  v=$(sed -n 's/^XKBVARIANT="\{0,1\}\([^"]*\)"\{0,1\}/\1/p' /etc/default/keyboard 2>/dev/null | head -n1)
  case "$l" in
    fr) case "$v" in bepo*) echo "Français BÉPO";; "") echo "Français (AZERTY)";; *) echo "Français (AZERTY, $v)";; esac ;;
    be) echo "Belge (AZERTY)";; ch) [[ $v == fr* ]] && echo "Suisse romande (QWERTZ)" || echo "Suisse (QWERTZ)";;
    ca) echo "Canadien français";; us) echo "Anglais US (QWERTY)";; gb) echo "Anglais UK (QWERTY)";;
    de) echo "Allemand (QWERTZ)";; es) echo "Espagnol";; pt) echo "Portugais";; "") echo "non défini";;
    *) echo "$l${v:+ ($v)}";;
  esac
}
kbd_apply
while true; do
  KB=$(kbd_name)
  CH=$(whiptail --title "$T" --nocancel --default-item ok --menu \
"Clavier utilisé par ce serveur : $KB

C'est la disposition choisie pendant l'installation. Elle sert pour
les mots de passe qui vont être demandés : vérifiez qu'elle correspond
au clavier branché sur l'ordinateur (en France : AZERTY).

Test : tapez « azerty » ci-dessous avec l'option Tester." 19 $W 3 \
      ok "Le clavier est correct, continuer" \
      test "Tester le clavier" \
      change "Changer de disposition de clavier" 3>&1 1>&2 2>&3) || CH=ok
  case "$CH" in
    test) TXT=$(whiptail --title "$T" --inputbox "Tapez quelques lettres et chiffres (ex. : azerty 1234) :" 10 $W 3>&1 1>&2 2>&3) || true
          whiptail --title "$T" --msgbox "Vous avez tapé : ${TXT:-(rien)}\n\nSi le texte ne correspond pas aux touches pressées, choisissez « Changer de disposition »." 11 $W ;;
    change) clear; dpkg-reconfigure -f dialog keyboard-configuration </dev/tty1 >/dev/tty1 2>&1 || true
            kbd_apply ;;
    *) break ;;
  esac
done

# shellcheck disable=SC1090
[[ -f $CONF ]] && . "$CONF"
SERVERS=${MCIE_SERVERS:-ark,7d2d,gtarp}
AP=${MCIE_ARK_PLAYERS:-20}; AM=${MCIE_ARK_DETAIL:-TheIsland}
SP=${MCIE_7D2D_PLAYERS:-20}; SW=${MCIE_7D2D_DETAIL:-Navezgane}; SX=${MCIE_7D2D_CROSSPLAY:-0}
GP=${MCIE_GTARP_PLAYERS:-20}; GF=${MCIE_GTARP_DETAIL:-esx}
msg() { whiptail --title "$T" --msgbox "$1" "${2:-20}" $W; }
on() { [[ ",$SERVERS," == *",$1,"* ]]; }

msg "Bienvenue !

Debian 13 est installé. Cet assistant va maintenant :

  1. vérifier la connexion Internet ;
  2. confirmer les serveurs à installer et le nombre de joueurs ;
  3. calculer la configuration nécessaire pour les faire tourner
     en même temps, et créer un fichier d'échange si besoin ;
  4. définir le mot de passe d'administration (utilisateur « admin ») ;
  5. installer les serveurs : ARK ≈ 18 Go, 7 Days to Die ≈ 12 Go,
     GTA RP ≈ 1 Go à télécharger (de 30 à 90 minutes en tout).

Ne débranchez pas la machine pendant l'installation." 21

# ---------------------------------------------------------------- réseau
net_ok() {
  getent hosts deb.debian.org >/dev/null 2>&1 || return 1
  if on ark || on 7d2d; then getent hosts steamcdn-a.akamaihd.net >/dev/null 2>&1 || return 1; fi
  if on gtarp; then getent hosts runtime.fivem.net >/dev/null 2>&1 || return 1; fi
  return 0
}
until net_ok; do
  if ! whiptail --title "$T" --yes-button "Réessayer" --no-button "Plus tard" --yesno \
      "Pas de connexion Internet.\n\nVérifiez le câble réseau ou la box, puis réessayez.\n\n« Plus tard » : l'assistant se relancera au prochain démarrage.\nVous pouvez aussi lancer à tout moment :\n  sudo $SRC/iso/mcie-firstboot.sh" 15 $W; then
    clear; exit 0
  fi
  sleep 3
done

# ---------------------------------------------------------------- serveurs, joueurs, configuration
RAMHAVE=$(awk '/MemTotal/{printf "%.1f", $2/1048576}' /proc/meminfo)
SWAPHAVE=$(awk '/SwapTotal/{printf "%.1f", $2/1048576}' /proc/meminfo)
ark_base() { case "$1" in TheIsland) echo 4.5;; TheCenter|ScorchedEarth_P|Aberration_P|Extinction|Valguero_P) echo 4;;
  Ragnarok|Fjordur) echo 5;; Genesis) echo 6;; CrystalIsles) echo 6.5;; LostIsland) echo 7;; Gen2) echo 12.5;; *) echo 6;; esac; }
sd_base() { case "$1" in Navezgane|RWG:6144) echo 4;; RWG:8192) echo 5;; *) echo 6;; esac; }
askn() { # $1 texte, $2 défaut, $3 maximum → NUM
  local v
  while true; do
    v=$(whiptail --title "$T" --inputbox "$1" 11 $W "$2" 3>&1 1>&2 2>&3) || v=$2
    if [[ "$v" =~ ^[0-9]+$ ]] && (( v >= 1 && v <= $3 )); then NUM=$v; return; fi
    msg "Nombre invalide (1 à $3)." 8
  done
}
while true; do
  st() { on "$1" && echo ON || echo OFF; }
  CH=$(whiptail --title "$T" --separate-output --checklist "Serveurs à installer (barre d'espace pour cocher) :\n\nChacun reste indépendant : vous choisirez ensuite, dans le portail,\nlesquels tournent et lesquels démarrent avec la machine." 15 $W 3 \
      ark "ARK: Survival Evolved (panneau 9090)" "$(st ark)" \
      7d2d "7 Days to Die (panneau 8090)" "$(st 7d2d)" \
      gtarp "GTA RP / FiveM (panneau 7090)" "$(st gtarp)" 3>&1 1>&2 2>&3) || CH=${SERVERS//,/$'\n'}
  SERVERS=$(echo "$CH" | grep -E '^(ark|7d2d|gtarp)$' | paste -sd, -)
  [[ -n "$SERVERS" ]] || { msg "Choisissez au moins un serveur." 8; continue; }
  on ark && { askn "ARK: Survival Evolved — nombre de joueurs (1 à 255), 20 par défaut :\nCarte : $AM" "$AP" 255; AP=$NUM; }
  if on 7d2d; then
    MAXP=100; [[ $SX == 1 ]] && MAXP=8
    askn "7 Days to Die — nombre de joueurs (1 à $MAXP), 20 par défaut :\nMonde : $SW$([[ $SX == 1 ]] && echo ' — cross-play PS5/Xbox : 8 maximum')" "$(( SP > MAXP ? MAXP : SP ))" $MAXP; SP=$NUM
  fi
  on gtarp && { askn "GTA RP — nombre de joueurs (places), 20 par défaut :\nJusqu'à 48 avec la clé gratuite ; au-delà, abonnement Cfx.re." "$GP" 2048; GP=$NUM; }
  read -r RAMMIN RAMREC CPUMIN CPUREC DMIN DREC LEVEL < <(awk \
    -v a="$(on ark && echo 1 || echo 0)" -v ab="$(ark_base "$AM")" -v ap="$AP" \
    -v s="$(on 7d2d && echo 1 || echo 0)" -v sb="$(sd_base "$SW")" -v sp="$SP" \
    -v g="$(on gtarp && echo 1 || echo 0)" -v gp="$GP" -v h="$RAMHAVE" 'BEGIN{
    mn=1; rc=1; n=0; c=0; dm=10; dr=10
    if(a){mn+=ab+ap*0.10; rc+=ab+ap*0.15; n++; c+=2; dm+=30; dr+=50}
    if(s){mn+=sb+sp*0.2;  rc+=sb+sp*0.4;  n++; c+=4; dm+=50; dr+=90}
    if(g){mn+=2+gp*0.1;   rc+=2+gp*0.2;   n++; c+=2; dm+=30; dr+=50}
    rc*=1.25; m8=s?8:4; if(rc<m8) rc=m8
    printf "%.1f %.1f %d %d %d %d %s\n", mn, rc, c, c+2, dm, dr, (h>=rc*0.95)?"ok":((h>=mn)?"juste":"bas") }')
  L=""
  on ark   && L+="  ARK: Survival Evolved : $AP joueurs, $AM"$'\n'
  on 7d2d  && L+="  7 Days to Die         : $SP joueurs, $SW"$'\n'
  on gtarp && L+="  GTA RP (FiveM)        : $GP joueurs, $([[ $GF == qbcore ]] && echo QBCore || echo 'ESX Legacy')"$'\n'
  case $LEVEL in
    ok) V="✔ Cette machine peut faire tourner ces serveurs en même temps." ;;
    juste) V="⚠ Suffisant pour les lancer ensemble, mais sans marge." ;;
    *) V="✖ Pas assez de RAM pour les faire tourner en même temps :
  faites-les tourner l'un après l'autre depuis le portail (port 6090)." ;;
  esac
  if whiptail --title "$T" --yes-button "Continuer" --no-button "Modifier" --yesno \
"Serveurs choisis :
$L
Pour les faire tourner EN MÊME TEMPS :
  Mémoire    : $RAMMIN Go minimum, $RAMREC Go conseillés
  Processeur : $CPUMIN cœurs minimum, $CPUREC conseillés (fréquence élevée)
  Disque     : $DMIN Go minimum, $DREC Go conseillés sur SSD

Cette machine : $RAMHAVE Go de RAM, swap $SWAPHAVE Go, $(nproc) cœur(s),
$(df -BG --output=avail / | tail -1 | tr -dc '0-9') Go libres.
$V" 23 $W; then
    break
  fi
done

# ---------------------------------------------------------------- swap si nécessaire
if [[ $LEVEL != ok ]] && awk -v s="$SWAPHAVE" 'BEGIN{exit !(s<2)}'; then
  SWAPSIZE=$(awk -v r="$RAMREC" -v h="$RAMHAVE" 'BEGIN{x=int(r-h+0.999); if(x<4)x=4; if(x>16)x=16; print x}')
  FREE=$(df -BG --output=avail / | tail -1 | tr -dc '0-9')
  if (( FREE > SWAPSIZE + 60 )) && whiptail --title "$T" --yesno \
      "La RAM est juste pour ces serveurs.\n\nCréer un fichier d'échange (swap) de $SWAPSIZE Go ?\nIl évite les plantages quand la mémoire est pleine (au prix de ralentissements)." 12 $W; then
    if { fallocate -l "${SWAPSIZE}G" /swapfile && chmod 600 /swapfile && mkswap /swapfile && swapon /swapfile; } >>"$LOG" 2>&1; then
      grep -q '^/swapfile' /etc/fstab || echo '/swapfile none swap sw 0 0' >> /etc/fstab
      echo 'vm.swappiness=10' > /etc/sysctl.d/91-mcie-swap.conf
    else
      msg "Impossible de créer le fichier d'échange (voir $LOG). L'installation continue." 8
    fi
  fi
fi

# ---------------------------------------------------------------- clé FiveM, mot de passe
LICENSE=""
if on gtarp; then
  LICENSE=$(whiptail --title "$T" --inputbox "GTA RP : clé de licence du serveur FiveM (facultatif ici) :\n\nGratuite : portal.cfx.re › Server Registration Keys › Generate Key.\nLaissez vide pour la saisir plus tard dans l'assistant txAdmin." 13 $W "" 3>&1 1>&2 2>&3) || LICENSE=""
  LICENSE=$(printf '%s' "$LICENSE" | tr -d '[:space:]"')
fi
while true; do
  PW1=$(whiptail --title "$T" --passwordbox "Mot de passe d'administration (utilisateur « admin », 6 caractères minimum).\nIl sert pour le portail (6090) et les panneaux de chaque serveur." 11 $W 3>&1 1>&2 2>&3) || continue
  PW2=$(whiptail --title "$T" --passwordbox "Confirmez le mot de passe :" 10 $W 3>&1 1>&2 2>&3) || continue
  [[ "$PW1" == "$PW2" && ${#PW1} -ge 6 ]] && break
  msg "Les mots de passe ne correspondent pas ou sont trop courts." 8
done

# ---------------------------------------------------------------- installation
clear
echo -e "\e[1;33m  MCIE Dedicated Server Volume 1 — installation des serveurs\e[0m"
echo "  Journal complet : $LOG"
echo
ARGS=(--servers "$SERVERS" --ark-players "$AP" --ark-map "$AM" --7d2d-players "$SP" --7d2d-world "$SW"
      --gtarp-players "$GP" --framework "$GF" --password-stdin --yes --start)
[[ $SX == 1 ]] && ARGS+=(--crossplay) || ARGS+=(--no-crossplay)
[[ -n "$LICENSE" ]] && ARGS+=(--license "$LICENSE")
printf '%s\n' "$PW1" | "$SRC/install.sh" "${ARGS[@]}" 2>&1 | tee -a "$LOG"
RC=${PIPESTATUS[1]}
unset PW1 PW2
IP=$(hostname -I | awk '{print $1}')
INFO=""
if on ark; then
  ADMIN=$(sed -n 's/^ADMIN_PASSWORD_INITIAL=//p' /etc/mcie-ark/admin-password.txt 2>/dev/null)
  INFO+="ARK   : http://$IP:9090 · mot de passe admin du jeu : ${ADMIN:-voir le panneau}"$'\n'
  INFO+="        box : 7777/UDP, 7778/UDP, 27015/UDP"$'\n'
fi
if on 7d2d; then
  TPW=$(sed -n 's/^TELNET_PASSWORD_INITIAL=//p' /etc/mcie-7d2d/telnet-password.txt 2>/dev/null)
  INFO+="7D2D  : http://$IP:8090 · mot de passe telnet : ${TPW:-voir le panneau}"$'\n'
  INFO+="        box : 26900/TCP+UDP, 26901-26903/UDP"$'\n'
fi
if on gtarp; then
  INFO+="GTA RP: http://$IP:7090 (onglet Démarrage pour finir txAdmin)"$'\n'
  INFO+="        box : 30120/TCP+UDP"$'\n'
fi
if [[ $RC -eq 0 ]]; then
  touch /etc/mcie-ds/firstboot.done
  systemctl disable mcie-firstboot.service >/dev/null 2>&1
  msg "Installation terminée !

Administration des serveurs : http://$IP:6090   (utilisateur admin)

$INFO
Chaque serveur se démarre et s'arrête séparément depuis le portail.
Ne jamais ouvrir sur Internet : 6090, 9090, 8090, 7090, 40120." 24
else
  msg "L'installation n'est pas complète (un serveur au moins a échoué).

Consultez le journal : $LOG
Les serveurs installés fonctionnent : http://$IP:6090

Pour réessayer :
  - redémarrez la machine (l'assistant se relancera), ou
  - lancez : sudo $SRC/install.sh" 16
fi
clear
exit 0
