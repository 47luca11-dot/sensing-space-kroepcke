# Liquid Glass (14.12.2026, Luca: Inventar wie Apples iOS 26 / macOS Tahoe, Kontostand in der Kapsel im selben Look).
# Kein eigenes kern-Modul: hud.py ruft tick()/menue() auf und stellt konto()/credits() als hud.glas_konto / hud.glas_credits bereit.
#   Inventar (Taste I, parkour.inventar setzt S["inv_offen"]): Brille (Zustand %, Risse, Akku, Signal, Sync, Holo, Scan),
#     Ausrüstung (4 Plätze, Klick = Taste 1-4), oben Zeit / Mission / Credits, unten Tasten.
#   Kontostand: konto(S, zeilen) zeigt ein Glas-Panel, Zeilen "LABEL ..... WERT" werden zu Spalten, BALANCE groß; konto(S, None) blendet aus.
# Glas = BackgroundBlur (Unschärfe) + M_UI_Glas (Rand, Glanz nach MPC_Glas.Licht, Kante, Risse) + Schatten; dazu M_PP_GlasLinse
# (Postprocess): die Szene wird am Rand jeder offenen Glasfläche gebrochen (Rechtecke über MPC_Glas R0-R7/Q0-Q7).
# Federn: Öffnen mit leichtem Überschwingen und Versatz je Panel, Schließen gedämpft. Glanzlicht folgt Maus und Kameradrehung.
# Assets: Scripts/glas/ue_glas_assets.py -> /Game/UI/Glas (WBP_Glas, BP_GlasWirt, L_GlasPool); fehlt das Level, bleibt alles stumm.
import unreal, math, time, re
K = None
G = {}
POOL = "/Game/UI/Glas/L_GlasPool"
VIS = unreal.SlateVisibility


def lin(r, g, b, a=1.0): return (r ** 2.2, g ** 2.2, b ** 2.2, a)


F = dict(gruen=(0.36, 0.95, 0.60), gelb=(1.0, 0.77, 0.32), rot=(1.0, 0.40, 0.40), blau=(0.40, 0.76, 1.0), weiss=(0.95, 0.97, 1.0),
         grau=(0.66, 0.70, 0.76))
TINT = (0.05, 0.07, 0.10, 0.30)           # dunkles Glas (sRGB-nah; Material rechnet direkt)
# Panel: Anker, Mitte (relativ zum Anker, Slate-Einheiten), Größe, Radius, Verzögerung beim Öffnen, Gruppe
PANELE = {
    "GB": dict(a=(0.5, 0.5), c=(-244, 30), s=(600, 500), r=34, v=0.00, g="inv"),
    "GA": dict(a=(0.5, 0.5), c=(314, 30), s=(460, 500), r=34, v=0.05, g="inv"),
    "GZ": dict(a=(0.5, 0.0), c=(-406, 84), s=(200, 60), r=30, v=0.09, g="inv"),
    "GM": dict(a=(0.5, 0.0), c=(-2, 84), s=(576, 60), r=30, v=0.11, g="inv"),
    "GC": dict(a=(0.5, 0.0), c=(404, 84), s=(204, 60), r=30, v=0.13, g="inv"),
    "GF": dict(a=(0.5, 1.0), c=(0, -76), s=(780, 46), r=23, v=0.16, g="inv"),
    "GK": dict(a=(0.5, 0.5), c=(0, -60), s=(640, 520), r=36, v=0.00, g="konto", oben=-300),   # wächst nach unten, Oberkante fest
}
# kleine Glasflächen in den Panels: Name -> (w, h, Radius, Tint)
KACHELN = {"GB_Chip_Glas": (124, 34, 17, None)}
for _i in range(4):
    KACHELN["GB_K%d_Glas" % _i] = (258, 58, 18, (0.10, 0.12, 0.16, 0.22))
    KACHELN["GA_S%d_Glas" % _i] = (412, 84, 24, (0.10, 0.12, 0.16, 0.20))
    KACHELN["GA_S%d_Nr_Glas" % _i] = (44, 44, 22, (0.16, 0.18, 0.22, 0.30))
    KACHELN["GA_S%d_Chip_Glas" % _i] = (106, 30, 15, None)
TEILE = [("brille", "SCAN GLASSES", "N  SCAN VIEW   ·   F  SCAN"), ("grappler", "GRAPPLER", "G  AIM   ·   R  FIRE"),
         ("duesen", "JUMP JETS", "SPACE ×2   ·   Y  BOOST"), ("federn", "JUMP SPRINGS", "HIGHER JUMPS · SOFT LANDINGS")]
TASTEN = ("One", "Two", "Three", "Four")
FUSS = "1 – 4   EQUIP          N   GLASSES          F   SCAN          I   CLOSE"
LINSE = dict(versatz=15.0, band=24.0)        # px bei 1080p: wie weit der Rand die Szene biegt, wie breit das Band ist
BLUR = 14.0
CREDITS0 = 212.40                           # Kontostand aus story.KONTO, bis ein Modul glas_credits() setzt


