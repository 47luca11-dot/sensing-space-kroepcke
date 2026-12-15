# gs2_lauf2.ps1 <skript.py>: GS_Test starten nach den Bedingungen des Koordinators (3.12. 06:21).
# Vor dem Start: 60 s Importpause im großen Editor, > 8 GB RAM, > 25 GB Commit. Im Lauf: höchstens 20 min, Editor < 16 GB, Commit > 15 GB,
# sonst wird NUR der hier selbst gestartete GS_Test-Prozess beendet (Prozessobjekt $p, keine Suche nach Namen).
param([string]$Skript="bahn_mini.py", [double]$MinCommit=15, [int]$MaxSek=1200)
$g="C:\Users\luca\Documents\Sensing Space\Claude Code\output\hannover\unreal"; $r="$g\GS_Test"; $L="$g\KroepckeUE\Saved\Logs\KroepckeUE.log"
$m='LogStaticMesh|LogMeshUtilities|LogInterchange|LogNaniteBuilder|LogTexture|ActorFactory'
function Get-Frei { $o=Get-CimInstance Win32_OperatingSystem; ,@(($o.FreePhysicalMemory/1MB),($o.FreeVirtualMemory/1MB)) }
function Measure-Import { @(Select-String -Path $L -Pattern $m).Count }
$n0=Measure-Import; $ruhe=0; $start=$false
for($i=0;$i -lt 720;$i++){
  Start-Sleep 10; $n=Measure-Import; if($n -eq $n0){$ruhe++}else{$ruhe=0}; $n0=$n
  if($ruhe -ge 6){ $f=Get-Frei; if($f[0] -gt 8 -and $f[1] -gt 25){$start=$true; break} }
}
$f=Get-Frei
if(-not $start){ "NICHT gestartet: Ruhe $ruhe, RAM {0:N1}, Commit {1:N1}" -f $f[0],$f[1]; exit 3 }
"Start {0}: RAM {1:N1}, Commit {2:N1}" -f (Get-Date -Format HH:mm:ss),$f[0],$f[1]
$env:UE_PYTHONPATH="$r\Scripts"
$p=Start-Process -FilePath "C:\Program Files\Epic Games\UE_5.8\Engine\Binaries\Win64\UnrealEditor.exe" -ArgumentList "`"$r\GS_Test.uproject`" -ExecCmds=`"py $Skript`" -unattended -nosplash -NoSound -log=GS_Test.log -ini:Engine:[/Script/Engine.RendererSettings]:r.GenerateMeshDistanceFields=False" -PassThru
"PID $($p.Id)"; $t0=Get-Date; $spitze=0; $minc=999
while(-not $p.WaitForExit(3000)){
  $p.Refresh(); $gb=$p.PrivateMemorySize64/1GB; $f=Get-Frei; if($gb -gt $spitze){$spitze=$gb}; if($f[1] -lt $minc){$minc=$f[1]}
  $s=((Get-Date)-$t0).TotalSeconds
  if($s -gt $MaxSek -or $gb -gt 16 -or $f[1] -lt $MinCommit){ "ABBRUCH eigener GS_Test-Editor: {0:N0} s, {1:N1} GB, Commit {2:N1}" -f $s,$gb,$f[1]; $p.Kill(); $p.WaitForExit(20000) | Out-Null; break }
}
"Ende {0}, Spitze {1:N1} GB, kleinster Commit {2:N1}" -f (Get-Date -Format HH:mm:ss),$spitze,$minc
Get-Content "$r\Saved\bahn_log.txt" -Encoding utf8
