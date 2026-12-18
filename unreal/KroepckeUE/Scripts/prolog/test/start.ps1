# 17.12.: -fullscreen wie 'Kroepcke spielen.bat', damit die Bildrate der Vorführung entspricht
# Prolog-Testspiel starten, eigenes Log, Sperrdatei. Ausgabe: PID
$P="C:\Users\luca\Documents\Sensing Space\Claude Code\output\hannover\unreal\KroepckeUE"
$proc=Start-Process -FilePath "C:\Program Files\Epic Games\UE_5.8\Engine\Binaries\Win64\UnrealEditor.exe" -ArgumentList "`"$P\KroepckeUE.uproject`" /Game/Maps/Kroepcke -game -fullscreen -nosplash LOG=SpielProlog.log" -PassThru
"PID $($proc.Id) Prolog-Sitzung: -game Test Prolog + Dachkapseln 15.12." | Out-File -Encoding utf8 "$P\Saved\_locks\prolog_test.lock"
$proc.Id