def _f(fn, *a):
    try: return fn(*a)
    except Exception as e:
        if G.get("fehler", 0) < 30: K.log("glas", getattr(fn, "__name__", fn), e); G["fehler"] = G.get("fehler", 0) + 1


# ---------------- Sitzung ----------------
def start(S):
    alt = G.get("konto_neu")
    G.clear()
    G.update(ls=None, ui=None, w={}, txt={}, op={}, farbe={}, pos={}, mid={}, fed={k: [0.0, 0.0] for k in PANELE}, t_auf={}, licht=-2.3,
             licht_v=0.0, mpc_c={}, linse_an=False, akku=0.86, konto=None, konto_neu=None, konto_t=0.0, konto_h=200.0, konto_hv=0.0,
             hero=0.0, lmb=False, hover=-1, t_lang=0.0, mission=("", ""), welt=S["welt"], gk_zeilen=[], ms=[0.0, 0], groesse={})
    G["credits"] = S.get("credits", CREDITS0); G["konto_neu"] = alt
    try: G["mpc"] = unreal.load_asset("/Game/UI/Glas/MPC_Glas")
    except Exception: G["mpc"] = None
    pool_laden(S)


def pool_laden(S):
    if G.get("ls") is not None: return
    try:
        import os
        if not os.path.exists(os.path.join(K.PROJ, "Content", "UI", "Glas", "L_GlasPool.umap")): raise RuntimeError("fehlt")
        r = unreal.LevelStreamingDynamic.load_level_instance(S["welt"], POOL, unreal.Vector(0, 0, 0), unreal.Rotator(0, 0, 0))
        G["ls"] = (r[0] if isinstance(r, tuple) else r) or False
        K.log("glas: Pool lädt", G["ls"])
    except Exception as e:
        K.log("glas: Pool fehlt (Scripts/glas/ue_glas_assets.py bauen)", e); G["ls"] = False


def ui_finden(S):
    if G.get("ui"): return True
    if not G.get("ls"): return False
    if G.get("ui_versuch", 0) > time.time(): return False
    G["ui_versuch"] = time.time() + 0.5
    alle = []
    for o in unreal.ObjectIterator(unreal.UserWidget):
        try:
            if o.get_class().get_name() == "WBP_Glas_C" and o.get_world() == S["welt"]: alle.append(o)
        except Exception: pass
    if not alle: return False
    G["ui"] = next((o for o in alle if o.is_in_viewport()), alle[0])
    for o in alle:
        if o is not G["ui"]: _f(o.remove_from_parent)
    _f(G["ui"].set_visibility, VIS.HIT_TEST_INVISIBLE)
    einrichten(S)
    K.log("glas: Oberfläche bereit", G["ui"].get_name())
    return True


def einrichten(S):
    """MIDs je Glasfläche (Größe/Radius/Tint fest), Ring, Balken; Panels unsichtbar"""
    welt = S["welt"]
    mats = {n: unreal.load_asset("/Game/UI/Glas/" + n) for n in ("M_UI_Glas", "M_UI_GlasSchatten", "M_UI_GlasRing", "M_UI_GlasBalken")}
    def mid(name, m):
        x = w(name)
        if x is None: return None
        d = unreal.MaterialLibrary.create_dynamic_material_instance(welt, mats[m])
        x.set_brush_from_material(d); G["mid"][name] = d
        return d
    for n, P in PANELE.items():
        sw, sh = P["s"]
        d = mid(n + "_Glas", "M_UI_Glas")
        if d: glas_form(d, sw, sh, P["r"], 18.0, TINT)
        d = mid(n + "_Schatten", "M_UI_GlasSchatten")
        if d:
            d.set_vector_parameter_value("Groesse", unreal.LinearColor(sw + 96, sh + 96, 0, 0))
            d.set_vector_parameter_value("Kasten", unreal.LinearColor(sw, sh, 0, 0))
            d.set_vector_parameter_value("Form", unreal.LinearColor(P["r"], 30.0, 12.0, 0.42 if sh > 100 else 0.30))
        b = w(n + "_Blur")
        if b: _f(b.set_blur_strength, BLUR)
        x = w(n)
        if x: _f(x.set_render_opacity, 0.0); _f(x.set_visibility, VIS.COLLAPSED); G["op"][n] = 0.0
    for n, (kw, kh, kr, kt) in KACHELN.items():
        d = mid(n, "M_UI_Glas")
        if d: glas_form(d, kw, kh, kr, min(12.0, kh * 0.4), kt or (0.5, 0.5, 0.5, 0.2), glanz=0.7, kante=0.8)
    mid("GB_Ring", "M_UI_GlasRing")
    for i in range(3): mid("GB_B%d" % i, "M_UI_GlasBalken")
    for i in range(3):
        d = G["mid"].get("GB_B%d" % i)
        if d: d.set_vector_parameter_value("Groesse", unreal.LinearColor(274, 10, 0, 0))
    # feste Texte
    for n, s in (("GB_Titel", "GLASSES"), ("GB_RingLbl", "CONDITION"), ("GA_Titel", "EQUIPMENT"), ("GA_Unter", "PRESS 1 – 4 OR CLICK A SLOT"),
                 ("GZ_L", "LOCAL TIME"), ("GM_L", "MISSION"), ("GC_L", "CREDITS"), ("GF_T", FUSS)):
        setz(n, s)
    for i, (tid, name, info) in enumerate(TEILE):
        setz("GA_S%d_Nr" % i, str(i + 1)); setz("GA_S%d_Name" % i, name); setz("GA_S%d_Info" % i, info)
    for i, (l, _) in enumerate((("BATTERY", 0), ("SIGNAL", 0), ("ILLUSION SYNC", 0))): setz("GB_L%d" % i, l)
    for i, l in enumerate(("LENS", "HOLO", "SCAN", "TEARS")): setz("GB_K%d_L" % i, l)
    for n in ("G_Grund",):
        x = w(n)
        if x: _f(x.set_visibility, VIS.COLLAPSED)


