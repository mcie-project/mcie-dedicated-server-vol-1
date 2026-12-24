#!/bin/sh
# publier-github.sh — publie les projets MCIE sur GitHub (compte mcie-project).
# UN SEUL script pour tous les projets : il publie CHAQUE zip « …-depot-github-final.zip » placé à côté
# de lui, chacun dans SON dépôt (le dépôt est reconnu d'après le contenu du zip, pas d'après le nom du script) :
#   MCIE-ARK-Server-Manager-…zip      -> https://github.com/mcie-project/mcie-ark-server-manager
#   MCIE-7D2D-Manager-…zip            -> https://github.com/mcie-project/mcie-7d2d-manager
#   MCIE-GTA-RP-Manager-…zip          -> https://github.com/mcie-project/mcie-gtarp-manager
#   MCIE-Dedicated-Server-Vol-1-…zip  -> https://github.com/mcie-project/mcie-dedicated-server-vol-1
#
# Windows : double-cliquez sur publier-github.bat.   Linux : sh publier-github.sh [zip…] [--oui]
# Les anciennes versions restent sur GitHub : chaque version s'ajoute par-dessus l'historique (commits,
# étiquettes et Releases conservés). Si une publication précédente avait retiré l'historique de la branche
# main, il est rétabli automatiquement (on tape OUI pour confirmer).
set -u
OWNER=mcie-project; BRANCHE=main; OUI=0; ZIPS=""
for a in "$@"; do case "$a" in --oui|-y) OUI=1 ;; -h|--help) sed -n '2,14p' "$0" | sed 's/^# \{0,1\}//'; exit 0 ;; *) ZIPS="$ZIPS
$a" ;; esac; done
ICI=$(cd "$(dirname "$0")" && pwd)
command -v git >/dev/null 2>&1 || { echo "ERREUR : Git n'est pas installé (https://git-scm.com/download/win)."; exit 1; }
[ -n "$ZIPS" ] || ZIPS=$(ls "$ICI"/MCIE-*-depot-github-final.zip 2>/dev/null)
[ -n "$ZIPS" ] || { echo "ERREUR : aucun zip « MCIE-…-depot-github-final.zip » à côté de ce script ($ICI)."; exit 1; }

nom_de() { case "$1" in
	mcie-ark-server-manager) echo "MCIE ARK Server Manager" ;;
	mcie-7d2d-manager) echo "MCIE 7D2D Manager" ;;
	mcie-gtarp-manager) echo "MCIE GTA RP Manager" ;;
	mcie-dedicated-server-vol-1) echo "MCIE Dedicated Server Volume 1" ;;
	*) echo "" ;; esac; }
win() { cygpath -w "$1" 2>/dev/null || echo "$1"; }

