$P="C:\Users\luca\Documents\Sensing Space\Claude Code\output\hannover\unreal\KroepckeUE"
$l = @(Get-ChildItem "$P\Saved\_locks" -ErrorAction SilentlyContinue | Where-Object { $_.Name -ne "leistung.lock" })
$u = @(Get-CimInstance Win32_Process -Filter "Name='UnrealEditor.exe'")
$o = Get-CimInstance Win32_OperatingSystem
$f = [math]::Round($o.FreeVirtualMemory/1MB,1)
"locks=" + ($l.Name -join ",") + " ue=" + $u.Count + " commitfrei=" + $f
if ($l.Count -eq 0 -and $u.Count -eq 0 -and $f -ge 25) { "FREI" }