def glas_form(d, sw, sh, r, rand, tint, glanz=1.0, kante=1.0, riss=0.0, hover=0.0, seed=0.0):
    d.set_vector_parameter_value("Groesse", unreal.LinearColor(sw, sh, 0, 0))
    d.set_vector_parameter_value("Form", unreal.LinearColor(r, rand, riss, hover))
    d.set_vector_parameter_value("Tint", unreal.LinearColor(*tint))
    d.set_vector_parameter_value("Extra", unreal.LinearColor(glanz, kante, seed, 0))


# ---------------- Widget-Helfer ----------------
def w(n):
    if n not in G["w"]:
        try: G["w"][n] = G["ui"].get_editor_property(n)
        except Exception: G["w"][n] = None
    return G["w"][n]


def setz(n, s):
    x = w(n)
    if x is None or G["txt"].get(n) == s: return
    _f(x.set_text, unreal.Text(s)); G["txt"][n] = s


def farbe(n, rgb, a=1.0):
    x = w(n); key = (tuple(round(c, 3) for c in rgb), round(a, 3))
    if x is None or G["farbe"].get(n) == key: return
    sc = unreal.SlateColor(); sc.set_editor_property("specified_color", unreal.LinearColor(*lin(*rgb, a))); _f(x.set_color_and_opacity, sc)
    G["farbe"][n] = key


def deck(n, a):
    x = w(n)
    if x is None: return
    a = round(max(0.0, min(1.0, a)), 3)
    if G["op"].get(n) == a: return
    if (G["op"].get(n, 0.0) > 0.0) != (a > 0.0): _f(x.set_visibility, VIS.HIT_TEST_INVISIBLE if a > 0 else VIS.COLLAPSED)
    _f(x.set_render_opacity, a); G["op"][n] = a


def vparam(n, p, v4):
    d = G["mid"].get(n)
    key = (n, p); v4 = tuple(round(c, 4) for c in v4)
    if d is None or G["mpc_c"].get(key) == v4: return
    _f(d.set_vector_parameter_value, p, unreal.LinearColor(*v4)); G["mpc_c"][key] = v4


def mpc(n, v4):
    v4 = tuple(round(c, 4) for c in v4)
    if not G.get("mpc") or G["mpc_c"].get(n) == v4: return
    _f(unreal.MaterialLibrary.set_vector_parameter_value, G["welt"], G["mpc"], n, unreal.LinearColor(*v4)); G["mpc_c"][n] = v4


def slot_groesse(n, x, y, bw, bh):
    key = (round(x, 1), round(y, 1), round(bw, 1), round(bh, 1))
    if G["pos"].get(n) == key: return
    s = _f(unreal.WidgetLayoutLibrary.slot_as_canvas_slot, w(n))
    if s: _f(s.set_position, unreal.Vector2D(x, y)); _f(s.set_size, unreal.Vector2D(bw, bh))
    G["pos"][n] = key


# ---------------- Federn ----------------
def feder(n, ziel, dt):
    """gedämpfte Feder: Öffnen mit leichtem Überschwingen (zeta 0,62), Schließen kritisch gedämpft"""
    x, v = G["fed"][n]
    k, z = (170.0, 0.62) if ziel > 0.5 else (240.0, 1.0)
    c = 2.0 * math.sqrt(k) * z
    schritte = max(1, int(dt * 240.0) + 1); h = dt / schritte
    for _ in range(schritte):
        v += (k * (ziel - x) - c * v) * h; x += v * h
    if abs(x - ziel) < 0.001 and abs(v) < 0.01: x, v = ziel, 0.0
    G["fed"][n] = [x, v]
    return x, v


