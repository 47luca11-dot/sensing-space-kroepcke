#!/bin/bash
# Passanten-Level bauen (Mini-Projekt) und ins Spiel kopieren. Vorher: kein fremder UnrealEditor, >= 12 GB Commit frei.
cd "$(dirname "$0")/../../.." || exit 1; PL=Prolog_Bau/Plugins/MoverExamples; E="/c/Program Files/Epic Games/UE_5.8/Engine/Plugins/Experimental/MoverExamples"
if [ ! -f KroepckeUE/Content/Prolog/Menge/SKM_Manny_Simple.uasset ]; then
  mkdir -p $PL/Content/Characters; cp -r "$E/Content/Characters/Mannequins" $PL/Content/Characters/
  echo '{"FileVersion":3,"Version":1,"VersionName":"1","FriendlyName":"MoverExamples","CanContainContent":true,"EnabledByDefault":true,"Modules":[]}' > $PL/MoverExamples.uplugin; fi
mkdir -p Prolog_Bau/Saved; printf '%s' '../passanten/ue_menge.py' > Prolog_Bau/Saved/prolog_skript.txt
powershell -NoProfile -ExecutionPolicy Bypass -File Prolog_Bau/bau.ps1 | tee KroepckeUE/Saved/passanten_bau.log
grep -q "MENGE gespeichert True" KroepckeUE/Saved/passanten_bau.log || { echo "BAU FEHLGESCHLAGEN"; exit 2; }
mkdir -p KroepckeUE/Content/Prolog/Menge && cp -r Prolog_Bau/Content/Prolog/Menge/. KroepckeUE/Content/Prolog/Menge/ && cp Prolog_Bau/Content/Prolog/L_PrologMenge.umap KroepckeUE/Content/Prolog/ && rm -rf $PL && echo KOPIERT
