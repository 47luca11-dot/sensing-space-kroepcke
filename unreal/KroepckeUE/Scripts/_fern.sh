#!/bin/bash
# leichte Stadtfassung: Probelauf mit 1 Zelle, dann Stapel. Sperre editor vorher halten, Editor mit kleiner Karte.
cd "$(dirname "$0")"; . ./_kachel_fkt.sh
fern() { printf 'exec(compile(open(r"%s/fern_bau.py", encoding="utf-8").read(), "fern_bau", "exec"))\n_fb(%s)\n' "$(cygpath -m "$PWD")" "$1" > _fern_lauf.py; ue _fern_lauf.py 6; }
fern 1; echo "$R" | grep -q "FERN importiert" || exit 1; ./_gb.sh
[ "$1" = probe ] && exit 0
for i in $(seq 1 30); do bash _lock.sh nimm editor kacheln 30 > /dev/null; fern 12; ./_gb.sh; echo "$R" | grep -q ALLE && break; echo "$R" | grep -q "FERN importiert" || exit 1; done
echo "FERN FERTIG"
