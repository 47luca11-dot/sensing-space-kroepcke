# Startbildschirm (wie startbildschirm/main.js im Browser): fünf Figuren in einer Reihe am Kröpcke, Kamera schwenkt zur gewählten,
# Panel mit Rolle/Name/Werten/Text, Roster-Karten mit Porträts, BEREIT -> Abblenden -> Spiel mit der gewählten Figur.
# Steuerung: Pfeile/A/D wechseln, Enter/Leertaste BEREIT, Maus: Karten/Pfeile/Figuren klicken, Figur ziehen = drehen.
# PROLOG (Luca 16.12.): eigener Knopf neben BEREIT, Taste P; beginnt immer am Anfang der Geschichte in der Kapsel. BEREIT/SPIELEN = freies Spiel in der Stadt.
# Zurück zum Startbildschirm: im Pausenmenü (Tab) die Rücktaste.
import unreal, math, time, random, os
K = None
ST = {}
STAT_NAMEN = ("Ausdauer", "Gesundheit", "Geschwindigkeit", "Wille")
# Reihenfolge = Reihe von links nach rechts (bau_start_szene.REIHE); Texte aus startbildschirm/main.js
FIGUREN = [
    dict(n="Luca1", name="LUCA 1", rolle="SPÄHER", werte=(7, 6, 7, 8),
         bio="Lange Locken, braune Lederjacke, Blick nach vorn. Geht leise und merkt sich jeden Weg."),
    dict(n="Luca2", name="LUCA 2", rolle="FUNKER", werte=(6, 7, 7, 7),
         bio="Schwarzes Shirt, Kabel im Ohr. Hört mehr, als er sagt."),
    dict(n="Mo", name="MO", rolle="TRÄGER", werte=(9, 8, 6, 7),
         bio="Schwarze Kapuzenjacke, weite helle Hose. Trägt, was andere stehen lassen."),
    dict(n="Carlos", name="CARLOS", rolle="PLÜNDERER", werte=(6, 7, 5, 9),
         bio="Langer Mantel, grauer Schal, Handschuhe. Kennt jeden Keller zwischen Bothfeld und Vahrenheide und bleibt ruhig, wenn alles brennt."),
    # Andis am 3.12. auf Wunsch aus der Auswahl genommen (Assets und StartFigur4 bleiben, hier verborgen)
]
N = len(FIGUREN)
SPIEL_WIDGETS = ("Kompass", "Ort", "Modus", "Ausdauer", "Minikarte", "MiniN", "MiniHinweis", "MiniPfeil", "Fadenkreuz", "Toast", "Hilfe")
PANEL = ("StRolle", "StRolleLinie", "StName", "StIndex", "StBio") + tuple("StStatName%d" % i for i in range(4)) + tuple("StSeg%d_%d" % (i, k) for i in range(4) for k in range(10))
# im Menü zusätzlich ausblenden (das HUD-Modul setzt sie im Spiel selbst)
SPIEL_NEBEN = ("KarteVoll", "KartePfeil", "KarteKopf", "KarteFuss", "Ziel", "ZielText", "Prompt", "Pause")
SEITLICH = 62.0        # Kamera so weit nach rechts versetzt, dass die gewählte Figur links der Bildmitte steht (Panel rechts)
BONE = (0.83, 0.80, 0.75); CREAM = (0.89, 0.82, 0.39); TEAL = (0.11, 0.65, 0.55); INK = (0.005, 0.01, 0.017)


def vorrat(V):
    eal = unreal.EditorAssetLibrary
    V["portraits"] = [unreal.load_asset("/Game/Spiel/UI/RT_Portrait%d" % i) for i in range(N)]


def damp(a, b, k, dt):
    return a + (b - a) * (1 - math.exp(-k * dt))


# ---------- UI (Sprites aus dem Browser, Widgets in hud.py gebaut) ----------
def HM():
    return next((m for m in K.MODULE if m.__name__.endswith(".hud")), None)


NAV = ("spind", "auftraege", "optionen")
OBEN = ("S_topbar", "S_play", "S_play_h", "S_gear", "S_gear_h") + tuple("S_nav_" + n for n in NAV) + tuple("S_nav_%s_h" % n for n in NAV)
UNTEN = ("S_rosterline", "S_hint") + tuple("S_kbg_%d" % k for k in range(N)) + tuple("S_kpor_%d" % k for k in range(N)) + tuple("S_card_%d_%s" % (k, z) for k in range(N) for z in "nha")


def rahmen():
    """Browser-Rahmen 1588x991, cover-skaliert (wie layout() in startbildschirm/main.js)"""
    h = HM().H; vw, vh = h["vw"], h["vh"]
    s = max(vw / 1588.0, vh / 991.0)
    return s, (vw - 1588 * s) / 2, (vh - 991 * s) / 2, max(0.0, (991 - vh / s) / 2)


def f_maus(m):
    if not m: return None
    s, ox, oy, _ = rahmen()
    return ((m[0] - ox) / s, (m[1] - oy) / s)


