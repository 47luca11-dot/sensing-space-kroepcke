# Leistungs-Testspiel starten wie "Kroepcke spielen.bat" (Vollbild 2560x1600), eigenes Log, Sperrdatei. Ausgabe: PID
$P="C:\Users\luca\Documents\Sensing Space\Claude Code\output\hannover\unreal\KroepckeUE"
$proc=Start-Process -FilePath "C:\Program Files\Epic Games\UE_5.8\Engine\Binaries\Win64\UnrealEditor.exe" -ArgumentList "`"$P\KroepckeUE.uproject`" /Game/Maps/Kroepcke -game -fullscreen -nosplash LOG=SpielLeistung.log" -PassThru
"PID $($proc.Id) leistung-agent: -game Messlauf Bildrate (60 fps) 14.12." | Out-File -Encoding utf8 "$P\Saved\_locks\leistung.lock"
$proc.Id
