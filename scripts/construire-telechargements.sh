#!/usr/bin/env bash
# ============================================================================
#  MCIE Dedicated Server Volume 1 — fichiers de la Release (lancé par GitHub Actions, ou à la main)
#  dist/telechargements/ : application, documentation HTML + PDF, kit ISO, SHA256SUMS
#  bash scripts/construire-telechargements.sh      (dépendances : zip, pandoc ; PDF : weasyprint)
# ============================================================================
[ -n "${BASH_VERSION:-}" ] || exec bash "$0" "$@"
set -euo pipefail
export LC_ALL=C.UTF-8 LANG=C.UTF-8
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
APP="mcie-dedicated-server-vol-1"; GUIDE="GUIDE-MCIE-DEDICATED-SERVER-VOL-1"; NOM="MCIE Dedicated Server Volume 1"
VERSION="$(sed -n 's/^VERSION="\(.*\)"/\1/p' "$ROOT/$APP/install.sh")"
OUT="$ROOT/dist"; T="$OUT/telechargements"; H="$OUT/docs"
cd "$ROOT"
rm -rf "$T" "$H"; mkdir -p "$T" "$H"

echo "==> Documentation HTML et PDF"
CSS="$OUT/mcie-doc.css"
cat > "$CSS" <<'CSS'
body{font-family:"DejaVu Sans",Arial,sans-serif;max-width:900px;margin:2em auto;padding:0 1.2em;line-height:1.5;color:#1d1d1f}
h1,h2,h3{color:#b45309} h1{border-bottom:3px solid #b45309;padding-bottom:.2em}
table{border-collapse:collapse;margin:1em 0;width:100%} th,td{border:1px solid #ccc;padding:.35em .6em;vertical-align:top} th{background:#f2f2f2}
code{background:#f4f4f4;padding:.05em .3em;border-radius:3px;font-size:.92em} pre{background:#f4f4f4;padding:.8em;overflow-x:auto;border-radius:6px}
img{max-width:100%} @page{size:A4;margin:16mm 14mm} @media print{body{max-width:none;margin:0}}
CSS
doc() {  # doc <fichier.md> <dossier de sortie>
  local md="$1" dst="$2" n; n="$(basename "$md" .md)"; mkdir -p "$dst"
  (cd "$(dirname "$md")" && pandoc "$(basename "$md")" -s --embed-resources --resource-path=.:..:../.. -c "$CSS" \
     --metadata pagetitle="$NOM $VERSION — $n" --metadata lang=fr -o "$dst/$n.html")
  if python3 -c "import weasyprint" 2>/dev/null; then
    python3 -c "import weasyprint,sys; weasyprint.HTML(sys.argv[1]).write_pdf(sys.argv[2])" "$dst/$n.html" "$dst/$n.pdf" 2>/dev/null || echo "    PDF non produit pour $n"
  fi
}
doc "docs/$GUIDE.md" "$H"
if [ -d docs/serveurs ]; then for g in docs/serveurs/*.md; do doc "$g" "$H/serveurs"; done; fi

W=$(mktemp -d); trap 'rm -rf "$W"' EXIT
echo "==> Application"
A="$W/$APP-$VERSION"; mkdir -p "$A"
cp -a "$APP/." "$A/"; cp "docs/$GUIDE.md" LICENSE "$A/"; cp "$H/$GUIDE.pdf" "$A/" 2>/dev/null || true
find "$A" -name '__pycache__' -prune -exec rm -rf {} +
(cd "$W" && zip -qr -X "$T/$APP-$VERSION-debian13.zip" "$APP-$VERSION")

echo "==> Documentation"
D="$W/$APP-$VERSION-documentation"; mkdir -p "$D"
cp -a "$H/." "$D/"; cp "docs/$GUIDE.md" "$D/"
(cd "$W" && zip -qr -X "$T/$APP-$VERSION-debian13-documentation-pdf-html.zip" "$(basename "$D")")

echo "==> Kit ISO"
K="$W/$APP-iso-kit-$VERSION"; mkdir -p "$K"
cp -a iso artwork docs "$APP" README.md LICENSE "$K/"
find "$K" -name '__pycache__' -prune -exec rm -rf {} +
(cd "$W" && zip -qr -X "$T/$APP-iso-kit-$VERSION-debian13.zip" "$(basename "$K")")

(cd "$T" && sha256sum ./*.zip | sed 's#  \./#  #' > SHA256SUMS)
ls -lh "$T"
