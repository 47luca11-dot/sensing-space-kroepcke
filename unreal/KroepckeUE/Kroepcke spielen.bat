@echo off
rem Kroepcke-Spiel ohne Editor (eigenes Fenster, Vollbild). Beenden: Alt+F4
rem Photoshop, Archicad und den Unreal-Editor vorher schliessen, sonst wird der Grafikspeicher knapp.
start "" "C:\Program Files\Epic Games\UE_5.8\Engine\Binaries\Win64\UnrealEditor.exe" "%~dp0KroepckeUE.uproject" /Game/Maps/Kroepcke -game -fullscreen -nosplash LOG=Spiel.log
