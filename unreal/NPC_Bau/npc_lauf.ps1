# npc_lauf.ps1: wartet auf genug freien Speicher, startet NPC_Bau, beendet nur den eigenen Prozess
$r="C:\Users\luca\Documents\Sensing Space\Claude Code\output\hannover\unreal\NPC_Bau"; $t0=Get-Date
while($true){ $o=Get-CimInstance Win32_OperatingSystem; $f=$o.FreePhysicalMemory/1MB; $v=$o.FreeVirtualMemory/1MB; if($f -gt 7 -and $v -gt 12){ break }; if(((Get-Date)-$t0).TotalMinutes -gt 55){ "NICHT gestartet: {0:N1} GB RAM, {1:N1} GB Commit frei" -f $f,$v; exit 3 }; Start-Sleep 15 }
"Start bei {0:N1} GB RAM, {1:N1} GB Commit frei" -f $f,$v
$env:UE_PYTHONPATH="$r\Scripts"
$p=Start-Process -FilePath "C:\Program Files\Epic Games\UE_5.8\Engine\Binaries\Win64\UnrealEditor.exe" -ArgumentList "`"$r\NPC_Bau.uproject`" -ExecCmds=`"py npc_bau.py`" -unattended -nosplash -NoSound -log=NPC_Bau.log" -PassThru
"PID $($p.Id)"
if(-not $p.WaitForExit(2400000)){ "ABBRUCH nach 40 min"; $p.Kill() }
Get-Content "$r\Saved\npc_log.txt" -Encoding utf8 -ErrorAction SilentlyContinue
