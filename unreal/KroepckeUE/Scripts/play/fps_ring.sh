#!/bin/bash
# fps_ring.sh: Bildrate am Startpunkt nach 25 s im Spiel, ohne und mit Modul "ring" (PIE muss aus sein, Sperre hat der Aufrufer)
cd "$(dirname "$0")"; C=./cmd.sh
for v in '{"ohne":"ring"}' '{"mit":1}'; do
 [ -e ../../Saved/_block_stop ] && exit 2
 $C "[$v]" 1 >/dev/null; $C '[{"pie":"an"}]' 25 >/dev/null; $C '[{"taste":"Enter"}]' 5 >/dev/null; $C '[{"taste":"Enter"}]' 25 >/dev/null
 for i in 1 2 3; do echo "$v $($C '[]' 3 | grep -o '"fps": [0-9.]*\|"phase": "[^"]*"\|"pos": [^]]*]' | tr '\n' ' ')"; done
 case $v in *ohne*) ./bild.sh t_karte_neustart;; esac
 $C '[{"pie":"aus"}]' 8 | grep -o '"pie": [a-z]*'
done
