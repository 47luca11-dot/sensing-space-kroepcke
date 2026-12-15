# Tauben: Schwärme an Treffpunkten (Actors aus tauben/ue_t3_setzen.py, Tag SpielTaube/TaubeG_<g>), Verhalten im Spiel:
# laufen, picken, umschauen, Abstand halten; Spielfigur zu nah -> nächste Taube fliegt auf, Schwarm folgt verzögert,
# Bogenflug auf Dachkante/Sims/ruhigen Platz 20–60 m, Ausweichen im Flug, Landung, später Rückkehr. Sound synthetisch.
import unreal, math, random, json, os, time
K = None
T = {}
D = os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()), "Import", "Tauben", "schwaerme")
CLIPS = ("Stehen", "Gehen", "Picken", "Umschauen", "Start", "Fliegen", "Gleiten", "Landen", "Kurve_L", "Kurve_R", "Sinken", "Anflug")
SOUNDS = tuple("Gurren%d" % k for k in range(1, 9)) + ("Abflug1", "Abflug2", "Abflug3", "Landung")
FAHRT_T = 1.1             # s: so früh fliegen Tauben vor dem fahrenden Roller auf (20 km/h ≈ 6 m, Rennen ≈ 4 m)
AKTIV_R = 7000.0          # cm: Gruppen in diesem Abstand werden simuliert
V_GEH = 18.0              # cm/s Gehtempo des Clips
TOUCH = 0.68              # s: Aufsetzen im Landen-Clip
MESH_VORN = (0.0, 1.0, 0.0)   # Blickrichtung des Meshes im Lokalraum (aus ue_t1: Blender -Y -> UE +Y)


def vorrat(V):
    eal = unreal.EditorAssetLibrary
    for c in CLIPS: V[("taube", c)] = eal.load_asset("/Game/Tauben/Clips/A_Taube_" + c)
    for s in SOUNDS: V[("taube_s", s)] = eal.load_asset("/Game/Tauben/Sound/Taube_" + s)
    V[("taube", "daempfung")] = eal.load_asset("/Game/Tauben/Sound/ATT_Taube")


def _vec(x, y, z): return unreal.Vector(x, y, z)


def start(S):
    T.clear(); T.update(t=0.0, gruppen={}, voegel=[], naechst_gurr=3.0, spur_i=0, abgleich=3.0, bekannt=set())
    aufnehmen(S)
    K.log("Tauben", len(T["voegel"]), "in", len(T["gruppen"]), "Gruppen")


def abgleich(S):
    """Nachgeladene Ring-Karten: entladene Tauben vergessen, neue aufnehmen"""
    ok = unreal.SystemLibrary.is_valid
    weg = [b for b in T["voegel"] if not ok(b["a"]) or not ok(b["c"])]
    if weg:
        tot = {id(b) for b in weg}
        T["voegel"] = [b for b in T["voegel"] if id(b) not in tot]
        for g in list(T["gruppen"].values()):
            g["voegel"] = [b for b in g["voegel"] if id(b) not in tot]
            if not g["voegel"]: del T["gruppen"][g["id"]]
        T["bekannt"] = {b["a"] for b in T["voegel"]}
    n = len(T["voegel"]); aufnehmen(S)
    if weg or len(T["voegel"]) != n: K.log("Tauben-Abgleich: weg", len(weg), "neu", len(T["voegel"]) - n)


def aufnehmen(S):
    for a in unreal.GameplayStatics.get_all_actors_with_tag(S["welt"], "SpielTaube"):
        if a in T["bekannt"]: continue
        gi = None; sitz = False
        for t in a.tags:
            t = str(t)
            if t.startswith("TaubeG_"): gi = int(t[7:])
            elif t == "TaubeSitz": sitz = True
        if gi is None: continue
        g = T["gruppen"].get(gi)
        if g is None:
            try:
                with open(os.path.join(D, "g%03d.json" % gi)) as fh: dat = json.load(fh)
            except Exception: continue
            g = dict(id=gi, dat=dat, voegel=[], cx=dat["cx"], cy=dat["cy"], alarm=0.0, rueck=None, aktiv=False)
            T["gruppen"][gi] = g
        c = a.skeletal_mesh_component
        try: setattr(c, "component_use_fixed_skel_bounds", True)    # sonst Verdeckungs-Culling (Schatten ohne Taube)
        except Exception: pass
        p = a.get_actor_location(); r = a.get_actor_rotation()
        b = dict(a=a, c=c, g=g, x=p.x, y=p.y, z=p.z, kurs=r.yaw + 90.0, zu="boden", sub="stehen", tn=random.uniform(0.5, 6), clip=None, rate=1.0,
                 tempo=random.uniform(0.85, 1.2), heim=(p.x, p.y, p.z), ort="sitz" if sitz else "heim", heim_ort="sitz" if sitz else "heim",
                 daheim=True, heim_kurs=r.yaw + 90.0, spur_t=random.random() * 0.2, hoch=0.0, mut=random.uniform(0.7, 1.15))
        if sitz: b["zu"] = "sitzt"
        g["voegel"].append(b); T["voegel"].append(b); T["bekannt"].add(a)


