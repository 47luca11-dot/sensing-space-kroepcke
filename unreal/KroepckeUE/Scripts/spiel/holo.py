# Hologramm-Modus der Stadt (Taste Ö, 05.12.): Postprocess M_PP_Holo (Kanten, Code, Punkte, Lookwechsel, Glitch) und Anvisieren
# mit punktierter Umrandung (Custom Stencil 7), Eckklammern und einem Steckbrief neben dem Objekt. Der Anteil kommt aus splats.SP["ho"].
# Shader: GS_Test/Scripts/holo_pp.py, MPC_Holo: V0 = (Anteil, Zeit, Glitch, Seed), V1 = Ziel-Rechteck (u0, v0, u1, v1), V2 = (aktiv, Typ, Panel-u, Panel-v)
import unreal, math, random, re, sys, time, os, json
K = None
HO = {}
STENCIL = 7
NAMEN = [  # Teil des Actor-/Mesh-Namens -> (Name, Typ, Zusatzzeilen)
    ("cafe_kroepcke", "CAFÉ KRÖPCKE", "PAVILLON · GASTRONOMIE", ["DACH  KUPFER, PATINIERT"]),
    ("moevenpick", "MÖVENPICK", "GASTRONOMIE", []),
    ("kiosk", "KIOSK KRÖPCKE", "VERKAUF · ARKADE", []),
    ("uhr", "KRÖPCKE-UHR", "STADTMÖBEL · ZEITGEBER", ["BAUJAHR 1977 (NACHBAU)"]),
    ("oper", "OPERNHAUS", "KULTURBAU", ["ARCH.  G. L. F. LAVES"]),
    ("bambus", "PFLANZKÜBEL", "VEGETATION · BAMBUS", []),
    ("baum", "STADTBAUM", "VEGETATION", []),
    ("taube", "STADTTAUBE", "COLUMBA LIVIA F. DOMESTICA", []),
    ("roller", "BOLT E-SCOOTER", "MIKROMOBILITÄT", ["VMAX  20 KM/H", "AKKU  82 %"]),
    ("laterne", "STRASSENLEUCHTE", "STADTMÖBEL · LICHT", []),
    ("bank", "SITZBANK", "STADTMÖBEL", []),
    ("poller", "POLLER", "STADTMÖBEL", []),
]


# 14.12. (Luca: wie die alte Browser-Punktwolke, sehr dunkel, bläulich, „viele kleine Punkte“) + nachts (Referenz holo_tracking_referenz.mp4,
# „Hitboxen wie eine Debug-Ansicht der Engine“): M_PP_Holo3 aus GS_Test/Scripts/effekte_bau.py (v3) mit eigener MPC_Holo3:
# feine dunkelblaue Punktwolke + weiße Tracking-Kästchen, Hitboxen (Glieder der Figuren an den Knochen, Figuren, Drohnen, Kiosk, Türen ...),
# Verbindungslinien, Pixelschrift-Beschriftungen, versetzte Bildkacheln, ausgebrannte Weißflächen. Die Hitboxen kommen von hier (HB, bis 40).
# Flackern (Brille verschlissen): flackern(S, dauer) -> Code-Ansicht blitzt kurz auf; S["holo_flacker"], S["holo_flacker_ende"] (time.time()).
EFFEKTE = "/Game/Spiel/Effekte/v7"
# 16.12. (Luca: Rechtecke „viel zu viel“, „flackert viel zu stark“, „zurück zu dem Punktwolken-Look von damals aus dem Browser“, bläulich
# leuchtend, Figur plastisch mit Spur aus ihrer Punktwolke): M_PP_Holo4 + M_GS2H_<Name> aus GS_Test/Scripts/holo4_bau.py. Fehlen die Assets,
# läuft der alte Stand (Holo3) weiter. Alle Regler stehen in HOLO4_LOOK und wirken sofort.
HOLO4 = "/Game/Spiel/Holo4/v13"; GS2H = "/Game/Figuren/_Splat/GS2H/v13"
# Abend 16.12. (Luca: „nur eine Textur auf den Meshes ... es sollen tatsächlich Punkte sein, die im Raum schweben, so wie damals im Browser“): die Stadt
# besteht im Holo-Modus aus 15 Mio echten 3D-Punkten (Level L_HoloPunkte, M_HoloPunkt, GS_Test/Scripts/holo5_punkte.py), die Meshes sind schwarz
# (M_PP_HoloLeer). NPCs, Tauben, Drohnen, Roller bekommen Stencil 5 und sehen aus wie die Hauptfigur.
HOLO4_LOOK = dict(punkt=0.42, punkt_px=0.55, schein=0.30, durchblick=0.10,  # V28: halbe Punktgröße cm, kleinste halbe Größe px, Schein, Punkte hinter Wänden
                  abstand=5.0, haufen=0.8, lose=0.05, schweben=0.9,      # V29: Punktabstand px (kleiner = dichter, teurer), Klumpen, Anteil loser Punkte, Schweben cm
                  leuchten=0.45, weit=0.55, reichweite=17000.0, dicke=4.0, # V30: Helligkeit, Helligkeit in 120 m, Sichtweite cm, Dicke der Flächen cm
                  hell=1.35,                                            # V4: Verstärkung der Punkte im Bild (Farbe nach Helligkeit)
                  nah=9.0, rest=0.02,                                    # V33: ohne Scan sichtbar: Umkreis m, Anteil vereinzelter Punkte dahinter. Den Rest deckt F auf (scan.py)
                  kapsel_grund=0.35, kapsel_tag=3.0,                     # V34: Dachkapseln (rot) mit der Scan-Brille: Helligkeit ohne Scan, Verstärkung bei Tageslicht
                  zelle=6.0, radius=0.85, dichte=0.65, klumpen=1.0, grund=0.22, gluehen=0.30, echtfarbe=0.0,   # ungenutzt seit v5
                  ferne=0.50, atmen=0.05, kanten=0.0, schimmer=0.0,      # V5: gezeichnete Umrisse/Flächen aus (Luca: alles aus Punkten, keine Konturen)
                  koerper=1.1, rand=0.75, linien=0.35, licht=0.95,       # V6 Figur: Körper, Randleuchten, Höhenlinien, Licht von links oben
                  rahmen=0.16,                                           # Deckkraft der Objekt-Ecken (0 = keine)
                  spur=0.8, spur_s=1.1, spur_m=2.4, spur_punkt=0.6, spur_wehen=16.0)   # Spur: Menge, Dauer s, höchstens m, Punkt cm, Verwehen cm
NRAHMEN = 6
PUNKTE = dict(zelle=2.6, radius=0.62, dichte=1.0, kanten=0.10,          # V3: Zelle px, Punkt-Radius px, Dichte, Kanten
              grund=0.0, belichtung=1.9, saettigung=0.32, gamma=0.85,   # V4: Grundhelligkeit, uExpo, uSat, uGamma
              rausch_lo=0.45, rausch_amp=0.8, flacker_hz=7.0, flacker=0.35,  # V5: uNoiseLo, uNoiseAmp, Flackern
              tracking=0.75, weiss=0.35, kacheln=1.0, linien=1.0)        # V6: Tracking-Dichte, Weißflächen, Bildkacheln, Linien
NBOX = 40
OBJ_WORTE = ("kiosk", "uhr", "cafe", "moevenpick", "laterne", "bank", "poller", "roller", "tuer", "door", "bambus", "baum", "ampel", "schild", "tram", "bahn")


