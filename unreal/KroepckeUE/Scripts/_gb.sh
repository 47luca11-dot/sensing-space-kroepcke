#!/bin/bash
# Haupteditor: privat/Arbeitssatz/RAM frei; "_gb.sh zahl" = nur privat als Ganzzahl
cd "$(dirname "$0")"; powershell -NoProfile -ExecutionPolicy Bypass -File _gb.ps1 $1
