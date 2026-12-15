# bau.ps1 [tv|ui|kapsel|""]: Mini-Editor starten (nur mit > 6 GB freiem RAM), Prolog-Assets bauen, höchstens 6 min; beendet nur den eigenen Prozess
param([string]$Nur="")
$r="C:\Users\luca\Documents\Sensing Space\Claude Code\output\hannover\unreal\Prolog_Bau"
New-Item -ItemType Directory -Force "$r\Saved" | Out-Null
if($Nur -eq "pool"){ Set-Content -Path "$r\Saved\prolog_skript.txt" -Value "ue_prolog_pool.py" -NoNewline -Encoding ascii } elseif($Nur){ Set-Content -Path "$r\Saved\prolog_nur.txt" -Value $Nur -NoNewline -Encoding ascii }
$f=(Get-CimInstance Win32_OperatingSystem).FreePhysicalMemory/1MB
if($f -lt 6){ "NICHT gestartet: nur {0:N1} GB frei" -f $f; exit 3 }
$env:UE_PYTHONPATH="$r\Scripts"
$p=Start-Process -FilePath "C:\Program Files\Epic Games\UE_5.8\Engine\Binaries\Win64\UnrealEditor.exe" -ArgumentList "`"$r\Prolog_Bau.uproject`" -ExecCmds=`"py prolog_bau.py`" -unattended -nosplash -NoSound -log=Prolog_Bau.log" -PassThru
"PID $($p.Id)"
if(-not $p.WaitForExit(360000)){ "ABBRUCH nach 6 min"; $p.Kill() }
Get-Content "$r\Saved\prolog_bau_log.txt" -Encoding utf8 -ErrorAction SilentlyContinue
