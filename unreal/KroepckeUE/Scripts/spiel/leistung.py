# Spielwerte fuer die Bildrate, nur waehrend Play (Editor-Aufnahmen behalten ihre Werte). Gemessen 3.12. mit _mess.sh (Saved/_fps_mess.txt):
# Kern 6,4 fps mit Hardware-Strahlenverfolgung (Grafikspeicher 8 GB voll, Auslagern), 30 fps ohne, bei voller Aufloesung.
import unreal
K = None
WERTE = {"r.Lumen.HardwareRayTracing": 0, "r.Streaming.PoolSize": 2000, "r.ScreenPercentage": 80}
EIGEN = " -game" in (" " + unreal.SystemLibrary.get_command_line())     # Start ohne Editor: Vollbild 2560x1600, deshalb kleinere Grundaufloesung
RES = 60 if EIGEN else 80
WERTE["r.ScreenPercentage"] = RES
ALT = {}


def _setze(welt, n, v): unreal.SystemLibrary.execute_console_command(welt, "%s %g" % (n, v))


def start(S):
    if not ALT:
        for n in WERTE: ALT[n] = unreal.SystemLibrary.get_console_variable_float_value(n)
    for n, v in WERTE.items(): _setze(S["welt"], n, v)
    K.log("Leistung gesetzt", WERTE, "vorher", ALT)


def tick(S, dt):
    """hud.py setzt beim Spielstart die Menue-Aufloesung (Grundwert 100): einmal auf 80 stellen, danach gilt der Regler."""
    if S.get("lst_res"): return
    H = S.get("hud") or {}; o = H.get("optw") or {}
    if H.get("phase") != "spiel" or "opt-res" not in o: return
    S["lst_res"] = True
    if o["opt-res"] >= 100: o["opt-res"] = RES; _setze(S["welt"], "r.ScreenPercentage", RES)


def sitzung_ende():
    for n, v in ALT.items(): _setze(None, n, v)
    if ALT: K.log("Leistung zurueckgesetzt", ALT)
    ALT.clear()
