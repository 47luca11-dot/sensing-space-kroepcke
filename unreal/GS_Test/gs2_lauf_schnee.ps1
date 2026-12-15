# gs2_lauf_schnee.ps1 <skript.py>: GS_Test (Mini-Editor) unbeaufsichtigt starten, Skript ausführen, beendet sich selbst. Höchstens 8 min,
# Abbruch NUR des hier gestarteten Prozesses ($p) bei > 12 GB oder < 12 GB Commit frei. Für schnee_bau.py (08.12.).
param([string]$Skript="schnee_bau.py",[double]$MinStart=16,[double]$MinLauf=12,[double]$MinRam=3.5)
$r="C:\Users\luca\Documents\Sensing Space\Claude Code\output\hannover\unreal\GS_Test"
function Get-Frei { $o=Get-CimInstance Win32_OperatingSystem; ,@(($o.FreePhysicalMemory/1MB),($o.FreeVirtualMemory/1MB)) }
$f=Get-Frei; "Start {0}: RAM {1:N1}, Commit {2:N1}" -f (Get-Date -Format HH:mm:ss),$f[0],$f[1]
if($f[0] -lt $MinRam -or $f[1] -lt $MinStart){ "NICHT gestartet (zu wenig Speicher)"; exit 3 }
$env:UE_PYTHONPATH="$r\Scripts"
$p=Start-Process -FilePath "C:\Program Files\Epic Games\UE_5.8\Engine\Binaries\Win64\UnrealEditor.exe" -ArgumentList "`"$r\GS_Test.uproject`" -ExecCmds=`"py $Skript`" -unattended -nosplash -NoSound -log=GS_Test.log" -PassThru
"PID $($p.Id)"; $t0=Get-Date; $spitze=0
while(-not $p.WaitForExit(3000)){
  $p.Refresh(); $gb=$p.PrivateMemorySize64/1GB; $f=Get-Frei; if($gb -gt $spitze){$spitze=$gb}
  $s=((Get-Date)-$t0).TotalSeconds
  if($s -gt 480 -or $gb -gt 12 -or $f[1] -lt $MinLauf){ "ABBRUCH eigener GS_Test-Editor: {0:N0} s, {1:N1} GB" -f $s,$gb; $p.Kill(); $p.WaitForExit(20000) | Out-Null; break }
}
"Ende {0}, Spitze {1:N1} GB" -f (Get-Date -Format HH:mm:ss),$spitze
Get-Content "$r\Saved\gs2_log.txt" -Encoding utf8


