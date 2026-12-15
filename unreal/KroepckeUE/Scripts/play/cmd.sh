#!/bin/bash
# cmd.sh '<json-liste>' [warte_s] : Befehl an play/steuer.py, danach Status ausgeben
S="C:/Users/luca/Documents/Sensing Space/Claude Code/output/hannover/unreal/KroepckeUE/Saved"
echo "$1" > "$S/play_cmd.json.tmp" && mv "$S/play_cmd.json.tmp" "$S/play_cmd.json"
sleep ${2:-1.5}
cat "$S/play_status.json"; echo
