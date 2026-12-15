# Zusätzlich > 16 GB Commit frei (Regel 03:25: nie unter 10 GB; Mini-Editor braucht rund 6-8 GB, kurz laufen lassen).
# gs2_lauf.ps1: startet GS_Test nur, wenn > 6 GB RAM frei sind (Freigabe-Grenze NACHT_0312). Wartet sonst bis zu 40 min. Editor beendet sich selbst.
param([string]$Skript="gs2_mini.py")
$r="C:\Users\luca\Documents\Sensing Space\Claude Code\output\hannover\unreal\GS_Test"; $ok=0
for($i=0;$i -lt 240;$i++){ $o=Get-CimInstance Win32_OperatingSystem; $f=$o.FreePhysicalMemory/1MB; $cf=$o.FreeVirtualMemory/1MB; if($f -gt 6.0 -and $cf -gt 16.0){$ok++}else{$ok=0}; if($ok -ge 2){break}; Start-Sleep 10 }
if($ok -lt 2){ "NICHT gestartet: {0:N1} GB RAM, {1:N1} GB Commit frei" -f $f,$cf; exit 3 }
"Start mit {0:N1} GB frei" -f $f
$env:UE_PYTHONPATH="$r\Scripts"
$p=Start-Process -FilePath "C:\Program Files\Epic Games\UE_5.8\Engine\Binaries\Win64\UnrealEditor.exe" -ArgumentList "`"$r\GS_Test.uproject`" -ExecCmds=`"py $Skript`" -unattended -nosplash -NoSound -log=GS_Test.log" -PassThru
"PID $($p.Id)"; $p.WaitForExit(); "Ende, Code $($p.ExitCode)"; Get-Content "$r\Saved\gs2_log.txt" -Encoding utf8
