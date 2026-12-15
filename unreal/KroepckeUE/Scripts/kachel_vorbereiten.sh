#!/bin/bash
# Rohkachel(n) fuer Unreal vorbereiten: Waende/Daecher nach ersetzen.json schneiden, Boden b* nach PNG, p0 ohne Steilflaechen.
# Aufruf: ./kachel_vorbereiten.sh kachel ...   (laeuft je Kachel parallel zu 3 Prozessen)
cd "$(dirname "$0")"; S="$PWD"; IMP="$S/../Import"; RAW="$S/../../../data/kroepcke_cycles"
eine() {
  t=$1; T="$IMP/_vb_$t"; mkdir -p "$T"
  for f in "$RAW"/${t}_nah_[wd]?_raw.glb; do n=$(basename "$f" _raw.glb)
    uv run --no-project --python 3.11 --with numpy python "$S/kachel_schneiden.py" "$f" "$T/$n.glb" "$IMP/korrekturen/ersetzen.json" | tail -1
    npx -y @gltf-transform/cli@4 png "$T/$n.glb" "$IMP/$n.glb" --formats "*" > /dev/null 2>&1; done
  for f in "$RAW"/${t}_nah_b?_raw.glb; do n=$(basename "$f" _raw.glb); [ -f "$IMP/$n.glb" ] || npx -y @gltf-transform/cli@4 png "$f" "$IMP/$n.glb" --formats "*" > /dev/null 2>&1; done
  if [ ! -f "$IMP/${t}_nah_p0.glb" ]; then
    uv run --no-project --python 3.11 --with numpy python "$S/kachel_schneiden.py" "$RAW/${t}_nah_p0_raw.glb" "$T/p0.glb" --steil | tail -1
    npx -y @gltf-transform/cli@4 png "$T/p0.glb" "$IMP/${t}_nah_p0.glb" --formats "*" > /dev/null 2>&1; fi
  rm -rf "$T"; echo "$t vorbereitet"
}
i=0; for t in "$@"; do eine $t & i=$((i+1)); [ $((i % 3)) -eq 0 ] && wait; done; wait; echo VORBEREITET
