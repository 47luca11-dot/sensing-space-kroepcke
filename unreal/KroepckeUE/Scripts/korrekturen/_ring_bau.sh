#!/bin/bash
# baut die Ring-Gebaeude; Nacht 3.12.: nur EIN Headless-Blender gleichzeitig (Regel Koordinator)
cd "$(dirname "$0")"
B="/c/Program Files/Blender Foundation/Blender 5.3/blender.exe"
read -a N < _ring_namen.txt
[ ${#N[@]} -gt 0 ] && "$B" -b --factory-startup -P fassaden.py -- gebaeude.json ../../Import/korrekturen "${N[@]}" > _ring_bau_0.log 2>&1
echo FERTIG; grep -i -l "traceback" _ring_bau_*.log; true
