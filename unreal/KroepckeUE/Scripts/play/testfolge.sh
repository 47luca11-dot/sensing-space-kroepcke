#!/bin/bash
# testfolge.sh <teil>: PIE-Testfolgen mit Bildern nach Saved/UI_Vergleich/ue_<name>.png
cd "$(dirname "$0")"
C=./cmd.sh; B=./bild.sh
case "$1" in
neustart)   # Play nach Editor-Neustart: Menü, Figur, Spiel, Laufen, Ausdauer
  $C '[{"pie":"an"}]' 30
  $C '[{"lade":0.45}]' 0.35; $B n_lade
  sleep 3; $B n_start
  for n in spind auftraege optionen gear custom; do $C "[{\"st_klick\":\"$( [ $n = gear ] && echo gear || ([ $n = custom ] && echo custom || echo nav_$n))\",\"s\":4}]" 0.65; $B n_reiter_$n; sleep 3.5; done
  $C '[{"taste":"Enter"}]' 4; $B n_hannover
  $C '[{"taste":"Enter"}]' 8; $B n_hud_ruhe
  $C '[{"halten":["W","LeftShift"],"s":2.5}]' 2; $B n_hud_lauf
  $C '[]' 1.5 ;;
optionen)   # Pause-Optionen vorher/nachher (Spiel muss laufen)
  $C '[{"maus":[0,0],"s":0.1}]' 1; $B o_basis
  $C '[{"opt":{"atmo-weather":4}}]' 3; $B o_regen
  $C '[{"opt":{"atmo-weather":2}}]' 3; $B o_nebel
  $C '[{"opt":{"atmo-weather":3}}]' 3; $B o_bedeckt
  $C '[{"opt":{"atmo-weather":0,"atmo-dust":2}}]' 3; $B o_staub
  $C '[{"opt":{"atmo-dust":1,"atmo-time":19.75}}]' 4; $B o_abend
  $C '[{"opt":{"atmo-time":8.0}}]' 4; $B o_morgen
  $C '[{"opt":{"atmo-time":15.5,"atmo-ev":1.5}}]' 4; $B o_hell
  $C '[{"opt":{"atmo-ev":-1.5}}]' 4; $B o_dunkel
  $C '[{"opt":{"atmo-ev":0,"atmo-con":1.5}}]' 3; $B o_kontrast
  $C '[{"opt":{"atmo-con":1.12}}]' 2 ;;
kulisse)    # Startbildschirm-Kulisse: Ruhe + Explosion an fester Stelle (wie Browser b_kul_*)
  $C '[{"pie":"an"}]' 30
  sleep 2; $B k_ruhe
  $C '[{"boom":[340,450]}]' 0.05; $B k_boom1
  sleep 0.3; $B k_boom2
  sleep 1.6; $B k_boom3 ;;
regen)      # Regen: Nässe, Pfützen, Spritzer; Nebel/Bedeckt-Himmel (Spiel muss laufen)
  $C '[{"opt":{"atmo-weather":0}}]' 3; $B r_klar
  $C '[{"opt":{"atmo-weather":4}}]' 5; $B r_regen
  $C '[{"maus":[0,60],"s":0.6}]' 2; $B r_regen_boden
  $C '[{"maus":[0,-60],"s":0.6}]' 2
  $C '[{"opt":{"atmo-weather":2}}]' 4; $B r_nebel
  $C '[{"opt":{"atmo-weather":3}}]' 4; $B r_bedeckt
  $C '[{"opt":{"atmo-weather":0}}]' 2 ;;
aus) $C '[{"pie":"aus"}]' 4 ;;
weltmitte)  # PlayerStart 60 m versetzt, Play ohne Menü und mit Menü, zurück
  $C '[{"ps":[6000,0,0],"rel":1}]' 1
  $C '[{"test":{"ohne_menue":true}},{"pie":"an"}]' 25; $B w_ohne_menue
  $C '[{"halten":["W"],"s":2}]' 2.5
  $C '[{"pie":"aus"}]' 5
  $C '[{"test":{"ohne_menue":false}},{"pie":"an"}]' 25; $B w_mit_menue
  $C '[{"taste":"Enter"}]' 4; $C '[{"taste":"Enter"}]' 8; $B w_spiel
  $C '[{"pie":"aus"}]' 5
  $C '[{"ps":"zurueck"}]' 1 ;;
esac
