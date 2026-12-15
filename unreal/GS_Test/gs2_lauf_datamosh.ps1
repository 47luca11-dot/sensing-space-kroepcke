# gs2_lauf_datamosh.ps1: GS_Test (Mini-Editor) unbeaufsichtigt mit datamosh_bau.py starten (08.12.), danach Content/Spiel/Datamosh nach KroepckeUE kopieren.
# Wartet bis zu 10 min, falls schon ein anderer GS_Test-Editor läuft (z. B. schnee_bau.py), und startet erst bei genug freiem Speicher.
# Höchstens 6 min Laufzeit; Abbruch NUR des hier gestarteten Prozesses ($p) bei > 12 GB oder < 12 GB Commit frei. Eigenes Log (GS_Test_datamosh.log).
$g="C:\Users\luca\Documents\Sensing Space\Claude Code\output\hannover\unreal"; $r="$g\GS_Test"
function Get-Frei { $o=Get-CimInstance Win32_OperatingSystem; ,@(($o.FreePhysicalMemory/1MB),($o.FreeVirtualMemory/1MB)) }
function Test-GsLaeuft { @(Get-CimInstance Win32_Process -Filter "name='UnrealEditor.exe'" | Where-Object { $_.CommandLine -like '*GS_Test.uproject*' }).Count -gt 0 }
function Test-Bereit { $f=Get-Frei; (-not (Test-GsLaeuft)) -and $f[0] -ge 3.5 -and $f[1] -ge 16 }
for($i=0; $i -lt 360 -and -not (Test-Bereit); $i++){ Start-Sleep 5 }      # bis 30 min warten (anderer Build, Spieltest)
$f=Get-Frei; "Start {0}: RAM {1:N1}, Commit {2:N1}" -f (Get-Date -Format HH:mm:ss),$f[0],$f[1]
if(-not (Test-Bereit)){ "NICHT gestartet (GS_Test belegt oder zu wenig Speicher)"; exit 3 }
$env:UE_PYTHONPATH="$r\Scripts"
$p=Start-Process -FilePath "C:\Program Files\Epic Games\UE_5.8\Engine\Binaries\Win64\UnrealEditor.exe" -ArgumentList "`"$r\GS_Test.uproject`" -ExecCmds=`"py datamosh_bau.py`" -unattended -nosplash -NoSound -log=GS_Test_datamosh.log" -PassThru
"PID $($p.Id)"; $t0=Get-Date; $spitze=0
while(-not $p.WaitForExit(3000)){
  $p.Refresh(); $gb=$p.PrivateMemorySize64/1GB; $f=Get-Frei; if($gb -gt $spitze){$spitze=$gb}
  $s=((Get-Date)-$t0).TotalSeconds
  if($s -gt 360 -or $gb -gt 12 -or $f[1] -lt 12){ "ABBRUCH eigener GS_Test-Editor: {0:N0} s, {1:N1} GB" -f $s,$gb; $p.Kill(); $p.WaitForExit(20000) | Out-Null; break }
}
"Ende {0}, Spitze {1:N1} GB" -f (Get-Date -Format HH:mm:ss),$spitze
Get-Content "$r\Saved\datamosh_log.txt" -Encoding utf8
Select-String -Path "$r\Saved\Logs\GS_Test_datamosh.log" -Pattern "M_PP_Datamosh|error X|Failed to compile|\[SM\d\].*rror" | Select-Object -First 25 | ForEach-Object { $_.Line }
$q="$r\Content\Spiel\Datamosh"; $z="$g\KroepckeUE\Content\Spiel\Datamosh"
if(Test-Path "$q\M_PP_Datamosh.uasset"){ New-Item -ItemType Directory -Force $z | Out-Null; Copy-Item "$q\*.uasset" $z -Force; "kopiert nach $z" }