def im_el(fm, key, dy=0.0, rand=0.0):
    if not fm: return False
    x, y, w_, h_ = HM().SP[key]["el"]
    y += dy
    return x - rand <= fm[0] <= x + w_ + rand and y - rand <= fm[1] <= y + h_ + rand


def im_box(fm, box, dy=0.0):
    return bool(fm) and box[0] <= fm[0] <= box[0] + box[2] and box[1] + dy <= fm[1] <= box[1] + box[3] + dy


def lage(oyc):
    """oben/unten um den abgeschnittenen Rand verschieben (--oy im Browser)"""
    hm = HM()
    if ST.get("oyc") == round(oyc, 2): return
    ST["oyc"] = round(oyc, 2)
    for n in OBEN + UNTEN:
        key = ST["key"].get(n)
        dy = oyc if n in OBEN else -oyc
        if key: hm.sprite(n, key, anker=(0, 0), dy=dy)
        else:
            k = int(n.split("_")[-1]); x, y, w_, h_ = hm.INFO["start"]["cards"][k]
            if n.startswith("S_kbg"): hm.setz(n, x, y + dy, w_, h_, (0, 0))
            else: hm.setz(n, x + 1, y + 1 + dy, w_ - 2, h_ - 2, (0, 0))


STORY = dict(x=1196, y=583.5, w=314, h=54, anchor=[0, 0], vw=1588, vh=991)      # PROLOG + ANPASSEN in einem Bild (Scripts/play/ui_prologknopf.py)
STORY_EL = {"prolog": [1196, 583.88, 144, 54], "custom": [1352, 583.88, 158, 54]}


def story_bilder():
    """Bilder zur Laufzeit laden (kein Editor-Import). Schlägt das fehl, bleibt das alte ANPASSEN stehen und P startet den Prolog"""
    hm = HM(); T = K.V["ui_tex"]
    if "story_ok" not in ST:
        ok = True
        for n in ("st_story", "st_story_h", "st_story_c"):
            if T.get(n) is None or not unreal.SystemLibrary.is_valid(T[n]):
                try: T[n] = unreal.RenderingLibrary.import_file_as_texture2d(K.S["welt"], os.path.join(K.PROJ, "Import", "ui", "sprites", n + ".png"))
                except Exception as e: T[n] = None; K.log("Prologknopf", n, e)
            ok = ok and T.get(n) is not None; hm.SP[n] = dict(STORY)
        ST["story_ok"] = ok
        if ok: hm.SP["st_prolog"] = dict(STORY, el=STORY_EL["prolog"]); hm.SP["st_anpassen"] = dict(STORY, el=STORY_EL["custom"])
    return ST["story_ok"]


def panel_setzen():
    """renderPanel(): Rolle, Name, Index, Werte, Text, aktive Karte"""
    i = ST["wahl"]; hm = HM()
    for n in ("role", "name", "index", "stats", "bio"):
        ST["key"]["S_" + n] = "st_%s_%d" % (n, i)
        hm.sprite("S_" + n, "st_%s_%d" % (n, i), anker=(0, 0))
    # Knöpfe folgen der Textlänge (Fluss im Browser: 22,94 px je Zeile; Sprites mit Figur 0 aufgenommen)
    dy = hm.SP["st_bio_%d" % i]["el"][3] - hm.SP["st_bio_0"]["el"][3]; ST["btn_dy"] = dy
    for n in ("ready", "ready_h"): hm.sprite("S_" + n, "st_" + n, anker=(0, 0), dy=dy)
    st_ = story_bilder()
    for n, k in (("custom", "story"), ("custom_h", "story_h")): hm.sprite("S_" + n, "st_" + (k if st_ else n), anker=(0, 0), dy=dy)
    pb = hm.SP["st_panelbg"]; hm.setz("S_panelbg", pb["x"], pb["y"], pb["w"], pb["h"] + dy, (0, 0))
    ST["aktiv"] = i


def toast(t, dauer=1.1):
    key = HM().INFO["start"]["toasts"].get(t)
    if key: ST["toast_key"] = key
    ST["toast_bis"] = time.time() + dauer


def ui_menue(an):
    hm = HM()
    hm.sicht("StartUI", an)
    if an:
        hm.ausblenden_spiel()
        ST["key"] = {n: "st_" + n[2:] for n in OBEN + UNTEN if not n.startswith(("S_kbg", "S_kpor"))}
        ST["oyc"] = None
        panel_setzen()