publier() {  # publier <zip> ; retourne 0 si publié
	ZIP="$(cd "$(dirname "$1")" && pwd)/$(basename "$1")"
	T=$(mktemp -d 2>/dev/null || echo "${TMPDIR:-/tmp}/mcie-$$-$RANDOM"); mkdir -p "$T/zip"
	err() { echo "   ERREUR : $*"; rm -rf "$T"; return 1; }
	echo; echo "=================================================================="
	echo "Zip : $(basename "$ZIP")"
	{ command -v unzip >/dev/null 2>&1 && unzip -q "$ZIP" -d "$T/zip"; } ||
	{ tar -xf "$ZIP" -C "$T/zip" 2>/dev/null; } ||
	{ command -v powershell.exe >/dev/null 2>&1 && powershell.exe -NoProfile -Command "Expand-Archive -LiteralPath '$(win "$ZIP")' -DestinationPath '$(win "$T/zip")' -Force"; } ||
	{ err "décompression impossible (zip incomplet ?)"; return 1; }
	SRC=$(find "$T/zip" -mindepth 1 -maxdepth 1 -type d | head -n 1)
	APP=$(basename "$SRC"); NOM=$(nom_de "$APP")
	[ -n "$NOM" ] && [ -f "$SRC/$APP/install.sh" ] || { err "ce zip n'est pas un dépôt MCIE connu ($APP)"; return 1; }
	DEPOT=$OWNER/$APP; URL=${MCIE_URL:-https://github.com/$DEPOT.git}
	[ -n "${MCIE_URL_BASE:-}" ] && URL="$MCIE_URL_BASE/$APP.git"
	VERSION=$(sed -n 's/^VERSION="\(.*\)"/\1/p' "$SRC/$APP/install.sh" | head -n 1); TAG=v$VERSION
	echo "Projet : $NOM $VERSION  ->  https://github.com/$DEPOT"
	git ls-remote "$URL" >"$T/ls.txt" 2>"$T/ls.err" || { cat "$T/ls.err"; err "dépôt $DEPOT inaccessible : créez-le sur https://github.com/new (propriétaire $OWNER, nom $APP, Public, sans README) et connectez-vous avec le compte $OWNER"; return 1; }
	# Les anciennes versions restent TOUJOURS sur GitHub : chaque version s'ajoute par-dessus l'historique.
	NEUF=1; FORCE=0
	if grep -q "refs/heads/$BRANCHE\$" "$T/ls.txt"; then
		git clone -q --branch "$BRANCHE" "$URL" "$T/depot" 2>/dev/null || { err "lecture de $DEPOT impossible"; return 1; }
		NEUF=0
		VACT=$(sed -n 's/^VERSION="\(.*\)"/\1/p' "$T/depot/$APP/install.sh" 2>/dev/null | head -n 1)
		echo "   GitHub : version ${VACT:-inconnue} -> ajout de la $VERSION par-dessus (anciennes versions conservées)"
		# historique des anciennes versions absent de main (publication précédente « nouveau départ ») : on le rétablit
		git -C "$T/depot" fetch -q --tags origin 2>/dev/null
		ANC=$(git -C "$T/depot" tag -l 'v*' --sort=-v:refname | grep -v "^$TAG\$" | head -n 1)
		if [ -n "$ANC" ] && ! git -C "$T/depot" merge-base --is-ancestor "$ANC^{commit}" HEAD 2>/dev/null; then
			echo "   L'historique des anciennes versions ($ANC et avant) n'est plus sur la branche $BRANCHE : il est rétabli,"
			echo "   puis $VERSION est ajoutée par-dessus. Rien n'est supprimé (Releases et étiquettes conservées)."
			if [ $OUI -ne 1 ]; then printf "   Tapez OUI pour continuer : "; read -r R || R=""; [ "$R" = OUI ] || [ "$R" = oui ] || { err "annulé pour $NOM, rien n'a été envoyé"; return 1; }; fi
			git -C "$T/depot" checkout -q -B "$BRANCHE" "$ANC^{commit}" || { err "rétablissement de $ANC impossible"; return 1; }
			FORCE=1
		fi
	fi
	if [ $NEUF -eq 1 ]; then mkdir -p "$T/depot"; git -C "$T/depot" init -q; git -C "$T/depot" checkout -q -b "$BRANCHE"; fi
	(
		cd "$T/depot" || exit 1
		git remote get-url origin >/dev/null 2>&1 && git remote set-url origin "$URL" || git remote add origin "$URL"
		git config core.autocrlf false; git config push.negotiate false; git config core.longpaths true; git config core.quotepath false; git config http.postBuffer 524288000
		git config user.name >/dev/null 2>&1 || git config user.name "$OWNER"
		git config user.email >/dev/null 2>&1 || git config user.email "$OWNER@users.noreply.github.com"
		find . -mindepth 1 -maxdepth 1 ! -name .git -exec rm -rf {} +
		cp -R "$SRC"/. . || exit 1
		git add -A; git ls-files -z '*.sh' | xargs -0 -r git update-index --chmod=+x
		if git diff --cached --quiet 2>/dev/null && [ $NEUF -eq 0 ] && [ $FORCE -eq 0 ]; then echo "   aucun changement"; else git commit -q -m "$NOM $VERSION pour Debian 13" || exit 1; fi
		git tag -f "$TAG" >/dev/null
		if [ $FORCE -eq 1 ]; then git push -q -f -u origin "$BRANCHE" || exit 2; else git push -q -u origin "$BRANCHE" || exit 2; fi
		git push -q -f origin "refs/tags/$TAG" || exit 2
	)
	rc=$?
	[ $rc -eq 0 ] || { err "envoi refusé vers $DEPOT (connexion avec le compte $OWNER ? droits sur le dépôt ?)"; return 1; }
	echo "   OK : https://github.com/$DEPOT  (étiquette $TAG : ISO et Release en 20 à 30 minutes, onglet Actions)"
	rm -rf "$T"; return 0
}

OK=""; KO=""
OLDIFS=$IFS; IFS='
'
for z in $ZIPS; do
	IFS=$OLDIFS
	[ -f "$z" ] || { KO="$KO
   $z (introuvable)"; continue; }
	if publier "$z"; then OK="$OK
   $(basename "$z")"; else KO="$KO
   $(basename "$z")"; fi
done
echo; echo "=================================================================="
[ -n "$OK" ] && echo "Publiés :$OK"
[ -n "$KO" ] && { echo "Non publiés :$KO"; exit 1; }
exit 0
