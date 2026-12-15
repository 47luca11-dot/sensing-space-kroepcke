param([string]$z='')
$c=Get-CimInstance Win32_Process -Filter "Name='UnrealEditor.exe'"|?{$_.CommandLine -match 'KroepckeUE'}|select -First 1
$o=Get-CimInstance Win32_OperatingSystem; $f=$o.FreePhysicalMemory/1MB
if(!$c){if($z){'0'}else{"kein Editor, RAM frei {0:N1}" -f $f};exit}
$p=Get-Process -Id $c.ProcessId
if($z){[int][math]::Floor($p.PrivateMemorySize64/1GB)}else{"privat {0:N1} GB, WS {1:N1}, RAM frei {2:N1}, CPU {3:N0}s" -f ($p.PrivateMemorySize64/1GB),($p.WorkingSet64/1GB),$f,$p.CPU}
