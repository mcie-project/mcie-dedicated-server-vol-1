#!/bin/sh
# MCIE Dedicated Server Volume 1 — écrans de l'installeur Debian (avant le partitionnement).
# Choix des serveurs, joueurs (20 par défaut), calcul de la configuration pour les faire
# tourner en même temps. Résultat : /tmp/mcie-choice (copié dans /etc/mcie-ds/install.conf).
# shellcheck disable=SC2034  # variables utilisées par db_subst via eval
. /usr/share/debconf/confmodule
debconf-loadtemplate mcie /mcie-di/mcie.templates

ask() { db_fset "$1" seen false; db_input critical "$1" || true; db_go || true; db_get "$1"; }
num() { # $1 question, $2 maximum, $3 défaut ; résultat dans NUM (pas de sous-shell : debconf)
  while true; do
    ask "$1"; NUM=$(echo "$RET" | tr -dc '0-9')
    if [ -n "$NUM" ] && [ "$NUM" -ge 1 ] && [ "$NUM" -le "$2" ]; then return; fi
    db_set "$1" "$3"
  done
}

db_fset mcie/welcome seen false; db_input critical mcie/welcome || true; db_go || true
RAMHAVE=$(awk '/MemTotal/{printf "%.1f", $2/1048576}' /proc/meminfo)
CPUS=$(grep -c ^processor /proc/cpuinfo)

while true; do
  ask mcie/servers; SEL=$(echo "$RET" | tr -d ' ')
  [ -n "$SEL" ] || { db_set mcie/servers "ark, 7d2d, gtarp"; continue; }
  A=0; S=0; G=0
  case ",$SEL," in *,ark,*) A=1;; esac
  case ",$SEL," in *,7d2d,*) S=1;; esac
  case ",$SEL," in *,gtarp,*) G=1;; esac
  AP=20; AM=TheIsland; SP=20; SW=Navezgane; SX=0; GP=20; GF=esx
  if [ $A = 1 ]; then
    num mcie/ark_players 255 20; AP=$NUM
    ask mcie/ark_map; AM=${RET:-TheIsland}
  fi
  if [ $S = 1 ]; then
    ask mcie/sd_crossplay; [ "$RET" = true ] && SX=1
    MAXP=100; [ $SX = 1 ] && { MAXP=8; db_set mcie/sd_players 8; }
    db_subst mcie/sd_players MAXP "$MAXP"
    num mcie/sd_players $MAXP $MAXP; SP=$NUM
    ask mcie/sd_world; SW=${RET:-Navezgane}
    [ $SX = 1 ] && [ "$SW" = "RWG:10240" ] && SW=RWG:8192
  fi
  if [ $G = 1 ]; then
    num mcie/gta_players 2048 20; GP=$NUM
    ask mcie/gta_framework; GF=${RET:-esx}
  fi
  case "$AM" in TheIsland) AB=4.5;; TheCenter|ScorchedEarth_P|Aberration_P|Extinction|Valguero_P) AB=4;;
    Ragnarok|Fjordur) AB=5;; Genesis) AB=6;; CrystalIsles) AB=6.5;; LostIsland) AB=7;; Gen2) AB=12.5;; *) AB=6;; esac
  case "$SW" in Navezgane|RWG:6144) SB=4;; RWG:8192) SB=5;; *) SB=6;; esac
  eval "$(awk -v a=$A -v ab=$AB -v ap=$AP -v s=$S -v sb=$SB -v sp=$SP -v g=$G -v gp=$GP -v h="$RAMHAVE" 'BEGIN{
    mn=1; rc=1; n=0; c=0; dm=10; dr=10
    if(a){mn+=ab+ap*0.10; rc+=ab+ap*0.15; n++; c+=2; dm+=30; dr+=50
      printf "DARK=\"ARK : %d joueurs : %.1f à %.1f Go\"\n", ap, ab+ap*0.10, ab+ap*0.15} else print "DARK=\"\""
    if(s){mn+=sb+sp*0.2; rc+=sb+sp*0.4; n++; c+=4; dm+=50; dr+=90
      printf "DSD=\"7 Days to Die : %d joueurs : %.1f à %.1f Go\"\n", sp, sb+sp*0.2, sb+sp*0.4} else print "DSD=\"\""
    if(g){mn+=2+gp*0.1; rc+=2+gp*0.2; n++; c+=2; dm+=30; dr+=50
      printf "DGTA=\"GTA RP : %d joueurs : %.1f à %.1f Go\"\n", gp, 2+gp*0.1, 2+gp*0.2} else print "DGTA=\"\""
    rc*=1.25; m8=s?8:4; if(rc<m8) rc=m8
    split("4 8 12 16 24 32 48 64 96 128 192 256",t," "); st=256; for(i=1;i<=12;i++) if(t[i]>=rc*0.95){st=t[i];break}
    printf "RAMMIN=%.1f RAMREC=%.1f RAMSTD=%d CPUMIN=%d CPUREC=%d DISKMIN=%d DISKREC=%d\n", mn, rc, st, c, c+2, dm, dr
    printf "LEVEL=%s\n", (h>=rc*0.95)?"ok":((h>=mn)?"juste":"bas") }')"
  case "$LEVEL" in
    ok) VERDICT="=> OK : cette machine peut faire tourner ces serveurs en même temps." ;;
    juste) VERDICT="=> ATTENTION : suffisant pour les lancer ensemble, mais sans marge." ;;
    *) VERDICT="=> INSUFFISANT pour les faire tourner en même temps (un à la fois reste possible)." ;;
  esac
  for t in mcie/requirements mcie/lowram; do
    for v in DARK DSD DGTA RAMMIN RAMREC RAMSTD CPUMIN CPUREC DISKMIN DISKREC RAMHAVE CPUS VERDICT; do
      eval "db_subst $t $v \"\$$v\""
    done
  done
  db_fset mcie/requirements seen false; db_input critical mcie/requirements || true; db_go || true
  [ "$LEVEL" != "bas" ] && break
  db_fset mcie/lowram seen false; db_input critical mcie/lowram || true; db_go || true
  db_get mcie/lowram; [ "$RET" = "true" ] && break
done

LIST=""; [ $A = 1 ] && LIST="ark"; [ $S = 1 ] && LIST="${LIST:+$LIST,}7d2d"; [ $G = 1 ] && LIST="${LIST:+$LIST,}gtarp"
cat > /tmp/mcie-choice <<CONF
# Choix faits pendant l'installation de l'ISO MCIE Dedicated Server Volume 1
MCIE_SERVERS="$LIST"
MCIE_ARK_PLAYERS=$AP
MCIE_ARK_DETAIL=$AM
MCIE_7D2D_PLAYERS=$SP
MCIE_7D2D_DETAIL=$SW
MCIE_7D2D_CROSSPLAY=$SX
MCIE_GTARP_PLAYERS=$GP
MCIE_GTARP_DETAIL=$GF
MCIE_RAM_LEVEL=$LEVEL
CONF
exit 0