def vorrat(V):
    V["mpc_holo"] = V["m_pp_holo"] = None
    ex = unreal.EditorAssetLibrary.does_asset_exist
    for n in K.NAMEN: V[(n, "m_gs2h")] = unreal.load_asset(GS2H + "/M_GS2H_" + n) if ex(GS2H + "/M_GS2H_" + n) else None
    for mp, mm in ((HOLO4 + "/MPC_Holo4", HOLO4 + "/M_PP_Holo4"), (EFFEKTE + "/MPC_Holo3", EFFEKTE + "/M_PP_Holo3"), ("/Game/Spiel/Holo/MPC_Holo", "/Game/Spiel/Holo/M_PP_Holo")):
        if mp.startswith(HOLO4) and not (ex(mp) and ex(mm)): continue
        try: V["mpc_holo"] = unreal.load_asset(mp); V["m_pp_holo"] = unreal.load_asset(mm)
        except Exception: V["mpc_holo"] = V["m_pp_holo"] = None
        if V["mpc_holo"] and V["m_pp_holo"]: break
    V["holo3"] = bool(V["m_pp_holo"] and V["m_pp_holo"].get_name() == "M_PP_Holo3")
    V["holo_leer"] = unreal.load_asset(HOLO4 + "/M_PP_HoloLeer") if ex(HOLO4 + "/M_PP_HoloLeer") else None
    V["holo_glas"] = unreal.load_asset(HOLO4 + "/M_HoloGlasWeg") if ex(HOLO4 + "/M_HoloGlasWeg") else None
    V["holo_koerper"] = unreal.load_asset(HOLO4 + "/M_HoloKoerper") if ex(HOLO4 + "/M_HoloKoerper") else None
    V["holo4"] = bool(V["m_pp_holo"] and V["m_pp_holo"].get_name() == "M_PP_Holo4")


def punkte_mpc(S, P=None):
    """Look (PUNKTE) in MPC_Holo3 V3..V6"""
    if K.V.get("holo4"):
        L = HOLO4_LOOK
        for n, kk in (("V3", ("zelle", "radius", "dichte", "klumpen")), ("V4", ("grund", "hell", "gluehen", "echtfarbe")),
                      ("V5", ("ferne", "atmen", "kanten", "schimmer")), ("V6", ("koerper", "rand", "linien", "licht")), ("V28", ("punkt", "punkt_px", "schein", "durchblick")),
                      ("V29", ("abstand", "haufen", "lose", "schweben")), ("V30", ("leuchten", "weit", "reichweite", "dicke"))): mpc(S, n, tuple(float(L[k_]) for k_ in kk))
        return
    if not K.V.get("holo3"): return
    P = P or PUNKTE
    for n, v in (("V3", (P["zelle"], P["radius"], P["dichte"], P["kanten"])), ("V4", (P["grund"], P["belichtung"], P["saettigung"], P["gamma"])),
                 ("V5", (P["rausch_lo"], P["rausch_amp"], P["flacker_hz"], P["flacker"])), ("V6", (P["tracking"], P["weiss"], P["kacheln"], P["linien"]))):
        mpc(S, n, v)


def scan4(S, dt):
    """Scan-Wellen (Taste F, scan.py) für Punkte und Figuren: die letzten zwei, damit ein neuer Scan den alten nicht sofort löscht"""
    sc = K.modul("scan"); C = getattr(sc, "SC", {}) if sc else {}; W = HO.setdefault("wellen", [None, None]); t = float(C.get("t_scan", 999.0)); o = C.get("ort")
    if W[1]: W[1][1] += dt
    if o is not None:
        if W[0] and t < W[0][1]: W[1] = W[0]
        W[0] = [(o.x * 0.01, o.y * 0.01, o.z * 0.01), t]
    for n, w in (("V31", W[0]), ("V32", W[1])): mpc(S, n, (*w[0], min(w[1], 999.0)) if w else (0.0, 0.0, 0.0, 999.0))
    HO["nah"] = 60.0 if S.get("holo_flacker") else HOLO4_LOOK["nah"]           # kurzes Aufblitzen im Prolog zeigt mehr
    mpc(S, "V33", (HO["nah"], HOLO4_LOOK["rest"], float(getattr(sc, "HALTEN", 10.0)), 42.0))


def gescannt(S, x, y, z):
    """ist der Ort (cm) im Holo-Modus gerade zu sehen? (Nahkreis oder Scan)"""
    p = S["pawn"].get_actor_location(); d = lambda q: math.sqrt((x * 0.01 - q[0]) ** 2 + (y * 0.01 - q[1]) ** 2 + (z * 0.01 - q[2]) ** 2); H = float(getattr(K.modul("scan"), "HALTEN", 10.0))
    return d((p.x * 0.01, p.y * 0.01, p.z * 0.01)) < HO.get("nah", 9.0) or any(w and d(w[0]) < 140.0 and 0.0 < w[1] - d(w[0]) / 42.0 < H - 1.0 for w in HO.get("wellen", ()))


def flackern(S, dauer):
    """Code-Ansicht blitzt für dauer s auf (verschlissene Brille); andere Module lesen S["holo_flacker"] / S["holo_flacker_ende"]"""
    if not HO.get("ok"): return
    HO["fl_t"] = 0.0; HO["fl_dauer"] = max(0.05, float(dauer))
    S["holo_flacker"] = True; S["holo_flacker_ende"] = time.time() + HO["fl_dauer"]


def _flacker_wert(S, dt):
    if HO.get("fl_t") is None: return 0.0
    HO["fl_t"] += dt; t, d = HO["fl_t"], HO["fl_dauer"]
    if t >= d:
        HO["fl_t"] = None; S["holo_flacker"] = False; return 0.0
    if t < 0.12 or t > d - 0.1: return 1.0 if random.random() < 0.55 else 0.0          # Ein- und Ausschalten stottert
    return 1.0 if random.random() < 0.93 else 0.0


def start(S):
    HO.clear(); HO.update(gewicht=None, ziel=None, ziel_t=0.0, komps=[], panel=None, txt=None, tipp=0.0, text="", gl_n=4.0, gl_bis=0.0, gl_st=0.0, seed=random.random() * 100, ok=bool(K.V.get("mpc_holo") and K.V.get("m_pp_holo")),
              fl_t=None, fl_dauer=0.0)
    S["holo_flacker"] = False; S["holo_flacker_ende"] = 0.0
    HB.clear(); HB.update(slots=[dict(key=None) for _ in range(NBOX)], quellen={}, q_t=0.0, f_t=0.0, figs=[], objs=[], obj_iter=None, knochen={}, aus=False)
    if not HO["ok"]: K.log("Holo: Assets fehlen"); return
    pp = unreal.GameplayStatics.get_all_actors_of_class(S["welt"], unreal.PostProcessVolume)
    HO["ppv"] = next((v for v in pp if v.unbound), pp[0] if pp else None)
    gewicht(S, 0.0)
    if K.V.get("holo4"):
        try:
            g = unreal.LevelStreamingDynamic.load_level_instance(S["welt"], HOLO4 + "/L_HoloPunkte", unreal.Vector(0, 0, 0), unreal.Rotator(0, 0, 0)); HO["pkt_ls"] = g[0] if isinstance(g, tuple) else g
        except Exception as e: K.log("Holo-Punkte: Level fehlt", e)
        baeume_finden(S)


def gewicht(S, w):
    v = HO.get("ppv")
    if not v or HO.get("gewicht") == w: return
    st = v.settings; wb = st.weighted_blendables; arr = list(wb.array); m = K.V["m_pp_holo"]
    arr = [b for b in arr if not (b.object and b.object.get_name() in ("M_PP_Holo", "M_PP_Holo2", "M_PP_Holo3", "M_PP_Holo4", "M_PP_HoloLeer"))]
    if w > 0:
        b = unreal.WeightedBlendable(); b.weight = w; b.object = m; arr.append(b)
        if K.V.get("holo4") and K.V.get("holo_leer"): b = unreal.WeightedBlendable(); b.weight = w; b.object = K.V["holo_leer"]; arr.append(b)
    if K.V.get("holo4"):                                               # Belichtung anhalten: die schwarze Stadt würde sie hochziehen (Blitz beim Ausschalten)
        if w > 0 and not HO.get("bel"):
            HO["bel"] = (st.override_auto_exposure_speed_up, st.auto_exposure_speed_up, st.override_auto_exposure_speed_down, st.auto_exposure_speed_down, unreal.SystemLibrary.get_console_variable_int_value("r.DepthOfFieldQuality"))
            st.override_auto_exposure_speed_up = st.override_auto_exposure_speed_down = True; st.auto_exposure_speed_up = st.auto_exposure_speed_down = 0.02
            unreal.SystemLibrary.execute_console_command(S["welt"], "r.DepthOfFieldQuality 0")
        elif w <= 0 and HO.get("bel"):
            st.override_auto_exposure_speed_up, st.auto_exposure_speed_up, st.override_auto_exposure_speed_down, st.auto_exposure_speed_down, q = HO.pop("bel")
            unreal.SystemLibrary.execute_console_command(S["welt"], "r.DepthOfFieldQuality %d" % q)
    wb.array = arr; st.weighted_blendables = wb; v.settings = st; HO["gewicht"] = w
    if w > 0: K.tiefe3(S["welt"])


