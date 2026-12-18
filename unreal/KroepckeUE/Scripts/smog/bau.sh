#!/bin/bash
# Rauch-Material bauen (Mini-Projekt) und ins Spiel kopieren
cd "$(dirname "$0")/../../.." || exit 1; printf '%s' '../smog/ue_smog.py' > Prolog_Bau/Saved/prolog_skript.txt
powershell -NoProfile -ExecutionPolicy Bypass -File Prolog_Bau/bau.ps1 | tee KroepckeUE/Saved/smog_bau.log
grep -a "error X\|Failed to compile\|SM6\].*rror\|smog.*rror" Prolog_Bau/Saved/Logs/Prolog_Bau.log | head -12
grep -q "SMOG3 gespeichert True" KroepckeUE/Saved/smog_bau.log || { echo FEHLGESCHLAGEN; exit 2; }
cp Prolog_Bau/Content/Prolog/Material/{M_PP_Smog3,T_Rauschen}.uasset KroepckeUE/Content/Prolog/Material/ && echo KOPIERT
