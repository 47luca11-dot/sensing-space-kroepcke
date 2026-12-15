#!/bin/bash
cd "$(dirname "$0")"; I="../../Import/Figuren"
until grep -qE "FERTIG D8|Error" $I/bv9/k8/log.txt; do sleep 20; done
./k8_kette.sh bv9 nur_rest >> $I/bv9/k8/log.txt 2>&1
for f in bv10 bv11; do ./k8_kette.sh $f > $I/$f/k8/log.txt 2>&1; done
echo QA_FERTIG