def mpc(S, n, v): unreal.MaterialLibrary.set_vector_parameter_value(S["welt"], K.V["mpc_holo"], n, unreal.LinearColor(*v))


def tick(S, dt):
    if not HO.get("ok"): return
    import sys
    sp = sys.modules.get("spiel.splats"); P = sp.SP if sp else {}
    a = 0.0 if S.get("menue") else float(P.get("ho", 0.0))
    fl = 0.0 if S.get("menue") else _flacker_wert(S, dt)
    voll = a > 0.0                                                    # richtige Code-Ansicht (Ö); beim Flackern nur das Bild
    a = max(a, fl)
    gewicht(S, 1.0 if (a > 0 or HO.get("fl_t") is not None) else 0.0)
    if a <= 0:
        if HO.get("ziel"): ziel_setzen(S, None)
        panel_zeigen(S, False)
        if HO.get("fl_t") is not None: mpc(S, "V0", (0.0, float(P.get("ht", 0.0)) % 1000.0, 0.0, HO["seed"]))
        if not HB.get("aus"): _hb_leeren(S)
        if K.V.get("holo4"): figur4(S, False); punkte5(S, False); licht5(S, False)
        return
    if K.V.get("holo4"): return tick4(S, dt, P, a, fl, voll)
    t = float(P.get("ht", 0.0))
    w = _verschleiss(S)                                               # verschlissene Brille: öfter Glitch
    if t > HO["gl_n"]: HO["gl_bis"] = t + random.uniform(0.05, 0.22 + 0.3 * w); HO["gl_st"] = random.uniform(0.2, 0.65 + 0.3 * w); HO["gl_n"] = t + random.uniform(4.5, 12.0) * (1.0 - 0.7 * w)
    g = max(HO["gl_st"] if t < HO["gl_bis"] else 0.0, P.get("ho_wert", (0, 0, 1, 0))[3] * 0.7)
    if fl > 0 and not voll: g = max(g, 0.35)
    mpc(S, "V0", (a, t % 1000.0, g, HO["seed"]))
    try: punkte_mpc(S)
    except Exception as e: K.log("Holo-Punkte", e)
    try: hitboxen(S, dt)
    except Exception as e: K.log("Holo-Hitboxen", e); _hb_leeren(S)
    if not voll:
        if HO.get("ziel"): ziel_setzen(S, None)
        panel_zeigen(S, False); mpc(S, "V2", (0, 0, 0, 0)); return
    HO["ziel_t"] -= dt
    if HO["ziel_t"] <= 0:
        HO["ziel_t"] = 0.12
        try: ziel_suchen(S)
        except Exception as e: K.log("Holo-Ziel", e)
    try: ziel_zeichnen(S, dt, t)
    except Exception as e: K.log("Holo-Zeichnen", e); HO["ziel"] = None


# ---------- Anvisieren ----------
def _name(a):
    n = a.get_actor_label() if hasattr(a, "get_actor_label") else a.get_name()
    try:
        c = a.get_component_by_class(unreal.StaticMeshComponent); m = c.get_editor_property("static_mesh") if c else None
        if m: n += " " + m.get_name()
    except Exception: pass
    return n


def ziel_suchen(S):
    cm = unreal.GameplayStatics.get_player_camera_manager(S["welt"], 0); c = cm.get_camera_location(); f = cm.get_camera_rotation().get_forward_vector()
    ign = [S["pawn"]] + [g["a"] for g in __import__("sys").modules["spiel.splats"].SP.get("gs", {}).values()]
    h = unreal.SystemLibrary.line_trace_single(S["welt"], c, unreal.Vector(c.x + f.x * 6000, c.y + f.y * 6000, c.z + f.z * 6000), unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, False, ign, unreal.DrawDebugTrace.NONE, True)
    a = None
    if h:
        t = h.to_tuple()
        if t[0] and t[9]:
            a = t[9]; o, e = a.get_actor_bounds(True)
            if K.V.get("holo4") and not gescannt(S, t[5].x, t[5].y, t[5].z): a = None                    # Ungescanntes lässt sich nicht anvisieren
            elif max(e.x, e.y) > 2600 or e.z < 8: a = None                                   # Gelände, Bodenplatten und ganze Kacheln nicht
    if a is None or HO.get("ziel") is None or a.get_path_name() != HO["ziel"].get_path_name(): ziel_setzen(S, a)


def ziel_setzen(S, a):
    for k in HO["komps"]:
        try: k.set_render_custom_depth(False); k.set_custom_depth_stencil_value(0)
        except Exception: pass
    HO["komps"] = []; HO["ziel"] = a
    if a is None: return
    for k in a.get_components_by_class(unreal.PrimitiveComponent):
        try:
            if k.is_visible() and not getattr(k, "render_custom_depth", False): k.set_render_custom_depth(True); k.set_custom_depth_stencil_value(STENCIL); HO["komps"].append(k)
        except Exception: pass
    HO["text"] = steckbrief(S, a); HO["tipp"] = 0.0


def steckbrief(S, a):
    roh = _name(a); kl = roh.lower(); name, typ, extra = None, "BAUWERK", []
    for k, n, t, x in NAMEN:
        if k in kl or (k == "roller" and any(str(q) == "SpielRoller" for q in a.tags)): name, typ, extra = n, t, list(x); break
    if name is None:
        b = re.sub(r"(StaticMeshActor_\d+|_nah_\w+|_nocol|_noshadow)", "", roh.split(" ")[0]).replace("_", " ").strip()
        name = re.sub(r"([a-zäöüß])(\d)", r"\1 \2", b).upper()[:26] or "OBJEKT"
    o, e = a.get_actor_bounds(True); p = S["pawn"].get_actor_location(); dist = math.sqrt((o.x - p.x) ** 2 + (o.y - p.y) ** 2 + (o.z - p.z) ** 2) / 100
    mats = []
    for k in a.get_components_by_class(unreal.MeshComponent):
        for m in (k.get_materials() or [])[:6]:
            if not m: continue
            n = re.sub(r"^(MI_PBR_|MI_GLAS_|MI_|M_)", "", m.get_name()); n = re.sub(r"^(Cafe_|Glas_)", "", n).split("_")[0].upper()
            if n and n not in mats: mats.append(n)
    zeilen = ["[ OBJEKT ERFASST ]", "NAME   " + name, "TYP    " + typ, "ID     0x%06X" % (abs(hash(a.get_path_name())) % 0xFFFFFF), "DIST   %.1f M" % dist,
              "MASSE  %.1f x %.1f x %.1f M" % (e.x * 2 / 100, e.y * 2 / 100, e.z * 2 / 100)]
    if mats: zeilen.append("MAT    " + " / ".join(mats[:3]))
    zeilen += extra + ["POS    %d / %d" % (round(o.x / 100), round(o.y / 100)), "SCAN   ||||||||||  OK"]
    return "\n".join(zeilen)


def _panel(S):
    if HO.get("panel"): return True
    if HO.get("panel_fehler"): return False                       # nicht jeden Frame neu versuchen (Tester 7: 669 Fehlerzeilen)
    try:
        import sys
        hm = sys.modules.get("spiel.hud"); H = hm.H
        wurzel = hm.w("ZielText").get_parent()
        bo = unreal.new_object(unreal.Border, outer=H["w"]); tb = unreal.new_object(unreal.TextBlock, outer=H["w"])
        bo.set_brush_color(unreal.LinearColor(0.0, 0.0, 0.0, 0.62)); bo.set_padding(unreal.Margin(10, 8, 12, 8)); bo.set_content(tb)
        f = tb.get_editor_property("font")
        try: f.set_editor_property("font_object", unreal.load_asset("/Engine/EngineFonts/DroidSansMono"))
        except Exception as e: K.log("Holo-Schrift", e)
        f.set_editor_property("size", 10); tb.set_font(f)
        fc = unreal.SlateColor(); fc.set_editor_property("specified_color", unreal.LinearColor(0.93, 0.96, 1.0, 1.0)); tb.set_color_and_opacity(fc)
        sl = wurzel.add_child_to_canvas(bo); sl.set_auto_size(True); sl.set_z_order(50)
        HO.update(panel=bo, txt=tb, slot=sl, wurzel=wurzel); return True
    except Exception as e:
        K.log("Holo-Panel", e); HO["panel"] = False; HO["panel_fehler"] = True; return False