# ---------------- Daten ----------------
def daten_brille(S):
    sc = K.modul("scan"); am = K.modul("ausruestung"); sp = K.modul("splats"); we = K.modul("welten")
    D = {}
    D["w"] = w_ = (sc.verschleiss(S) if sc else S.get("brille_verschleiss", 0.12))
    gesperrt = "brille" in (S.get("gesperrt") or ())
    z = am.zustand(S, "brille") if (am and hasattr(am, "zustand")) else ("AN" if K.INV.get("brille", True) else "AB")
    if gesperrt: z = "NICHT GEFUNDEN"
    D["z"] = z
    D["auf"] = bool(sc and sc.SC and sc.getragen(S))
    D["glitch"] = float(S.get("brille_glitch", 0.0) or 0.0)
    D["holo"] = float(sp.SP.get("ho", 0.0)) if (sp and getattr(sp, "SP", None)) else 0.0
    D["overlay"] = float(S.get("brille", 0.0) or 0.0)
    D["t_scan"] = sc.SC.get("t_scan", 999.0) if (sc and sc.SC) else 999.0
    D["halten"] = getattr(sc, "HALTEN", 10.0) if sc else 10.0
    D["drohnen"] = bool(sc and sc.SC and sc.drohnen_sichtbar())
    try: D["abstand"] = sc._mix(sc.GLITCH["abstand"], w_)
    except Exception: D["abstand"] = 20.0
    D["virtuell"] = bool(we and getattr(we, "WE", {}).get("zustand") == "virtuell")
    return D


def stufe(c):
    return F["gruen"] if c > 0.6 else (F["gelb"] if c > 0.3 else F["rot"])


def brille_zeichnen(S, D, dt):
    gefunden = D["z"] != "NICHT GEFUNDEN"
    cond = max(0.0, 1.0 - D["w"]) if gefunden else 0.0
    setz("GB_Unter", "TORQ OPTICS  ·  SECOND-HAND  ·  KIOSK KRÖPCKE" if gefunden else "NOT IN YOUR POSSESSION")
    # Zustand-Chip
    if not gefunden: chip, cf = "NOT FOUND", F["grau"]
    elif D["z"] == "AB": chip, cf = "STOWED", F["grau"]
    elif D["glitch"] > 0.0: chip, cf = "TEARING", F["rot"]
    elif D["auf"]: chip, cf = "ON", F["gruen"]
    else: chip, cf = "READY · N", F["blau"]
    setz("GB_Chip", chip); farbe("GB_Chip", cf)
    vparam("GB_Chip_Glas", "Tint", (cf[0] * 0.55, cf[1] * 0.55, cf[2] * 0.55, 0.30))
    # Ring
    col = stufe(cond)
    G["ring"] = G.get("ring", 0.0) + (cond - G.get("ring", 0.0)) * min(1.0, dt * 5.0)
    vparam("GB_Ring", "Wert", (G["ring"], 0.11, 0.7, 0))
    vparam("GB_Ring", "Farbe", lin(*col)); vparam("GB_Ring", "Farbe2", lin(*[min(1.0, c * 0.6 + 0.45) for c in col]))
    setz("GB_Prozent", ("%d%%" % round(G["ring"] * 100)) if gefunden else "—")
    # Akku (nur Anzeige): trägt man sie, entlädt sie sich, Holo/Glitches ziehen mehr; abgesetzt lädt sie
    if D["auf"]: G["akku"] -= dt / 2400.0 * (1.0 + D["holo"] + 2.0 * D["glitch"])
    else: G["akku"] += dt / 900.0
    G["akku"] = max(0.04, min(1.0, G["akku"]))
    ak = G["akku"] if gefunden else 0.0
    # Signal: virtuelle Welt stark, Smog schwach, Glitch reißt ab
    if not gefunden: sig, stxt = 0, "—"
    elif D["glitch"] > 0.0: sig, stxt = 1, "LINK DROPPING"
    elif D["virtuell"]: sig, stxt = 4, "NOON LINK"
    else: sig, stxt = 2, "SMOG · WEAK"
    # Illusion-Sync
    sync = 0.0 if not D["auf"] else max(0.0, 1.0 - 0.25 * D["w"] - 0.9 * D["glitch"])
    for i, (wert, txt_, c_, seg) in enumerate(((ak, "%d%%" % round(ak * 100) if gefunden else "—", F["gruen"] if ak > 0.25 else F["rot"], 0),
                                               (sig / 4.0, stxt, F["blau"], 4),
                                               (sync, ("%d%%" % round(sync * 100)) if D["auf"] else "OFFLINE", stufe(sync) if D["auf"] else F["grau"], 0))):
        setz("GB_V%d" % i, txt_); farbe("GB_V%d" % i, c_ if wert > 0 else F["grau"])
        vparam("GB_B%d" % i, "Wert", (wert, seg, 0, 0)); vparam("GB_B%d" % i, "Farbe", lin(*c_))
        vparam("GB_B%d" % i, "Farbe2", lin(*[min(1.0, c * 0.6 + 0.45) for c in c_]))
    # Kacheln
    w_ = D["w"]
    if not gefunden: lens = ("—", F["grau"])
    else: lens = (("HAIRLINE CRACK", F["gelb"]) if w_ < 0.25 else ("CRACKED", F["gelb"]) if w_ < 0.5 else ("SPLINTERED", F["rot"]) if w_ < 0.75 else ("FAILING", F["rot"]))
    if D["holo"] > 0.05: holo = ("CODE VIEW", F["blau"])
    elif D["overlay"] > 0.5: holo = ("OVERLAY ON", F["gruen"])
    else: holo = ("IDLE", F["grau"])
    if not gefunden or D["z"] == "AB": scan = ("NO SCANNER", F["grau"])
    elif D["t_scan"] < D["halten"]: scan = ("MEMORY %d S" % max(1, math.ceil(D["halten"] - D["t_scan"])), F["blau"])
    else: scan = ("READY · F", F["gruen"])
    if not D["auf"]: tear = ("~1 / %d S" % round(D["abstand"]), F["grau"]) if gefunden else ("—", F["grau"])
    elif D["drohnen"]: tear = ("DRONES VISIBLE", F["rot"])
    elif D["glitch"] > 0.0: tear = ("TEARING NOW", F["rot"])
    else: tear = ("~1 / %d S" % round(D["abstand"]), F["gelb"] if w_ > 0.4 else F["weiss"])
    for i, (t_, c_) in enumerate((lens, holo, scan, tear)):
        setz("GB_K%d_V" % i, t_); farbe("GB_K%d_V" % i, c_)
    # Risse im Glas des Brillen-Panels: mehr Verschleiß, mehr Sprünge
    vparam("GB_Glas", "Form", (34, 18.0, (0.18 + 0.82 * w_) if gefunden else 0.0, 0.0))