# ---------- Hilfen ----------
def anim(b, name, loop=True, rate=1.0, pos=None):
    seq = K.V.get(("taube", name))
    if seq is None: return
    if b["clip"] != name:
        b["c"].play_animation(seq, loop); b["clip"] = name; b["rate"] = None
        if pos is not None: b["c"].set_position(pos, False)
    if b["rate"] != rate:
        b["c"].set_play_rate(rate); b["rate"] = rate


def setzen(b, vorn=None, oben=(0.0, 0.0, 1.0)):
    """Actor an (x,y,z) mit Blickrichtung kurs (Grad) bzw. Vektor vorn und Oben-Vektor"""
    if vorn is None:
        k = math.radians(b["kurs"]); vorn = (math.cos(k), math.sin(k), 0.0)
    f = _vec(*vorn); u = _vec(*oben)
    rot = unreal.MathLibrary.make_rot_from_yz(f, u) if MESH_VORN[1] > 0 else unreal.MathLibrary.make_rot_from_yz(f * -1.0, u)
    b["a"].set_actor_location_and_rotation(_vec(b["x"], b["y"], b["z"]), rot, False, True)


def raster_h(g, x, y):
    r = g["dat"]["raster"]; st = r["st"]; nx = r["nx"]
    i = int(round((x - r["x0"]) / st)); j = int(round((y - r["y0"]) / st))
    if i < 0 or j < 0 or i >= nx or j >= nx: return None
    k = j * nx + i
    return r["h"][k] if r["ok"][k] else None


def strahl(a, b):
    h = unreal.SystemLibrary.line_trace_single(T["welt"], a, b, unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, True, [T["pawn"]], unreal.DrawDebugTrace.NONE, True)
    if h is None: return None
    t = h.to_tuple()
    return t[4] if t[0] else None


def boden_unter(x, y, z):
    p = strahl(_vec(x, y, z + 150), _vec(x, y, z - 400))
    return p.z if p else None


def ton(name, x, y, z, laut=1.0, hoehe=1.0):
    s = K.V.get(("taube_s", name))
    if s is None: return
    try:
        unreal.GameplayStatics.play_sound_at_location(T["welt"], s, _vec(x, y, z), unreal.Rotator(0, 0, 0), laut, hoehe, 0.0,
                                                      K.V.get(("taube", "daempfung")), None, None)
    except Exception as e:
        if not T.get("ton_fehler"): K.log("Tauben-Ton", e); T["ton_fehler"] = True


# ---------- Bezier-Flug ----------
def bez(P, u):
    a = 1 - u
    return tuple(a * a * a * P[0][i] + 3 * a * a * u * P[1][i] + 3 * a * u * u * P[2][i] + u * u * u * P[3][i] for i in range(3))


def bez_d(P, u):
    a = 1 - u
    return tuple(3 * a * a * (P[1][i] - P[0][i]) + 6 * a * u * (P[2][i] - P[1][i]) + 3 * u * u * (P[3][i] - P[2][i]) for i in range(3))


def bahn(p0, p3, zusatz=0.0):
    dx, dy = p3[0] - p0[0], p3[1] - p0[1]; L = math.hypot(dx, dy) + 1e-3; ux, uy = dx / L, dy / L
    dz = p3[2] - p0[2]
    h1 = max(260.0, 0.25 * L, dz * 0.9 + 200) + zusatz
    p1 = (p0[0] + ux * L * 0.18, p0[1] + uy * L * 0.18, p0[2] + h1)
    p2 = (p3[0] - ux * L * 0.22, p3[1] - uy * L * 0.22, p3[2] + 160 + max(0.0, -dz) * 0.25 + zusatz * 0.6)
    return [p0, p1, p2, p3]


