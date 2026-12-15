# Hologramm-Modus der Stadt (Taste Ö, 05.12.): Postprocess M_PP_Holo (Kanten, Code, Punkte, Lookwechsel, Glitch) und Anvisieren
# mit punktierter Umrandung (Custom Stencil 7), Eckklammern und einem Steckbrief neben dem Objekt. Der Anteil kommt aus splats.SP["ho"].
# Shader: GS_Test/Scripts/holo_pp.py, MPC_Holo: V0 = (Anteil, Zeit, Glitch, Seed), V1 = Ziel-Rechteck (u0, v0, u1, v1), V2 = (aktiv, Typ, Panel-u, Panel-v)
import unreal, math, random, re, sys, time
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
PUNKTE = dict(zelle=2.6, radius=0.62, dichte=1.0, kanten=0.10,          # V3: Zelle px, Punkt-Radius px, Dichte, Kanten
              grund=0.0, belichtung=1.9, saettigung=0.32, gamma=0.85,   # V4: Grundhelligkeit, uExpo, uSat, uGamma
              rausch_lo=0.45, rausch_amp=0.8, flacker_hz=7.0, flacker=0.35,  # V5: uNoiseLo, uNoiseAmp, Flackern
              tracking=0.75, weiss=0.35, kacheln=1.0, linien=1.0)        # V6: Tracking-Dichte, Weißflächen, Bildkacheln, Linien
NBOX = 40
OBJ_WORTE = ("kiosk", "uhr", "cafe", "moevenpick", "laterne", "bank", "poller", "roller", "tuer", "door", "bambus", "baum", "ampel", "schild", "tram", "bahn")


def vorrat(V):
    V["mpc_holo"] = V["m_pp_holo"] = None
    for mp, mm in ((EFFEKTE + "/MPC_Holo3", EFFEKTE + "/M_PP_Holo3"), ("/Game/Spiel/Holo/MPC_Holo", "/Game/Spiel/Holo/M_PP_Holo")):
        try: V["mpc_holo"] = unreal.load_asset(mp); V["m_pp_holo"] = unreal.load_asset(mm)
        except Exception: V["mpc_holo"] = V["m_pp_holo"] = None
        if V["mpc_holo"] and V["m_pp_holo"]: break
    V["holo3"] = bool(V["m_pp_holo"] and V["m_pp_holo"].get_name() == "M_PP_Holo3")


def punkte_mpc(S, P=None):
    """Look (PUNKTE) in MPC_Holo3 V3..V6"""
    if not K.V.get("holo3"): return
    P = P or PUNKTE
    for n, v in (("V3", (P["zelle"], P["radius"], P["dichte"], P["kanten"])), ("V4", (P["grund"], P["belichtung"], P["saettigung"], P["gamma"])),
                 ("V5", (P["rausch_lo"], P["rausch_amp"], P["flacker_hz"], P["flacker"])), ("V6", (P["tracking"], P["weiss"], P["kacheln"], P["linien"]))):
        mpc(S, n, v)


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


def gewicht(S, w):
    v = HO.get("ppv")
    if not v or HO.get("gewicht") == w: return
    st = v.settings; wb = st.weighted_blendables; arr = list(wb.array); m = K.V["m_pp_holo"]
    arr = [b for b in arr if not (b.object and b.object.get_name() in ("M_PP_Holo", "M_PP_Holo2", "M_PP_Holo3"))]
    if w > 0:
        b = unreal.WeightedBlendable(); b.weight = w; b.object = m; arr.append(b)
    wb.array = arr; st.weighted_blendables = wb; v.settings = st; HO["gewicht"] = w
    if w > 0: unreal.SystemLibrary.execute_console_command(S["welt"], "r.CustomDepth 3")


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
        return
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
            if max(e.x, e.y) > 2600 or e.z < 8: a = None                                   # Gelände, Bodenplatten und ganze Kacheln nicht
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
    if random.random() < 0.06: s = "".join(ch if ch in "\n " or random.random() > 0.15 else random.choice("01") for ch in s)      # Text glitcht
    HO["txt"].set_text(unreal.Text(s + ("_" if n < len(txt) else "")))
    panel_zeigen(S, True)


def sitzung_ende():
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
    if not K.V.get("holo3") or not HB: return
    for i in range(NBOX): mpc(S, "V%d" % (8 + i), (1, 1, 0, 0))
    for s_ in HB.get("slots", []): s_["key"] = None
    HB["aus"] = True