def panel_zeigen(S, an):
    if HO.get("panel") and HO.get("panel_an") != an:
        HO["panel"].set_visibility(unreal.SlateVisibility.HIT_TEST_INVISIBLE if an else unreal.SlateVisibility.COLLAPSED); HO["panel_an"] = an


def ziel_zeichnen(S, dt, t):
    a = HO.get("ziel")
    if a is None or not unreal.SystemLibrary.is_valid(a):
        mpc(S, "V2", (0, 0, 0, 0)); panel_zeigen(S, False); return
    o, e = a.get_actor_bounds(True); pc = S["pc"]; W = S["welt"]
    vs = unreal.WidgetLayoutLibrary.get_viewport_size(W); sk = unreal.WidgetLayoutLibrary.get_viewport_scale(W) or 1.0
    xs, ys = [], []
    for i in range(8):
        q = unreal.Vector(o.x + (e.x if i & 1 else -e.x), o.y + (e.y if i & 2 else -e.y), o.z + (e.z if i & 4 else -e.z))
        r = unreal.GameplayStatics.project_world_to_screen(pc, q, False)
        if isinstance(r, tuple): r = next((x for x in r if hasattr(x, "x")), None)
        if r is None: continue
        xs.append(r.x); ys.append(r.y)
    if len(xs) < 2: mpc(S, "V2", (0, 0, 0, 0)); panel_zeigen(S, False); return
    x0, x1 = max(0.0, min(xs)), min(vs.x, max(xs)); y0, y1 = max(0.0, min(ys)), min(vs.y, max(ys))
    if x1 - x0 < 4 or y1 - y0 < 4: mpc(S, "V2", (0, 0, 0, 0)); panel_zeigen(S, False); return
    if not _panel(S): return
    pw = 250 * sk; px_ = x1 + 28 * sk if x1 + 28 * sk + pw < vs.x else max(4.0, x0 - 28 * sk - pw); py_ = min(max(8.0, y0), vs.y - 200 * sk)
    HO["slot"].set_position(unreal.Vector2D(px_ / sk, py_ / sk))
    mpc(S, "V1", (x0 / vs.x, y0 / vs.y, x1 / vs.x, y1 / vs.y)); mpc(S, "V2", (1.0, 0.0, (px_ if px_ > x1 else px_ + pw) / vs.x, (py_ + 8 * sk) / vs.y))
    HO["tipp"] += dt; txt = HO["text"]; n = int(min(len(txt), HO["tipp"] * 140))
    s = txt[:n]
    if random.random() < (0.0 if K.V.get("holo4") else 0.06): s = "".join(ch if ch in "\n " or random.random() > 0.15 else random.choice("01") for ch in s)      # Text glitcht
    HO["txt"].set_text(unreal.Text(s + ("_" if n < len(txt) else "")))
    panel_zeigen(S, True)


def sitzung_ende():
    try:
        if HO.get("figur4") is not None: figur4(K.S, False)
        gewicht(K.S, 0.0); licht5(K.S, False); K.S["brille"] = 0.0; punkte5(K.S, False)
    except Exception: pass
    HO.clear(); HB.clear()


def _verschleiss(S):
    sc = K.modul("scan")
    try: return float(sc.verschleiss(S)) if sc and hasattr(sc, "verschleiss") else 0.0
    except Exception: return 0.0


# ---------- Hitboxen (14.12. nachts): echte Daten auf den Bildschirm projiziert, sehr unruhig ----------
HB = {}
GLIEDER = [  # Name, Knochen-Kandidaten (Rigify im UE-Import; Punkt -> Unterstrich)
    ("kopf", ("spine_006", "spine.006", "head", "Head")), ("hals", ("spine_004", "spine.004", "neck_01", "neck")),
    ("becken", ("spine", "pelvis", "hips", "Hips")), ("brust", ("spine_003", "spine.003", "spine_03", "chest")),
    ("oa_l", ("upper_arm_L", "upper_arm.L", "upperarm_l")), ("ua_l", ("forearm_L", "forearm.L", "lowerarm_l")), ("ha_l", ("hand_L", "hand.L", "hand_l")),
    ("oa_r", ("upper_arm_R", "upper_arm.R", "upperarm_r")), ("ua_r", ("forearm_R", "forearm.R", "lowerarm_r")), ("ha_r", ("hand_R", "hand.R", "hand_r")),
    ("os_l", ("thigh_L", "thigh.L", "thigh_l")), ("us_l", ("shin_L", "shin.L", "calf_l")), ("fu_l", ("foot_L", "foot.L", "foot_l")),
    ("os_r", ("thigh_R", "thigh.R", "thigh_r")), ("us_r", ("shin_R", "shin.R", "calf_r")), ("fu_r", ("foot_R", "foot.R", "foot_r")),
]
KASTEN = [("kopf", ("kopf", "+kopf")), ("rumpf", ("becken", "hals")), ("oa_l", ("oa_l", "ua_l")), ("ua_l", ("ua_l", "ha_l")),
          ("oa_r", ("oa_r", "ua_r")), ("ua_r", ("ua_r", "ha_r")), ("os_l", ("os_l", "us_l")), ("us_l", ("us_l", "fu_l")),
          ("os_r", ("os_r", "us_r")), ("us_r", ("us_r", "fu_r"))]


def _kamera(S):
    cm = unreal.GameplayStatics.get_player_camera_manager(S["welt"], 0)
    c = cm.get_camera_location(); r = cm.get_camera_rotation(); fov = cm.get_fov_angle()
    vs = unreal.WidgetLayoutLibrary.get_viewport_size(S["welt"])
    f, ri, u = r.get_forward_vector(), r.get_right_vector(), r.get_up_vector()
    th = math.tan(math.radians(max(5.0, fov)) * 0.5)
    return ((c.x, c.y, c.z), (f.x, f.y, f.z), (ri.x, ri.y, ri.z), (u.x, u.y, u.z), th, (vs.x / vs.y) if vs.y > 0 else 1.78)


def _proj(KM, p):
    c, f, r, u, th, asp = KM
    d = (p[0] - c[0], p[1] - c[1], p[2] - c[2]); x = d[0] * f[0] + d[1] * f[1] + d[2] * f[2]
    if x < 15.0: return None
    return (0.5 + 0.5 * (d[0] * r[0] + d[1] * r[1] + d[2] * r[2]) / (x * th), 0.5 - 0.5 * (d[0] * u[0] + d[1] * u[1] + d[2] * u[2]) / (x * th) * asp, x)


def _rechteck(KM, punkte, rand_cm=8.0, rand_px=3.0):
    pr = [q for q in (_proj(KM, p) for p in punkte) if q]
    if len(pr) < len(punkte) * 0.5 or not pr: return None
    xs = [q[0] for q in pr]; ys = [q[1] for q in pr]; x = min(q[2] for q in pr)
    mu = rand_cm / (2.0 * x * KM[4]); mv = mu * KM[5]
    mu = max(mu, rand_px / 1600.0); mv = max(mv, rand_px / 900.0)
    r = [min(xs) - mu, min(ys) - mv, max(xs) + mu, max(ys) + mv]
    if r[2] < 0.0 or r[0] > 1.0 or r[3] < 0.0 or r[1] > 1.0 or r[2] - r[0] > 1.6: return None
    return r


def _ecken(o, e):
    return [(o[0] + sx * e[0], o[1] + sy * e[1], o[2] + sz * e[2]) for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)]


def _knochen(mesh):
    """Gliedknochen je Skelett (gecacht)"""
    try: sk = mesh.get_skeletal_mesh_asset(); kk = sk.get_path_name() if sk else ""
    except Exception: kk = ""
    if kk in HB["knochen"]: return HB["knochen"][kk]
    m = {}
    for n, kand in GLIEDER:
        for b in kand:
            try:
                if mesh.does_socket_exist(b): m[n] = b; break
            except Exception: pass
    HB["knochen"][kk] = m; return m


