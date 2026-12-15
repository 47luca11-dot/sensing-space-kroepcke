# HUD: Kompass, Ortsname, Modus/Ausdauer, Toasts, Fadenkreuz, Prompt, Hilfe (H), Pause (Tab). Widget WBP_SpielHUD.
import unreal, math, time, json, os
K = None
H = {}
WEB = r"C:\Users\luca\Documents\Sensing Space\Claude Code\output\hannover\web\assets\city"
HILFE = """STEUERUNG
W A S D      gehen
SHIFT        rennen (am Seil: einholen)
C            schleichen · beim Rennen: rutschen
LEERTASTE    springen · Seil lösen
MAUS         umsehen (hoch = hoch)
G / RMT      Grappler zielen · R / LMT feuern
KLICK        Geländer runterrutschen (wenn angezeigt)
F            Scan
N            Scan-Brille
M            Karte · Mausrad Zoom
1 - 5        Figur wechseln
V            Figur: Scan-Splats / Mesh
H            Hilfe · TAB Pause
RÜCKTASTE    (in der Pause) Startbildschirm"""
RICHT = {0: "N", 45: "NO", 90: "O", 135: "SO", 180: "S", 225: "SW", 270: "W", 315: "NW"}


def vorrat(V):
    V["hud_cls"] = unreal.EditorAssetLibrary.load_blueprint_class("/Game/Spiel/UI/WBP_SpielHUD")
    V["hud_bp"] = unreal.load_class(None, "/Game/Spiel/UI/BP_SpielHUD.BP_SpielHUD_C")
    try:
        man = json.load(open(os.path.join(WEB, "manifest.json"), encoding="utf-8"))
        V["orte"] = [(l["name"], l["p"][0] * 100, l["p"][1] * 100, l.get("r", 70) * 100) for l in man.get("labels", [])]
    except Exception as e:
        V["orte"] = []; unreal.log("[spiel] Orte: " + str(e))


def w(name):
    return H["w"].get_editor_property(name)


def setz(name, text):
    if H["cache"].get(name) != text:
        w(name).set_text(unreal.Text(text)); H["cache"][name] = text


def sicht(name, an):
    if H["vis"].get(name) != an:
        w(name).set_visibility(unreal.SlateVisibility.HIT_TEST_INVISIBLE if an else unreal.SlateVisibility.COLLAPSED); H["vis"][name] = an


def start(S):
    H.clear(); H.update(cache={}, vis={}, hilfe_bis=time.time() + 16, pause=False)
    S["hud"] = H


def finden(S):
    alle = [o for o in unreal.ObjectIterator(unreal.UserWidget)
            if o.get_class().get_name() == "WBP_SpielHUD_C" and o.get_world() == S["welt"] and o.is_in_viewport()]
    if not alle: return
    wd = alle[0]
    for o in alle[1:]:
        o.remove_from_parent()
    H["w"] = wd
    setz("Hilfe", HILFE)
    for n in ("Pause", "KarteVoll", "KartePfeil", "KarteKopf", "KarteFuss", "Ziel", "ZielText", "Prompt"): sicht(n, False)
    if not S.get("menue"): sicht("StartMenue", False)
    for m in K.MODULE:
        if hasattr(m, "ui_start"): m.ui_start(S)


def kompass(yaw):
    b = (yaw + 90.0) % 360.0
    teile = []
    for i in range(-15, 16):
        a = (round(b / 5.0) * 5 + i * 5) % 360
        if a in RICHT: teile.append(RICHT[a].center(3))
        elif a % 15 == 0: teile.append(" | ")
        else: teile.append(" · ")
    return "".join(teile)


def tick(S, dt):
    jetzt = time.time()
    if "w" not in H:
        finden(S)
        if "w" not in H:
            hd = S["pc"].get_hud()
            if (hd is None or hd.get_class().get_name() != "BP_SpielHUD_C") and jetzt - H.get("hud_versuch", 0) > 1.0:
                H["hud_versuch"] = jetzt; S["pc"].client_set_hud(K.V["hud_bp"])
            return
    setz("Kompass", kompass(S["yaw"]))
    p = S["pawn"].get_actor_location()
    ort = ""; best = 1e18
    for n, x, y, r in K.V.get("orte", []):
        d = (p.x - x) ** 2 + (p.y - y) ** 2
        if d < r * r and d < best: best = d; ort = n
    setz("Ort", ort.upper())
    setz("Modus", S.get("modus", ""))
    a = S.get("ausdauer", 1.0); n = int(round(a * 20))
    setz("Ausdauer", "AUSDAUER " + "█" * n + "░" * (20 - n))
    S["toasts"] = [t for t in S["toasts"] if t[1] > jetzt]
    setz("Toast", S["toasts"][-1][0] if S["toasts"] else "")
    pr = S.get("prompt")
    sicht("Prompt", bool(pr)); setz("Prompt", pr or "")
    S["prompt"] = None
    if K.gedrueckt("H"): H["hilfe_bis"] = 0 if H["hilfe_bis"] > jetzt else jetzt + 1e9
    sicht("Hilfe", H["hilfe_bis"] > jetzt)
    if K.gedrueckt("Tab"):
        H["pause"] = not H["pause"]
        unreal.GameplayStatics.set_global_time_dilation(S["welt"], 0.0001 if H["pause"] else 1.0)
        setz("Pause", "PAUSE\n\n" + HILFE + "\n\nTAB WEITER")
    sicht("Pause", H["pause"])
    sicht("Fadenkreuz", not H["pause"])