def start_ui(S, dt, m):
    hm = HM(); h = hm.H
    s, ox, oy, oyc = rahmen(); lage(oyc)
    fm = f_maus(m)
    menue = ST["phase"] == "menue"
    def tw(k, an, d): return hm.tween("st_" + k, 1.0 if an else 0.0, d, dt)
    for n in ("S_grade", "S_panelbg", "S_topbar", "S_rule", "S_rosterline", "S_hint"):
        hm.deck(n, 1)
    ST["hover"] = None
    for n in NAV:
        hv = menue and im_el(fm, "st_nav_" + n, oyc)
        if hv: ST["hover"] = "nav_" + n
        x = tw("nav_" + n, hv, 0.2); hm.deck("S_nav_" + n, 1 - x); hm.deck("S_nav_%s_h" % n, x)
    hv = menue and im_el(fm, "st_play", oyc)
    if hv: ST["hover"] = "play"
    x = tw("play", hv, 0.2); hm.deck("S_play", 1 - x); hm.deck("S_play_h", x)
    gx, gy, gw, gh = hm.SP["st_gear"]["el"]
    hv = menue and bool(fm) and abs(fm[0] - (gx + gw / 2)) <= 29 and abs(fm[1] - (gy + gh / 2 + oyc)) <= 29
    if hv: ST["hover"] = "gear"
    x = tw("gear", hv, 0.2); r = 60 * hm.ease(tw("gear_r", hv, 0.4))
    for n in ("S_gear", "S_gear_h"):
        wd = hm.w(n); wd.set_render_transform_pivot(unreal.Vector2D(0.5, 0.5)); wd.set_render_transform_angle(r)
    hm.deck("S_gear", 1 - x); hm.deck("S_gear_h", x)
    lmb = K.unten("LeftMouseButton")
    for a in ("prev", "next"):
        hv = menue and im_el(fm, "st_" + a)
        if hv: ST["hover"] = a
        sc = 1 + 0.08 * hm.ease(tw(a + "_s", hv, 0.2))
        if hv and lmb: sc = 0.95
        for n in ("S_" + a, "S_%s_h" % a):
            wd = hm.w(n); wd.set_render_transform_pivot(unreal.Vector2D(0.5, 0.5)); wd.set_render_scale(unreal.Vector2D(sc, sc))
        hm.deck("S_" + a, 0 if hv else 1); hm.deck("S_%s_h" % a, 1 if hv else 0)
    st_ = ST.get("story_ok")
    for n in ("ready", "custom"):
        if n == "custom" and st_:                                  # zwei Knöpfe in einem Bild: das Überblend-Bild zeigt den, der unter der Maus liegt
            p_, c_ = (menue and im_el(fm, k, ST.get("btn_dy", 0.0)) for k in ("st_prolog", "st_anpassen")); hv = p_ or c_
            if hv: ST["hover"] = "prolog" if p_ else "custom"; hm.sprite("S_custom_h", "st_story_h" if p_ else "st_story_c", anker=(0, 0), dy=ST.get("btn_dy", 0.0))
        else:
            hv = menue and im_el(fm, "st_" + n, ST.get("btn_dy", 0.0))
            if hv: ST["hover"] = n
        x = tw(n, hv, 0.2); hm.deck("S_" + n, 1 - x); hm.deck("S_%s_h" % n, x)
    # Panelwechsel (#panel.swap): 0,28 s ausblenden + 18 px nach rechts, nach 0,23 s Inhalt tauschen, wieder einblenden
    ST["swap"] += dt
    t = ST["swap"]
    if t >= 0.23 and not ST["swap_gesetzt"]:
        panel_setzen(); ST["swap_gesetzt"] = True
    if t < 0.23: a_ = 1 - hm.ease(t / 0.28)
    else:
        v0 = 1 - hm.ease(0.23 / 0.28); a_ = v0 + (1 - v0) * hm.ease((t - 0.23) / 0.28)
    a_ = max(0.0, min(1.0, a_))
    for n in ("S_role", "S_name", "S_stats", "S_bio"):
        hm.deck(n, a_)
        if ST.get("swap_a") != round(a_, 3): hm.w(n).set_render_translation(unreal.Vector2D(18 * (1 - a_), 0))
    ST["swap_a"] = round(a_, 3)
    hm.deck("S_index", 1)
    # Karten
    karten = hm.INFO["start"]["cards"]
    for k in range(N):
        hv = menue and im_box(fm, karten[k], -oyc)
        if hv: ST["hover"] = "karte%d" % k
        akt = ST["aktiv"] == k
        hm.deck("S_kbg_%d" % k, 1); hm.deck("S_kpor_%d" % k, 1.0 - ST.get("lade_la", 0.0))   # Porträts erst nach dem Laden (wie Browser)
        xa = tw("ka%d" % k, akt, 0.0); xh = tw("kh%d" % k, hv and not akt, 0.2)
        hm.deck("S_card_%d_a" % k, xa); hm.deck("S_card_%d_h" % k, (1 - xa) * xh); hm.deck("S_card_%d_n" % k, (1 - xa) * (1 - xh))
    # Meldung
    an = time.time() < ST["toast_bis"]
    x = tw("toast", an, 0.5)
    if ST.get("toast_key"): hm.sprite("S_toast", ST["toast_key"], anker=(0, 0))
    hm.deck("S_toast", x)
    # Ladeanzeige (#loading): sichtbar, bis Figuren und Porträts bereit sind (~1,6 s), dann 0,6 s ausblenden; Balken 1,1 s ease-in-out
    ST["lade_t"] = ST.get("lade_t", 0.0) + dt
    la = 1.0 if ST["lade_t"] < 1.6 else max(0.0, 1.0 - (ST["lade_t"] - 1.6) / 0.6)
    ST["lade_la"] = la
    if "st_lade" in hm.SP:
        if not ST.get("lade_z"):                          # über den Karten (z-index wie #loading)
            for n in ("S_lade", "S_lade_clip"):
                try: hm.slot(n).set_z_order(60)
                except Exception as e: K.log("lade_z", e)
            ST["lade_z"] = True
        hm.deck("S_lade", la); hm.deck("S_lade_clip", la)
        if la > 0:
            sx, sy, sw, sh = hm.INFO["start"]["lade_spur"]; sg = hm.SP["st_lade_seg"]
            ph = (ST["lade_t"] % 1.1) / 1.1; ph = ph * ph * (3 - 2 * ph)
            links = (-0.4 + 1.4 * ph) * sw
            hm.setz("S_lade_seg", links - 0.3 * sw + (sg["x"] - sx), sg["y"] - sy, sg["w"], sg["h"], (0, 0))
    # Blende (#fade, 1,2 s)
    hm.deck("Blende", 1.0) if ST["blende"] > 0 else hm.deck("Blende", 0)
    hm.w("Blende").set_color_and_opacity(unreal.LinearColor(0, 0, 0, ST["blende"]))