def _quellen(S, KM):
    """alle Hitbox-Quellen: key -> Rechteck (u0, v0, u1, v1)"""
    q = {}
    jetzt = HB["q_t"]
    if jetzt <= 0.0 or not HB["figs"]:                                 # Figuren 1x je s neu suchen
        HB["q_t"] = 1.0; c = KM[0]
        figs = [(S["pawn"], S.get("mesh"))]
        try:
            for a in unreal.GameplayStatics.get_all_actors_of_class(S["welt"], unreal.Character):
                if a == S["pawn"]: continue
                l = a.get_actor_location(); dd = (l.x - c[0]) ** 2 + (l.y - c[1]) ** 2
                if dd < 4000.0 ** 2: figs.append((a, a.get_component_by_class(unreal.SkeletalMeshComponent), dd))
        except Exception as e: K.log("Holo-Figuren", e)
        HB["figs"] = [figs[0]] + [(a, m) for a, m, _ in sorted(figs[1:], key=lambda x: x[2])[:3]]
    for i, (a, mesh) in enumerate(HB["figs"]):
        try:
            if not unreal.SystemLibrary.is_valid(a): continue
            o, e = a.get_actor_bounds(True)
            r = _rechteck(KM, _ecken((o.x, o.y, o.z), (min(e.x, 60), min(e.y, 60), e.z)), 4.0)
            if r: q[("fig", i)] = r
            if not mesh: continue
            kn = _knochen(mesh)
            pos = {}
            for n, b in kn.items():
                v = mesh.get_socket_location(b); pos[n] = (v.x, v.y, v.z)
            if "kopf" in pos: pos["+kopf"] = (pos["kopf"][0], pos["kopf"][1], pos["kopf"][2] + 20.0)
            for n, (b0, b1) in KASTEN:
                if b0 in pos and b1 in pos:
                    r = _rechteck(KM, [pos[b0], pos[b1]], 9.0 if n != "rumpf" else 14.0)
                    if r: q[("glied", i, n)] = r
        except Exception: pass
    dm = sys.modules.get("spiel.drohnen")
    if dm and getattr(dm, "D", None):
        for d in dm.D.get("liste", []):
            if not d.get("bereit"): continue
            p = d.get("draw") or (d.get("x"), d.get("y"), d.get("z"))
            if (p[0] - KM[0][0]) ** 2 + (p[1] - KM[0][1]) ** 2 > 7000.0 ** 2: continue
            r = _rechteck(KM, _ecken(p, (55.0, 55.0, 22.0)), 3.0)
            if r: q[("drohne", d["i"])] = r
    c = KM[0]
    for i, (a, o, e) in enumerate(HB["objs"]):
        if (o[0] - c[0]) ** 2 + (o[1] - c[1]) ** 2 > 4500.0 ** 2: continue
        r = _rechteck(KM, _ecken(o, e), 3.0)
        if r and (r[2] - r[0]) < 0.9: q[("obj", i)] = r
    return q


def _objekte_suchen(S, n=250):
    """Kiosk, Uhr, Türen, Laternen ... nach Namen, schrittweise (das Level hat sehr viele Actors)"""
    if HB["obj_iter"] is None:
        try: HB["obj_alle"] = list(unreal.GameplayStatics.get_all_actors_of_class(S["welt"], unreal.StaticMeshActor)); HB["obj_iter"] = 0
        except Exception: HB["obj_iter"] = -1; return
    i0 = HB["obj_iter"]
    if i0 < 0: return
    al = HB["obj_alle"]
    for a in al[i0:i0 + n]:
        try:
            nm = _name(a).lower()
            if any(w in nm for w in OBJ_WORTE):
                o, e = a.get_actor_bounds(True)
                if max(e.x, e.y) < 1500 and e.z > 10: HB["objs"].append((a, (o.x, o.y, o.z), (e.x, e.y, e.z)))
        except Exception: pass
    HB["obj_iter"] = i0 + n if i0 + n < len(al) else -1
    if HB["obj_iter"] < 0: HB.pop("obj_alle", None); K.log("Holo: %d Objekte mit Hitbox" % len(HB["objs"]))


def hitboxen(S, dt):
    if not K.V.get("holo3"): return
    HB["aus"] = False
    _objekte_suchen(S)
    HB["q_t"] -= dt; HB["f_t"] -= dt
    if HB["f_t"] <= 0.0 or not HB["quellen"]:                          # Ziele 20x je s (dazwischen hinken die Kästen hinterher)
        HB["f_t"] = 0.05; HB["quellen"] = _quellen(S, _kamera(S))
    Q = HB["quellen"]; sl = HB["slots"]
    belegt = {s_["key"] for s_ in sl if s_["key"] is not None}
    frei = [s_ for s_ in sl if s_["key"] is None]
    neu = [k_ for k_ in Q if k_ not in belegt]
    random.shuffle(neu)
    for k_ in neu:                                                     # neue Quellen: Kästen tauchen auf
        if not frei: break
        s_ = frei.pop(); s_.clear(); s_.update(key=k_, cur=list(Q[k_]), t=0.0, k=random.uniform(6.0, 24.0), frz=0.0, infl=1.0, inf_t=0.0,
                                               jit=(0.0, 0.0), jit_t=0.0, vis=True, tot=None, um=None, um_t=0.0)
    vs = unreal.WidgetLayoutLibrary.get_viewport_size(S["welt"]); px = (1.0 / max(vs.x, 1.0), 1.0 / max(vs.y, 1.0))
    keys = list(Q)
    for i, s_ in enumerate(sl):
        k_ = s_["key"]
        if k_ is None: mpc(S, "V%d" % (8 + i), (1, 1, 0, 0)); continue
        s_["t"] += dt
        if k_ not in Q and s_["tot"] is None: s_["tot"] = 0.0
        if s_["tot"] is not None:                                      # Quelle weg: Kasten fällt zusammen und stirbt
            s_["tot"] += dt
            if s_["tot"] > 0.18: s_["key"] = None; mpc(S, "V%d" % (8 + i), (1, 1, 0, 0)); continue
            c = s_["cur"]; mx, my = (c[0] + c[2]) * 0.5, (c[1] + c[3]) * 0.5; f = 1.0 - s_["tot"] / 0.18
            c = [mx + (c[0] - mx) * f, my + (c[1] - my) * (1 + f) * 0.5, mx + (c[2] - mx) * f, my + (c[3] - my) * (1 + f) * 0.5]
            mpc(S, "V%d" % (8 + i), tuple(c) if random.random() < 0.7 else (1, 1, 0, 0)); continue
        if s_["um"] is None and keys and random.random() < dt * 0.12:  # springt kurz auf ein anderes Ziel
            s_["um"] = random.choice(keys); s_["um_t"] = random.uniform(0.12, 0.35)
        if s_["um"] is not None:
            s_["um_t"] -= dt
            if s_["um_t"] <= 0 or s_["um"] not in Q: s_["um"] = None
        tgt = Q[s_["um"] if s_["um"] is not None else k_]
        if s_["frz"] > 0: s_["frz"] -= dt                              # hängt kurz und holt dann auf
        else:
            if random.random() < dt * 0.5: s_["frz"] = random.uniform(0.08, 0.4)
            kk = min(1.0, dt * (s_["k"] * (2.5 if s_["t"] < 0.3 else 1.0)))
            s_["cur"] = [c + (g - c) * kk for c, g in zip(s_["cur"], tgt)]
        s_["jit_t"] -= dt
        if s_["jit_t"] <= 0: s_["jit_t"] = random.uniform(0.04, 0.12); s_["jit"] = (random.uniform(-1.5, 1.5) * px[0], random.uniform(-1.5, 1.5) * px[1])
        s_["inf_t"] -= dt
        if s_["inf_t"] <= 0:
            s_["infl"] = 1.0
            if random.random() < dt * 1.2: s_["infl"] = random.uniform(0.82, 1.4); s_["inf_t"] = random.uniform(0.06, 0.22)
        if s_["t"] < 0.16: s_["vis"] = random.random() < 0.5                       # Einschalten stottert
        elif random.random() < dt * 2.0: s_["vis"] = False
        else: s_["vis"] = s_["vis"] or random.random() < 0.6
        c = s_["cur"]; mx, my = (c[0] + c[2]) * 0.5 + s_["jit"][0], (c[1] + c[3]) * 0.5 + s_["jit"][1]
        hx, hy = (c[2] - c[0]) * 0.5 * s_["infl"], (c[3] - c[1]) * 0.5 * s_["infl"]
        mpc(S, "V%d" % (8 + i), (mx - hx, my - hy, mx + hx, my + hy) if s_["vis"] else (1, 1, 0, 0))
    mpc(S, "V7", (float(NBOX), 0, 0, 0))


