#!/bin/bash
cd "$(dirname "$0")"; I="../../Import/Figuren"
until grep -qE "K8 FERTIG bv12" $I/bv12/k8/log.txt; do sleep 20; done
./k8_kette.sh andis > $I/andis/k8/log.txt 2>&1
echo QB_FERTIG
