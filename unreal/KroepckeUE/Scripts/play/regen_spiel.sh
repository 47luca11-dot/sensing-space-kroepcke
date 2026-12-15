#!/bin/bash
# regen_spiel.sh: ein Fenster (~8 min) mit Sperre play-ui: Nässe-Actors setzen (nur fehlende), Menü 4x rechts (nach CARLOS -> LUCA 1), Spiel, Tasten 1-5, Regen, Pause, Roller
cd "$(dirname "$0")"; C=./cmd.sh; B=./bild.sh
timeout 200 bash run.sh play/lauf11_regen.py 2 2>&1 | grep -v ResourceWarning | tail -12 | cut -c1-260
grep -q . ../../Saved/play_status.json || exit 1
$C '[{"pie":"an"}]' 28 | cut -c1-60
$B t_start; for i in 1 2 3; do $C '[{"taste":"Right"}]' 2 | grep -o '"wahl": [0-9]'; done; sleep 1; $B t_carlos
echo "nach CARLOS:"; $C '[{"taste":"Right"}]' 2 | grep -o '"wahl": [0-9]'
$C '[{"taste":"Enter"}]' 5 >/dev/null; $C '[{"taste":"Enter"}]' 6 >/dev/null
for k in One Two Three Four Five; do echo -n "$k "; $C "[{\"taste\":\"$k\"}]" 1.5 | grep -o '"figur": "[^"]*"'; $B t_fig_$k; done
$C '[{"taste":"Two"}]' 1.5 >/dev/null
$C '[{"maus":[60,0],"s":1.0}]' 2 >/dev/null; $B t_klar
V='"fps": [0-9.]*'; echo "LUCA 1 Splat/Mesh(V):"; $C '[]' 8 | grep -o "$V"; $B t_luca1_splat; $C '[{"taste":"V"}]' 8 | grep -o "$V"; $B t_luca1_mesh; $C '[{"taste":"V"}]' 3 >/dev/null
P='"res[a-z_]*": [0-9.a-z]*'
echo "Regler:"; $C '[{"taste":"Tab"}]' 2 | grep -o "$P"; $B t_pause; $C '[{"opt":{"opt-res":90}}]' 1.5 | grep -o "$P"; $C '[{"opt":{"opt-res":80}}]' 1.5 | grep -o "$P"; $C '[{"taste":"Tab"}]' 2 | grep -o '"pause": [a-z]*'
$C '[{"taste":"F"}]' 3.5 >/dev/null; $B t_scan_mini; $C '[{"taste":"M"}]' 2 | grep -o '"karte": [a-z]*'; $B t_karte; $C '[{"taste":"M"}]' 1.5 | grep -o '"karte": [a-z]*'
$C '[{"opt":{"atmo-weather":4}}]' 6 >/dev/null; $B t_regen
$C '[{"maus":[0,25],"s":0.8}]' 2 >/dev/null; $B t_regen_boden; $C '[{"maus":[0,-25],"s":0.8}]' 2 >/dev/null
$C '[{"opt":{"atmo-weather":2}}]' 4 >/dev/null; $B t_nebel
$C '[{"opt":{"atmo-weather":3}}]' 4 >/dev/null; $B t_bedeckt
$C '[{"opt":{"atmo-weather":0}}]' 2 >/dev/null
$C '[{"halten":["W","LeftShift"],"s":3}]' 3.5 | grep -o '"pos".*"modus": "[^"]*"'
# Roller: danebenstellen, E, fahren, HUD/Tacho ansehen, absteigen
R='"roller": [^}]*}\?\|"prompt": [^,]*\|"fehler": [0-9]*'
echo "ROLLER"; $C '[{"zum_roller":1}]' 2.5 | grep -o "$R\|\"roller_n\": [0-9a-z]*" ; $B t_roller_prompt
$C '[{"taste":"E"}]' 4 | grep -o "$R"
$C '[{"halten":["W"],"s":6}]' 4.5 | grep -o "$R"; $B t_roller_fahrt
sleep 3; $C '[{"halten":["S"],"s":3}]' 4 | grep -o "$R"
$C '[{"taste":"E"}]' 4 | grep -o "$R\|\"modus\": \"[^\"]*\""