def _hb_leeren(S):
    if K.V.get("holo4") and HB:
        for i in range(NRAHMEN): mpc(S, "V%d" % (14 + i), (0, 0, 0, 0))
        HB["r4"] = {}; HB["aus"] = True; return
    if not K.V.get("holo3") or not HB: return
    for i in range(NBOX): mpc(S, "V%d" % (8 + i), (1, 1, 0, 0))
    for s_ in HB.get("slots", []): s_["key"] = None
    HB["aus"] = True


# ---------- Holo 4 (16.12.): ruhige blaue Punktwolke ----------
def tick4(S, dt, P, a, fl, voll):
    t = float(P.get("ht", 0.0)); w = _verschleiss(S)
    if t > HO["gl_n"]:                                                 # selten und kurz; verschlissene Brille etwas öfter
        HO["gl_bis"] = t + random.uniform(0.05, 0.14); HO["gl_st"] = random.uniform(0.15, 0.30 + 0.15 * w); HO["gl_n"] = t + random.uniform(28.0, 60.0) * (1.0 - 0.5 * w)
    g = HO["gl_st"] if t < HO["gl_bis"] else 0.0
    if 0.0 < a < 1.0: g = max(g, 0.25)                                 # beim Umschalten
    mpc(S, "V0", (a, t % 1000.0, min(g, 0.8), HO["seed"]))
    for f, arg in ((punkte_mpc, (S,)), (scan4, (S, dt)), (punkte5, (S, True)), (licht5, (S, voll and a >= 0.999)), (figur4, (S, True)), (spur4, (S, dt)), (rahmen4, (S, dt))):
        try: f(*arg)
        except Exception as e:
            if not HO.get("f4_" + f.__name__): HO["f4_" + f.__name__] = True; K.log("Holo4", f.__name__, e)      # einmal melden, nicht jedes Bild
    if not voll:
        if HO.get("ziel"): ziel_setzen(S, None)
        panel_zeigen(S, False); mpc(S, "V2", (0, 0, 0, 0)); return
    HO["ziel_t"] -= dt
    if HO["ziel_t"] <= 0:
        HO["ziel_t"] = 0.12
        try: ziel_suchen(S)
        except Exception as e: K.log("Holo-Ziel", e)
    try: ziel_zeichnen(S, dt, t)
    except Exception as e: K.log("Holo-Zeichnen", e); HO["ziel"] = None


def _splat_actoren(S):
    for a in unreal.GameplayStatics.get_all_actors_with_tag(S["welt"], "SpielSplat2"):
        n = next((str(q)[9:] for q in a.tags if str(q).startswith("SplatFig_")), None)
        if a.static_mesh_component: yield n, a.static_mesh_component


def figur4(S, an):
    """Splat-Material der Figuren gegen M_GS2H tauschen; Ausrüstung und Mesh-Figuren (Mech) mit Stencil 5 als Figur markieren. an=False: zurück"""
    F = HO.get("figur4"); ds = sys.modules.get("spiel.datensturm"); sturm = getattr(ds, "DS", {}) if ds else {}
    if an and F is None:
        F = HO["figur4"] = dict(mat=[], teile=[], mt=0.0, fig=None)
        if not sturm.get("figur"):                                     # im Punktwolken-Sturm trägt die Figur schon dessen Material
            bild = os.path.join(unreal.SystemLibrary.get_project_directory(), "Import", "Splat", "gs2")
            for n, c in _splat_actoren(S):
                m = K.V.get((n, "m_gs2h"))
                if not m: continue
                try: J = json.load(open(os.path.join(bild, "GS2_%s.json" % n), encoding="utf-8"))
                except Exception as e: K.log("Holo4 Figur ohne JSON", n, e); continue
                mid = unreal.MaterialLibrary.create_dynamic_material_instance(S["welt"], m)
                mid.set_scalar_parameter_value("NN", float(J["n"])); mid.set_scalar_parameter_value("ZR", float(J["zr"]))
                F["mat"].append((c, c.get_material(0), mid)); c.set_material(0, mid)
    if an:
        F["mt"] -= S.get("_dt", 0.016)
        if F["mt"] <= 0.0 or F["fig"] != S.get("figur"):               # 2x je s: neu angelegte Ausrüstung, Figurenwechsel
            F["mt"] = 0.5
            if F["fig"] != S.get("figur"): _teile_frei(F); F["fig"] = S.get("figur")
            ks = []
            sp = sys.modules.get("spiel.splats"); G = getattr(sp, "SP", {}).get("gs", {}).get(S.get("figur")) if sp else None
            if not (G and G.get("komp") is not None) and S.get("mesh"): ks.append(S["mesh"])
            am = sys.modules.get("spiel.ausruestung")
            if am: ks += [d["c"] for d in getattr(am, "A", {}).get("trage", {}).values() if d.get("c") and d.get("zeigen")]
            hat = F.setdefault("hat", {})
            for k_ in ks: _teil_dazu(F, hat, k_.get_path_name(), k_, k_ == S.get("mesh"))      # Figur ohne Splat (Mesh): Leuchtpunkte am Körper wie bei den NPCs
            _lebende(S, F, hat)
    elif F is not None:
        for c, alt, mid in F["mat"]:
            if sturm.get("figur"): sturm["figur"] = [(x, alt if x == c else m) for x, m in sturm["figur"]]     # der Sturm setzt nachher das richtige Material zurück
            elif unreal.SystemLibrary.is_valid(c): c.set_material(0, alt)
        _teile_frei(F); HO["figur4"] = None; HO["weg4"] = []


def _teil_dazu(F, hat, key, c, punkte, rot=False):
    """ein Mesh zum Hologramm machen (Stencil 5), punkte: dazu Leuchtpunkte am Körper (Overlay). Wer schon Custom Depth schreibt, bleibt, wie er ist:
    Splat-Figuren erkennt der Shader an ihrer Hülle"""
    if key in hat: return
    try:
        if not c.is_visible() or c.get_editor_property("render_custom_depth"): return
        c.set_render_custom_depth(True); c.set_custom_depth_stencil_value(4 if rot else 6 if punkte else 5); F["teile"].append(c); hat[key] = True
        if punkte and K.V.get("holo_koerper"): c.set_overlay_material(K.V["holo_koerper"]); F.setdefault("ueber", []).append(c)
    except Exception as e: hat[key] = False; K.log("Holo-Körper", e)