def maus(S):
    try:
        r = S["pc"].get_mouse_position()
        if isinstance(r, tuple):
            r = [x for x in r if not isinstance(x, bool)]
            return (float(r[0]), float(r[1]))
    except Exception:
        pass
    return None


def viewport(S):
    try:
        v = unreal.WidgetLayoutLibrary.get_viewport_size(S["welt"])
        return (v.x, v.y)
    except Exception:
        return (1920.0, 1080.0)


def waehlen(i):
    i %= len(FIGUREN)
    if i == ST["wahl"]: return
    ST["wahl"] = i; ST["swap"] = 0.0; ST["swap_gesetzt"] = False
    HM().ton("klick")



# ---------- Kulisse wie im Browser (bg.jpg, Schnee, Feuer, Explosionen; M_PP_Kulisse + Ebene "StartKulisse") ----------
BOOM_ZONEN = [(230, 450, 345, 555, 3), (665, 712, 345, 520, 1), (925, 1040, 340, 555, 2), (1050, 1250, 430, 540, 2), (90, 205, 450, 540, 1)]


def bild_zu_rahmen(ix, iy):
    C = max(1588 / 1376.0, 991 / 768.0)
    x = ix * C - (1376 * C - 1588) / 2; y = iy * C - (768 * C - 991) / 2
    return (x - 794) * 1.04 + 794, (y - 495.5) * 1.04 + 495.5


def kulisse_an(S, an):
    welt = S["welt"]
    KU = ST.setdefault("kul", {})
    if "ebene" not in KU:
        def tag(t):
            a = unreal.GameplayStatics.get_all_actors_with_tag(welt, t); return a[0] if a else None
        KU.update(ebene=tag("StartKulisse"), feuer=tag("StartLichtFeuer"), boom=tag("StartLichtBoom"),
                  key=tag("StartLichtKey"), fuell=tag("StartLichtFuell"), rim=tag("StartLichtRim"))
        KU["feuer_i"] = KU["feuer"].point_light_component.intensity if KU["feuer"] else 0.0
        KU["boom_i"] = KU["boom"].point_light_component.intensity if KU["boom"] else 0.0
    for n in ("ebene", "feuer", "boom", "key", "fuell", "rim"):
        if KU.get(n): KU[n].set_actor_hidden_in_game(not an)
    if KU.get("ebene"):                                    # Keying-Grün der Ebene soll nicht als Licht auf die Mesh-Figuren fallen (9.12.)
        try: KU["ebene"].static_mesh_component.set_affect_dynamic_indirect_lighting(False)
        except Exception as e: K.log("Ebene GI", e)
    KU.update(t=0.0, naechste=4.0, shake=0.0, flash=0.0, boomv=0.0, slot=0, mx=0.0, my=0.0)
    hm = HM()
    if hm:
        hm.mpc("Kul", 1.0 if an else 0.0)
        for j in range(2): hm.mpc("E%dt" % j, -100.0)
        if an: hm.mpc("Regen", 0.0); hm.mpc("Staub", 0.0)      # Spielwetter nicht im Menü
        elif "sonne" in hm.H: hm.wetter_anwenden(S)


