#!/bin/bash
# lauf.sh <skript.py> <von> <bis> [schritt] [extra]  – führt ein _TB-Skript in Blöcken im laufenden Editor aus (wartet auf freie Lücke)
cd "$(dirname "$0")/.."
S=$1; A=$2; E=$3; ST=${4:-4}; X=${5:-}
for ((i=A; i<E; i+=ST)); do
  { echo "_TB = ($i, $((i+ST))${X:+, $X})"; cat "tauben/$S"; } > tauben/_tb_tmp.py
  uv run --no-project --python 3.11 python ue_warte_run.py tauben/_tb_tmp.py 90 2>&1 | grep -v "^$" | tail -${ZEILEN:-6}
done