def bahn_frei(P, n=9):
    a = P[0]
    for k in range(1, n + 1):
        b = bez(P, k / n)
        if k == 1: a = (a[0], a[1], a[2] + 40)
        if k == n: b = (b[0], b[1], b[2] + 40)
        if strahl(_vec(*a), _vec(*b)) is not None: return False
        a = b
    return True


def bahn_planen(p0, p3, n=9):
    for zus in (0.0, 450.0, 1000.0):
        P = bahn(p0, p3, zus)
        if bahn_frei(P, n): return P
    return None


# ---------- Ziele ----------
def ziel_waehlen(g, spieler, start):
    dat = g["dat"]; kand = []
    wx, wy = start[0] - spieler.x, start[1] - spieler.y; wl = math.hypot(wx, wy) + 1e-3; wx, wy = wx / wl, wy / wl
    for p in dat["sitz"]:
        kand.append(("sitz", p))
    for p in dat["ruhig"]:
        kand.append(("ruhig", p))
    random.shuffle(kand)
    best = []
    for art, p in kand:
        dx, dy = p[0] - start[0], p[1] - start[1]; d = math.hypot(dx, dy)
        if d < 1800 or d > 6200: continue
        weg = (dx * wx + dy * wy) / d
        if weg < -0.25: continue
        if math.hypot(p[0] - spieler.x, p[1] - spieler.y) < 900: continue
        best.append(((1.4 if art == "sitz" else 1.0) * (1 + weg) + random.random() * 0.8, art, p))
    best.sort(key=lambda e: -e[0])
    return best


def platz_neben(art, p, k):
    """k-ter Platz bei einem Anker: auf Kanten entlang der Kante (35 cm), am Boden in einer Scheibe"""
    if art == "sitz":
        yaw = math.radians(p[3]); tx, ty = -math.sin(yaw), math.cos(yaw)
        s = (k + 1) // 2 * (1 if k % 2 else -1) * 36.0
        x, y = p[0] + tx * s, p[1] + ty * s
        z = boden_unter(x, y, p[2])
        if z is None or abs(z - p[2]) > 30: return None
        return (x, y, z, p[3])
    r = 60 + 45 * math.sqrt(k) ; a = k * 2.39996
    x, y = p[0] + math.cos(a) * r, p[1] + math.sin(a) * r
    z = boden_unter(x, y, p[2])
    if z is None or abs(z - p[2]) > 40: return None
    return (x, y, z, random.uniform(-180, 180))