def kulisse_tick(S, dt, m):
    KU = ST.get("kul"); hm = HM()
    if not KU or not hm: return
    KU["t"] += dt; t = KU["t"]
    s, ox, oy, _ = rahmen(); vw, vh = hm.H["vw"], hm.H["vh"]
    hm.mpc("KT", t); hm.mpc("Fx0", ox / vw); hm.mpc("Fy0", oy / vh); hm.mpc("Fsx", vw / s); hm.mpc("Fsy", vh / s)
    if m:                                                   # Maus-Parallaxe (wie mouse.sx/sy, Glättung 3/s)
        mx, my = m[0] / vw * 2 - 1, m[1] / vh * 2 - 1
        k = min(1.0, dt * 3); KU["mx"] += (mx - KU["mx"]) * k; KU["my"] += (my - KU["my"]) * k
    hm.mpc("Mx", KU["mx"]); hm.mpc("My", KU["my"])
    # Explosionen alle 7-13 s (erste nach 4 s), abwechselnd in zwei Plätzen
    KU["naechste"] -= dt
    if KU["naechste"] <= 0:
        tot = sum(z[4] for z in BOOM_ZONEN); r = random.random() * tot
        for z in BOOM_ZONEN:
            r -= z[4]
            if r <= 0: break
        ex, ey = bild_zu_rahmen(*(KU.pop("spot") if KU.get("spot") else (random.uniform(z[0], z[1]), random.uniform(z[2], z[3]))))
        k = random.uniform(1.1, 1.6); j = KU["slot"]; KU["slot"] = 1 - j
        for n, v in (("x", ex), ("y", ey), ("t", t), ("k", k), ("s", random.random() * 97.0), ("L", random.uniform(7, 12))):
            hm.mpc("E%d%s" % (j, n), v)
        KU["shake"] = min(1.4, KU["shake"] + k); KU["flash"] = 1.0; KU["boomv"] = 1.0
        KU["fl"] = (ex, ey, max(math.hypot(ex - cx, ey - cy) for cx in (0, 1588) for cy in (0, 991)))
        KU["sub"] = [t + random.uniform(0.06, 0.3) for _ in range(2 + (random.random() < 0.5))]
        KU["naechste"] = random.uniform(7, 13)
    for ts in list(KU.get("sub", [])):
        if ts <= t: KU["sub"].remove(ts); KU["shake"] = min(1.5, KU["shake"] + 0.25)
    KU["shake"] *= math.exp(-dt * 2.6); KU["flash"] *= math.exp(-dt * 5); KU["boomv"] *= math.exp(-dt * 3.2)
    sh = KU["shake"] * 16
    hm.mpc("ShX", sh * (math.sin(t * 61) * 0.6 + math.sin(t * 37.3) * 0.4)); hm.mpc("ShY", sh * (math.sin(t * 53.7) * 0.6 + math.sin(t * 29.1) * 0.4))
    hm.mpc("Fl", KU["flash"])
    if KU.get("fl"): hm.mpc("FlX", KU["fl"][0]); hm.mpc("FlY", KU["fl"][1]); hm.mpc("FlR", KU["fl"][2])
    try:                                                    # Lichter an den Figuren: Feuer flackert, Explosion leuchtet auf
        if KU.get("feuer"): KU["feuer"].point_light_component.set_intensity(KU["feuer_i"] * (2.2 + math.sin(t * 11) * 0.5 + math.sin(t * 23.7) * 0.3) / 2.5)
        if KU.get("boom"): KU["boom"].point_light_component.set_intensity(KU["boom_i"] * KU["boomv"] + 0.001)
    except Exception as e:
        K.log("Kulisse Licht", e)


# ---------- Menü auf/zu ----------
def menue_auf(S):
    ST.update(welt=S["welt"], aktiv=0, wahl=ST.get("wahl", 0), swap=1.0, swap_gesetzt=True, cache={}, toast_bis=0, phase="menue", key={}, toast_key=None,
              drag=None, lmb=False, fidget=time.time() + 3, portrait_n=0, blende=1.0, t=0.0)
    S["menue"] = True
    welt = S["welt"]
    ST["figs"] = [unreal.GameplayStatics.get_all_actors_with_tag(welt, "StartFigur%d" % i)[0] for i in range(N)]
    for a in unreal.GameplayStatics.get_all_actors_with_tag(welt, "StartFigur4"): a.set_actor_hidden_in_game(True)
    ST["kam"] = unreal.GameplayStatics.get_all_actors_with_tag(welt, "StartKamera")[0]
    if "kam0" not in ST or ST.get("welt_pfad") != welt.get_path_name():
        ST["welt_pfad"] = welt.get_path_name()
        ST["kam0"] = ST["kam"].get_actor_location(); ST["rot0"] = ST["kam"].get_actor_rotation()
        ST["fig0"] = [a.get_actor_location() for a in ST["figs"]]
        ST["yaw0"] = [a.get_actor_rotation().yaw for a in ST["figs"]]
        ST["portrait_n"] = 0
    ST["kam_pos"] = ziel_kamera(ST["wahl"]); ST["lade_t"] = 0.0
    try:                                                   # horizontales FOV = Browser-Rahmen (2*atan(tan 12° * 1588/991) = 37,8°)
        cc = ST["kam"].get_cine_camera_component()
        setattr(cc, "current_focal_length", 36.0 / (2 * math.tan(math.atan(math.tan(math.radians(12.0)) * 1588.0 / 991.0))))
    except Exception as e:
        K.log("Startkamera", e)
    ST["spin"] = [0.0] * N; ST["ruhe"] = [0.0] * N; ST["yaw"] = list(ST["yaw0"])
    for a in ST["figs"]:
        a.set_actor_hidden_in_game(False); a.set_actor_enable_collision(False)   # Kulisse ohne Kollision
    for a in unreal.GameplayStatics.get_all_actors_with_tag(welt, "StartKulisse"): a.set_actor_enable_collision(False)   # stand als unsichtbare Wand 1,2 m vor dem Spawn
    pawn = S["pawn"]
    pawn.set_actor_hidden_in_game(True)
    S["cm"].set_movement_mode(unreal.MovementMode.MOVE_NONE, 0)
    S["pc"].set_view_target_with_blend(ST["kam"], 0.0, unreal.ViewTargetBlendFunction.VT_BLEND_LINEAR, 0.0, False)
    if HM(): HM().cursor(S, True)
    ST["ui_bereit"] = False
    try: kulisse_an(S, True)
    except Exception as e: K.log("Kulisse", e)


