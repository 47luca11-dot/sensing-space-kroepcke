#!/bin/bash
# _gs2_aktiv.sh an|zurueck : Splat-Laufzeit aktivieren (splats.py.neu -> splats.py) bzw. GS1-Stand aus Saved/Backup_gs_0312 zurückholen. Danach _spiel_install.py im Editor.
cd "$(dirname "$0")"; B=../Saved/Backup_gs_0312
case "$1" in
 an) for f in splats bau_splats; do [ -s $B/$f.py ] && cp spiel/$f.py.neu spiel/$f.py || exit 1; done; python -c "import ast;[ast.parse(open('spiel/%s.py'%f,encoding='utf-8').read()) for f in ('splats','bau_splats')]" && echo aktiv;;
 zurueck) cp $B/splats.py spiel/splats.py; cp $B/bau_splats.py spiel/bau_splats.py; echo zurueck;;
esac
