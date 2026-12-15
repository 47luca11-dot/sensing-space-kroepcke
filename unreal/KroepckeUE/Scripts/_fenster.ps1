# Fenstertitel des Haupteditors + CPU
Add-Type @"
using System;using System.Text;using System.Collections.Generic;using System.Runtime.InteropServices;
public class W{public delegate bool D(IntPtr h,IntPtr l);[DllImport("user32.dll")]public static extern bool EnumWindows(D d,IntPtr l);
[DllImport("user32.dll")]public static extern uint GetWindowThreadProcessId(IntPtr h,out uint p);[DllImport("user32.dll",CharSet=CharSet.Unicode)]public static extern int GetWindowText(IntPtr h,StringBuilder s,int n);
[DllImport("user32.dll")]public static extern bool IsWindowVisible(IntPtr h);
public static List<string> L(uint pid){var r=new List<string>();EnumWindows((h,l)=>{uint p;GetWindowThreadProcessId(h,out p);if(p==pid&&IsWindowVisible(h)){var s=new StringBuilder(300);GetWindowText(h,s,300);r.Add(s.ToString());}return true;},IntPtr.Zero);return r;}}
"@
$p=Get-CimInstance Win32_Process -Filter "Name='UnrealEditor.exe'"|?{$_.CommandLine -match 'KroepckeUE'}|select -First 1
if(!$p){'kein Editor';exit}
$q=Get-Process -Id $p.ProcessId
"PID {0} CPU {1:N0} privat {2:N1} WS {3:N1} reagiert {4}" -f $q.Id,$q.CPU,($q.PrivateMemorySize64/1GB),($q.WorkingSet64/1GB),$q.Responding
[W]::L([uint32]$q.Id)|?{$_}
