# Aufnahme des Unreal-Editor-Fensters (auch verdeckt) per PrintWindow -> PNG; Ausschnitt = Viewport
import ctypes, ctypes.wintypes as W, sys, subprocess
from PIL import Image
try:
    ctypes.windll.shcore.SetProcessDpiAwareness(2)
except Exception:
    pass
u = ctypes.windll.user32; g = ctypes.windll.gdi32
ziel = sys.argv[1]
pid = int(subprocess.check_output(["powershell", "-NoProfile", "-Command", "(Get-Process UnrealEditor | Where-Object { $_.MainWindowHandle -ne 0 } | Select-Object -First 1).Id"]).strip())
hw = []
CB = ctypes.WINFUNCTYPE(ctypes.c_bool, W.HWND, W.LPARAM)
def cb(h, l):
    p = W.DWORD(); u.GetWindowThreadProcessId(h, ctypes.byref(p))
    if p.value == pid and u.IsWindowVisible(h):
        n = ctypes.create_unicode_buffer(256); u.GetWindowTextW(h, n, 256)
        if "Unreal Editor" in n.value: hw.append(h)
    return True
u.EnumWindows(CB(cb), 0)
h = hw[0]; r = W.RECT(); u.GetWindowRect(h, ctypes.byref(r)); bw, bh = r.right - r.left, r.bottom - r.top
hdc = u.GetWindowDC(h); mdc = g.CreateCompatibleDC(hdc); bmp = g.CreateCompatibleBitmap(hdc, bw, bh); g.SelectObject(mdc, bmp)
u.PrintWindow(h, mdc, 2)
class BIH(ctypes.Structure):
    _fields_ = [("biSize", W.DWORD), ("biWidth", W.LONG), ("biHeight", W.LONG), ("biPlanes", W.WORD), ("biBitCount", W.WORD),
                ("biCompression", W.DWORD), ("biSizeImage", W.DWORD), ("biXPelsPerMeter", W.LONG), ("biYPelsPerMeter", W.LONG),
                ("biClrUsed", W.DWORD), ("biClrImportant", W.DWORD)]
bi = BIH(); bi.biSize = ctypes.sizeof(BIH); bi.biWidth = bw; bi.biHeight = -bh; bi.biPlanes = 1; bi.biBitCount = 32
buf = ctypes.create_string_buffer(bw * bh * 4)
g.GetDIBits(mdc, bmp, 0, bh, buf, ctypes.byref(bi), 0)
im = Image.frombuffer("RGBA", (bw, bh), buf, "raw", "BGRA", 0, 1).convert("RGB")
voll = len(sys.argv) > 2 and sys.argv[2] == "voll"
if voll: im.save(ziel)
else: im.crop((0, int(bh * 0.184), int(bw * 0.789), int(bh * 0.944))).save(ziel)
g.DeleteObject(bmp); g.DeleteDC(mdc); u.ReleaseDC(h, hdc)
print("gespeichert", ziel, bw, bh)
