param([string]$ziel)
Add-Type -TypeDefinition @'
using System; using System.Runtime.InteropServices; using System.Drawing;
public class FensterX {
  [DllImport("user32.dll")] public static extern bool PrintWindow(IntPtr h, IntPtr hdc, uint f);
  [DllImport("user32.dll")] public static extern bool GetWindowRect(IntPtr h, out RECT r);
  public struct RECT { public int L, T, R, B; }
  public static Bitmap Bild(IntPtr h) { RECT r; GetWindowRect(h, out r); var b = new Bitmap(r.R - r.L, r.B - r.T); using (var g = Graphics.FromImage(b)) { var dc = g.GetHdc(); PrintWindow(h, dc, 2); g.ReleaseHdc(dc); } return b; }
}
'@ -ReferencedAssemblies System.Drawing
$p = Get-Process UnrealEditor | Where-Object { $_.MainWindowHandle -ne 0 } | Select-Object -First 1
$b = [FensterX]::Bild($p.MainWindowHandle)
$crop = $b.Clone((New-Object System.Drawing.Rectangle 20, 282, ($b.Width - 22), ($b.Height - 284)), $b.PixelFormat)
$crop.Save($ziel); "gespeichert $ziel $($crop.Width)x$($crop.Height)"
