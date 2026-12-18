Add-Type @"
using System; using System.Runtime.InteropServices;
public class L { [StructLayout(LayoutKind.Sequential)] public struct I { public uint s; public uint t; } [DllImport("user32.dll")] public static extern bool GetLastInputInfo(ref I i); [DllImport("user32.dll")] public static extern IntPtr GetForegroundWindow(); [DllImport("user32.dll")] public static extern uint GetWindowThreadProcessId(IntPtr h, out uint p); }
"@
$i = New-Object L+I; $i.s = 8; [void][L]::GetLastInputInfo([ref]$i); $p = 0; [void][L]::GetWindowThreadProcessId([L]::GetForegroundWindow(), [ref]$p); "Eingabe vor $(([Environment]::TickCount - $i.t)/1000) s, vorn $((Get-Process -Id $p).Name) $p"
