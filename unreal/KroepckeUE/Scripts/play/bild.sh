#!/bin/bash
# bild.sh <name> : Editorfenster (mit PIE + UI) aufnehmen -> Saved/UI_Vergleich/ue_<name>.png (voll)
# vorher Klick auf leere Stelle der Werkzeugleiste, damit ein offenes Inhalts-Schubfach den Viewport nicht verdeckt
cd "C:/Users/luca/Documents/Sensing Space/Claude Code/output/hannover/unreal/KroepckeUE"
uv run --no-project --python 3.11 python Scripts/play/klick.py 1400 164 >/dev/null 2>&1; sleep 0.4
uv run --no-project --python 3.11 --with pillow python Scripts/fenster.py "Saved/UI_Vergleich/ue_$1.png" voll 2>&1 | tail -1