def ausruestung_zeichnen(S, mc, klick):
    am = K.modul("ausruestung"); gesperrt = S.get("gesperrt") or ()
    hov = -1
    for i, (tid, name, info) in enumerate(TEILE):
        z = am.zustand(S, tid) if (am and hasattr(am, "zustand")) else ("AN" if K.INV.get(tid, True) else "AB")
        if tid in gesperrt: chip, cf = "LOCKED", F["grau"]
        elif z == "NICHT GEFUNDEN": chip, cf = "NOT FOUND", F["grau"]
        elif S.get("figur") == "Mech" and am and tid in getattr(am, "MECH_VERBAUT", ()): chip, cf = "BUILT-IN", F["blau"]
        elif z == "AN": chip, cf = "EQUIPPED", F["gruen"]
        else: chip, cf = "STOWED", F["gelb"]
        setz("GA_S%d_Chip" % i, chip); farbe("GA_S%d_Chip" % i, cf)
        vparam("GA_S%d_Chip_Glas" % i, "Tint", (cf[0] * 0.5, cf[1] * 0.5, cf[2] * 0.5, 0.28))
        aus = chip in ("NOT FOUND", "LOCKED")
        farbe("GA_S%d_Name" % i, F["grau"] if aus else F["weiss"])
        r = G.get("rect_GA")
        if mc and r:
            # Zeile i im Panel GA: x 24..436, y 98 + i*96 .. +84 (Slate) -> px über Rechteck des Panels
            x0, y0, sk = r
            if x0 + 24 * sk <= mc[0] <= x0 + 436 * sk and y0 + (98 + i * 96) * sk <= mc[1] <= y0 + (182 + i * 96) * sk: hov = i
        G.setdefault("hov", [0.0] * 4)
        G["hov"][i] += ((1.0 if hov == i else 0.0) - G["hov"][i]) * 0.3
        vparam("GA_S%d_Glas" % i, "Form", (24, 12.0, 0.0, round(G["hov"][i], 3)))
    if klick and hov >= 0:
        K.TEST["einmal"].add(TASTEN[hov])          # parkour.inventar schaltet wie mit Taste 1-4
        hm = K.modul("hud")
        if hm and hasattr(hm, "ton"): _f(hm.ton, "klick")
    G["hover"] = hov


