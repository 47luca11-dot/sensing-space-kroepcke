# klick.py x y : Linksklick per PostMessage ins Editor-Hauptfenster (Fensterkoordinaten, physische Pixel), ohne den Mauszeiger zu bewegen
import ctypes, ctypes.wintypes as W, sys, subprocess
try: ctypes.windll.shcore.SetProcessDpiAwareness(2)
except Exception: pass
u = ctypes.windll.user32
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
h = hw[0]; x, y = int(sys.argv[1]), int(sys.argv[2])
lp = (y << 16) | (x & 0xFFFF)
u.PostMessageW(h, 0x0200, 0, lp); u.PostMessageW(h, 0x0201, 1, lp); u.PostMessageW(h, 0x0202, 0, lp)
print("klick", x, y)
