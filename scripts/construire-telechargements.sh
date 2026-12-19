#!/usr/bin/env bash
# ============================================================================
#  MCIE Dedicated Server Volume 1 — prépare la documentation (HTML, PDF) et le dossier telechargements/
#  (zips prêts à installer, kit ISO, SHA256SUMS), comme dans MCIE Mail.
#
#  bash scripts/construire-telechargements.sh
#  Dépendances : zip, pandoc, et pour le PDF : pip install weasyprint
# ============================================================================
[ -n "${BASH_VERSION:-}" ] || exec bash "$0" "$@"
set -euo pipefail
export LC_ALL=C.UTF-8 LANG=C.UTF-8
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
APP="mcie-dedicated-server-vol-1"
GUIDE="GUIDE-MCIE-DEDICATED-SERVER-VOL-1"
VERSION="$(sed -n 's/^VERSION="\(.*\)"/\1/p' "$ROOT/$APP/install.sh")"
T="$ROOT/telechargements"
cd "$ROOT"

echo "==> Documentation HTML et PDF ($GUIDE)"
mkdir -p docs/html docs/pdf
cat > /tmp/mcie-doc.css <<'CSS'
body{font-family:"DejaVu Sans",Arial,sans-serif;max-width:900px;margin:2em auto;padding:0 1.2em;line-height:1.5;color:#1d1d1f}
h1,h2,h3{color:#b7791f} h1{border-bottom:3px solid #b7791f;padding-bottom:.2em}
table{border-collapse:collapse;margin:1em 0;width:100%} th,td{border:1px solid #ccc;padding:.35em .6em;vertical-align:top} th{background:#f2f2f2}
code{background:#f4f4f4;padding:.05em .3em;border-radius:3px;font-size:.92em} pre{background:#f4f4f4;padding:.8em;overflow-x:auto;border-radius:6px}
img{max-width:100%} blockquote{border-left:4px solid #b7791f;margin:1em 0;padding:.2em 1em;background:#faf7f5}
@page{size:A4;margin:16mm 14mm} @media print{body{max-width:none;margin:0}}
CSS
(cd docs && pandoc "$GUIDE.md" -s --embed-resources --resource-path=.:.. -c /tmp/mcie-doc.css \
   --metadata pagetitle="MCIE Dedicated Server Volume 1 $VERSION — Guide" --metadata lang=fr -o "html/$GUIDE.html")
if python3 -c "import weasyprint" 2>/dev/null; then
  python3 -c "import weasyprint,sys; weasyprint.HTML(sys.argv[1]).write_pdf(sys.argv[2])" "docs/html/$GUIDE.html" "docs/pdf/$GUIDE.pdf" 2>/dev/null
else
  echo "    (weasyprint absent : PDF non régénéré — pip install weasyprint)"
fi

echo "==> Téléchargements"
mkdir -p "$T"
find "$T" -maxdepth 1 -name '*.zip' -delete
W=$(mktemp -d); trap 'rm -rf "$W"' EXIT

# 1. l'application prête à installer sur une Debian 13 existante
A="$W/$APP-$VERSION"; mkdir -p "$A"
cp -a "$APP/." "$A/"; cp docs/"$GUIDE".md LICENSE "$A/"; cp "docs/pdf/$GUIDE.pdf" "$A/" 2>/dev/null || true
mkdir -p "$A/guides-des-serveurs"; cp docs/serveurs/pdf/*.pdf "$A/guides-des-serveurs/"
find "$A" -name '__pycache__' -prune -exec rm -rf {} +
(cd "$W" && zip -qr -X "$T/$APP-$VERSION-debian13.zip" "$APP-$VERSION")

# 2. la documentation (Markdown, HTML, PDF)
D="$W/$APP-$VERSION-documentation"; mkdir -p "$D"
cp docs/"$GUIDE".md "$D/"; cp docs/html/*.html "$D/" 2>/dev/null || true; cp docs/pdf/*.pdf "$D/" 2>/dev/null || true
cp -a docs/serveurs "$D/guides-des-serveurs"
(cd "$W" && zip -qr -X "$T/$APP-$VERSION-debian13-documentation-pdf-html.zip" "$(basename "$D")")

# 3. le kit pour construire l'ISO sur n'importe quelle machine Debian / Ubuntu / WSL
K="$W/$APP-iso-kit-$VERSION"; mkdir -p "$K"
cp -a iso artwork docs "$APP" README.md LICENSE "$K/"
find "$K" -name '__pycache__' -prune -exec rm -rf {} +
(cd "$W" && zip -qr -X "$T/$APP-iso-kit-$VERSION-debian13.zip" "$(basename "$K")")

cp "RELEASE-v$VERSION.md" "$T/" 2>/dev/null || true
(cd "$T" && sha256sum ./*.zip | sed 's#  \./#  #' > SHA256SUMS)
ls -lh "$T"
