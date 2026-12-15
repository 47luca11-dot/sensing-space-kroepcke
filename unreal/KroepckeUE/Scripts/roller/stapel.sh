#!/bin/bash
# Fenster im Haupteditor (Sperre "roller" muss gehalten werden): stapel.sh setzen | pie | szene <kopfzeile> | aus
cd "$(dirname "$0")/../.."; ue() { timeout ${2:-110} uv run --no-project --python 3.11 python Scripts/ue_run.py "$1" 2>&1 | grep -v "^$\|Deprecat" | tail -${3:-12} | cut -c1-900; }
read -r o e < Saved/_locks/editor/info 2>/dev/null; [ "$o" = roller ] || { echo "Sperre gehoert '$o'"; exit 1; }
case "$1" in
 setzen) ue Scripts/roller/h_ue_setzen.py 600;;
 pie) ue Scripts/roller/k_pie.py;;
 szene) { echo "_SZ = dict($2)"; cat Scripts/roller/l_szene.py; } > Scripts/roller/_sz_tmp.txt; ue Scripts/roller/_sz_tmp.txt;;
 aus) ue Scripts/tauben/_pie_aus.py;;
esac
