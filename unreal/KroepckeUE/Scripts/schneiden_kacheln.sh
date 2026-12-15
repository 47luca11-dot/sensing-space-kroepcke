#!/bin/bash
# Wie schneiden_alle.sh, aber nur Wände/Dächer der genannten Kacheln. Aufruf: ./schneiden_kacheln.sh kroepcke k_172_172 ...
set -e
cd "$(dirname "$0")"; S="$PWD"; IMP="$S/../Import"; RAW="$S/../../../data/kroepcke_cycles"; TMP="$IMP/_schnitt_k"; mkdir -p "$TMP"
for t in "$@"; do
  for f in "$IMP"/${t}_nah_[wd]?.glb; do
    n=$(basename "$f"); raw="$RAW/${n%.glb}_raw.glb"; [ -f "$raw" ] || continue
    uv run --no-project --python 3.11 --with numpy python "$S/kachel_schneiden.py" "$raw" "$TMP/$n" "$IMP/korrekturen/ersetzen.json" | tail -1
    npx @gltf-transform/cli@4 png "$TMP/$n" "$f" --formats "*" > /dev/null
  done
done
rm -rf "$TMP"; echo SCHNITT FERTIG
