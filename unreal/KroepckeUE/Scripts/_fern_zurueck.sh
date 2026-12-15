#!/bin/bash
# Fernstadt auf eine Sicherung setzen: _fern_zurueck.sh <Quellordner mit Fernstadt.umap, Mat/> <Ablage fuer jetzigen Stand>. Editor wird sauber beendet (vorher _z.py: nichts offen!)
cd "$(dirname "$0")"; Q="$1"; N="$2"; C=../Content/Kroepcke/Fern
[ -f "$Q/Fernstadt.umap" ] && [ -d "$Q/Mat" ] && [ ! -e "$N" ] || { echo "Ordner pruefen"; exit 1; }
timeout 60 uv run --no-project --python 3.11 python ue_run.py _quit.py 2>&1 | grep quit
for i in $(seq 1 40); do [ "$(./_gb.sh zahl | tr -cd 0-9)" = "0" ] && break; sleep 5; done
[ "$(./_gb.sh zahl | tr -cd 0-9)" = "0" ] || { echo "Editor laeuft noch, nichts geaendert"; exit 1; }
mkdir -p "$N/Mat" && cp -p ../Content/Maps/Ring/Fernstadt.umap "$N/" && cp -p $C/Mat/* "$N/Mat/" && diff -rq $C/Mat "$N/Mat" && cmp ../Content/Maps/Ring/Fernstadt.umap "$N/Fernstadt.umap" || { echo "Ablage fehlerhaft, nichts geaendert"; exit 1; }
[ -f $C/M_FernPBR.uasset ] && mv $C/M_FernPBR.uasset "$N/"
[ -f "$Q/M_FernPBR.uasset" ] && cp -p "$Q/M_FernPBR.uasset" $C/
cp -p "$Q/Fernstadt.umap" ../Content/Maps/Ring/; cp -p "$Q"/Mat/* $C/Mat/
cmp ../Content/Maps/Ring/Fernstadt.umap "$Q/Fernstadt.umap" && diff -rq $C/Mat "$Q/Mat" && echo "ZURUECK ok, Mat $(ls $C/Mat | wc -l), jetziger Stand in $N"