def _lebende(S, F, hat):
    """NPCs, Tauben, Drohnen und Roller in der Nähe erscheinen als Hologramm wie die Hauptfigur (Luca, 16.12.)"""
    p = S["pawn"].get_actor_location(); GS = unreal.GameplayStatics; t = time.time()
    nah = lambda x, y, r: (x - p.x) ** 2 + (y - p.y) ** 2 < r * r
    tm = sys.modules.get("spiel.tauben")
    for i, b in enumerate((getattr(tm, "T", {}) or {}).get("voegel", []) if tm else []):
        if ("t", i) not in hat and nah(b["x"], b["y"], 7000.0): _teil_dazu(F, hat, ("t", i), b["c"], True)
    if t > F.get("leute_t", 0.0):                                      # Liste nur alle 3 s holen (>1300 Actors)
        F["leute_t"] = t + 3.0; F["leute"] = [a for kl in (unreal.SkeletalMeshActor, unreal.Character) for a in GS.get_all_actors_of_class(S["welt"], kl) if a != S["pawn"] and not a.actor_has_tag("SpielTaube")]
        F["roller"] = list(GS.get_all_actors_with_tag(S["welt"], "SpielRoller"))
    for L, r, kl, pk in ((F["leute"], 9000.0, unreal.SkeletalMeshComponent, True), (F["roller"], 5000.0, unreal.StaticMeshComponent, False)):
        for a in L:
            if not unreal.SystemLibrary.is_valid(a): continue
            q = a.get_actor_location()
            if not nah(q.x, q.y, r) or a.get_editor_property("hidden"): continue
            for c in a.get_components_by_class(kl)[:6]: _teil_dazu(F, hat, c.get_path_name(), c, pk and not a.actor_has_tag("SpielAusruestung"))
    dm = sys.modules.get("spiel.drohnen")
    for d in (getattr(dm, "D", {}) or {}).get("liste", []) if dm else []:
        c = d["c"].get("koerper") if d.get("bereit") and d.get("c") else None
        if c: _teil_dazu(F, hat, ("d", d["i"]), c, False, True)               # Drohnen gibt es nur mit Brille -> rot
    for d in ((getattr(sys.modules.get("spiel.prolog"), "PR", {}) or {}).get("brillen") or {}).values():      # Brillen der NPCs: in NOON unsichtbar -> rot
        if d.get("an") and unreal.SystemLibrary.is_valid(d["g"]):
            for c in d["g"].get_components_by_class(unreal.MeshComponent): _teil_dazu(F, hat, c.get_path_name(), c, False, True)


# 17.12. gemessen: r.Lumen.DiffuseIndirect.Allow und r.ShadowQuality halten das Bild beim Umschalten je 100-190 ms an -> bleiben an
LICHT_AUS = ("r.Lumen.Reflections.Allow", "r.VolumetricFog")


def licht5(S, an):
    """Im Holo-Modus ist die Stadt schwarz: Lumen, Nebel und Schatten aus spart ~5 ms je Bild (gemessen 16.12.). Beim Ausschalten sofort wieder an, noch während der Überblendung"""
    if an == bool(HO.get("lumen")) or (an and S.get("holo_flacker")): return      # kurzes Aufblitzen: nicht umschalten, jeder Wechsel hält das Bild kurz an
    namen = LICHT_AUS; SL = unreal.SystemLibrary
    if an:
        HO["lumen"] = [(n, SL.get_console_variable_int_value(n)) for n in namen]
        for n in namen: SL.execute_console_command(S["welt"], n + " 0")
    else:
        for n, v in HO.pop("lumen"): SL.execute_console_command(S["welt"], "%s %d" % (n, v))


def baeume_finden(S):
    L = HO["baum"] = []
    for o in unreal.ObjectIterator(unreal.StaticMeshComponent):
        try:
            m = o.get_editor_property("static_mesh")
            if m and "/Baeume/" in m.get_path_name() and o.get_world() == S["welt"]: L.append(o)
        except Exception: pass
    K.log("Holo: Bäume", len(L))


def glas_finden(S):
    """alle Glas-Slots der Stadt (Eltern M_KroepckeGlas, im Datensturm M_KroepckeGlasSturm)"""
    L = HO["glas_slots"] = []
    for a in unreal.GameplayStatics.get_all_actors_of_class(S["welt"], unreal.StaticMeshActor):
        c = a.static_mesh_component
        for i in range(c.get_num_materials() if c else 0):
            m = c.get_material(i)
            if isinstance(m, unreal.MaterialInstance) and m.parent and m.parent.get_name().startswith("M_KroepckeGlas"): L.append((c, i))
    K.log("Holo: Glas-Slots", len(L))


def glas5(S, an):
    """Im Holo-Modus die echten Scheiben ausblenden: ihre Spiegelung löscht sonst die Punkte der Fenster (Luca 16.12.: Fenster sollen aus Punkten bestehen)"""
    weg = K.V.get("holo_glas"); T = HO.get("glas_weg")
    if an and T is None and weg and HO.get("glas_slots"):
        T = HO["glas_weg"] = []
        for c, i in HO["glas_slots"]:
            if unreal.SystemLibrary.is_valid(c): m = c.get_material(i); c.set_material(i, weg); T.append((c, i, m))
    elif not an and T is not None:
        HO["glas_weg"] = None
        for c, i, m in T:                                              # nur zurückstellen, was noch unseres ist (der Datensturm tauscht dieselben Slots)
            if unreal.SystemLibrary.is_valid(c) and c.get_material(i) == weg: c.set_material(i, m)


def pkt_bereit(S):
    """Punkte-Actors, Bäume und Glas-Slots einmal einsammeln (~0,8 s); der Prolog ruft es im Schwarzbild vor der Kapsel (prolog._kapsel_schritt)"""
    ls = HO.get("pkt_ls")
    if HO.get("pkt") is not None: return True
    if not ls or not ls.is_level_visible(): return False
    HO["pkt"] = list(unreal.GameplayStatics.get_all_actors_with_tag(S["welt"], "HoloPunkte")); HO["pkt_c"] = []
    for a in HO["pkt"]:
        for c in a.get_components_by_class(unreal.InstancedStaticMeshComponent): HO["pkt_c"].append((c, next((float(str(t)[1:]) for t in c.component_tags if str(t).startswith("R")), 0.0), a.actor_has_tag("HoloKapseln")))
    baeume_finden(S); glas_finden(S); K.log("Holo-Punkte bereit", len(HO["pkt"]), "Gruppen")
    return True


def punkte5(S, an):
    """echte 3D-Punkte ein-/ausblenden (Stadt nur im Holo-Modus, Dachkapseln auch mit der Scan-Brille) und nur so weit zeichnen, wie man gerade sieht"""
    ls = HO.get("pkt_ls"); br = float(S.get("brille") or 0.0) if not an and not S.get("menue") else 0.0; zu = (bool(an), bool(an) or br > 0.01)
    if not ls or (not zu[1] and HO.get("pkt_zu", (False, False)) == zu): return
    if HO.get("pkt") is None and not pkt_bereit(S): return
    nur_brille = zu[1] and not an
    if nur_brille:                                                     # Scan-Brille (N): nur die roten Kapseln über dem normalen Bild
        p = S["pawn"].get_actor_location(); punkte_mpc(S); scan4(S, S.get("_dt", 0.016)); mpc(S, "V0", (0.0, time.time() % 1000.0, 0.0, HO["seed"])); mpc(S, "V7", (0.0, p.x, p.y, p.z))
        mpc(S, "V30", (HOLO4_LOOK["leuchten"], HOLO4_LOOK["weit"], 22000.0, HOLO4_LOOK["dicke"]))
    mpc(S, "V34", (br, HOLO4_LOOK["kapsel_grund"], HOLO4_LOOK["kapsel_tag"], 0.0))
    if zu[1]:
        wach = any(w and w[1] < 15.0 for w in HO.get("wellen", ())); fov = unreal.GameplayStatics.get_player_camera_manager(S["welt"], 0).get_fov_angle()
        weit = 22000.0 if nur_brille else HOLO4_LOOK["reichweite"]; kk = (HOLO4_LOOK["abstand"], round(fov / 5.0), weit, wach or nur_brille, HO.get("nah", 9.0))
        if HO.get("pkt_k") != kk:
            HO["pkt_n"] = 12 if HO.get("pkt_k") else 999; HO["pkt_k"] = kk; Q = HO["pkt_q"] = []; f = 800.0 / math.tan(math.radians(max(20.0, fov + 3.0)) * 0.5)
            for c, rho, kap in HO["pkt_c"]:
                d = min(weit, 100.0 * f / (kk[0] * math.sqrt(max(rho, 1e-4))) * 1.2)
                if not kk[3]: d = min(d, 9000.0 if rho < 0.3 else kk[4] * 100.0 + 600.0)      # nichts gescannt: nur Nahkreis und vereinzelte Punkte
                d += 4500 if rho < 0.3 else 2300 if rho < 1.5 else 1200 if rho < 5 else 700; Q.append((rho, int(d), c))
            Q.sort(key=lambda q: q[0])                                 # hinten = dichte Punkte ganz nah, die zuerst
        # 17.12.: alle 174 Gruppen in einem Bild umzustellen hielt es ~100 ms an (Scan mit F); die Welle braucht ohnehin Zeit bis zu den fernen
        for _ in range(min(HO.get("pkt_n", 12), len(HO.get("pkt_q", ())))):      # erstes Mal (noch keine Sichtweiten): alle sofort
            _, d, c = HO["pkt_q"].pop()
            if unreal.SystemLibrary.is_valid(c): c.set_cull_distances(d, d)
    if HO.get("pkt_zu", (False, False)) != zu:
        HO["pkt_zu"] = zu
        for a in HO["pkt"]: a.set_actor_hidden_in_game(not zu[1 if a.actor_has_tag("HoloKapseln") else 0])
    if not S.get("holo_flacker"): glas5(S, an)                         # beim kurzen Aufblitzen nicht: der Tausch kostet einen Ruck
    if bool(HO.get("pkt_an")) != bool(an):
        HO["pkt_an"] = an
        if an:                                                         # Baum-Meshes weg: ihre Kronen verdecken die Punkte der gescannten Bäume (und kosten Zeit)
            HO["baum_weg"] = [c for c in HO.get("baum", []) if unreal.SystemLibrary.is_valid(c) and c.is_visible()]
            for c in HO["baum_weg"]: c.set_visibility(False)
        else:
            for c in HO.pop("baum_weg", []): c.set_visibility(True)


