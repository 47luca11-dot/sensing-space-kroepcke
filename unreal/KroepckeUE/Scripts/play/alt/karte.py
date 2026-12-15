# Minikarte + große Karte (M) mit Gedächtnis: nur Gescanntes/Begangenes ist sichtbar (RT_Gedaechtnis, 1 m/px).
import unreal, math, time
K = None
KA = {}
X0, Z0, BW, BH = -960.0, -896.0, 1824.0, 2016.0     # Weltgrenzen der Karte (Spiel-Meter); UE: X = x*100, Y = z*100


def vorrat(V):
    eal = unreal.EditorAssetLibrary
    V["m_karte"] = eal.load_asset("/Game/Spiel/UI/M_Karte")
    V["rt_ged"] = eal.load_asset("/Game/Spiel/UI/RT_Gedaechtnis")
    V["weiss"] = eal.load_asset("/Engine/EngineResources/WhiteSquareTexture")


def uv(x, y):
    return ((x / 100.0 - X0) / BW, (y / 100.0 - Z0) / BH)


def start(S):
    KA.clear(); KA.update(offen=False, mpp=0.35, mitte=None, letzt=0, aufgedeckt=0, bereit=False)


def ui_start(S):
    welt = S["welt"]
    KA["mini"] = unreal.MaterialLibrary.create_dynamic_material_instance(welt, K.V["m_karte"])
    KA["voll"] = unreal.MaterialLibrary.create_dynamic_material_instance(welt, K.V["m_karte"])
    hud = S["hud"]["w"]
    hud.get_editor_property("Minikarte").set_brush_from_material(KA["mini"])
    hud.get_editor_property("KarteVoll").set_brush_from_material(KA["voll"])
    KA["voll"].set_scalar_parameter_value("Kreis", 0.0)
    KA["mini"].set_scalar_parameter_value("Skala", 140.0)
    KA["bereit"] = True


def malen(punkte_listen, kreise):
    """punkte_listen: Polygone in Kartenpixeln (Fächer um Punkt 0); kreise: (px, py, r_px)"""
    welt = K.S["welt"]; rt = K.V["rt_ged"]
    canvas, groesse, ctx = unreal.RenderingLibrary.begin_draw_canvas_to_render_target(welt, rt)
    weiss = unreal.LinearColor(1, 1, 1, 1)
    for px, py, r in kreise:
        canvas.draw_polygon(K.V["weiss"], unreal.Vector2D(px, py), unreal.Vector2D(r, r), 24, weiss)
    for poly in punkte_listen:
        tris = []
        c = poly[0]
        for i in range(1, len(poly)):
            a, b = poly[i], poly[(i % (len(poly) - 1)) + 1]
            t = unreal.CanvasUVTri()
            t.v0_pos = unreal.Vector2D(*c); t.v1_pos = unreal.Vector2D(*a); t.v2_pos = unreal.Vector2D(*b)
            t.v0_color = weiss; t.v1_color = weiss; t.v2_color = weiss
            tris.append(t)
        canvas.draw_triangles(K.V["weiss"], tris)
    unreal.RenderingLibrary.end_draw_canvas_to_render_target(welt, ctx)


def scan_aufdecken(ursprung):
    """360 Strahlen in 2 Höhen bis 150 m, sichtbares Polygon in die Maske"""
    polys = []
    for h in (40.0, 220.0):
        o = unreal.Vector(ursprung.x, ursprung.y, ursprung.z - 155 + h)
        poly = [((o.x / 100 - X0), (o.y / 100 - Z0))]
        for i in range(0, 361, 2):
            a = math.radians(i)
            e = unreal.Vector(o.x + math.cos(a) * 15000, o.y + math.sin(a) * 15000, o.z)
            tr, p, n, act = K.spur(o, e)
            q = p if tr else e
            d = unreal.Vector(q.x - o.x, q.y - o.y, 0); L = d.length()
            if tr and L > 0: q = unreal.Vector(q.x + d.x / L * 150, q.y + d.y / L * 150, 0)
            poly.append(((q.x / 100 - X0), (q.y / 100 - Z0)))
        polys.append(poly)
    malen(polys, [])


def tick(S, dt):
    if not KA.get("bereit"): return
    p = S["pawn"].get_actor_location(); jetzt = time.time()
    if jetzt - KA["letzt"] > 0.25:
        KA["letzt"] = jetzt
        malen([], [((p.x / 100 - X0), (p.y / 100 - Z0), 9.0)])
    u, v = uv(p.x, p.y)
    rot = math.radians(-(S["yaw"] + 90.0))        # Karte so drehen, dass Blickrichtung oben ist
    mi = KA["mini"]
    mi.set_vector_parameter_value("Mitte", unreal.LinearColor(u, v, 0, 0))
    mi.set_scalar_parameter_value("Drehung", -rot)
    hud = S["hud"]["w"]
    # Pfeil der Minikarte zeigt die Figur-Blickrichtung relativ zur Kamera
    fy = S["pawn"].get_actor_rotation().yaw
    hud.get_editor_property("MiniPfeil").set_render_transform_angle(fy - S["yaw"])
    hud.get_editor_property("MiniN").set_render_transform_angle(0)
    # Große Karte
    if K.gedrueckt("M"):
        KA["offen"] = not KA["offen"]; KA["mitte"] = [u, v]
        unreal.GameplayStatics.set_global_time_dilation(S["welt"], 0.0001 if KA["offen"] else 1.0)
    vis = KA["offen"]
    for n in ("KarteVoll", "KartePfeil", "KarteKopf", "KarteFuss"):
        S["hud"]["vis"].pop(n, None)
        hud.get_editor_property(n).set_visibility(unreal.SlateVisibility.HIT_TEST_INVISIBLE if vis else unreal.SlateVisibility.COLLAPSED)
    S["karte_offen"] = vis
    if vis:
        vp = unreal.WidgetLayoutLibrary.get_viewport_size(S["welt"]); sc = unreal.WidgetLayoutLibrary.get_viewport_scale(S["welt"])
        bw, bh = vp.x / sc, vp.y / sc
        if K.unten("MouseScrollUp"): KA["mpp"] = max(0.12, KA["mpp"] * 0.88)
        if K.unten("MouseScrollDown"): KA["mpp"] = min(3.5, KA["mpp"] * 1.13)
        sp = 300 * KA["mpp"] * dt
        KA["mitte"][0] += ((K.unten("D") - K.unten("A")) * sp) / BW
        KA["mitte"][1] += ((K.unten("S") - K.unten("W")) * sp) / BH
        vo = KA["voll"]
        vo.set_vector_parameter_value("Mitte", unreal.LinearColor(KA["mitte"][0], KA["mitte"][1], 0, 0))
        vo.set_scalar_parameter_value("Skala", KA["mpp"] * bw)
        vo.set_scalar_parameter_value("Seitenverhaeltnis", bw / bh)
        # Pfeil an Spielerposition
        dx = (u - KA["mitte"][0]) * BW / KA["mpp"]; dy = (v - KA["mitte"][1]) * BH / KA["mpp"]
        sl = unreal.WidgetLayoutLibrary.slot_as_canvas_slot(hud.get_editor_property("KartePfeil"))
        sl.set_position(unreal.Vector2D(dx, dy))
        hud.get_editor_property("KartePfeil").set_render_transform_angle(fy + 90.0)
