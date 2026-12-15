#!/bin/bash
# gs2_bereit.sh: fertige GS2-Assets des Mini-Projekts nach KroepckeUE/Saved/_gs2_bereit kopieren (ohne die alten Test-Assets M_GS2/MPC_GS2)
cd "$(dirname "$0")"; Z=../KroepckeUE/Saved/_gs2_bereit; rm -rf $Z; mkdir -p $Z; for f in Content/Figuren/_Splat/GS2/*.uasset; do b=$(basename $f); [ $b = M_GS2.uasset ] || [ $b = MPC_GS2.uasset ] || cp -p $f $Z/; done; ls $Z | wc -l