def menue_zu(S):
    """Spiel mit der gewählten Figur beginnen (nach dem Abblenden)"""
    i = ST["wahl"]; f = FIGUREN[i]
    K.figur_setzen(K.NAMEN.index(f["n"]))
    for a in ST["figs"]: a.set_actor_hidden_in_game(True)
    pawn = S["pawn"]
    kap = K.komp(pawn, unreal.CapsuleComponent)
    hh = kap.get_scaled_capsule_half_height() if kap else 92.0
    p = ST["fig0"][i]
    yaw = ST["rot0"].yaw                                   # Blick wie die Menükamera (zur Uhr)
    pawn.set_actor_location_and_rotation(unreal.Vector(p.x, p.y, p.z + hh + 2), unreal.Rotator(roll=0, pitch=0, yaw=yaw), False, True)
    S["yaw"] = yaw; S["pitch"] = -8.0
    pawn.set_actor_hidden_in_game(False)
    S["cm"].set_movement_mode(unreal.MovementMode.MOVE_WALKING, 0)
    S["pc"].set_view_target_with_blend(pawn, 0.0, unreal.ViewTargetBlendFunction.VT_BLEND_LINEAR, 0.0, False)

    try: kulisse_an(S, False)
    except Exception as e: K.log("Kulisse", e)
    S["menue"] = False
    ui_menue(False)
    hm = HM()
    if hm: hm.phase("spielstart")                          # wie im Browser: neue Seite zeigt das Spielstart-Panel "HANNOVER"
    S["toasts"] = []
    S["prolog_wunsch"] = "an" if ST.get("prolog") else "aus"; ST["prolog_warte"] = 0.0 if ST.pop("prolog", None) else None      # prolog.tick liest das
    K.log("Startbildschirm -> Spiel", f["name"], "Prolog", S["prolog_wunsch"])


def start(S):
    ST.clear()
    if K.TEST.get("ohne_menue"):
        S["menue"] = False
        try: HM().sicht("StartUI", False)
        except Exception as e: K.log("ohne_menue", e)
        return
    menue_auf(S)


# ---------- Kamera / Figuren ----------
def ziel_kamera(i):
    """Kamera wie im Browser-Startbildschirm (FOV 24° vertikal im 1588x991-Rahmen, 4,4 m Abstand, 1,08 m hoch, 4,5° nach oben,
    gewählte Figur bei NDC x = -0,24, also links neben dem Panel)"""
    f = ST["fig0"][i]
    yaw = math.radians(ST["rot0"].yaw)
    fwd = (math.cos(yaw), math.sin(yaw)); rgt = (-fwd[1], fwd[0])
    halb_w = 440.0 * math.tan(math.radians(12.0)) * (1588.0 / 991.0)
    q = 0.24 * halb_w
    return (f.x - fwd[0] * 440.0 + rgt[0] * q, f.y - fwd[1] * 440.0 + rgt[1] * q, f.z + 108.0)


def figur_drehen(dt):
    for k, a in enumerate(ST["figs"]):
        if ST["drag"] and ST["drag"].get("fig") == k: continue
        ST["yaw"][k] += ST["spin"][k] * dt; ST["spin"][k] *= math.exp(-2.6 * dt)
        if abs(ST["spin"][k]) < 3:
            ST["ruhe"][k] += dt
            if ST["ruhe"][k] > 3.5:                        # nach einer Pause langsam zurück nach vorn
                d = ST["yaw0"][k] - ST["yaw"][k]; d = (d + 180) % 360 - 180
                ST["yaw"][k] = ST["yaw0"][k] - d * math.exp(-(1.6 if ST["ruhe"][k] < 50 else 8) * dt)
        else:
            ST["ruhe"][k] = 0.0
        rot = a.get_actor_rotation()
        if abs(rot.yaw - ST["yaw"][k]) > 0.01:
            a.set_actor_rotation(unreal.Rotator(roll=0, pitch=0, yaw=ST["yaw"][k]), False)


