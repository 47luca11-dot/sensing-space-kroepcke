# Eigenes Effekte-Testspiel starten (Kröpcke-Level, 1600x900) und Sperrdatei schreiben. Ausgabe: PID
$P="C:\Users\luca\Documents\Sensing Space\Claude Code\output\hannover\unreal\KroepckeUE"
$proc=Start-Process -FilePath "C:\Program Files\Epic Games\UE_5.8\Engine\Binaries\Win64\UnrealEditor.exe" -ArgumentList "`"$P\KroepckeUE.uproject`" /Game/Maps/Kroepcke -game -windowed -ResX=1600 -ResY=900 -log LOG=SpielEffekte.log" -PassThru
"PID $($proc.Id) ue_effekte: -game Test Punktwolken-Effekte (Holo/Glitch/Enthuellen) 14.12." | Out-File -Encoding utf8 "$P\Saved\_locks\ue_effekte.lock"
$proc.Id
