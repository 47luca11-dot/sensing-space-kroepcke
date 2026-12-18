# Medienfassaden am Kröpcke – Bau im Editor (Mo, 16.12.2026). Umsetzung des Browser-Systems web/js/werbung.js für Unreal.
# NOCH NICHT IN UNREAL GETESTET (auf dem Mac gibt es kein UE 5.8): beim ersten Lauf die Ausgabe lesen, Fehler stehen mit Abschnitt dabei.
#
# Erzeugt, ohne Bestehendes zu verändern (wie Prolog-/Missions-Pool, denn Python kann im Spiel keine Actors erzeugen):
#   /Game/Werbung/Material/M_Werbung_Screen   unbeleuchtet, Custom-HLSL werbung_screen.hlsl (VR/Code-Mischung, Kachel-Übergang,
#                                              LED-Raster, Blickwinkel, Schaukasten-Tiefe), Parameter siehe Kopf der .hlsl
#   /Game/Werbung/Material/MI_Werbung_<id>     je Screen: Video, Lage, Größe, Bildpunkte
#   /Game/Werbung/Material/M_Werbung_Rahmen    dunkles Metall (Kabinett, Blenden, Konsolen, Steg)
#   /Game/Werbung/Material/M_Werbung_Draht     Produkt in der Code-Ansicht (Drahtgitter, cyan)
#   /Game/Werbung/Material/M_Werbung_Kegel     Sensor-Kegel (additiv)
#   /Game/Werbung/Medien/FMS_<id>, MP_<id>, MT_<id>   Videoquelle (Content/Movies/Werbung/<id>.mp4), Player, Video-Textur
#   /Game/Werbung/L_Werbung                    Nachlade-Level: Screens, Rahmen, Rechtecklichter, Produkt + Kegel (versteckt)
#   Import/werbung/werbung_platz.json          gemessene Lage je Screen (Strahltest an der Kröpcke-Karte) für spiel/werbung.py
#
# Ablauf: 1. Videos rendern (pipeline/werbung_video/render.mjs, liegen schon in Content/Movies/Werbung)
#         2. im Kröpcke-Editor: python Scripts/ue_run.py Scripts/werbung/ue_werbung_bau.py   (die Karte /Game/Maps/Kroepcke wird geladen)
#         3. Spiel starten: spiel/werbung.py lädt L_Werbung nach (Modul steht in kern.installieren)
# Lage der Screens: Werte aus dem Browser (SCREENS unten, Meter, Ursprung Kröpcke-Uhr, x Ost, z Süd = UE y) werden am echten
# Unreal-Gebäude nachgemessen (Strahlen auf die Fassade, Ausgleichsgerade/-kreis). Weicht die Messung zu stark ab, bleibt der Browserwert.
import unreal, os, json, math

eal = unreal.EditorAssetLibrary; MEL = unreal.MaterialEditingLibrary; at = unreal.AssetToolsHelpers.get_asset_tools()
EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
LES = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
PROJ = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
HIER = os.path.join(PROJ, "Scripts", "werbung")
D = "/Game/Werbung"
KARTE = "/Game/Maps/Kroepcke"
PLAN = os.path.join(PROJ, "Import", "werbung", "werbung_plan.json")
PLATZ = os.path.join(PROJ, "Import", "werbung", "werbung_platz.json")
WEG = unreal.Vector(0, 0, -50000)
MESSEN = True                     # False: nur Browserwerte verwenden (kein Strahltest)