def kopf_zeichnen(S):
    hm = K.modul("hud"); H = getattr(hm, "H", {}) if hm else {}
    we = K.modul("welten")
    virt = bool(we and getattr(we, "WE", {}).get("zustand") == "virtuell")
    h = 12.0 if virt else float(H.get("optw", {}).get("atmo-time", 15.5))
    setz("GZ_V", "%02d:%02d" % (int(h) % 24, int(round((h % 1.0) * 60)) % 60) + ("  NOON" if virt else ""))
    cr = S.get("credits", G["credits"])
    setz("GC_V", "{:,.2f} CR".format(cr)); farbe("GC_V", F["rot"] if cr < 250 else F["weiss"])
    # Mission (alle 0,5 s, missionen() rechnet Distanzen)
    if time.time() > G["t_lang"]:
        G["t_lang"] = time.time() + 0.5
        mm = K.modul("mission"); t_ = "NO ACTIVE MISSION"
        try:
            if mm and getattr(mm, "M", None):
                vm = mm.verfolgte(S, mm.missionen(S))
                if vm:
                    m, st = vm; keys = [k for k, _ in m["schritte"]]
                    schritt = mm.txt(dict(m["schritte"]).get(keys[st["i"]], "")) if keys else ""
                    t_ = mm.txt(m["titel"]).upper() + "  ·  " + schritt
        except Exception as e:
            if G.get("mf", 0) < 3: K.log("glas Mission", e); G["mf"] = G.get("mf", 0) + 1
        if len(t_) > 58: t_ = t_[:56].rstrip() + "…"
        setz("GM_V", t_)


# ---------------- Kontostand ----------------
PUNKTE = re.compile(r"\s*\.{2,}\s*")
ROT_WORTE = ("DECLINED", "INSUFFICIENT", "OVERDUE", "THROTTLED")


def konto(S, zeilen):
    """Prolog/Kapsel: Kontostand als Glas-Panel. zeilen = Liste von Strings (wie story.KONTO, bereits mit Namen eingesetzt);
    nach und nach mehr Zeilen = das Panel wächst mit. None oder [] blendet aus."""
    G["konto_neu"] = list(zeilen) if zeilen else None          # vor dem ersten tick: start() übernimmt es


def credits(S, wert):
    S["credits"] = float(wert)


def konto_aufbauen(zeilen):
    """Zeilen -> Kopf, Hero (BALANCE), Reihen [(Label, Wert, Farbe, Trenner davor)]"""
    kopf = zeilen[0] if zeilen else ""; hero = None; reihen = []; trenner = False
    for z in zeilen[1:]:
        if not z.strip(): trenner = bool(reihen) or hero is not None; continue
        teile = PUNKTE.split(z.strip(), maxsplit=1)
        if len(teile) == 2:
            l, v = teile
            if hero is None and "BALANCE" in l.upper(): hero = (l, v); continue
        else:
            l, v = z.strip(), ""
        rot = v.strip().startswith("-") or any(x in (l + " " + v).upper() for x in ROT_WORTE)
        reihen.append((l, v, F["rot"] if rot else F["weiss"], trenner)); trenner = False
    return kopf, hero, reihen[:10]


def konto_zeichnen(S, dt, x_panel):
    zeilen = G.get("konto_neu")
    if zeilen != G.get("konto"):
        G["konto"] = zeilen
        if zeilen:
            kopf, hero, reihen = konto_aufbauen(zeilen)
            setz("GK_Kopf", kopf)
            if hero and not G.get("hero_ziel"):
                G["hero_t"] = 0.0
            G["hero_ziel"] = hero
            y = 160 if hero else 64
            ys = []; linie = 0
            for i in range(10):
                if i < len(reihen):
                    l, v, c, tr = reihen[i]
                    if tr:
                        if linie < 4: slot_groesse("GK_Linie%d" % linie, 36, y + 4, 568, 1); deck("GK_Linie%d" % linie, 1.0); linie += 1
                        y += 14
                    setz("GK_Z%d_L" % i, l); setz("GK_Z%d_V" % i, v)
                    farbe("GK_Z%d_L" % i, c if not v else (0.80, 0.84, 0.89)); farbe("GK_Z%d_V" % i, c)
                    slot_groesse("GK_Z%d_L" % i, 36, y, 568 if not v else 380, 22); slot_groesse("GK_Z%d_V" % i, 300, y, 304, 22)
                    deck("GK_Z%d_L" % i, 1.0); deck("GK_Z%d_V" % i, 1.0)
                    ys.append(y); y += 34
                else:
                    deck("GK_Z%d_L" % i, 0.0); deck("GK_Z%d_V" % i, 0.0)
            for j in range(linie, 4): deck("GK_Linie%d" % j, 0.0)
            G["konto_hz"] = y + 22
            G["gk_neu_t"] = time.time()
            if G.get("gk_n", 0) < len(reihen):              # neue Zeile: kurz aufleuchten
                G["gk_blink"] = len(reihen) - 1
            G["gk_n"] = len(reihen)
    # Höhe federt mit
    hz = G.get("konto_hz", 200.0)
    k, c = 220.0, 2.0 * math.sqrt(220.0) * 0.8
    G["konto_hv"] += (k * (hz - G["konto_h"]) - c * G["konto_hv"]) * dt; G["konto_h"] += G["konto_hv"] * dt
    if abs(G["konto_h"] - hz) < 0.3 and abs(G["konto_hv"]) < 0.5: G["konto_h"] = hz; G["konto_hv"] = 0.0
    h = max(120.0, G["konto_h"]); P = PANELE["GK"]; bw = P["s"][0]
    G["groesse"]["GK"] = (bw, h)
    cx, cy = P["c"][0], P["oben"] + h * 0.5
    G["mitte"] = {"GK": (cx, cy)}
    slot_groesse("GK", cx, cy, bw, h)
    slot_groesse("GK_Blur", 0, 0, bw, h); slot_groesse("GK_Glas", 0, 0, bw, h); slot_groesse("GK_Schatten", -48, -34, bw + 96, h + 96)
    vparam("GK_Glas", "Groesse", (bw, h, 0, 0)); vparam("GK_Schatten", "Groesse", (bw + 96, h + 96, 0, 0)); vparam("GK_Schatten", "Kasten", (bw, h, 0, 0))
    # Hero: Betrag zählt hoch
    hero = G.get("hero_ziel")
    if hero:
        G["hero_t"] = G.get("hero_t", 0.0) + dt
        l, v = hero
        m = re.search(r"-?[\d,]+(\.\d+)?", v)
        if m:
            ziel = float(m.group(0).replace(",", "")); s = min(1.0, G["hero_t"] / 0.9); s = 1 - (1 - s) ** 3
            nk = len(m.group(1)) - 1 if m.group(1) else 0
            zahl = ("{:,.%df}" % nk).format(ziel * s)
            setz("GK_Hero", v[:m.start()] + zahl + v[m.end():])
            try: credits(S, ziel)
            except Exception: pass
        else:
            setz("GK_Hero", v)
        setz("GK_HeroL", l.upper()); farbe("GK_Hero", F["rot"] if v.strip().startswith("-") else F["weiss"])
        deck("GK_HeroL", 1.0); deck("GK_Hero", min(1.0, G["hero_t"] / 0.25))
    else:
        deck("GK_HeroL", 0.0); deck("GK_Hero", 0.0)
    deck("GK_Kopf", 1.0 if G.get("konto") else 0.0)


