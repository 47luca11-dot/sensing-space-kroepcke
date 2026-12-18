# Eigenes Testspielfenster (PID aus prolog_test.lock) aufnehmen / anklicken. fenster.py bild <datei> | klick <x> <y> (Pixel im Bild 1920x1080) | zeig <x> <y> | serie <ordner> <s Abstand> <s max>
import sys, re, time, os, ctypes, struct
from ctypes import wintypes
from PIL import Image
u = ctypes.windll.user32; [setattr(getattr(ctypes.windll.gdi32, n), 'restype', ctypes.c_void_p) for n in ('CreateCompatibleDC', 'CreateCompatibleBitmap', 'SelectObject')]; ctypes.windll.user32.GetDC.restype = ctypes.c_void_p; ctypes.windll.shcore.SetProcessDpiAwareness(2)
LK = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../../Saved/_locks/prolog_test.lock")
PID = int(re.search(r"PID (\d+)", open(LK, encoding="utf-8-sig").read()).group(1))
def fenster():
    T = []
    @ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    def cb(h, l):
        p = wintypes.DWORD(); u.GetWindowThreadProcessId(h, ctypes.byref(p)); r = wintypes.RECT(); u.GetClientRect(h, ctypes.byref(r))
        if p.value == PID and u.IsWindowVisible(h) and r.right > 600: T.append(h)
        return True
    u.EnumWindows(cb, 0); return T[0] if T else None
def lage(h):
    r = wintypes.RECT(); u.GetClientRect(h, ctypes.byref(r)); p = wintypes.POINT(0, 0); u.ClientToScreen(h, ctypes.byref(p)); return p.x, p.y, r.right, r.bottom
def bild(datei, b=1280):
    # Bildschirm mit 200 % Skalierung: Fenster melden doppelte Größe, der Inhalt liegt links oben -> schwarzen Rand abschneiden
    """nur der Inhalt des Spielfensters (PrintWindow), auch wenn andere Fenster davor liegen - nimmt nie den übrigen Bildschirm auf"""
    h = fenster(); g = ctypes.windll.gdi32
    if not h or u.IsIconic(h): return False
    _, _, w, hh = lage(h); dc = ctypes.c_void_p(u.GetDC(h)); m = g.CreateCompatibleDC(dc); bm = g.CreateCompatibleBitmap(dc, w, hh); m, bm = ctypes.c_void_p(m), ctypes.c_void_p(bm); g.SelectObject(m, bm); u.PrintWindow(h, m, 3)
    k = struct.pack("<IiiHHIIiiII", 40, w, -hh, 1, 32, 0, 0, 0, 0, 0, 0); p = ctypes.create_string_buffer(w * hh * 4); g.GetDIBits(m, bm, 0, hh, p, k, 0)
    g.DeleteObject(bm); g.DeleteDC(m); u.ReleaseDC(h, dc)
    im = Image.frombuffer("RGB", (w, hh), p, "raw", "BGRX", 0, 1); x = im.crop((w // 2, hh // 2, w, hh)).getextrema(); im = im.crop((0, 0, w // 2, hh // 2)) if max(e[1] for e in x) < 2 else im; im.resize((b, int(b * hh / w))).save(datei, quality=85); return True
a = sys.argv
if a[1] == "bild": print(bild(a[2], int(a[3]) if len(a) > 3 else 1600), lage(fenster()), "vorn", u.GetForegroundWindow() == fenster())
elif a[1] in ("klick", "zeig"):
    h = fenster(); x, y, w, hh = lage(h); X = int(x + float(a[2]) * w / 1920); Y = int(y + float(a[3]) * hh / 1080); u.SetCursorPos(X, Y); time.sleep(.4)
    if a[1] == "klick":
        assert u.GetForegroundWindow() == h, "Fenster nicht vorn"
        u.mouse_event(2, 0, 0, 0, 0); time.sleep(.08); u.mouse_event(4, 0, 0, 0, 0)
    print(X, Y, w, hh)
elif a[1] == "serie":
    os.makedirs(a[2], exist_ok=True); t0 = time.time()
    while time.time() - t0 < float(a[4]):
        t = time.time(); e = time.localtime(t)
        try:
            if not bild(os.path.join(a[2], time.strftime("%H%M%S", e) + ".jpg"), 960) and not fenster(): break
        except Exception as x: print(x)
        time.sleep(max(.05, float(a[3]) - time.time() + t))