def fidgets(S):
    """kleine Gesten wie im Browser (Kopf neigen), jeweils einmal abspielen, dann wieder Atmen"""
    jetzt = time.time()
    for k, a in enumerate(ST["figs"]):
        bis = ST.get("geste_bis", {}).get(k)
        if bis and jetzt > bis:
            n = FIGUREN[k]["n"]
            a.skeletal_mesh_component.play_animation(K.V[(n, "Idle_Breathing")], True)
            ST["geste_bis"][k] = None
    if jetzt < ST["fidget"]: return
    ST["fidget"] = jetzt + random.uniform(3.5, 7.5)
    k = random.randrange(N); n = FIGUREN[k]["n"]
    seq = K.V.get((n, random.choice(("HeadTilt_L", "HeadTilt_R"))))
    if seq is None or (ST.get("geste_bis", {}).get(k)): return
    ST["figs"][k].skeletal_mesh_component.play_animation(seq, False)
    ST.setdefault("geste_bis", {})[k] = jetzt + seq.get_play_length() - 0.05


def portraits(S):
    """einmalig: je Figur die feste SceneCapture (StartPortrait<i>) 12-mal auslösen, damit Lumen/TAA nachziehen"""
    if ST["portrait_n"] >= N * 12 or ST["t"] < 0.6: return
    k = ST["portrait_n"] // 12
    pa = unreal.GameplayStatics.get_all_actors_with_tag(ST["welt"], "StartPortrait%d" % k)
    if pa: pa[0].capture_component2d.capture_scene()
    ST["portrait_n"] += 1


# ---------- Tick ----------
def menue_tick(S, dt):
    hm = HM()
    if hm is None: return
    if "w" not in hm.H:
        if not hm.finden(S):
            hd = S["pc"].get_hud(); jetzt = time.time()
            if (hd is None or hd.get_class().get_name() != "BP_SpielHUD_C") and jetzt - ST.get("hud_versuch", 0) > 1.0:
                ST["hud_versuch"] = jetzt; S["pc"].client_set_hud(K.V["hud_bp"])
            return
        ST["ui_bereit"] = False
    hm.masse(S)
    if not ST.get("ui_bereit"):
        ui_menue(True); ST["ui_bereit"] = True
    hm.cursor(S, True)
    jetzt_ = time.time(); dt = min(0.25, max(0.0, jetzt_ - ST.get("t_ui", jetzt_))); ST["t_ui"] = jetzt_   # echte Zeit für Übergänge
    ST["t"] += dt
    m = maus(S)
    vp = viewport(S)
    # Blende: beim Öffnen aufblenden (0,8 s), nach BEREIT abblenden (#fade 1,2 s; Seitenwechsel nach 0,9 s)
    if ST["phase"] == "menue":
        ST["blende"] = max(0.0, ST["blende"] - dt / 0.8)
    else:
        ST["start_t"] = ST.get("start_t", 0.0) + dt
        ST["blende"] = min(1.0, 1 - (1 - hm.ease(ST["start_t"] / 1.2)) if ST["start_t"] < 0.9 else 1.0)
        if ST["start_t"] >= 0.9:
            ST["blende"] = 1.0
            start_ui(S, dt, m)
            menue_zu(S); ST["blende_aus"] = 1.0; ST["start_t"] = 0.0
            return
    # Eingaben
    if ST["phase"] == "menue":
        if K.gedrueckt("Left") or K.gedrueckt("A"): waehlen(ST["wahl"] - 1)
        if K.gedrueckt("Right") or K.gedrueckt("D"): waehlen(ST["wahl"] + 1)
        for k, t in enumerate(("One", "Two", "Three", "Four")):
            if K.gedrueckt(t): waehlen(k)
        if K.gedrueckt("Enter") or K.gedrueckt("SpaceBar"): bereit()
        elif K.gedrueckt("P"): bereit(True)
        klicks(S, m)
    start_ui(S, dt, m)
    if ST.get("hover") != ST.get("hover_ton"):
        ST["hover_ton"] = ST.get("hover")
        if ST["hover_ton"]: hm.ton("hover")
    try: kulisse_tick(S, dt, m)
    except Exception as e: K.log("Kulisse", e)
    # Kamera schwenkt weich zur gewählten Figur, Maus gibt etwas Parallaxe
    z = ziel_kamera(ST["wahl"])
    kp = ST["kam_pos"]
    kp = (damp(kp[0], z[0], 3.2, dt), damp(kp[1], z[1], 3.2, dt), damp(kp[2], z[2], 3.2, dt)); ST["kam_pos"] = kp
    mx, my = 0.0, 0.0
    if m and vp[0] > 0:
        mx = max(-1, min(1, m[0] / vp[0] * 2 - 1)); my = max(-1, min(1, m[1] / vp[1] * 2 - 1))
    ST["mx"] = damp(ST.get("mx", 0), mx, 3, dt); ST["my"] = damp(ST.get("my", 0), my, 3, dt)
    yaw = math.radians(ST["rot0"].yaw + 90); r = (math.cos(yaw), math.sin(yaw))
    pos = unreal.Vector(kp[0] + r[0] * ST["mx"] * 8, kp[1] + r[1] * ST["mx"] * 8, kp[2] - ST["my"] * 4)
    rot = unreal.Rotator(roll=0, pitch=4.48 - ST["my"] * 0.5, yaw=ST["rot0"].yaw + ST["mx"] * 0.6)
    ST["kam"].set_actor_location_and_rotation(pos, rot, False, True)
    figur_drehen(dt)
    fidgets(S)
    portraits(S)