# ---------------- Linse (Postprocess) ----------------
def linse_blendable(S, an):
    if G.get("linse_an") == an: return
    G["linse_an"] = an
    try:
        m = G.get("m_linse") or unreal.load_asset("/Game/UI/Glas/M_PP_GlasLinse"); G["m_linse"] = m
        if not m: return
        if "ppv" not in G:
            pp = unreal.GameplayStatics.get_all_actors_of_class(S["welt"], unreal.PostProcessVolume)
            G["ppv"] = next((v for v in pp if v.get_editor_property("unbound")), pp[0] if pp else None)
        v = G["ppv"]
        if not v: return
        st = v.settings; wb = st.weighted_blendables
        arr = [b for b in list(wb.array) if not (b.object and b.object.get_name() == "M_PP_GlasLinse")]
        if an: arr.append(unreal.WeightedBlendable(1.0, m))
        wb.array = arr; st.weighted_blendables = wb; v.settings = st
    except Exception as e:
        K.log("glas Linse", e)


# ---------------- Tick ----------------
def tick(S, dt, hud_a=1.0):
    if not G or G.get("welt") is not S["welt"]: start(S)
    if G.get("ls") is None: pool_laden(S)
    if not ui_finden(S): return
    t0 = time.perf_counter()
    hm = K.modul("hud"); H = getattr(hm, "H", {}) if hm else {}
    frei = not S.get("menue") and not H.get("pause") and not H.get("karte")
    inv = bool(S.get("inv_offen")) and frei
    kon = bool(G.get("konto_neu")) and frei and not inv
    jetzt = time.time(); G["uhr"] = G.get("uhr", 0.0) + dt; uhr = G["uhr"]
    ziele = {}
    for n, P in PANELE.items():
        an = inv if P["g"] == "inv" else kon
        if an: G["t_auf"].setdefault(P["g"], uhr)
        else: G["t_auf"].pop(P["g"], None)
        verz = P["v"] if an else 0.0
        ziele[n] = 1.0 if (an and uhr - G["t_auf"].get(P["g"], uhr) >= verz) else 0.0
    sichtbar = any(G["fed"][n][0] > 0.001 or ziele[n] > 0 for n in PANELE)
    if not sichtbar:
        if G.get("war_sichtbar"):
            for n in list(PANELE) + ["G_Grund"]: deck(n, 0.0)
            mpc("Linse", (0, 0, 0, 0)); linse_blendable(S, False); G["war_sichtbar"] = False
        _messen(t0, False)
        return
    G["war_sichtbar"] = True
    vs = unreal.WidgetLayoutLibrary.get_viewport_size(S["welt"]); dpi = unreal.WidgetLayoutLibrary.get_viewport_scale(S["welt"]) or 1.0
    VW, VH = max(10.0, vs.x), max(10.0, vs.y)
    # Maus (physische px) und Licht
    mc = hm.maus(S) if (hm and hasattr(hm, "maus") and S.get("ui_sperre")) else None
    lmb = K.unten("LeftMouseButton"); klick = G["lmb"] and not lmb; G["lmb"] = lmb
    mx = ((mc[0] / VW) * 2.0 - 1.0) if mc else 0.0
    my = ((mc[1] / VH) * 2.0 - 1.0) if mc else 0.0
    yaw = float(S.get("yaw", 0.0) or 0.0)
    try:
        cr = S["pc"].player_camera_manager.get_camera_rotation(); yaw = cr.yaw
    except Exception: pass
    ziel_l = -2.25 + 0.95 * mx + 0.35 * my + 0.55 * math.sin(math.radians(yaw))
    kk = 90.0; G["licht_v"] += (kk * (ziel_l - G["licht"]) - 2 * math.sqrt(kk) * 0.75 * G["licht_v"]) * dt; G["licht"] += G["licht_v"] * dt
    bewegung = 0.0
    # Panels: Feder -> Deckkraft, Skala, Versatz; Rechteck für die Linse
    rects = []
    for n, P in PANELE.items():
        x, v = feder(n, ziele[n], dt)
        bewegung = max(bewegung, abs(v))
        a = max(0.0, min(1.0, x * 1.5))
        deck(n, a)
        if a <= 0.0: continue
        sk = 0.90 + 0.10 * x if ziele[n] > 0.5 else 0.94 + 0.06 * x
        ty = (1.0 - x) * (18.0 if P["a"][1] < 0.5 else -18.0 if P["a"][1] > 0.5 else 22.0)
        wd = w(n)
        key = (round(sk, 4), round(ty, 2))
        if wd and G["pos"].get(n + "#t") != key:
            _f(wd.set_render_scale, unreal.Vector2D(sk, sk)); _f(wd.set_render_translation, unreal.Vector2D(0.0, ty)); G["pos"][n + "#t"] = key
        bw, bh = G["groesse"].get(n, P["s"])
        c0 = G.get("mitte", {}).get(n, P["c"])
        cx = P["a"][0] * VW + c0[0] * dpi; cy = P["a"][1] * VH + (c0[1] + ty) * dpi
        hw, hh = bw * 0.5 * sk * dpi, bh * 0.5 * sk * dpi
        rects.append(((cx - hw) / VW, (cy - hh) / VH, (cx + hw) / VW, (cy + hh) / VH, P["r"] * sk * dpi, a))
        G["rect_" + n] = (cx - hw, cy - hh, sk * dpi)
    # Abdunklung hinter dem Inventar
    ia = max(0.0, min(1.0, G["fed"]["GB"][0])) if inv or G["fed"]["GB"][0] > 0.001 else 0.0
    deck("G_Grund", ia * 0.9)
    # MPC: Licht + Linsen
    gl = float(S.get("brille_glitch", 0.0) or 0.0)
    mpc("Licht", (G["licht"], 1.0 + min(0.8, bewegung * 0.25), gl * (1.0 if inv else 0.0), round(jetzt % 1000.0, 1)))
    k = dpi
    mpc("Linse", (len(rects), 0, 0, 0))
    for i, (x0, y0, x1, y1, r, a) in enumerate(rects[:8]):
        mpc("R%d" % i, (x0, y0, x1, y1)); mpc("Q%d" % i, (r, LINSE["versatz"] * k, LINSE["band"] * k, a))
    linse_blendable(S, True)
    # Inhalte
    if inv or G["fed"]["GB"][0] > 0.01:
        D = daten_brille(S)
        brille_zeichnen(S, D, dt)
        ausruestung_zeichnen(S, mc, klick and inv)
        kopf_zeichnen(S)
    if G.get("konto") or G.get("konto_neu") or G["fed"]["GK"][0] > 0.001:
        konto_zeichnen(S, dt, G["fed"]["GK"][0])
    _messen(t0, True)