# ---------------- Standorte (aus web/js/werbung.js SCREENS, Stand 15.12.) ----------------
SCREENS = [
    dict(id="hero", kind="hero", typ="flat", a=(-45.32, -34.14), b=(-33.0, -29.78), u=0.5, w=12.4, h=6.975, y0=10.2, off=0.75, schaukasten=True, steg=True),
    dict(id="ost", kind="hero", typ="flat", a=(3.47, -13.56), b=(20.66, -7.52), u=0.40, w=11.0, h=6.19, y0=11.6, off=0.7),
    dict(id="ecke", kind="corner", typ="curved", c=(-25.6, -36.3), r=3.2, t0=2, t1=102, y0=9.0, h=12.0),
    dict(id="nord", kind="vertical", typ="flat", a=(-5.33, -60.29), b=(-23.10, -36.91), u=0.36, w=6.0, h=12.0, y0=5.4, off=0.6),
    dict(id="west", kind="vertical", typ="flat", a=(-46.66, 21.57), b=(-43.02, 5.81), u=0.5, w=6.5, h=13.0, y0=4.6, off=0.6),
    dict(id="band", kind="band", typ="flat", a=(7.63, 69.76), b=(-20.55, 19.33), u=0.62, w=34.0, h=2.656, y0=5.0, off=0.55, dach=True),
    dict(id="klein", kind="small", typ="flat", a=(28.67, 0.13), b=(19.35, -3.26), u=0.5, w=6.0, h=3.5, y0=7.2, off=0.5),
]
BOGEN_SEGMENTE = 12               # gebogener Eck-Screen aus so vielen flachen Streifen
PRODUKT_MESH = "/Game/Spiel/Brille/SM_Brille"   # 3D-Produkt aus dem Hero-Screen (Platzhalter bis es ein TORQ-Modell gibt)

for d_ in (D, D + "/Material", D + "/Medien"):
    if not eal.does_directory_exist(d_): eal.make_directory(d_)
plan = json.load(open(PLAN, encoding="utf-8"))["screens"]
WUERFEL = unreal.load_asset("/Engine/BasicShapes/Cube")
KEGEL = unreal.load_asset("/Engine/BasicShapes/Cone")


def V(x, y, z): return unreal.Vector(x, y, z)


def asset(name, pfad, cls, fabrik):
    p = pfad + "/" + name
    if eal.does_asset_exist(p): return eal.load_asset(p)
    f = None
    for fn in fabrik:
        if hasattr(unreal, fn): f = getattr(unreal, fn)(); break
    return at.create_asset(name, pfad, cls, f)


# ---------------- Materialien ----------------
def neues_material(name):
    p = D + "/Material/" + name
    if eal.does_asset_exist(p):
        m = eal.load_asset(p); MEL.delete_all_material_expressions(m)
    else:
        m = at.create_asset(name, D + "/Material", unreal.Material, unreal.MaterialFactoryNew())
    return m


def knoten(m, cls, x, y, **kw):
    e = MEL.create_material_expression(m, cls, x, y)
    for k, v in kw.items(): e.set_editor_property(k, v)
    return e


def skalar(m, name, wert, x, y): return knoten(m, unreal.MaterialExpressionScalarParameter, x, y, parameter_name=name, default_value=wert)
def vektor(m, name, w, x, y): return knoten(m, unreal.MaterialExpressionVectorParameter, x, y, parameter_name=name, default_value=unreal.LinearColor(*w))


