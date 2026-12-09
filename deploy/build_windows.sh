#!/usr/bin/env bash
# Builds a self-contained Windows bundle as one self-extracting .exe.
# No Python on the target machine; the SQLite database is bundled.
#
#   ./deploy/build_windows.sh [outdir]
#
# Needs: curl, unzip, 7z, and a local .venv with pip (only to fetch wheels).
set -euo pipefail

PY_VER=3.11.9
PY_TAG=311
SEVENZIP_MSI=7z2501-x64.msi
REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
OUT="${1:-$REPO/dist}"
WORK="$OUT/.build"
STAGE="$WORK/vrhsudrs"
PIP="${PIP:-$REPO/.venv/bin/pip}"

# pymupdf pulls in pymupdf4llm/pymupdf-layout, which drag along networkx. Only
# plain `pymupdf` is used, so they are pruned. onnxruntime is NOT pruned any
# more: it is the query encoder, and without it this bundle had no semantic
# search at all (torch would have been ~1 GB; onnxruntime is ~15 MB and the
# int8 ONNX model 118 MB).
PRUNE=(networkx pymupdf4llm pymupdf_layout PyWin32.chm)

echo ">> staging in $WORK"
rm -rf "$WORK" && mkdir -p "$STAGE"/{lib,python,data,src} "$WORK/wheels"

echo ">> embeddable CPython $PY_VER"
curl -fsSL -o "$WORK/python-embed.zip" \
  "https://www.python.org/ftp/python/$PY_VER/python-$PY_VER-embed-amd64.zip"
unzip -q "$WORK/python-embed.zip" -d "$STAGE/python"

echo ">> windows wheels"
"$PIP" download --quiet --dest "$WORK/wheels" \
  --platform win_amd64 --python-version "${PY_VER%.*}" --only-binary=:all: \
  "httpx[http2]>=0.27" "selectolax>=0.3.21" "pymupdf>=1.24" "typer>=0.12" \
  "mcp[cli]>=1.2,<2" "sqlite-vec>=0.1.6" pywin32 \
  "numpy>=1.26" "onnxruntime>=1.17" "tokenizers>=0.15"
for w in "$WORK"/wheels/*.whl; do unzip -qo "$w" -d "$STAGE/lib"; done

for p in "${PRUNE[@]}"; do rm -rf "$STAGE"/lib/"$p" "$STAGE"/lib/"$p"-*.dist-info; done
# pywin32 ships its DLLs in a wheel data dir; the loader needs them by python.exe.
mv "$STAGE"/lib/pywin32_system32/*.dll "$STAGE/python/"
rm -rf "$STAGE"/lib/pywin32-*.data

# ._pth replaces site.py, so pywin32's .pth is never read — list its dirs here.
printf 'python%s.zip\n.\n..\\lib\n..\\lib\\win32\n..\\lib\\win32\\lib\n..\\lib\\pythonwin\n..\\src\n' \
  "$PY_TAG" > "$STAGE/python/python$PY_TAG._pth"

echo ">> source + database + model + vectors"
cp -r "$REPO/src/vrhsudrs" "$STAGE/src/"
find "$STAGE/src" -name __pycache__ -type d -exec rm -rf {} +

# Ship the slim copy built by `vrhsudrs build-dist` (contentless FTS, no vector
# table, compressed text): ~1.1 GiB instead of the 4.33 GiB working database.
DB="$REPO/data/vrhsudrs-dist.db"
if [ ! -f "$DB" ]; then
  echo "!! $DB missing - run: vrhsudrs build-dist" >&2
  exit 1
fi
cp "$DB" "$STAGE/data/vrhsudrs.db"

# The query encoder (int8 ONNX + tokenizer) and the int8 vector matrix that
# replaces chunks_vec. Without both, semantic search silently degrades to BM25.
for f in model vectors.i8 vectors.ids vectors.json; do
  if [ ! -e "$REPO/data/$f" ]; then
    echo "!! data/$f missing - run: vrhsudrs build-onnx && vrhsudrs build-vectors" >&2
    exit 1
  fi
  cp -r "$REPO/data/$f" "$STAGE/data/"
done
cp "$REPO"/deploy/win/{vrhsudrs.cmd,INSTALIRAJ.cmd,obrisi.cmd,install.py,uninstall.py,PROCITAJ.txt} "$STAGE/"

echo ">> windows sfx module"
curl -fsSL -o "$WORK/7z.msi" "https://www.7-zip.org/a/$SEVENZIP_MSI"
7z e -y -o"$WORK" "$WORK/7z.msi" _7zCon.sfx >/dev/null

echo ">> compressing (several minutes)"
( cd "$WORK" && 7z a -t7z -m0=lzma2 -mx5 -mmt=on payload.7z vrhsudrs >/dev/null )

cat "$WORK/_7zCon.sfx" "$WORK/payload.7z" > "$OUT/vrhsudrs-setup.exe"
rm -rf "$WORK"
echo ">> done: $OUT/vrhsudrs-setup.exe ($(du -h "$OUT/vrhsudrs-setup.exe" | cut -f1))"