def _teile_frei(F):
    for k_ in F["teile"]:
        try: k_.set_render_custom_depth(not k_.get_editor_property("render_in_main_pass")); k_.set_custom_depth_stencil_value(0)      # unsichtbares Figuren-Mesh = Tiefenhülle einer Splat-Figur (splats.py): bleibt an
        except Exception: pass
    for k_ in F.pop("ueber", []):
        try: k_.set_overlay_material(None)
        except Exception: pass
    F["teile"] = []; F["hat"] = {}


def spur4(S, dt):
    """Lage der Figur der letzten Sekunde -> V20..V26; die Spurpunkte im Material bleiben dort stehen. Phase läuft mit 1/Lebensdauer"""
    L = HOLO4_LOOK; T = S["mesh"].get_world_transform(); p = T.translation; yaw = math.radians(T.rotation.rotator().yaw)
    z = HO["z4"] = HO.get("z4", 0.0) + dt; W = HO.setdefault("weg4", [])
    if W and (W[-1][1] - p.x) ** 2 + (W[-1][2] - p.y) ** 2 + (W[-1][3] - p.z) ** 2 > 400.0 ** 2: W.clear()      # versetzt (Aufzug, Teleport): keine Spur quer durch die Stadt
    W.append((z, p.x, p.y, p.z, yaw))
    while len(W) > 2 and W[1][0] < z - L["spur_s"] - 0.1: W.pop(0)
    v = S["pawn"].get_velocity(); tempo = math.sqrt(v.x * v.x + v.y * v.y + v.z * v.z) / 100.0
    ziel = min(L["spur_s"], L["spur_m"] / max(tempo, 0.1)); d = HO["sd4"] = HO.get("sd4", ziel) + (ziel - HO.get("sd4", ziel)) * min(1.0, dt * 3.0)
    HO["ph4"] = (HO.get("ph4", 0.0) + dt / max(0.15, d)) % 1000.0
    mpc(S, "V7", (float(NRAHMEN), p.x, p.y, p.z))
    j = len(W) - 1
    for i in range(1, 8):
        zi = z - d * i / 7.0
        while j > 0 and W[j][0] > zi: j -= 1
        A_ = W[j]; B_ = W[min(j + 1, len(W) - 1)]; f = 0.0 if B_[0] <= A_[0] else max(0.0, min(1.0, (zi - A_[0]) / (B_[0] - A_[0])))
        dy = (B_[4] - A_[4] + math.pi) % (2 * math.pi) - math.pi; y = A_[4] + dy * f - yaw
        mpc(S, "V%d" % (19 + i), (A_[1] + (B_[1] - A_[1]) * f - p.x, A_[2] + (B_[2] - A_[2]) * f - p.y, A_[3] + (B_[3] - A_[3]) * f - p.z, (y + math.pi) % (2 * math.pi) - math.pi))
    mpc(S, "V27", (HO["ph4"], L["spur"], L["spur_punkt"], L["spur_wehen"]))


def rahmen4(S, dt):
    """höchstens 5 blasse Eck-Rahmen: Menschen, Drohnen, nächste Objekte. Sie kleben am Objekt, blenden langsam ein und aus, springen nie"""
    HB["aus"] = False; _objekte_suchen(S); KM = _kamera(S); c = KM[0]; R = HB.setdefault("r4", {}); HB["q_t"] -= dt
    def recht(k_):
        if k_[0] == "fig":
            o, e = k_[1].get_actor_bounds(True); return _rechteck(KM, _ecken((o.x, o.y, o.z), (min(e.x, 45), min(e.y, 45), e.z)), 3.0)
        if k_[0] == "drohne":
            d = next((d for d in sys.modules["spiel.drohnen"].D.get("liste", []) if d["i"] == k_[1] and d.get("bereit")), None)
            return _rechteck(KM, _ecken(d.get("draw") or (d["x"], d["y"], d["z"]), (55.0, 55.0, 22.0)), 3.0) if d else None
        a, o, e = HB["objs"][k_[1]]; return _rechteck(KM, _ecken(o, e), 2.0)
    if HB["q_t"] <= 0.0:                                               # Auswahl 2x je s; wer schon dabei ist, hat Vorrang
        HB["q_t"] = 0.5; kand = []
        for a in unreal.GameplayStatics.get_all_actors_of_class(S["welt"], unreal.Character):
            if a == S["pawn"]: continue
            l = a.get_actor_location(); d2 = (l.x - c[0]) ** 2 + (l.y - c[1]) ** 2
            if d2 < 2500.0 ** 2: kand.append((d2 * 0.2, ("fig", a)))
        dm = sys.modules.get("spiel.drohnen")
        for d in (getattr(dm, "D", {}) or {}).get("liste", []) if dm else []:
            if not d.get("bereit"): continue
            q = d.get("draw") or (d.get("x"), d.get("y"), d.get("z")); d2 = (q[0] - c[0]) ** 2 + (q[1] - c[1]) ** 2
            if d2 < 5000.0 ** 2: kand.append((d2 * 0.2, ("drohne", d["i"])))
        for i, (a, o, e) in enumerate(HB["objs"]):
            d2 = (o[0] - c[0]) ** 2 + (o[1] - c[1]) ** 2
            if d2 < 2500.0 ** 2: kand.append((d2, ("obj", i)))
        kand.sort(key=lambda x: x[0] * (0.5 if x[1] in R else 1.0)); HB["wahl4"] = wahl = []
        ort = lambda k_: (lambda q: (q.x, q.y, q.z))(k_[1].get_actor_location()) if k_[0] == "fig" else HB["objs"][k_[1]][1] if k_[0] == "obj" else next(((d.get("draw") or (d["x"], d["y"], d["z"])) for d in dm.D["liste"] if d["i"] == k_[1]), (1e9, 1e9, 1e9))
        for _, k_ in [x for x in kand[:60] if gescannt(S, *ort(x[1]))][:24]:
            r = recht(k_)
            if r and 0.015 < r[2] - r[0] < 0.45 and r[3] - r[1] < 0.8: wahl.append(k_)
            if len(wahl) >= 5: break
    for k_ in HB.get("wahl4", []):
        if k_ not in R:
            frei = [i for i in range(NRAHMEN) if i not in {q["i"] for q in R.values()}]
            if frei: R[k_] = dict(i=frei[0], a=0.0)
    for k_, q in list(R.items()):
        an = k_ in HB.get("wahl4", []); q["a"] = max(0.0, min(1.0, q["a"] + dt * (1.6 if an else -1.6)))
        r = None
        try: r = recht(k_)
        except Exception: pass
        if r is None: q["a"] = 0.0
        else: mpc(S, "V%d" % (8 + q["i"]), tuple(r))
        mpc(S, "V%d" % (14 + q["i"]), (q["a"] * HOLO4_LOOK["rahmen"], 0.0, 0.0, 0.0))
        if q["a"] <= 0.0 and (not an or r is None): del R[k_]
