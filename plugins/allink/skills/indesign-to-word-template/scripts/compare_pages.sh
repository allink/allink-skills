#!/bin/bash
# Render a .docx with LibreOffice and make side-by-side JPGs against the reference PDF.
# Usage: compare_pages.sh built.docx reference.pdf prefix [page ...]   (fonts must be installed for LibreOffice)
docx=$1; ref=$2; pre=$3; shift 3
soffice=${SOFFICE:-$(command -v soffice || echo /Applications/LibreOffice.app/Contents/MacOS/soffice)}
[ -x "$soffice" ] || { echo "LibreOffice not found; install it or set SOFFICE to the soffice binary." >&2; exit 1; }
"$soffice" --headless --convert-to pdf --outdir "$(dirname "$docx")" "$docx" >/dev/null 2>&1
pdf="${docx%.docx}.pdf"; pdfinfo "$ref" | grep Pages; pdfinfo "$pdf" | grep Pages
rm -f "${pre}"a-*.jpg "${pre}"b-*.jpg
pdftoppm -jpeg -r 80 "$ref" "${pre}a"; pdftoppm -jpeg -r 80 "$pdf" "${pre}b"
uv run -q --no-project --with pillow python - "$pre" "$@" <<'PY'
import sys, glob
from PIL import Image
pre = sys.argv[1]
fa = sorted(glob.glob(f'{pre}a-*.jpg')); fb = sorted(glob.glob(f'{pre}b-*.jpg'))
for p in (sys.argv[2:] or range(1, len(fa) + 1)):
    p = int(p); A = Image.open(fa[p - 1])
    B = Image.open(fb[p - 1]) if p <= len(fb) else Image.new('RGB', A.size, 'red')
    w, h = A.size; M = Image.new('RGB', (2 * w + 4, h), 'gray'); M.paste(A, (0, 0)); M.paste(B.resize((w, h)), (w + 4, 0))
    M.save(f'{pre}cmp{p}.jpg'); print(f'{pre}cmp{p}.jpg  (left = original, right = Word build)')
PY
