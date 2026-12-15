#!/bin/bash
# Schneidet alle importierten Kacheln (Wände w*, Dächer d*) nach korrekturen/ersetzen.json und wandelt nach PNG.
set -e
cd "$(dirname "$0")"; S="$PWD"; IMP="$S/../Import"; RAW="$S/../../../data/kroepcke_cycles"; [ -d "$RAW" ] || RAW="$S/../../../output/hannover/data/kroepcke_cycles"; TMP="$IMP/_schnitt"; mkdir -p "$TMP"
for f in "$IMP"/kroepcke_nah_[wd]?.glb "$IMP"/k_*_nah_[wd]?.glb; do
  n=$(basename "$f"); raw="$RAW/${n%.glb}_raw.glb"
  [ -f "$raw" ] || continue
  uv run --no-project --python 3.11 --with numpy python "$S/kachel_schneiden.py" "$raw" "$TMP/$n" "$IMP/korrekturen/ersetzen.json"
  npx @gltf-transform/cli@4 png "$TMP/$n" "$f" --formats "*" > /dev/null
done
for f in "$IMP"/kroepcke_nah_p0.glb "$IMP"/k_*_nah_p0.glb; do n=$(basename "$f"); uv run --no-project --python 3.11 --with numpy python "$S/kachel_schneiden.py" "$RAW/${n%.glb}_raw.glb" "$TMP/$n" --steil; npx @gltf-transform/cli@4 png "$TMP/$n" "$f" --formats "*" > /dev/null; done
rm -rf "$TMP"; echo SCHNITT FERTIG
