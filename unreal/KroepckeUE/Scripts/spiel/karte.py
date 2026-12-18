# Minikarte + große Karte (M) mit Gedächtnis: nur Gescanntes/Begangenes ist sichtbar (RT_Gedaechtnis, 1 m/px).
import unreal, math, time, os, json, threading
K = None
KA = {}
X0, Z0, BW, BH = -960.0, -896.0, 1824.0, 2016.0     # Weltgrenzen der Karte (Spiel-Meter); UE: X = x*100, Y = z*100


def vorrat(V):
    eal = unreal.EditorAssetLibrary
    V["m_karte"] = unreal.load_asset("/Game/Spiel/UI/M_Karte")
    V["rt_ged"] = unreal.load_asset("/Game/Spiel/UI/RT_Gedaechtnis")
    V["weiss"] = unreal.load_asset("/Engine/EngineResources/WhiteSquareTexture")


DATEI = os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()), "Saved", "karte_gedaechtnis.json")


# Gedächtnis wie localStorage im Browser: gelaufene Kreise (4-m-Raster) und Scan-Polygone überdauern das Spielende
def laden():
    try: d = json.load(open(DATEI, encoding="utf-8"))
    except Exception: d = {}
    KA["kreise"] = {tuple(c) for c in d.get("kreise", [])}; KA["polys"] = d.get("polys", [])[-200:]; KA["dirty"] = False; KA["sich"] = time.time()


def _schreiben(kreise, polys):
    try:
        kreise.sort(); t = json.dumps(dict(kreise=kreise, polys=polys))      # dumps statt dump: C-Kodierer, etwa 10x schneller
        with open(DATEI + ".tmp", "w", encoding="utf-8") as f: f.write(t)
        os.replace(DATEI + ".tmp", DATEI)
    except Exception as e: KA["sich_fehler"] = str(e)


def sichern():
    """17.12.: im Hintergrund. Vorher stand das Bild dabei ~90 ms (630 KB), beim Laufen über neues Gelände alle paar Schritte"""
    fa = KA.get("faden")
    if fa and fa.is_alive(): return                                   # bleibt dirty, nächstes Mal
    if KA.get("sich_fehler"): K.log("Karte sichern", KA.pop("sich_fehler"))
    KA["dirty"] = False; KA["sich"] = time.time()
    KA["faden"] = threading.Thread(target=_schreiben, args=(list(KA["kreise"]), list(KA["polys"][-200:])), daemon=False); KA["faden"].start()


def uv(x, y):
    return ((x / 100.0 - X0) / BW, (y / 100.0 - Z0) / BH)


def start(S):
    KA.clear(); KA.update(offen=False, mpp=0.35, mitte=None, letzt=0, aufgedeckt=0, bereit=False, neu=True)
    laden()


def ui_start(S):
    KA["bereit"] = True          # Zeichnen übernimmt hud.py (M_UI_Karte wie karte.js)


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
    KA.setdefault("polys", []).extend([[round(a, 1), round(b, 1)] for a, b in q] for q in polys); KA["dirty"] = True


def tick(S, dt):
    if not KA.get("bereit"): return
    p = S["pawn"].get_actor_location(); jetzt = time.time()
    if jetzt - KA["letzt"] > 0.25:
        KA["letzt"] = jetzt
        kx, ky = p.x / 100 - X0, p.y / 100 - Z0
        if KA.pop("neu", False): malen(KA["polys"], [(a, b, 9.0) for a, b in KA["kreise"]])     # Gemerktes einmal je Spielstart
        malen([], [(kx, ky, 9.0)])
        c = (round(kx / 4) * 4, round(ky / 4) * 4)
        if c not in KA["kreise"]: KA["kreise"].add(c); KA["dirty"] = True
        if KA["dirty"] and jetzt - KA["sich"] > 5.0: sichern()
    # Große Karte (M): hud.py zeichnet, hier nur auf/zu (Esc schließt auch, wie im Browser)
    hm = S.get("hud") or {}
    if K.gedrueckt("M") and not hm.get("pause") and hm.get("phase") == "spiel":
        hm["karte"] = not hm.get("karte")
    elif hm.get("karte") and K.TEST is not None and (K.unten("Escape") or K.unten("Tab")):
        hm["karte"] = False
    S["karte_offen"] = bool(hm.get("karte"))
