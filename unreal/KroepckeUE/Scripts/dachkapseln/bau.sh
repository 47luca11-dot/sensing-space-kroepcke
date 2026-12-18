#!/bin/bash
# Dach-Kapseln neu bauen: verteilen (CPU) -> Level im Mini-Projekt -> ins Spiel kopieren. Vorher: kein fremder UnrealEditor, >= 12 GB Commit frei.
cd "$(dirname "$0")/../../.." || exit 1
[ "$1" = "nurlevel" ] || python KroepckeUE/Scripts/dachkapseln/verteilen.py || exit 1
mkdir -p Prolog_Bau/Saved; printf '%s' '../dachkapseln/ue_dachkapseln.py' > Prolog_Bau/Saved/prolog_skript.txt
powershell -NoProfile -ExecutionPolicy Bypass -File Prolog_Bau/bau.ps1 | tee KroepckeUE/Saved/dachkapseln_bau.log
grep -q "DACHKAPSELN gespeichert True" KroepckeUE/Saved/dachkapseln_bau.log || { echo "BAU FEHLGESCHLAGEN, nichts kopiert"; exit 2; }
mkdir -p KroepckeUE/Content/Prolog/Dach && cp -r Prolog_Bau/Content/Prolog/Dach/. KroepckeUE/Content/Prolog/Dach/ && cp Prolog_Bau/Content/Prolog/L_DachKapseln.umap KroepckeUE/Content/Prolog/ && echo "KOPIERT"