# ---------- Verhalten ----------
def abflug(g, b0, spieler, fahrt=None):
    """Schwarm einer Gruppe aufscheuchen: b0 zuerst, andere mit Verzögerung; fahrt = (ux, uy, m/s): Roller -> fast gleichzeitig, steiler, schneller"""
    ziele = ziel_waehlen(g, spieler, (b0["x"], b0["y"], b0["z"]))
    if fahrt:          # nicht in Fahrtrichtung vor dem Roller her, lieber zur Seite
        def quer(e):
            dx, dy = e[2][0] - b0["x"], e[2][1] - b0["y"]; return e[0] - 1.6 * max(0.0, (dx * fahrt[0] + dy * fahrt[1]) / (math.hypot(dx, dy) + 1e-3) - 0.45)
        ziele.sort(key=lambda e: -quer(e))
    flieger = [b for b in g["voegel"] if b["zu"] in ("boden", "sitzt") and abs(b["z"] - b0["z"]) < 300]
    flieger.sort(key=lambda b: math.hypot(b["x"] - b0["x"], b["y"] - b0["y"]))
    groesse = len(flieger)
    # große Schwärme: weit entfernte Tiere bleiben teils sitzen
    if groesse > 14 and not fahrt:
        flieger = [b for b in flieger if math.hypot(b["x"] - spieler.x, b["y"] - spieler.y) < 1100 or random.random() < 0.55]
    anker = []
    for gew, art, p in ziele[:6]:
        anker.append((art, p))
    if not anker:
        anker = [("heim", (g["cx"] + random.uniform(-300, 300), g["cy"] + random.uniform(-300, 300), g["dat"]["boden"], 0))]
    k_anker = {}
    for rang, b in enumerate(flieger):
        art, p = anker[min(len(anker) - 1, rang // 9)]
        k = k_anker.get(id(p), 0); k_anker[id(p)] = k + 1
        b["ziel_anker"] = (art, p, k)
        b["zu"] = "warten"; b["hast"] = bool(fahrt)
        if fahrt: b["tn"] = T["t"] + (0.0 if b is b0 else min(0.55, 0.03 + 0.011 * rang) + random.uniform(0.0, 0.16))
        else: b["tn"] = T["t"] + (0.0 if b is b0 else 0.07 + 0.035 * rang + random.uniform(0.0, 0.35))
    g["alarm"] = T["t"]; g["rueck"] = T["t"] + random.uniform(28, 70)
    laut = min(1.0, (0.65 if fahrt else 0.45) + 0.03 * groesse)
    ton("Abflug%d" % random.randint(1, 3), b0["x"], b0["y"], b0["z"] + 30, laut, random.uniform(0.92, 1.08))
    if groesse > (4 if fahrt else 10):
        T.setdefault("toene", []).append((T["t"] + 0.25, "Abflug%d" % random.randint(1, 3), b0["x"], b0["y"], b0["z"], laut * 0.8))
    if groesse > 24:
        T["toene"].append((T["t"] + 0.55, "Abflug%d" % random.randint(1, 3), g["cx"], g["cy"], b0["z"], laut * 0.7))


def losfliegen(b):
    art, p, k = b["ziel_anker"]
    z = None
    for kk in (k, k + 7, k + 15, k + 3):
        z = platz_neben(art, p, kk) if art != "heim" else (p[0], p[1], p[2], 0)
        if z: break
    if z is None: z = (b["heim"][0], b["heim"][1], b["heim"][2], random.uniform(-180, 180)); art = "heim"
    P = bahn_planen((b["x"], b["y"], b["z"]), z[:3])
    if P is None:
        z = (b["heim"][0], b["heim"][1], b["heim"][2], 0); art = "heim"
        P = bahn((b["x"], b["y"], b["z"]), z[:3], 600.0)
    L = 0.0; q = P[0]
    for i in range(1, 9):
        r = bez(P, i / 8); L += math.dist(q, r); q = r
    hast = b.pop("hast", False)
    v = random.uniform(980, 1200) if hast else random.uniform(780, 950)
    b.update(zu="start", P=P, dauer=max(1.8, L / v), tf=0.0, ziel=z, ziel_art=art, hoch=0.0, hoch_ziel=0.0)
    anim(b, "Start", False, random.uniform(1.2, 1.4) if hast else random.uniform(0.95, 1.1))


def flug_tick(b, dt):
    b["tf"] += dt
    if b["zu"] == "start":
        if b["tf"] < 0.12: return
        b["zu"] = "flug"; b["tf"] = 0.0
    u_t = min(1.0, b["tf"] / b["dauer"])
    # Zeitverzerrung: anfahren, am Ende abbremsen
    u = u_t * u_t * (3 - 2 * u_t) * 0.55 + u_t * 0.45
    p = bez(b["P"], u); d = bez_d(b["P"], u)
    # Ausweichen: kurzer Strahl in Flugrichtung
    b["spur_t"] -= dt
    if b["spur_t"] <= 0 and u_t < 0.85:
        b["spur_t"] = 0.22
        dl = math.sqrt(d[0] ** 2 + d[1] ** 2 + d[2] ** 2) + 1e-3
        a = _vec(*p); e = _vec(p[0] + d[0] / dl * 260, p[1] + d[1] / dl * 260, p[2] + d[2] / dl * 260 + b["hoch"])
        if strahl(a + _vec(0, 0, b["hoch"]), e) is not None: b["hoch_ziel"] = min(b["hoch_ziel"] + 180, 900)
    b["hoch_ziel"] *= (1 - min(1.0, dt * 0.25)) if u_t > 0.6 else 1.0
    if u_t > 0.8: b["hoch_ziel"] = 0.0
    b["hoch"] += (b["hoch_ziel"] - b["hoch"]) * min(1.0, dt * 3)
    b["x"], b["y"], b["z"] = p[0], p[1], p[2] + b["hoch"]
    rest = (1 - u_t) * b["dauer"]
    hl = math.hypot(d[0], d[1]) + 1e-3
    steig = math.degrees(math.atan2(d[2], hl))
    kurs = math.degrees(math.atan2(d[1], d[0]))
    dk = (kurs - b["kurs"] + 540) % 360 - 180
    b["kurs"] = kurs
    quer = max(-38.0, min(38.0, -dk / max(dt, 1e-3) * 0.12))
    b["quer"] = b.get("quer", 0.0) + (quer - b.get("quer", 0.0)) * min(1.0, dt * 4)
    nick = max(-28.0, min(30.0, steig * 0.6))
    if rest <= TOUCH:
        if b["clip"] != "Landen":
            anim(b, "Landen", False, 1.0, pos=TOUCH - rest)
            if random.random() < 0.3: ton("Landung", b["x"], b["y"], b["z"], 0.35)
        nick = nick * 0.3
    elif b["clip"] != "Start" or b["c"].get_position() > 0.5:
        dreh = dk / max(dt, 1e-3)
        if rest <= TOUCH + 0.9 and u_t > 0.5: wunsch, rate = "Anflug", 1.0
        elif d[2] < -0.25 * hl and u_t > 0.45:
            wunsch, rate = ("Gleiten", 1.0) if (T["t"] + b.setdefault("phase", random.random() * 3)) % 2.4 < 1.3 else ("Sinken", b["tempo"])
        elif abs(dreh) > 55: wunsch, rate = ("Kurve_R" if dreh > 0 else "Kurve_L"), b["tempo"]
        else: wunsch, rate = "Fliegen", b["tempo"] * (1.1 if steig > 10 else 1.0)
        if wunsch != b["clip"] and (T["t"] - b.get("clip_t", -9) > 0.35 or wunsch == "Anflug"):
            anim(b, wunsch, True, rate); b["clip_t"] = T["t"]
    # Ausrichtung: vorn = Flugrichtung (geneigt), oben gekippt (Kurve)
    k = math.radians(kurs); n = math.radians(nick if rest > TOUCH else 0.0); q = math.radians(b["quer"])
    vorn = (math.cos(k) * math.cos(n), math.sin(k) * math.cos(n), math.sin(n))
    seite = (-math.sin(k), math.cos(k), 0.0)
    oben = (-math.sin(n) * math.cos(k) * math.cos(q) + seite[0] * math.sin(q), -math.sin(n) * math.sin(k) * math.cos(q) + seite[1] * math.sin(q), math.cos(n) * math.cos(q))
    setzen(b, vorn, oben)
    if u_t >= 1.0:
        z = b["ziel"]; b["x"], b["y"], b["z"] = z[0], z[1], z[2]; b["kurs"] = z[3] if b["ziel_art"] == "sitz" else b["kurs"]
        b["quer"] = 0.0
        b["zu"] = "landet"; b["tn"] = T["t"] + (1.2 - TOUCH); setzen(b)
        b["daheim"] = b["ziel_art"] == "heim"
        b["ort"] = b["heim_ort"] if b["daheim"] else b["ziel_art"]
        if b["daheim"]: b["kurs"] = random.uniform(-180, 180) if b["ort"] == "heim" else b["heim_kurs"]


def boden_tick(b, dt, spieler, sv, g):
    """Bodenverhalten (heim: mit Raster laufen, sonst nur am Platz)"""
    t = T["t"]
    if b.get("geh"):
        gx, gy = b["geh"]; dx, dy = gx - b["x"], gy - b["y"]; d = math.hypot(dx, dy)
        v = V_GEH * b["geh_rate"] * b["tempo"]
        if d < v * dt + 1:
            b["geh"] = None; b["sub"] = "stehen"; b["tn"] = t + random.uniform(0.3, 2.0); anim(b, "Stehen", True, random.uniform(0.9, 1.1))
        else:
            b["x"] += dx / d * v * dt; b["y"] += dy / d * v * dt
            h = raster_h(g, b["x"], b["y"]) if b["ort"] == "heim" else None
            if h is not None: b["z"] += (h - b["z"]) * min(1.0, dt * 10)
            soll = math.degrees(math.atan2(dy, dx)); dk = (soll - b["kurs"] + 540) % 360 - 180
            b["kurs"] += max(-dt * 360, min(dt * 360, dk))
            setzen(b)
        return
    if t < b["tn"]: return
    # neue Handlung
    r = random.random()
    kann_gehen = b["ort"] == "heim"
    if kann_gehen and r < 0.32:
        for _ in range(6):
            a = random.uniform(0, 2 * math.pi); s = random.uniform(40, 220)
            x, y = b["x"] + math.cos(a) * s, b["y"] + math.sin(a) * s
            if math.hypot(x - g["cx"], y - g["cy"]) > g["dat"]["R"] + 150: continue
            if raster_h(g, x, y) is None or raster_h(g, (x + b["x"]) / 2, (y + b["y"]) / 2) is None: continue
            if any(o is not b and math.hypot(o["x"] - x, o["y"] - y) < 28 for o in g["voegel"]): continue
            b["geh"] = (x, y); b["geh_rate"] = random.uniform(0.85, 1.15); b["sub"] = "gehen"
            anim(b, "Gehen", True, b["geh_rate"] * b["tempo"]); return
    if r < 0.72 and b["ort"] != "sitz":
        b["sub"] = "picken"; anim(b, "Picken", True, random.uniform(0.85, 1.2)); b["tn"] = t + random.uniform(1.3, 5.0)
    elif r < 0.86:
        b["sub"] = "umschauen"; anim(b, "Umschauen", False, random.uniform(0.9, 1.15)); b["tn"] = t + 2.4
    else:
        b["sub"] = "stehen"; anim(b, "Stehen", True, random.uniform(0.85, 1.15)); b["tn"] = t + random.uniform(1.5, 5.0)


def weggehen(b, g, spieler):
    """vor einer langsam näherkommenden Figur ein Stück weglaufen (statt gleich aufzufliegen)"""
    dx, dy = b["x"] - spieler.x, b["y"] - spieler.y; d = math.hypot(dx, dy) + 1e-3
    for w in (0, 35, -35, 70, -70):
        a = math.atan2(dy, dx) + math.radians(w + random.uniform(-15, 15))
        x, y = b["x"] + math.cos(a) * 90, b["y"] + math.sin(a) * 90
        if raster_h(g, x, y) is not None:
            b["geh"] = (x, y); b["geh_rate"] = 1.9; b["sub"] = "weg"
            anim(b, "Gehen", True, 1.9 * b["tempo"]); return True
    return False


def tempo_figur(S, sp, dt):
    """Tempo der Figur in cm/s; der Roller darf sie auch per set_actor_location bewegen, dann zählt der Ortsunterschied"""
    v = S["pawn"].get_velocity(); alt = T.get("sp_alt"); T["sp_alt"] = (sp.x, sp.y)
    ax, ay = T.get("sp_v", (0.0, 0.0))
    if alt and dt > 1e-4:
        wx, wy = (sp.x - alt[0]) / dt, (sp.y - alt[1]) / dt
        if math.hypot(wx, wy) > 3000: wx = wy = ax = ay = 0.0          # Teleport/Respawn
        k = min(1.0, dt * 10); ax += (wx - ax) * k; ay += (wy - ay) * k
    T["sp_v"] = (ax, ay)
    return v if math.hypot(v.x, v.y) >= math.hypot(ax, ay) * 0.8 else _vec(ax, ay, 0.0)


def faehrt(S, sv):
    """Roller aktiv? Schalter S["roller"]["aktiv"] (Modul roller.py) und in Bewegung > 2 m/s"""
    r = S.get("roller"); r = r.get("aktiv") if isinstance(r, dict) else r       # roller.py: dict mit "aktiv", immer vorhanden
    return bool(r or T.get("test_fahrt")) and sv > (1.6 if T.get("fahrt") else 2.0)


def tick(S, dt):
    if S.get("hud", {}).get("pause"): return
    if S.get("sturm"): return              # Sturm (datensturm.py): Tauben sind in Deckung (ausgeblendet), Schwärme ruhen
    if "bekannt" not in T: return
    t0 = time.perf_counter()
    try:
        T["abgleich"] -= dt
        if T["abgleich"] <= 0: T["abgleich"] = 3.0; abgleich(S)
        _tick(S, dt)
    finally:
        T["ms"] = T.get("ms", 0.0) * 0.95 + (time.perf_counter() - t0) * 1000 * 0.05


def _tick(S, dt):
    T["t"] += dt; t = T["t"]; T["welt"] = S["welt"]; T["pawn"] = S["pawn"]
    sp = S["pawn"].get_actor_location(); vel = tempo_figur(S, sp, dt)
    sv = math.hypot(vel.x, vel.y) / 100.0
    fahrt = T["fahrt"] = faehrt(S, sv)
    # Fluchtabstand (cm): gehend ~1,5 m, rennend deutlich mehr, schleichend weniger
    flucht = 150.0 + 75.0 * max(0.0, sv - 1.5)
    if S.get("schleichen") and not fahrt: flucht = 85.0
    if fahrt: ux, uy = vel.x / (sv * 100 + 1e-3), vel.y / (sv * 100 + 1e-3)
    for zeit, n, x, y, z, l in list(T.get("toene", [])):
        if t >= zeit: ton(n, x, y, z, l, random.uniform(0.9, 1.1)); T["toene"].remove((zeit, n, x, y, z, l))
    for g in T["gruppen"].values():
        dg = math.hypot(g["cx"] - sp.x, g["cy"] - sp.y)
        unterwegs = any(b["zu"] not in ("boden", "sitzt") or not b["daheim"] for b in g["voegel"])
        if dg > AKTIV_R and not unterwegs: continue
        # Rückkehr nach einiger Zeit, wenn die Figur weg ist
        if g["rueck"] and t > g["rueck"]:
            if dg > g["dat"]["R"] + 1200:
                for b in g["voegel"]:
                    if b["zu"] in ("boden", "sitzt") and not b["daheim"]:
                        b["ziel_anker"] = ("heim", b["heim"], 0); b["zu"] = "warten"; b["tn"] = t + random.uniform(0, 5)
                g["rueck"] = None
            else:
                g["rueck"] = t + 8.0
        for b in g["voegel"]:
            zu = b["zu"]
            if zu in ("start", "flug"):
                flug_tick(b, dt); continue
            if zu == "warten":
                if t >= b["tn"]: losfliegen(b)
                continue
            if zu == "landet":
                if t >= b["tn"]:
                    b["zu"] = "boden" if b["ort"] != "sitz" else "sitzt"; b["sub"] = "stehen"; b["tn"] = t + random.uniform(0.5, 2.5)
                    b["geh"] = None; anim(b, "Stehen", True, 1.0)
                continue
            # Boden/Sitz: Fluchtprüfung
            dx, dy, dz = b["x"] - sp.x, b["y"] - sp.y, b["z"] - (sp.z - 90)
            d = math.hypot(dx, dy)
            if abs(dz) < 250:
                naeher = ((vel.x * dx + vel.y * dy) / (d + 1e-3)) / 100.0     # > 0 = Figur kommt näher
                grenze = flucht + (60.0 if naeher > 2.5 else 0.0)
                if fahrt:
                    # Roller: voraus nach Zeit bis zur Begegnung (FAHRT_T), seitlich der Spur nur nah, dahinter kaum
                    vor = dx * ux + dy * uy; quer = abs(-dx * uy + dy * ux)
                    if (0 < vor < sv * 100 * FAHRT_T * b["mut"] and quer < 130 + 0.35 * vor) or d < 260:
                        abflug(g, b, sp, (ux, uy, sv)); continue
                elif d < grenze:
                    abflug(g, b, sp); continue
                if d < 300 and zu == "boden" and b["ort"] == "heim" and sv < 2.5 and b.get("sub") != "weg" and naeher > 0.2:
                    if weggehen(b, g, sp): continue
            boden_tick(b, dt, sp, sv, g)
    # Gurren in der Nähe
    if t > T["naechst_gurr"]:
        T["naechst_gurr"] = t + random.uniform(2.5, 7.0)
        nah = [b for b in T["voegel"] if b["zu"] in ("boden", "sitzt") and math.hypot(b["x"] - sp.x, b["y"] - sp.y) < 2500]
        if nah:
            b = random.choice(nah); ton("Gurren%d" % random.randint(1, 8), b["x"], b["y"], b["z"] + 20, random.uniform(0.6, 1.0), random.uniform(0.88, 1.1))
