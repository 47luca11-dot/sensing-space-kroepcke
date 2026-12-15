#!/bin/bash
# k_lauf.sh <name>: PIE aus, Bühne neu setzen, PIE an, Startbild -> Saved/UI_Vergleich/ue_k_<name>.png (+ Ausschnitt _k_<name>.jpg)
cd "$(dirname "$0")"
./cmd.sh '[{"pie":"aus"}]' 4 | cut -c1-60
timeout 120 bash run.sh play/lauf10_licht.py 2 2>&1 | grep -v ResourceWarning | tail -6 | cut -c1-250
./cmd.sh '[{"pie":"an"}]' 25 | cut -c1-120; ./bild.sh k_$1
cd ../../Saved/UI_Vergleich; python -c "
from PIL import Image
im=Image.open('ue_k_$1.png').convert('RGB').crop((21,279,2049,1446)); im.thumbnail((1200,800)); im.save('_k_$1.jpg',quality=88)"