def material_screen(video0):
    m = neues_material("M_Werbung_Screen")
    m.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    cu = knoten(m, unreal.MaterialExpressionCustom, -400, 0)
    cu.set_editor_property("output_type", unreal.CustomMaterialOutputType.CMOT_FLOAT3)
    cu.set_editor_property("code", open(os.path.join(HIER, "werbung_screen.hlsl"), encoding="utf-8").read())
    y = [0]

    def nxt(): y[0] += 90; return y[0]
    tex = knoten(m, unreal.MaterialExpressionTextureObjectParameter, -1100, 0, parameter_name="Video", texture=video0)
    ein = [("Video", tex, ""),
           ("WP", knoten(m, unreal.MaterialExpressionWorldPosition, -1100, nxt()), ""),
           ("CP", knoten(m, unreal.MaterialExpressionCameraPositionWS, -1100, nxt()), ""),
           ("EA", knoten(m, unreal.MaterialExpressionEyeAdaptation, -1100, nxt()), ""),
           ("Zeit", knoten(m, unreal.MaterialExpressionTime, -1100, nxt()), "")]
    for n, w in (("Mitte", (0, 0, 0, 0)), ("AX", (1, 0, 0, 0)), ("AY", (0, 0, 1, 0)), ("AZ", (0, 1, 0, 0)), ("Geo", (0, 10, 6, 0)),
                 ("Bogen", (0, 1.5, 0, 0)), ("Px", (1024, 576, 0, 0))):
        ein.append((n, vektor(m, n, w, -1100, nxt()), ""))          # Standardausgang = RGB (float3)
    for n, w in (("Mix", 0.0), ("Glitch", 0.0), ("Tiefe", 0.0), ("Dim", 1.0), ("HellVR", 1.8), ("HellCode", 1.25), ("Seed", 0.0),
                 ("KachelM", 0.55), ("Anpassung", 0.15), ("Gamma", 1.0), ("Radius", 3.0)):
        ein.append((n, skalar(m, n, w, -1100, nxt()), ""))
    ins = []
    for n, _, _ in ein:
        ci = unreal.CustomInput(); ci.set_editor_property("input_name", n); ins.append(ci)
    cu.set_editor_property("inputs", ins)
    for n, e, pin in ein:
        if not MEL.connect_material_expressions(e, pin, cu, n): print("  nicht verbunden:", n)
    MEL.connect_material_property(cu, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    MEL.recompile_material(m); eal.save_loaded_asset(m); print("Material M_Werbung_Screen")
    return m


def material_rahmen():
    m = neues_material("M_Werbung_Rahmen")
    MEL.connect_material_property(vektor(m, "Farbe", (0.028, 0.030, 0.034, 1), -400, 0), "RGB", unreal.MaterialProperty.MP_BASE_COLOR)
    MEL.connect_material_property(skalar(m, "Metallic", 0.85, -400, 120), "", unreal.MaterialProperty.MP_METALLIC)
    MEL.connect_material_property(skalar(m, "Rauheit", 0.42, -400, 200), "", unreal.MaterialProperty.MP_ROUGHNESS)
    MEL.recompile_material(m); eal.save_loaded_asset(m); print("Material M_Werbung_Rahmen")
    return m


def material_leucht(name, farbe, kraft, additiv=False, draht=False):
    m = neues_material(name)
    m.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    if additiv:
        m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_ADDITIVE)
        m.set_editor_property("two_sided", True)
    if draht:
        m.set_editor_property("wireframe", True); m.set_editor_property("two_sided", True)
    mul = knoten(m, unreal.MaterialExpressionMultiply, -200, 0)
    MEL.connect_material_expressions(vektor(m, "Farbe", farbe + (1,), -500, 0), "RGB", mul, "A")
    MEL.connect_material_expressions(skalar(m, "Kraft", kraft, -500, 120), "", mul, "B")
    MEL.connect_material_property(mul, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    MEL.recompile_material(m); eal.save_loaded_asset(m); print("Material", name)
    return m


# ---------------- Medien ----------------
def medien(sid):
    pfad = D + "/Medien"
    src = asset("FMS_" + sid, pfad, unreal.FileMediaSource, ["FileMediaSourceFactoryNew"])
    src.set_file_path("./Movies/Werbung/%s.mp4" % sid)
    eal.save_loaded_asset(src)
    mp = asset("MP_" + sid, pfad, unreal.MediaPlayer, ["MediaPlayerFactoryNew"])
    for k, v in (("play_on_open", True), ("loop", True), ("native_audio_out", False)):
        try: mp.set_editor_property(k, v)
        except Exception as e: print("  MediaPlayer", k, e)
    eal.save_loaded_asset(mp)
    mt = asset("MT_" + sid, pfad, unreal.MediaTexture, ["MediaTextureFactoryNew"])
    mt.set_editor_property("media_player", mp)
    for k, v in (("auto_clear", True), ("clear_color", unreal.LinearColor(0, 0, 0, 1)), ("enable_gen_mips", True), ("new_style_output", True)):
        try: mt.set_editor_property(k, v)
        except Exception as e: print("  MediaTexture", k, "(nicht gesetzt)", e)
    eal.save_loaded_asset(mt)
    print("Medien", sid, src.get_path_name(), mp.get_path_name(), mt.get_path_name())
    return src, mp, mt


# ---------------- Lage messen ----------------
def welt():
    try: return unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    except Exception: return unreal.EditorLevelLibrary.get_editor_world()


def strahl(w, a, b):
    h = unreal.SystemLibrary.line_trace_single(w, a, b, unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, True, [], unreal.DrawDebugTrace.NONE, True)
    if h is None: return None
    t = h.to_tuple()
    return t[4] if t[0] else None


def wandrahmen(S):
    """Browser-Rechnung (wandFrame): Mitte auf der Wand, Normale zur Uhr hin. Alles in cm/UE-Achsen."""
    (ax, az), (bx, bz) = S["a"], S["b"]
    dx, dz = bx - ax, bz - az; L = math.hypot(dx, dz)
    nx, nz = dz / L, -dx / L
    mx, mz = ax + dx * S["u"], az + dz * S["u"]
    if nx * -mx + nz * -mz < 0: nx, nz = -nx, -nz
    return dict(mx=mx * 100, my=mz * 100, nx=nx, ny=nz)


def boden(w, x, y):
    # 17.12.: oberes Viertel aus 3x3 Strahlen (±3 m), nicht ein einzelner: vor H&M traf der eine Strahl den U-Bahn-Abgang (-319 cm),
    # der Hero-Screen saß dadurch 3,2 m zu tief im Erdgeschoss. Auch der Median lag dort noch im Abgang (-192), das obere Viertel = Platz (-4).
    zs = []
    for dx in (-300, 0, 300):
        for dy in (-300, 0, 300):
            p = strahl(w, V(x + dx, y + dy, 3000), V(x + dx, y + dy, -3000))
            if p is not None and abs(p.z) < 400: zs.append(p.z)
    return sorted(zs)[(3 * len(zs)) // 4] if zs else 0.0


def messen_flach(w, S, F):
    """Strahlen auf die Fassade über die Screen-Fläche; Ausgleichsgerade der Treffer -> neue Mitte/Normale"""
    rx, ry = F["ny"], -F["nx"]                       # entlang der Wand (rechts aus Betrachtersicht)
    W, H = S["w"] * 100, S["h"] * 100
    z0 = F["z0"]
    pts = []
    for i in range(7):
        s = (i / 6.0 - 0.5) * W * 0.9
        for j in range(3):
            z = z0 + H * (0.2 + 0.3 * j)
            ox, oy = F["mx"] + rx * s + F["nx"] * 1500, F["my"] + ry * s + F["ny"] * 1500
            p = strahl(w, V(ox, oy, z), V(ox - F["nx"] * 3000, oy - F["ny"] * 3000, z))
            if p is not None: pts.append((p.x, p.y, (ox - p.x) * F["nx"] + (oy - p.y) * F["ny"]))
    if len(pts) < 8: return None, "zu wenige Treffer (%d)" % len(pts)
    ds = sorted(p[2] for p in pts); med = ds[len(ds) // 2]
    pts = [p for p in pts if abs(p[2] - med) < 250]           # Bäume, Laternen, Vorbauten aussortieren
    if len(pts) < 6: return None, "Treffer streuen"
    # Ausgleichsgerade (Hauptachse der Punkte)
    cx = sum(p[0] for p in pts) / len(pts); cy = sum(p[1] for p in pts) / len(pts)
    sxx = sum((p[0] - cx) ** 2 for p in pts); syy = sum((p[1] - cy) ** 2 for p in pts); sxy = sum((p[0] - cx) * (p[1] - cy) for p in pts)
    ang = 0.5 * math.atan2(2 * sxy, sxx - syy)
    tx, ty = math.cos(ang), math.sin(ang)
    nx, ny = -ty, tx
    if nx * F["nx"] + ny * F["ny"] < 0: nx, ny = -nx, -ny
    dreh = math.degrees(math.acos(max(-1.0, min(1.0, nx * F["nx"] + ny * F["ny"]))))
    # neue Mitte: alte Mitte auf die gemessene Wand projiziert
    t = (F["mx"] - cx) * tx + (F["my"] - cy) * ty
    mx, my = cx + tx * t, cy + ty * t
    versatz = math.hypot(mx - F["mx"], my - F["my"])
    rest = max(abs((p[0] - cx) * nx + (p[1] - cy) * ny) for p in pts)
    if dreh > 25 or versatz > 400 or rest > 120:
        return None, "Messung verworfen (Drehung %.1f°, Versatz %.0f cm, Unebenheit %.0f cm)" % (dreh, versatz, rest)
    return dict(mx=mx, my=my, nx=nx, ny=ny), "gemessen: Drehung %.1f°, Versatz %.0f cm, %d Treffer" % (dreh, versatz, len(pts))


def messen_bogen(w, S, z0):
    cx, cy, r = S["c"][0] * 100, S["c"][1] * 100, S["r"] * 100
    pts = []
    for i in range(9):
        th = math.radians(S["t0"] + (S["t1"] - S["t0"]) * i / 8.0)
        sx, sy = math.sin(th), math.cos(th)
        for j in range(2):
            z = z0 + S["h"] * 100 * (0.3 + 0.4 * j)
            o = V(cx + sx * (r + 1500), cy + sy * (r + 1500), z)
            p = strahl(w, o, V(cx, cy, z))
            if p is not None: pts.append((p.x, p.y))
    if len(pts) < 8: return None, "zu wenige Treffer (%d)" % len(pts)
    # Kreis-Ausgleich (Kasa): x² + y² + a x + b y + c = 0
    n = len(pts); sx = sum(p[0] for p in pts) / n; sy = sum(p[1] for p in pts) / n
    u = [(p[0] - sx, p[1] - sy) for p in pts]
    suu = sum(a * a for a, b in u); svv = sum(b * b for a, b in u); suv = sum(a * b for a, b in u)
    suuu = sum(a ** 3 for a, b in u); svvv = sum(b ** 3 for a, b in u); suvv = sum(a * b * b for a, b in u); svuu = sum(b * a * a for a, b in u)
    det = suu * svv - suv * suv
    if abs(det) < 1e-6: return None, "Kreis unbestimmt"
    b1 = 0.5 * (suuu + suvv); b2 = 0.5 * (svvv + svuu)
    uc = (b1 * svv - b2 * suv) / det; vc = (b2 * suu - b1 * suv) / det
    ncx, ncy = uc + sx, vc + sy
    nr = math.sqrt(uc * uc + vc * vc + (suu + svv) / n)
    vers = math.hypot(ncx - cx, ncy - cy)
    if vers > 300 or abs(nr - r) > 200:
        return None, "Kreis verworfen (Versatz %.0f cm, Radius %.0f statt %.0f cm)" % (vers, nr, r)
    return (ncx, ncy, nr), "gemessen: Mitte %.0f cm versetzt, Radius %.0f cm, %d Treffer" % (vers, nr, len(pts))


def karte_laden():
    """Kröpcke-Karte öffnen, aber nicht neu laden, wenn sie schon offen ist (sonst gehen ungespeicherte Änderungen verloren)"""
    try:
        if welt().get_path_name().split(".")[0] == KARTE: return
    except Exception: pass
    LES.load_level(KARTE)


def lage_bestimmen():
    try:
        karte_laden()
    except Exception as e:
        print("Karte laden", e)
    w = welt()
    platz = {}
    for S in SCREENS:
        sid = S["id"]
        if S["typ"] == "flat":
            F = wandrahmen(S)
            zb = boden(w, F["mx"] + F["nx"] * 400, F["my"] + F["ny"] * 400) if MESSEN else 0.0
            F["z0"] = zb + S["y0"] * 100
            neu, txt = messen_flach(w, S, F) if MESSEN else (None, "nicht gemessen")
            if neu: F.update(neu)
            off = S["off"] * 100
            mitte = (F["mx"] + F["nx"] * off, F["my"] + F["ny"] * off, F["z0"] + S["h"] * 50)
            platz[sid] = dict(typ="flat", mitte=mitte, n=(F["nx"], F["ny"], 0.0), wand=(F["mx"], F["my"]), off=off,
                              w=S["w"], h=S["h"], boden=zb, notiz=txt)
        else:
            cx, cy, r = S["c"][0] * 100, S["c"][1] * 100, S["r"] * 100
            tm = math.radians((S["t0"] + S["t1"]) / 2)
            zb = boden(w, cx + math.sin(tm) * (r + 500), cy + math.cos(tm) * (r + 500)) if MESSEN else 0.0
            z0 = zb + S["y0"] * 100
            neu, txt = messen_bogen(w, S, z0) if MESSEN else (None, "nicht gemessen")
            if neu: cx, cy, r = neu[0], neu[1], neu[2] + 25          # Screen 25 cm vor der Turmwand
            else: r += 25
            platz[sid] = dict(typ="curved", mitte=(cx, cy, z0), r=r, t0=math.radians(S["t0"]), t1=math.radians(S["t1"]), h=S["h"], boden=zb, notiz=txt)
        print("Lage", sid, platz[sid]["notiz"])
    os.makedirs(os.path.dirname(PLATZ), exist_ok=True)
    json.dump(platz, open(PLATZ, "w", encoding="utf-8"), indent=1)
    return platz


# ---------------- Level ----------------
def vorbereiten(a, tags, label, sichtbar=True, kollision=False):
    a.tags = tags; a.set_actor_label(label)
    a.set_actor_hidden_in_game(not sichtbar)
    a.set_actor_enable_collision(kollision)
    rc = a.root_component
    if rc: rc.set_mobility(unreal.ComponentMobility.MOVABLE)


def quader(ort, yaw, groesse, mat, tags, label, kollision=True, schatten=True):
    """Würfel (100 cm, Mitte) als Bauteil: groesse in cm (entlang Normale, entlang Wand, Höhe)"""
    a = EAS.spawn_actor_from_class(unreal.StaticMeshActor, V(*ort), unreal.Rotator(roll=0, pitch=0, yaw=yaw))
    c = a.static_mesh_component; c.set_mobility(unreal.ComponentMobility.MOVABLE); c.set_static_mesh(WUERFEL); c.set_material(0, mat)
    c.set_cast_shadow(schatten)
    a.set_actor_scale3d(V(groesse[0] / 100.0, groesse[1] / 100.0, groesse[2] / 100.0))
    vorbereiten(a, tags, label, True, kollision)
    if not kollision: c.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
    return a


def mic(sid, parent, video, werte, vektoren):
    p = D + "/Material/MI_Werbung_" + sid
    mi = eal.load_asset(p) if eal.does_asset_exist(p) else at.create_asset("MI_Werbung_" + sid, D + "/Material", unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    MEL.set_material_instance_parent(mi, parent)
    MEL.set_material_instance_texture_parameter_value(mi, "Video", video)
    for k, v in werte.items(): MEL.set_material_instance_scalar_parameter_value(mi, k, v)
    for k, v in vektoren.items(): MEL.set_material_instance_vector_parameter_value(mi, k, unreal.LinearColor(*v))
    MEL.update_material_instance(mi); eal.save_loaded_asset(mi)
    return mi


def bauen(platz, mats, medien_):
    lp = D + "/L_Werbung"
    if eal.does_asset_exist(lp): eal.delete_asset(lp)
    if eal.does_asset_exist(lp):
        LES.load_level(lp)
        for a_ in EAS.get_all_level_actors(): EAS.destroy_actor(a_)
    else:
        LES.new_level(lp)
    rahmen = mats["rahmen"]
    for i, S in enumerate(SCREENS):
        sid = S["id"]; P = platz[sid]; meta = plan[sid]
        tag0 = ["Werbung", "Werbung_" + sid]
        px = (meta["breite"], meta["hoehe"], 0, 0)
        if P["typ"] == "flat":
            nx, ny = P["n"][0], P["n"][1]
            rx, ry = ny, -nx                                    # rechts aus Sicht des Betrachters (UE linkshändig: Z x Blickrichtung -n)
            yaw = math.degrees(math.atan2(ny, nx))              # lokale X-Achse = Normale
            mx, my, mz = P["mitte"]; W, H, off = S["w"] * 100, S["h"] * 100, P["off"]
            mi = mic(sid, mats["screen"], medien_[sid][2],
                     dict(Seed=(i * 0.37) % 1, Tiefe=0.0),
                     dict(Mitte=(mx, my, mz, 0), AX=(rx, ry, 0, 0), AY=(0, 0, 1, 0), AZ=(nx, ny, 0, 0), Geo=(0, S["w"], S["h"], 0), Px=px))
            def bei(n, s, z):   # n entlang Normale, s entlang Wand (rechts), z hoch – relativ zur Bildmitte, cm
                return (mx + nx * n + rx * s, my + ny * n + ry * s, mz + z)
            quader(bei(-2, 0, 0), yaw, (4, W, H), mi, tag0 + ["WerbungSchirm", "WerbungSchirm_" + sid], "Werbung_%s_Schirm" % sid, schatten=False)
            kd = min(42.0, off - 8.0)
            T = tag0 + ["WerbungRahmen"]
            quader(bei(-kd / 2 - 4, 0, 0), yaw, (kd, W + 22, H + 22), rahmen, T, "Werbung_%s_Kabinett" % sid)
            for (s, z, gs, gz) in ((0, H / 2 + 8, W + 30, 13), (0, -H / 2 - 8, W + 30, 13), (-W / 2 - 8, 0, 13, H + 30), (W / 2 + 8, 0, 13, H + 30)):
                quader(bei(3, s, z), yaw, (16, gs, gz), rahmen, T, "Werbung_%s_Blende" % sid)
            kons = max(2, round(S["w"] / 4.5)); armL = off - kd
            for k in range(kons):
                s = (k / (kons - 1) - 0.5) * (W - 100)
                for z in (H * 0.38, -H * 0.38):
                    quader(bei(-kd - armL / 2, s, z), yaw, (armL + 4, 14, 22), rahmen, T, "Werbung_%s_Konsole" % sid)
                    quader(bei(-off + 2, s, z), yaw, (4, 36, 42), rahmen, T, "Werbung_%s_Wandplatte" % sid)
            if S.get("steg"):
                quader(bei(-5, 0, -H / 2 - 55), yaw, (75, W + 60, 8), rahmen, T, "Werbung_%s_Steg" % sid)
                for k in range(9):
                    quader(bei(30, -W / 2 + W * k / 8, -H / 2 - 8), yaw, (4, 4, 95), rahmen, T, "Werbung_%s_Pfosten" % sid)
                quader(bei(30, 0, -H / 2 + 38), yaw, (5, W + 60, 5), rahmen, T, "Werbung_%s_Gelaender" % sid)
            if S.get("dach"):
                quader(bei(8, 0, H / 2 + 20), yaw, (55, W + 50, 7), rahmen, T, "Werbung_%s_Dach" % sid)
            licht_ort, licht_yaw, licht_b, licht_h = bei(40, 0, 0), yaw, W, H
        else:
            cx, cy, z0 = P["mitte"]; R = P["r"]; t0, t1 = P["t0"], P["t1"]; H = S["h"] * 100
            mi = mic(sid, mats["screen"], medien_[sid][2],
                     dict(Seed=(i * 0.37) % 1, Tiefe=0.0, Radius=R / 100.0),
                     dict(Mitte=(cx, cy, z0, 0), AX=(1, 0, 0, 0), AY=(0, 0, 1, 0), AZ=(0, 1, 0, 0), Geo=(1, 0, S["h"], 0),
                          Bogen=(t0, t1, 0, 0), Px=px))
            n = BOGEN_SEGMENTE; seg = 2 * R * math.sin((t1 - t0) / n / 2) + 2
            T = tag0 + ["WerbungRahmen"]
            for k in range(n):
                th = t0 + (t1 - t0) * (k + 0.5) / n; sx, sy = math.sin(th), math.cos(th); yaw = math.degrees(math.atan2(sy, sx))
                quader((cx + sx * (R - 2), cy + sy * (R - 2), z0 + H / 2), yaw, (4, seg, H), mi,
                       tag0 + ["WerbungSchirm", "WerbungSchirm_" + sid], "Werbung_%s_Schirm_%02d" % (sid, k), schatten=False)
                quader((cx + sx * (R - 30), cy + sy * (R - 30), z0 + H / 2), yaw, (50, seg, H + 20), rahmen, T, "Werbung_%s_Kabinett" % sid)
                for z in (H + 9, -9):
                    quader((cx + sx * (R - 10), cy + sy * (R - 10), z0 + z), yaw, (40, seg + 4, 18), rahmen, T, "Werbung_%s_Kappe" % sid)
            for th in (t0, t1):
                sx, sy = math.sin(th), math.cos(th); yaw = math.degrees(math.atan2(sy, sx))
                quader((cx + sx * (R - 10), cy + sy * (R - 10), z0 + H / 2), yaw + 90, (16, 50, H + 30), rahmen, T, "Werbung_%s_Seite" % sid)
            tm = (t0 + t1) / 2; sx, sy = math.sin(tm), math.cos(tm)
            licht_ort, licht_yaw, licht_b, licht_h = (cx + sx * (R + 40), cy + sy * (R + 40), z0 + H / 2), math.degrees(math.atan2(sy, sx)), R * (t1 - t0), H
        # Lichtschein: Rechtecklicht vor dem Screen (Farbe/Stärke setzt spiel/werbung.py aus dem Video-Zeitplan)
        a = EAS.spawn_actor_from_class(unreal.RectLight, V(*licht_ort), unreal.Rotator(roll=0, pitch=0, yaw=licht_yaw))
        lc = a.light_component; lc.set_mobility(unreal.ComponentMobility.MOVABLE); lc.set_cast_shadows(False); lc.set_intensity(0.0)
        for k, v in (("source_width", licht_b), ("source_height", licht_h), ("attenuation_radius", 2600.0), ("barn_door_angle", 70.0),
                     ("intensity_units", unreal.LightUnits.CANDELAS)):
            try: lc.set_editor_property(k, v)
            except Exception as e: print("  RectLight", k, e)
        vorbereiten(a, tag0 + ["WerbungLicht", "WerbungLicht_" + sid], "Werbung_%s_Licht" % sid)
    # Produkt (versteckt) + 3 Sensor-Kegel; spiel/werbung.py bewegt sie vor dem Hero-Screen
    sm = unreal.load_asset(PRODUKT_MESH) if eal.does_asset_exist(PRODUKT_MESH) else None
    if sm:
        a = EAS.spawn_actor_from_class(unreal.StaticMeshActor, WEG)
        c = a.static_mesh_component; c.set_mobility(unreal.ComponentMobility.MOVABLE); c.set_static_mesh(sm); c.set_cast_shadow(True)
        vorbereiten(a, ["Werbung", "WerbungProdukt"], "Werbung_Produkt", sichtbar=False)
        c.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
    else:
        print("Produkt fehlt:", PRODUKT_MESH, "(Screens laufen ohne 3D-Produkt)")
    for k in range(3):
        a = EAS.spawn_actor_from_class(unreal.StaticMeshActor, WEG)
        c = a.static_mesh_component; c.set_mobility(unreal.ComponentMobility.MOVABLE); c.set_static_mesh(KEGEL); c.set_material(0, mats["kegel"])
        c.set_cast_shadow(False); c.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
        vorbereiten(a, ["Werbung", "WerbungKegel", "WerbungKegel_%d" % k], "Werbung_Kegel_%d" % k, sichtbar=False)
    print("Level gespeichert", LES.save_current_level())


# ---------------- Ablauf ----------------
schritte = []
try:
    medien_ = {S["id"]: medien(S["id"]) for S in SCREENS}; schritte.append("Medien")
    mats = dict(screen=material_screen(medien_["hero"][2]), rahmen=material_rahmen(),
                draht=material_leucht("M_Werbung_Draht", (0.35, 0.9, 1.0), 6.0, draht=True),
                kegel=material_leucht("M_Werbung_Kegel", (0.25, 0.85, 1.0), 0.35, additiv=True)); schritte.append("Materialien")
    platz = lage_bestimmen(); schritte.append("Lage")
    bauen(platz, mats, medien_); schritte.append("Level")
    karte_laden()                                             # Editor wieder auf die Kröpcke-Karte
    print("Werbung fertig:", ", ".join(schritte))
except Exception:
    import traceback
    print("Werbung ABGEBROCHEN nach", schritte); traceback.print_exc()