def klicks(S, m):
    unten = K.unten("LeftMouseButton")
    if unten and not ST["lmb"]:                 # gedrückt
        ST["lmb"] = True
        ST["drag"] = dict(start=m, letzt=m, weg=0.0, fig=figur_unter(S, m), ui=ui_treffer(m), t=time.time(), v=0.0)
    elif unten and ST["drag"] and m and ST["drag"]["letzt"]:
        d = ST["drag"]; dx = m[0] - d["letzt"][0]
        d["weg"] += abs(dx) + abs(m[1] - d["letzt"][1]); d["letzt"] = m
        if d["fig"] is not None and d["ui"] is None and d["weg"] > 5:
            k = d["fig"]; ST["yaw"][k] -= dx * 0.45; ST["ruhe"][k] = 0.0
            ST["figs"][k].set_actor_rotation(unreal.Rotator(roll=0, pitch=0, yaw=ST["yaw"][k]), False)
            d["v"] = -dx * 0.45 / max(1e-3, S.get("_dt", 1 / 60)); d["t"] = time.time()
    elif not unten and ST["lmb"]:               # losgelassen
        ST["lmb"] = False; d = ST["drag"]; ST["drag"] = None
        if not d: return
        if d["weg"] < 5:
            if d["ui"] is not None: ui_klick(d["ui"])
            elif d["fig"] is not None: waehlen(d["fig"])
        elif d["fig"] is not None and time.time() - d["t"] < 0.08:
            ST["spin"][d["fig"]] = max(-720, min(720, d["v"]))


def ui_treffer(m):
    """Klickziel unter der Maus (Hover-Zustand aus start_ui)"""
    return ST.get("hover")


def ui_klick(n):
    if n in ("play", "ready"): bereit()
    elif n == "prolog": bereit(True)
    elif n == "prev": waehlen(ST["wahl"] - 1)
    elif n == "next": waehlen(ST["wahl"] + 1)
    elif n.startswith("karte"): waehlen(int(n[5:]))
    else: HM().ton("toast"); toast({"nav_spind": "SPIND", "nav_auftraege": "AUFTRÄGE", "nav_optionen": "OPTIONEN", "gear": "OPTIONEN", "custom": "ANPASSEN"}.get(n, ""))


def figur_unter(S, m):
    if not m: return None
    best = None
    for k, a in enumerate(ST["figs"]):
        p = a.get_actor_location()
        try:
            r1 = S["pc"].project_world_location_to_screen(unreal.Vector(p.x, p.y, p.z), False)
            r2 = S["pc"].project_world_location_to_screen(unreal.Vector(p.x, p.y, p.z + 180), False)
            f = r1[0] if isinstance(r1, tuple) and not isinstance(r1[0], bool) else (r1[1] if isinstance(r1, tuple) else r1)
            h = r2[0] if isinstance(r2, tuple) and not isinstance(r2[0], bool) else (r2[1] if isinstance(r2, tuple) else r2)
        except Exception:
            continue
        breite = abs(f.y - h.y) * 0.16
        if h.y <= m[1] <= f.y and abs(m[0] - f.x) < breite:
            d = abs(m[0] - f.x)
            if best is None or d < best[0]: best = (d, k)
    return best[1] if best else None


def bereit(prolog=False):
    if ST["phase"] != "menue": return
    ST["phase"] = "start"; ST["start_t"] = 0.0; ST["prolog"] = bool(prolog)
    HM().ton("start")
    if prolog: return
    toast(FIGUREN[ST["wahl"]]["name"] + " · EINSATZ", 2.0)


def tick(S, dt):
    """läuft im Spiel: Blende nach dem Start wieder auf (die neue Seite erscheint)"""
    hm = HM()
    jetzt_ = time.time(); dt = min(0.25, max(0.0, jetzt_ - ST.get("t_ui", jetzt_))); ST["t_ui"] = jetzt_
    if ST.get("prolog_warte") is not None and hm and "w" in hm.H:      # Bild bleibt schwarz, bis die Kapsel steht (sonst blitzt der Platz auf)
        ST["prolog_warte"] += dt; pr = K.modul("prolog"); ph = getattr(pr, "PR", {}).get("phase")
        if (ph in (None, "laden", "fertig") or S.get("prolog_wunsch") or getattr(pr, "PR", {}).get("wunsch")) and ST["prolog_warte"] < 125.0:
            hm.deck("Blende", 1.0); hm.w("Blende").set_color_and_opacity(unreal.LinearColor(0, 0, 0, 1)); return
        ST["prolog_warte"] = None
    if ST.get("blende_aus", 0) > 0 and hm and "w" in hm.H:
        ST["blende_aus"] = max(0.0, ST["blende_aus"] - dt / 0.5)
        hm.deck("Blende", 1.0 if ST["blende_aus"] > 0 else 0.0)
        hm.w("Blende").set_color_and_opacity(unreal.LinearColor(0, 0, 0, ST["blende_aus"]))