def _messen(t0, offen):
    """eigene Zeitmessung (ms) -> Saved/glas_profil.txt alle 600 Bilder, getrennt nach offen / zu"""
    s = (time.perf_counter() - t0) * 1000.0
    k = "offen" if offen else "zu"
    m = G.setdefault("prof", {"offen": [0.0, 0, 0.0], "zu": [0.0, 0, 0.0]})[k]
    m[0] += s; m[1] += 1; m[2] = max(m[2], s)
    if m[1] >= 600:
        try:
            import os
            open(os.path.join(K.PROJ, "Saved", "glas_profil.txt"), "a", encoding="utf-8").write(
                "%s  %-5s  mittel %.3f ms  max %.3f ms  (%d Bilder)\n" % (time.strftime("%H:%M:%S"), k, m[0] / m[1], m[2], m[1]))
        except Exception: pass
        G["prof"][k] = [0.0, 0, 0.0]


def menue(S):
    """Startbildschirm: alles aus (ohne Animation)"""
    if not G.get("ui"): return
    for n in PANELE:
        G["fed"][n] = [0.0, 0.0]; deck(n, 0.0)
    deck("G_Grund", 0.0); mpc("Linse", (0, 0, 0, 0)); linse_blendable(S, False)


def sitzung_ende():
    G.clear()
