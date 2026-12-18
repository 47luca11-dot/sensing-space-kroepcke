# Drohnen, Alarm und Fang – Port von Mos web/js/drohnen.js, alarm.js und fang.js (Branch mohammad/mech-figur, Commit a71a1048).
# 14 Späh-Drohnen fliegen Mos Routen (Kröpcke, Georgstraße, Bahnhofstraße, Opernplatz, Markthalle, Holzmarkt ...), scannen mit
# einem Lichtkegel, erfassen die Figur (Bernstein -> Rot), funken Alarm, suchen nach Lärm. Alarmpegel 0..3 (RUHIG, AUFMERKSAM,
# GESUCHT, RÄUMUNG) steigt durch Lärm (Scan, Rennen, Düsen, Stampfer, Stolpern, Patchen) und Entdeckung, sinkt in der Ruhe.
# Fang: eine rote Drohne mit der Figur im Kegel hält sie 3 s fest -> mit dem Grappler treffen (Absturz) oder "geräumt" (Startpunkt).
# Grappler (grappler.py): Haken an der Drohne, Umschalt am Boden = herunterreißen, Leertaste direkt darunter = abstoßen.
# Stampfer stört Drohnen im Umkreis von 14 m (blind, sacken ab).
# Schnittstelle für andere Module: melden(S, ort, staerke) (Lärm, ort = unreal.Vector in cm), S["alarm"] = Pegel 0..3,
#   K.ereignis("alarm_stufe"/"fang"/"befreit"/"geraeumt"); Lärm aus parkour/grappler kommt über K.ereignis -> bei_ereignis().
# Bild: Komponenten in BP_FigurSpieler (Scripts/figuren/drohnen_bauen.py), weil Python im -game keine Komponenten anlegen kann.
# Einheiten intern cm, UE-Achsen (+X Ost, -Y Nord, Z oben; Ursprung Kröpcke-Uhr). Mos Rahmen: Meter, +X Ost, -Z Nord, Y oben.
# 14.12. nachts (Luca): Drohnen gibt es nur mit aufgesetzter Brille (scan.getragen): sonst ruhen sie unsichtbar (kein Flug, kein Scan,
#   kein Alarm). Mit Brille fliegen sie, sind aber nur sichtbar, wenn die verschlissene Brille reißt (scan.drohnen_sichtbar(), stotternd),
#   und zwar als feine rote Punktwolke (seit 16.12. M_DrohnePunkteRot, vorher bläulich M_DrohnePunkte). Summen nur, solange sichtbar.
import unreal, math, time, json, os
PUNKT_MAT = "/Game/Spiel/Holo4/v13/M_DrohnePunkteRot"      # 16.12. (Luca): in NOON unsichtbar, nur mit Ausrüstung zu sehen -> rot statt blau (GS_Test/Scripts/holo5_punkte.py)
K = None
D = {}          # Drohnen
A = {}          # Alarm
F = {}          # Fang-Bild

DR = dict(scale=1.15, hoehe=420.0, tempo=230.0, halt=2.6, kegel=17.0, reichweite=1700.0, neigung=52.0, schwenk=34.0,
          erfassen=0.75, verlieren=0.6, suchen=4.5, funk=3.0, gestoert=5.5, aus=12.0, treffer_r=95.0, lod=2800.0,
          sicht=15000.0, kegel_hell=2.6, fleck_hell=2.0)
STUFE = [dict(tempo=1.0, weit=1.0, erfassen=1.0, suchen=1.0), dict(tempo=1.3, weit=1.15, erfassen=0.8, suchen=1.6),
         dict(tempo=1.7, weit=1.35, erfassen=0.6, suchen=2.6), dict(tempo=2.1, weit=1.6, erfassen=0.45, suchen=4.0)]
HORCH_R = 9500.0
AL = dict(scan=0.5, rennen=0.035, duese=0.12, stampf=0.3, stolpern=0.1, drohne_runter=0.4, erfasst=1.0, funk=0.5, ruhe=10.0,
          sinken=0.03, sinken_leise=0.05, fang=3.0, hyst=0.3, horch_pause=2.5)
STUFEN = ("RUHIG", "AUFMERKSAM", "GESUCHT", "RÄUMUNG")
STUFE_HOCH = ("", "AUFMERKSAM · EINE DROHNE KOMMT NACHSEHEN", "GESUCHT · LEISE BLEIBEN", "RÄUMUNG · NICHT IM KEGEL BLEIBEN")
# Routen in Mos Rahmen (m, [x, z]); schleife = Runde, sonst hin und zurück
ROUTEN = [
    ("Kröpcke", True, [(-30, -20), (2, -22), (15, -6), (-25, -4)]),
    ("Georgstraße", False, [(-42, -18), (-62, -22), (-80, -24)]),
    ("Bahnhofstraße", False, [(12, -50), (30, -85), (50, -112)]),
    ("Opernplatz", True, [(46, 66), (78, 68), (80, 82), (46, 84)]),
    ("Durchgang Süd", False, [(-50, 60), (-58, 95), (-67, 126)]),
    ("Kröpcke Südwest", False, [(-38.5, 49.9), (-59.4, 83.7), (-75, 124.8)]),
    ("Kröpcke Südost", False, [(23.8, 65.3), (35.2, 87.6), (68.1, 78.1)]),
    ("Georgstraße West", False, [(-91.6, -36.7), (-111.8, -50.8), (-145.7, -44.3)]),
    ("Opernplatz Nord", False, [(94.1, 61), (63.3, 52.1), (45.7, 75.1)]),
    ("Markthalle", False, [(-282.1, 394.7), (-245.2, 373), (-221.1, 348.1)]),
    ("Weg zum Kiosk", False, [(-328.1, 430.7), (-358.2, 397.7), (-388.9, 385.2)]),
    ("Holzmarkt Ost", False, [(-368.8, 352), (-351.7, 376.4)]),
    ("Holzmarkt Süd", False, [(-406.7, 381.7), (-443.1, 365.9), (-445.7, 391.5)]),
    ("Holzmarkt Nord", False, [(-426.3, 341.9), (-423.2, 309.1), (-428, 278.5)]),
]
AMBER = (1.0, 0.52, 0.08)
ROT = (1.0, 0.08, 0.04)
# Scannerauge im Drohnen-Rahmen (cm; vorn, rechts, oben): Mo: (0, bb.min.y * 0.55, bb.min.z * 0.62) * scale, Nase = -Z
AUGE = (0.9513 * 0.62 * 115.0, 0.0, -0.3428 * 0.55 * 115.0)
# Helligkeiten in Unreal: Mos Werte (DR) gelten für three.js ohne Belichtung; im Kröpcke-Level steht die Belichtung auf EV 10-15
# (Tageslicht) -> Leuchtflächen brauchen ~2500-fache Werte, Spot in Candela (PIE-Test 10.12.)
HELL = dict(kegel=2500.0, fleck=9000.0, auge=10000.0, ring=12000.0, fang=12000.0, spot=400000.0)
# Fleck/Ringe über dem Trefferpunkt: die Schneedecke hebt die sichtbare Oberfläche über die Kollision -> 3 cm lagen darunter
FLECK_HOCH = 20.0
PFAD = "/Game/Drohnen/"
DATEN = "drohnen_daten.json"        # von drohnen_bauen.py: Drehung des importierten Modells (Nase -> +X)


# ---------------- kleine Mathematik (Tupel statt unreal.Vector, schneller) ----------------
def clamp(x, a, b): return a if x < a else (b if x > b else x)
def wrap(a): return math.atan2(math.sin(a), math.cos(a))
def vec(x, y, z): return unreal.Vector(x, y, z)
def tv(v): return (v.x, v.y, v.z)
def add(a, b, k=1.0): return (a[0] + b[0] * k, a[1] + b[1] * k, a[2] + b[2] * k)
def sub(a, b): return (a[0] - b[0], a[1] - b[1], a[2] - b[2])
def dot(a, b): return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]
def laenge(a): return math.sqrt(a[0] * a[0] + a[1] * a[1] + a[2] * a[2])
def norm(a):
    l = laenge(a)
    return (a[0] / l, a[1] / l, a[2] / l) if l > 1e-9 else (0.0, 0.0, -1.0)
def lerp3(a, b, k): return (a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k, a[2] + (b[2] - a[2]) * k)
def farbe(k): return lerp3(AMBER, ROT, k)
def smoothstep(a, b, x):
    t = clamp((x - a) / (b - a), 0.0, 1.0) if b != a else (1.0 if x >= b else 0.0)
    return t * t * (3 - 2 * t)


def mo(x, z): return (x * 100.0, z * 100.0)          # Mos Meter (x Ost, z Süd) -> UE cm (x Ost, y Süd)


# ---------------- Vorrat / Sitzung ----------------
def vorrat(V):
    try: V["m_drohne_punkte"] = unreal.load_asset(PUNKT_MAT if unreal.EditorAssetLibrary.does_asset_exist(PUNKT_MAT) else "/Game/Spiel/Effekte/v7/M_DrohnePunkte")
    except Exception: V["m_drohne_punkte"] = None
    for n in ("SM_Drohne", "SM_Drohne_Fern", "S_Drohne_Summen", "S_Drohne_Lock", "S_Drohne_Piep", "ATT_Drohne"):
        try:
            a = unreal.load_asset(PFAD + n)
            if a: V[n] = a
        except Exception as e:
            K.log("drohnen vorrat " + n, e)


def _asset(n):
    a = K.V.get(n)
    if a is None:
        try: a = unreal.load_asset(PFAD + n)
        except Exception: a = None
        if a: K.V[n] = a
    return a


def start(S):
    D.clear(); A.clear(); F.clear()
    D.update(an=False, T=0.0, schon=0.0, stufe=0, liste=[], ringe=[], frei_ringe=[], spot_an=False, summen=[], rot_mesh=None,
             start=None, start_yaw=0.0, hinweis=False)
    A.update(pegel=0.0, stufe=0, ruhe_t=0.0, fang_t=0.0, horch_t=0.0, laut=None, laut_neu=False, faenger=None, blick=0.0, sek=0)
    F.update(T=0.0, an=0.0, sichtbar=None)
    S["alarm"] = 0.0
    if K.TEST.get("keine_drohnen"): return
    try:
        _aufbauen(S)
    except Exception as e:
        K.log("drohnen: Aufbau fehlgeschlagen", e); D["an"] = False


def sitzung_ende():
    for h in D.get("summen", []):
        try: h["c"].stop()
        except Exception: pass
    D.clear(); A.clear(); F.clear()


def _komponenten(S):
    k = {}
    for c in S["pawn"].get_components_by_class(unreal.SceneComponent):
        n = c.get_name()
        if n.startswith("Drohne") or n.startswith("Fang_"): k[n] = c
    return k


def _mid(c):
    try: return c.create_dynamic_material_instance(0, c.get_material(0), "")
    except Exception:
        try: return c.create_dynamic_material_instance(0)
        except Exception: return None


def _aufbauen(S):
    k = _komponenten(S)
    if "Drohne_00" not in k or "Drohne_Licht" not in k:
        K.log("drohnen: BP_FigurSpieler hat keine Drohnen-Komponenten -> Scripts/figuren/drohnen_bauen.py im Editor ausführen")
        return
    try:
        dat = json.load(open(os.path.join(os.path.dirname(__file__), DATEN), encoding="utf-8"))
        r = dat.get("rot_mesh", [0.0, 90.0, 0.0])
    except Exception:
        r = [0.0, 90.0, 0.0]
    D["rot_mesh"] = unreal.Rotator(roll=r[0], pitch=r[1], yaw=r[2]) if len(r) == 3 else unreal.Rotator(yaw=90.0)
    D["k"] = k
    D["nah"], D["fern"] = _asset("SM_Drohne"), _asset("SM_Drohne_Fern")
    for i, (name, schleife, wp) in enumerate(ROUTEN):
        sfx = "%02d" % i
        c = dict(koerper=k.get("Drohne_" + sfx), auge=k.get("Drohne_Auge_" + sfx), kegel=k.get("Drohne_Kegel_" + sfx),
                 fleck=k.get("Drohne_Fleck_" + sfx))
        if not all(c.values()): continue
        d = dict(i=i, name=name, schleife=schleife, wp_mo=wp, wp=None, c=c, bereit=False, versuch=0.0, sichtbar=None, lod=0)
        d["m"] = dict(auge=_mid(c["auge"]), kegel=_mid(c["kegel"]), fleck=_mid(c["fleck"]))
        if d["m"]["fleck"]:
            try: d["m"]["fleck"].set_scalar_parameter_value("Phase", i * 1.7)
            except Exception: pass
        for kk in c.values(): kk.set_visibility(False, False)
        c["koerper"].set_world_scale3d(vec(DR["scale"], DR["scale"], DR["scale"]))
        _punkt_material(c["koerper"])
        c["auge"].set_world_scale3d(vec(0.15, 0.15, 0.15))
        D["liste"].append(d)
    for i in range(8):
        r = k.get("Drohne_Ring_%d" % i)
        if r: r.set_visibility(False, False); D["frei_ringe"].append(dict(c=r, m=_mid(r)))
    D["licht"] = k["Drohne_Licht"]; D["licht"].set_intensity(0.0)
    for n in ("Fang_Ring", "Fang_Rand", "Fang_Saeule", "Fang_Strahl"):
        c = k.get(n)
        if c: c.set_visibility(False, False); F[n] = dict(c=c, m=_mid(c))
    p = S["pawn"].get_actor_location(); D["start"] = p; D["start_yaw"] = S.get("yaw", 0.0)
    D["an"] = bool(D["liste"])
    K.log("drohnen: %d Drohnen, %d Ringe, Fang %s" % (len(D["liste"]), len(D["frei_ringe"]), "ja" if "Fang_Ring" in F else "nein"))


# Straßenboden unter (x, y): von 6 m abwärts, Vordächer/Dächer überspringen (wie Mos _boden: nicht von oben)
def _punkt_material(c):
    m = K.V.get("m_drohne_punkte")
    if not m or not c: return
    try:
        for j in range(max(1, c.get_num_materials())): c.set_material(j, m)
    except Exception as e: K.log("drohnen: Punktmaterial", e)


def _brille():
    """(auf, sichtbar): Brille getragen? Drohne gerade durch die Illusion sichtbar?"""
    sc = K.modul("scan")
    if not sc or not hasattr(sc, "getragen"): return True, True
    try:
        auf = sc.getragen(K.S)
        return auf, auf and sc.drohnen_sichtbar()
    except Exception: return True, True


def _strassenboden(x, y):
    z0 = 600.0
    for _ in range(5):
        h = K.boden_bei(x, y, z0, 4000.0)
        if not h: return None
        if h[0] <= 250.0: return h[0] if h[0] > -500.0 else None
        z0 = h[0] - 30.0
    return None


def _bereit_machen(d):
    wp = []
    for (x, z) in d["wp_mo"]:
        ux, uy = mo(x, z); g = _strassenboden(ux, uy)
        if g is None: return False
        wp.append((ux, uy, g))
    d.update(wp=wp, ziel=1, richtung=1, halt_t=DR["halt"] * 0.5 * (d["i"] % 2), x=wp[0][0], y=wp[0][1], z=wp[0][2] + DR["hoehe"],
             vx=0.0, vy=0.0, yaw=math.atan2(wp[1][1] - wp[0][1], wp[1][0] - wp[0][0]), bank=0.0, phase=d["i"] * 1.7,
             aim=(0.0, 0.0, -1.0), state="patrouille", k=0.0, lost_t=0.0, funk_t=0.0, letzte=(0.0, 0.0, 0.0), such_t=0.0,
             anflug_t=0.0, rot=0.0, kegel_len=800.0, sieht=False, basis=min(w[2] for w in wp), last=0.0, last_ziel=0.0, hell=1.0,
             innen=0.0, haelt=False, horch=False, stoer_t=0.0, stoer_p=None, aus_t=0.0, vz=0.0, spin=0.0, boden=None, boden_t=0.0,
             auge=(wp[0][0], wp[0][1], wp[0][2] + DR["hoehe"]), lock=False, bereit=True, draw=(0.0, 0.0, 0.0), pitch=0.0, roll=0.0)
    return True


def st(): return STUFE[clamp(D.get("stufe", 0), 0, 3)]
def weite(): return DR["reichweite"] * st()["weit"]


# ---------------- je Bild ----------------
def tick(S, dt):
    if not D.get("an") or S.get("menue"): return
    if S.get("ui_sperre") and not S.get("inv_offen"):
        _alles_aus(); return
    auf, D["flimmer"] = _brille()
    if not auf: _alles_aus(); return                     # ohne Brille gibt es keine Drohnen
    dt = min(dt, 0.1)
    D["T"] += dt; D["schon"] = max(0.0, D["schon"] - dt)
    T = D["T"]
    fu = K.fuss(); fuss = (fu.x, fu.y, fu.z)
    v = S["pawn"].get_velocity(); hv = math.hypot(v.x, v.y)
    boden = S["cm"].is_moving_on_ground()
    try:
        cmgr = unreal.GameplayStatics.get_player_camera_manager(S["welt"], 0); kam = tv(cmgr.get_camera_location())
    except Exception:
        kam = add(fuss, (0, 0, 160))
    brust = (fuss[0], fuss[1], fuss[2] + 120.0)
    naechste, nd = None, 1e18
    for d in D["liste"]:
        if not d["bereit"]:
            if T >= d["versuch"]:
                d["versuch"] = T + 2.0
                if not _bereit_machen(d): continue
            else: continue
        _flug(dt, d, brust)
        _scanner(dt, d, S, fuss)
        _zeichnen(dt, d, kam)
        e = laenge(sub(d["draw"], brust))
        if e < nd: nd, naechste = e, d
    _spot(naechste, nd)
    _ringe(dt)
    _ton(kam)
    _alarm_tick(S, dt, fuss, hv, boden)
    _fang_bild(S, dt, fuss)


def _alles_aus():
    if D.get("versteckt"): return
    D["versteckt"] = True
    for d in D["liste"]:
        if d.get("sichtbar"):
            for c in d["c"].values(): c.set_visibility(False, False)
            d["sichtbar"] = False
    if D.get("licht"): D["licht"].set_intensity(0.0)
    for h in D.get("summen", []): h["c"].set_volume_multiplier(0.001)


# ---------------- Flug ----------------
def _boden(d, x, y, z_von):
    """Boden unter der Drohne, gecacht (alle 0,2 s neu)"""
    if d["boden"] is None or D["T"] >= d["boden_t"]:
        h = K.boden_bei(x, y, z_von, 4000.0)
        d["boden"] = h[0] if h else d["basis"]; d["boden_t"] = D["T"] + 0.2
    return d["boden"]


def _naechster_wp(d):
    b, bd = 0, 1e18
    for i, w in enumerate(d["wp"]):
        e = math.hypot(w[0] - d["x"], w[1] - d["y"])
        if e < bd: bd, b = e, i
    return b


def _steuern(dt, d, tx, ty, tempo, blick=None):
    dx, dy = tx - d["x"], ty - d["y"]; L = math.hypot(dx, dy)
    vx = dx / L * min(tempo, L * 1.2) if L > 5.0 else 0.0
    vy = dy / L * min(tempo, L * 1.2) if L > 5.0 else 0.0
    a = min(1.0, dt * 1.6)
    d["vx"] += (vx - d["vx"]) * a; d["vy"] += (vy - d["vy"]) * a
    d["x"] += d["vx"] * dt; d["y"] += d["vy"] * dt
    yw = d["yaw"]
    if blick: yw = math.atan2(blick[1] - d["y"], blick[0] - d["x"])
    elif math.hypot(d["vx"], d["vy"]) > 30.0: yw = math.atan2(d["vy"], d["vx"])
    rate = clamp(wrap(yw - d["yaw"]) * 2.2, -1.4, 1.4)
    d["yaw"] += rate * dt
    d["bank"] += (-rate * 0.28 - d["bank"]) * min(1.0, dt * 3)        # wie bei Mo: kippt in der Kurve nach außen


def _flug(dt, d, brust):
    T = D["T"]; s = st()
    if d["state"] == "absturz":
        d["vz"] -= 1350.0 * dt; d["spin"] += dt * 8
        d["x"] += d["vx"] * dt; d["y"] += d["vy"] * dt; d["z"] += d["vz"] * dt
        h = K.boden_bei(d["x"], d["y"], d["z"] + 100.0, 6000.0)
        gz = (h[0] if h else d["basis"]) + 38.0
        if d["z"] <= gz:
            d.update(z=gz, state="aus", aus_t=DR["aus"], vx=0.0, vy=0.0, last=0.0)
            K.toast("DROHNE AUSGESCHALTET", 1.4)
            _ring((d["x"], d["y"], d["z"]), (1.4, 0.9, 0.4), 3.5)
            K.ereignis("drohne_aus", name=d["name"])
        d["draw"] = (d["x"], d["y"], d["z"]); d["pitch"] = math.degrees(d["spin"] * 0.7); d["roll"] = -math.degrees(d["spin"])
        return
    if d["state"] == "aus":
        d["aus_t"] -= dt
        d["draw"] = (d["x"], d["y"], d["z"]); d["pitch"] = 20.0; d["roll"] = -66.0
        if d["aus_t"] <= 0:
            d.update(state="patrouille", ziel=_naechster_wp(d), halt_t=0.0, spin=0.0, vz=0.0, bank=0.0)
        return
    st_ = d["state"]
    if st_ in ("gestoert", "gefesselt"):
        _steuern(dt, d, d["x"], d["y"], 0.0)
        if st_ == "gestoert":
            d["stoer_t"] -= dt
            if d["stoer_t"] <= 0:
                d.update(state="suchen", such_t=0.0, letzte=d["stoer_p"] or (d["x"], d["y"], d["z"]))
    elif st_ == "patrouille":
        z = d["wp"][d["ziel"]]
        dist = math.hypot(z[0] - d["x"], z[1] - d["y"])
        if dist < 60.0:
            d["halt_t"] += dt
            if d["halt_t"] > DR["halt"]:
                d["halt_t"] = 0.0
                if d["schleife"]: d["ziel"] = (d["ziel"] + 1) % len(d["wp"])
                else:
                    if not (0 <= d["ziel"] + d["richtung"] < len(d["wp"])): d["richtung"] *= -1
                    d["ziel"] += d["richtung"]
            _steuern(dt, d, z[0], z[1], 0.0)
        else:
            _steuern(dt, d, z[0], z[1], DR["tempo"] * s["tempo"])
    elif st_ in ("erfassen", "alarm"):
        hd = math.hypot(brust[0] - d["x"], brust[1] - d["y"])
        if st_ == "alarm" and hd > 900.0 and d["sieht"]: tx, ty = brust[0], brust[1]
        else: tx, ty = d["x"], d["y"]
        _steuern(dt, d, tx, ty, 140.0 * s["tempo"] if st_ == "alarm" else 0.0, brust)
    elif st_ == "suchen":
        tx, ty = d["letzte"][0], d["letzte"][1]
        hd = math.hypot(tx - d["x"], ty - d["y"])
        if hd > 600.0: _steuern(dt, d, tx, ty, (DR["tempo"] * 1.5 if d["horch"] else 180.0) * s["tempo"])
        else: _steuern(dt, d, d["x"], d["y"], 0.0)
        if hd <= 600.0: d["such_t"] += dt
        else: d["anflug_t"] += dt
        if d["such_t"] > DR["suchen"] * s["suchen"] or d["anflug_t"] > 45.0:
            d.update(state="patrouille", such_t=0.0, anflug_t=0.0, horch=False, ziel=_naechster_wp(d))
    # Höhe halten (Last am Haken drückt sie tiefer, gestört sackt sie ab), schweben
    d["last"] += (d["last_ziel"] - d["last"]) * min(1.0, dt * 2.2); d["last_ziel"] = 0.0
    gz = max(_boden(d, d["x"], d["y"], d["z"] + 100.0), d["basis"]) + DR["hoehe"] - d["last"] * 170.0 - (80.0 if d["state"] == "gestoert" else 0.0)
    d["z"] += (gz - d["z"]) * min(1.0, dt * 1.5)
    ph = d["phase"]
    bob = math.sin(T * 1.6 + ph) * 12.0 + math.sin(T * 0.7 + ph * 2) * 6.0
    d["draw"] = (d["x"], d["y"], d["z"] + bob)
    fwd = (math.cos(d["yaw"]) * d["vx"] + math.sin(d["yaw"]) * d["vy"]) / 100.0
    zit = 0.16 if d["state"] == "gestoert" else (0.07 + 0.1 * d["last"] if d["state"] == "gefesselt" else 0.0)
    d["pitch"] = math.degrees(-fwd * 0.05 + math.sin(T * 1.1 + ph) * 0.02 + math.sin(T * 19 + ph) * zit)
    d["roll"] = math.degrees(d["bank"] - math.sin(T * 0.9 + ph) * 0.03 - math.sin(T * 23 + ph * 3) * zit)


# ---------------- Scanner ----------------
def _rotator(d): return unreal.Rotator(roll=d["roll"], pitch=d["pitch"], yaw=math.degrees(d["yaw"]))


def _auge(d):
    r = _rotator(d); f = tv(r.get_forward_vector()); u = tv(r.get_up_vector())
    return add(add(d["draw"], f, AUGE[0]), u, AUGE[2])


def _im_kegel(d, p):
    v = sub(p, d["auge"]); L = laenge(v)
    if L > weite() * 1.05 or L < 30.0: return False
    v = (v[0] / L, v[1] / L, v[2] / L)
    if dot(v, d["aim"]) < math.cos(math.radians(DR["kegel"])): return False
    h = K.strahl(vec(*d["auge"]), vec(*v), L)
    return h is None or h[0] >= L - 35.0


def _scanner(dt, d, S, fuss):
    T = D["T"]; ph = d["phase"]
    d["auge"] = _auge(d)
    hoch = 0.6 if S.get("schleichen") else 1.0
    sieht = False
    # grobe Vorprüfung ohne Strahl: zu weit weg -> niemand im Kegel
    if laenge(sub(add(fuss, (0, 0, 100)), d["auge"])) < weite() * 1.05 + 200:
        for h in (155.0 * hoch, 110.0 * hoch, 50.0):
            if _im_kegel(d, (fuss[0], fuss[1], fuss[2] + h)): sieht = True; break
    if D["schon"] > 0 or K.TEST.get("unsichtbar"): sieht = False
    if d["state"] in ("gestoert", "gefesselt", "absturz", "aus"):
        d["sieht"] = False
        w = norm((math.sin(T * 7 + ph) * 0.5, math.cos(T * 5.3 + ph) * 0.5, -1.0))
        d["aim"] = norm(lerp3(d["aim"], w, min(1.0, dt * 4)))
        d["rot"] += ((0.6 if d["state"] == "gefesselt" else 0.0) - d["rot"]) * min(1.0, dt * 6)
        return
    d["sieht"] = sieht
    if d["state"] == "patrouille":
        sw = math.radians(DR["schwenk"]) * (1.0 if d["halt_t"] > 0 else 0.55) * math.sin(T * 1.25 + ph)
        p = math.radians(DR["neigung"] + 6 * math.sin(T * 0.8 + ph)); yw = d["yaw"] + sw
        ziel = (math.cos(yw) * math.cos(p), math.sin(yw) * math.cos(p), -math.sin(p))
        if sieht: d.update(state="erfassen", k=0.0, lost_t=0.0); _lock(d, True)
    else:
        if sieht: d["letzte"] = (fuss[0], fuss[1], fuss[2] + 110.0); d["lost_t"] = 0.0
        else: d["lost_t"] += dt
        ziel = norm(sub(d["letzte"], d["auge"]))
        if d["state"] == "erfassen":
            d["k"] += dt / (DR["erfassen"] * st()["erfassen"]) if sieht else -dt / DR["erfassen"] * 0.5
            if d["lost_t"] > DR["verlieren"] or d["k"] < -0.2: d.update(state="suchen", such_t=0.0); _lock(d, False)
            elif d["k"] >= 1: d.update(state="alarm", funk_t=0.0); _lock(d, False); _alarm_drohne(d, fuss)
        elif d["state"] == "alarm":
            d["funk_t"] += dt
            if sieht and d["funk_t"] > DR["funk"]: d["funk_t"] = 0.0; _funk(d, fuss, False)
            if d["lost_t"] > 1.2 and not d["haelt"]:
                d.update(state="suchen", such_t=0.0); K.toast("DROHNE HAT DICH VERLOREN", 1.4)
        elif d["state"] == "suchen":
            if d["horch"]:
                w = T * 1.5 + ph; r = 260.0 * max(0.0, math.sin(T * 0.8 + ph)); l = d["letzte"]
                ziel = norm(sub((l[0] + math.cos(w) * r, l[1] + math.sin(w) * r, l[2] + 90.0), d["auge"]))
            else:
                sw = math.radians(40) * math.sin(T * 1.6 + ph); yw = d["yaw"] + sw; p = math.radians(40)
                ziel = (math.cos(yw) * math.cos(p), math.sin(yw) * math.cos(p), -math.sin(p))
            if sieht: d.update(state="erfassen", k=0.5); _lock(d, True)
    kk = 3.0 if d["state"] in ("patrouille", "suchen") else 7.0
    d["aim"] = norm(lerp3(d["aim"], ziel, min(1.0, dt * kk)))
    rz = 1.0 if d["state"] == "alarm" else (max(0.0, d["k"]) if d["state"] == "erfassen" else 0.0)
    d["rot"] += (rz - d["rot"]) * min(1.0, dt * 6)


def _alarm_drohne(d, fuss):
    K.toast("ERFASST · ALARM – POSITION GEFUNKT", 2.2)
    _funk(d, fuss, True)


def _funk(d, fuss, erst):
    laerm(AL["erfasst"] if erst else AL["funk"], None, "drohne")       # Position kennt die Drohne schon selbst
    _piep(d)
    _ring(d["draw"], (1.6, 0.15, 0.08), 11.0)
    K.ereignis("drohne_funk", name=d["name"], erst=erst, ort=vec(*fuss))


# ---------------- Bild ----------------
def _zeige(d, an):
    if d["sichtbar"] == an: return
    d["sichtbar"] = an
    for c in d["c"].values(): c.set_visibility(an, False)
    if not an: d["kegel_an"] = d["fleck_an"] = False


def _sicht(c, d, key, an):
    if d.get(key) != an: d[key] = an; c.set_visibility(an, False)


def _zeichnen(dt, d, kam):
    D["versteckt"] = False
    T = D["T"]; ph = d["phase"]
    dkam = laenge(sub(kam, d["draw"]))
    sichtbar = dkam < DR["sicht"] and D.get("flimmer", True)
    _zeige(d, sichtbar)
    if not sichtbar: return
    c, m = d["c"], d["m"]
    s = d["state"]
    hell = 0.0 if s == "aus" else ((0.6 if math.sin(T * 40 + ph) > 0.5 else 0.0) if s == "absturz" else
            ((0.9 if math.sin(T * 31 + ph) > 0.3 else 0.08) if s == "gestoert" else
             (0.55 + 0.45 * math.sin(T * 14 + ph) if s == "gefesselt" else 1.0)))
    d["hell"] = hell
    col = farbe(d["rot"])
    rot = unreal.MathLibrary.compose_rotators(D["rot_mesh"], _rotator(d))
    c["koerper"].set_world_location_and_rotation(vec(*d["draw"]), rot, False, True)
    lod = 1 if dkam > DR["lod"] else 0
    if lod != d["lod"] and D.get("fern") and D.get("nah"):
        d["lod"] = lod; c["koerper"].set_static_mesh(D["fern"] if lod else D["nah"]); _punkt_material(c["koerper"])
    c["auge"].set_world_location(vec(*d["auge"]), False, True)
    if m["auge"]:
        g = (5 + 3 * d["rot"] * (0.6 + 0.4 * math.sin(T * 18))) * hell * HELL["auge"]
        m["auge"].set_vector_parameter_value("Farbe", unreal.LinearColor(col[0] * g, col[1] * g, col[2] * g, 1.0))
    # Kegel bis zum ersten Hindernis
    w = weite()
    h = K.strahl(vec(*d["auge"]), vec(*d["aim"]), w)
    L = min(w, h[0]) if h else w
    d["kegel_len"] += (L - d["kegel_len"]) * min(1.0, dt * 10)
    r = math.tan(math.radians(DR["kegel"])) * d["kegel_len"]
    kegel_an = hell > 0.05 and s != "absturz"
    _sicht(c["kegel"], d, "kegel_an", kegel_an)
    if kegel_an:
        a = d["aim"]
        c["kegel"].set_world_location_and_rotation(vec(*d["auge"]), unreal.MathLibrary.make_rot_from_z(vec(-a[0], -a[1], -a[2])), False, True)
        c["kegel"].set_world_scale3d(vec(r / 100.0, r / 100.0, d["kegel_len"] / 100.0))
        # Kamera im Kegel (z. B. beim Fang): Kegel fast ausblenden, sonst färbt die Innenwand das ganze Bild
        v = sub(kam, d["auge"]); cd = laenge(v); cc = dot(v, a) / cd if cd > 1 else 1.0
        innen = smoothstep(math.cos(math.radians(DR["kegel"] + 10)), math.cos(math.radians(DR["kegel"])), cc) if cd < d["kegel_len"] + 400 else 0.0
        d["innen"] += (innen - d["innen"]) * min(1.0, dt * 8)
        if m["kegel"]:
            kk = DR["kegel_hell"] * (1 + d["rot"] * 0.15) * hell * (1 - 0.92 * d["innen"]) * HELL["kegel"]
            m["kegel"].set_vector_parameter_value("Farbe", unreal.LinearColor(col[0] * kk, col[1] * kk, col[2] * kk, 1.0))
            m["kegel"].set_scalar_parameter_value("Len", d["kegel_len"] / 100.0)
    # Lichtfleck am Boden
    fleck_an = kegel_an and h is not None and h[0] < w
    _sicht(c["fleck"], d, "fleck_an", fleck_an)
    if fleck_an:
        a = d["aim"]; p = tv(h[1]); n = tv(h[2])
        if dot(n, a) > 0: n = (-a[0], -a[1], -a[2])
        cos_i = max(0.25, -dot(a, n))
        ax = sub(a, (n[0] * dot(a, n), n[1] * dot(a, n), n[2] * dot(a, n)))
        ax = norm(ax) if laenge(ax) > 0.01 else (1.0, 0.0, 0.0)
        c["fleck"].set_world_location_and_rotation(vec(*add(p, n, FLECK_HOCH)), unreal.MathLibrary.make_rot_from_zx(vec(*n), vec(*ax)), False, True)
        c["fleck"].set_world_scale3d(vec(r / cos_i / 100.0, r / 100.0, 1.0))
        if m["fleck"]:
            kk = DR["fleck_hell"] * (1 + d["rot"] * 0.5) * HELL["fleck"]
            m["fleck"].set_vector_parameter_value("Farbe", unreal.LinearColor(col[0] * kk, col[1] * kk, col[2] * kk, 1.0))


def _spot(d, nd):
    L = D["licht"]
    if d is not None and nd < 3000.0 and d.get("sichtbar"):
        a = d["aim"]; col = farbe(d["rot"])
        L.set_world_location_and_rotation(vec(*d["auge"]), unreal.MathLibrary.make_rot_from_x(vec(*a)), False, True)
        L.set_light_color(unreal.LinearColor(col[0], col[1], col[2], 1.0), True)
        L.set_intensity(HELL["spot"] * (1.0 if d["state"] == "patrouille" else 1.6) * d["hell"])
        D["spot_an"] = True
    elif D["spot_an"]:
        L.set_intensity(0.0); D["spot_an"] = False


def _ring(pos, farb, radius):
    """Funkimpuls / Aufschlag: flacher Ring, wird größer und blasst aus (1,4 s)"""
    if D["frei_ringe"]: r = D["frei_ringe"].pop()
    elif D["ringe"]: r = D["ringe"].pop(0)
    else: return
    r.update(t=0.0, r=radius, farbe=farb)
    r["c"].set_world_location_and_rotation(vec(*pos), unreal.Rotator(), False, True)
    r["c"].set_visibility(True, False)
    D["ringe"].append(r)


def _ringe(dt):
    for r in list(D["ringe"]):
        r["t"] += dt; f = r["t"] / 1.4
        if f >= 1:
            r["c"].set_visibility(False, False); D["ringe"].remove(r); D["frei_ringe"].append(r); continue
        s = 0.6 + f * r["r"]
        r["c"].set_world_scale3d(vec(s, s, 1.0))
        if r["m"]:
            k = (1 - f) * (1 - f) * 0.55 * HELL["ring"]; fa = r["farbe"]
            r["m"].set_vector_parameter_value("Farbe", unreal.LinearColor(fa[0] * k, fa[1] * k, fa[2] * k, 1.0))
            r["m"].set_scalar_parameter_value("Innen", 0.96)


# ---------------- Ton ----------------
def _ton(kam):
    """Summen: zwei Schleifen-Quellen hängen an den zwei nächsten Drohnen (Mo: jede Drohne summt, hörbar bis 60 m)"""
    if not D["summen"]:
        snd = _asset("S_Drohne_Summen")
        if snd is None or D.get("ton_fehlt"): D["ton_fehlt"] = True; return
        for _ in range(2):
            try:
                c = unreal.GameplayStatics.spawn_sound_at_location(K.S["welt"], snd, vec(*kam), unreal.Rotator(), 0.001, 1.0, 0.0,
                                                                  _asset("ATT_Drohne"), None, False)
            except Exception as e:
                K.log("drohnen: Summen", e); D["ton_fehlt"] = True; return
            if c: D["summen"].append(dict(c=c, d=None))
    nah = sorted((laenge(sub(d["draw"], kam)), d["i"], d) for d in D["liste"] if d.get("bereit") and d["state"] not in ("aus",) and d.get("sichtbar"))
    nah = [x for x in nah if x[0] < 6000.0][:len(D["summen"])]
    for j, h in enumerate(D["summen"]):
        if j < len(nah):
            e, _, d = nah[j]
            h["c"].set_world_location(vec(*d["draw"]), False, True)
            h["c"].set_volume_multiplier(0.9)
            sp = math.hypot(d["vx"], d["vy"]) / 100.0
            h["c"].set_pitch_multiplier((78 + sp * 4 + d["rot"] * 10) / 78.0)
        else:
            h["c"].set_volume_multiplier(0.001)


def _spiele(name, ort, laut=1.0, hoehe=1.0):
    s = _asset(name)
    if s is None: return
    try:
        if ort is None: unreal.GameplayStatics.play_sound2d(K.S["welt"], s, laut, hoehe, 0.0)
        else: unreal.GameplayStatics.play_sound_at_location(K.S["welt"], s, vec(*ort), unreal.Rotator(), laut, hoehe, 0.0, _asset("ATT_Drohne"), None)
    except Exception as e:
        K.log("drohnen: Ton " + name, e)


def _lock(d, an):
    if an and not d["lock"]: _spiele("S_Drohne_Lock", d["auge"], 0.8)          # 620 -> 1250 Hz über DR.erfassen
    d["lock"] = an


def _piep(d):
    _spiele("S_Drohne_Piep", d["auge"], 1.0)
    _spiele("S_Drohne_Piep", None, 0.22)                  # leise ungerichtet, damit der Alarm auch aus der Ferne klar ist


# ---------------- Eingriffe (Grappler, Stampfer, Alarm) ----------------
def _stopp(d):
    if d["state"] == "erfassen": d["lock"] = False


def _aktiv():
    return [d for d in D.get("liste", []) if d.get("bereit")]


def horch(pos, n=1):
    """Lärm gehört: die n nächsten freien Drohnen im Umkreis (95 m) fliegen zur Quelle und suchen dort -> Anzahl"""
    frei = [d for d in _aktiv() if d["state"] in ("patrouille", "suchen") and math.hypot(d["x"] - pos[0], d["y"] - pos[1]) < HORCH_R]
    frei.sort(key=lambda d: (d["x"] - pos[0]) ** 2 + (d["y"] - pos[1]) ** 2 + (d["z"] - pos[2]) ** 2)
    for d in frei[:n]: d.update(state="suchen", such_t=0.0, anflug_t=0.0, horch=True, letzte=tuple(pos))
    return len(frei[:n])


def beruhigen(schon=12.0):
    D["schon"] = schon
    for d in _aktiv():
        if d["state"] in ("erfassen", "alarm", "suchen"):
            _stopp(d); d.update(state="patrouille", k=0.0, such_t=0.0, anflug_t=0.0, horch=False, ziel=_naechster_wp(d))


def stoss(pos, radius):
    """Stampfer: Drohnen im Umkreis (cm) werden DR.gestoert Sekunden blind -> Anzahl"""
    n = 0
    for d in _aktiv():
        if d["state"] in ("absturz", "aus", "gefesselt"): continue
        if laenge(sub((d["x"], d["y"], d["z"]), pos)) > radius: continue
        _stopp(d); d.update(state="gestoert", stoer_t=DR["gestoert"], stoer_p=tuple(pos), k=0.0); n += 1
    return n


def strahl(o, rich, weit):
    """Grappler: Strahl (unreal.Vector o, Einheitsvektor rich, cm) gegen die Drohnen -> (d, abstand, punkt) der nächsten oder None"""
    if not D.get("an"): return None
    o = tv(o); rich = tv(rich); best = None
    for d in _aktiv():
        if d["state"] in ("aus", "absturz") or not d.get("sichtbar"): continue
        c = d["draw"]; oc = sub(c, o); t = dot(oc, rich)
        if t < 50.0 or t > weit: continue
        q2 = dot(oc, oc) - t * t; r = DR["treffer_r"] + t * 0.012
        if q2 > r * r: continue
        dist = t - math.sqrt(max(0.0, r * r - q2)) * 0.5
        if best is None or dist < best[1]: best = (d, dist, vec(*c))
    return best


def haken(d, an):
    if d is None: return
    if an:
        if d["state"] in ("absturz", "aus"): return
        _stopp(d); d.update(state="gefesselt", k=0.0)
    elif d["state"] == "gefesselt":
        d.update(state="suchen", such_t=0.0, letzte=(d["x"], d["y"], d["z"]))


def last(d, k):
    if d: d["last_ziel"] = max(d["last_ziel"], k)


def absturz(d, vx=0.0, vy=0.0, vz=0.0):
    """herunterreißen / wegtreten: Stoß in cm/s (UE-Achsen); sie fällt und liegt DR.aus Sekunden"""
    if d is None or d["state"] in ("absturz", "aus"): return
    _stopp(d); d.update(state="absturz", vx=vx, vy=vy, vz=vz, spin=0.0)


def anker(d):
    """Hakenpunkt an der Drohne (unter dem Körper)"""
    return vec(d["draw"][0], d["draw"][1], d["draw"][2] - 22.0)


def frei(d):
    return d is not None and d.get("state") not in ("absturz", "aus")


def faenger():
    return A.get("faenger")


# ---------------- Alarm (alarm.js) ----------------
def laerm(betrag, pos, grund=""):
    """Lärm melden: betrag in Stufen (1 = eine ganze Stufe), pos = (x, y, z) cm oder unreal.Vector oder None"""
    if not A or betrag <= 0: return
    A["pegel"] = min(3.0, A["pegel"] + betrag); A["ruhe_t"] = 0.0
    if pos is not None:
        A["laut"] = tv(pos) if hasattr(pos, "x") else tuple(pos); A["laut_neu"] = True


def melden(S, ort, staerke):
    """für patch.py / story: Lärm an ort (unreal.Vector, cm) in Mos Einheiten (1 = eine Alarmstufe)"""
    laerm(float(staerke), ort, "patch")
    S["alarm"] = A.get("pegel", 0.0)


def scan_aufdecken(ort):
    """scan.py ruft das bei jedem Scan (F) auf: Scannen ist laut"""
    laerm(AL["scan"], ort, "scan")


def bei_ereignis(S, typ, kw):
    """Ereignisse aus parkour.py / grappler.py (kern.ereignis)"""
    if not A: return
    if typ in ("duese", "schub", "flip", "wandsprung"):
        laerm(AL["duese"], K.fuss(), "duese")
    elif typ == "stampf":
        f = K.fuss(); laerm(AL["stampf"], f, "stampf")
        n = stoss((f.x, f.y, f.z + 100.0), 1400.0)
        if n: K.toast("%d DROHNEN GESTÖRT" % n if n > 1 else "DROHNE GESTÖRT", 1.2)
    elif typ == "stumble":
        laerm(AL["stolpern"], K.fuss(), "stolpern")
    elif typ == "drohne_runter":
        laerm(AL["drohne_runter"], K.fuss(), "drohne")


def _alarm_tick(S, dt, fuss, hv, boden):
    rennen = (K.unten("LeftShift") or K.unten("RightShift")) and not S.get("schleichen") and boden and hv > 300.0 and not S.get("sonder")
    if rennen: laerm(AL["rennen"] * dt, fuss, "rennen")
    gesehen = any(d["state"] in ("erfassen", "alarm") or (d["state"] == "suchen" and d["horch"]) for d in _aktiv())
    A["ruhe_t"] += dt
    if not gesehen and A["ruhe_t"] > AL["ruhe"] and A["pegel"] > 0:
        leise = S.get("schleichen") or hv < 30.0
        A["pegel"] = max(0.0, A["pegel"] - (AL["sinken_leise"] if leise else AL["sinken"]) * dt)
    neu = min(3, int(math.floor(A["pegel"] + 1e-6)))
    if neu < A["stufe"] and A["pegel"] > A["stufe"] - AL["hyst"]: neu = A["stufe"]
    if neu != A["stufe"]:
        von = A["stufe"]; A["stufe"] = neu
        faengt = A["faenger"] or any(x["state"] == "alarm" and x["sieht"] for x in _aktiv())   # beim Fang keine Meldung über dem Countdown
        if not faengt:
            if neu > von: K.toast(STUFE_HOCH[neu], 2.6)
            else: K.toast("ALLES RUHIG" if neu == 0 else "ALARM SINKT · " + STUFEN[neu], 1.8)
        K.ereignis("alarm_stufe", von=von, stufe=neu)
    A["horch_t"] -= dt
    if A["laut_neu"] and A["stufe"] >= 1 and A["horch_t"] <= 0 and A["laut"]:
        horch(A["laut"], 99 if A["stufe"] >= 3 else A["stufe"]); A["horch_t"] = AL["horch_pause"]
    A["laut_neu"] = False
    D["stufe"] = A["stufe"]
    S["alarm"] = A["pegel"]
    # Fang: hält eine rote Drohne die Figur im Kegel, kann sie sich AL.fang Sekunden nicht bewegen -> Grappler oder geräumt
    if not A["faenger"] and not K.TEST.get("unsichtbar"):
        d = next((x for x in _aktiv() if x["state"] == "alarm" and x["sieht"]), None)
        if d: A.update(faenger=d, fang_t=0.0); d["haelt"] = True; _fang_start(S, d)
    d = A["faenger"]
    if d:
        if d["state"] != "alarm":
            d["haelt"] = False; A.update(faenger=None, fang_t=0.0); _befreit(S, d["state"] in ("absturz", "aus"))
        else:
            A["fang_t"] += dt
            rest = max(0.0, AL["fang"] - A["fang_t"])
            if S.get("sonder") == "fang":
                v = S["pawn"].get_velocity(); setattr(S["cm"], "velocity", vec(0.0, 0.0, min(v.z, 0.0)))
            S["prompt"] = "FESTGEHALTEN · %d S · DROHNE MIT DEM GRAPPLER TREFFEN" % math.ceil(rest)
            sek = math.ceil(rest)
            if sek != A["sek"]: A["sek"] = sek; _spiele("S_Drohne_Piep", None, 0.35, 1.0 + 0.15 * (3 - sek))
            # Kamera dreht kurz von selbst zur Drohne, damit man sie anvisieren kann
            if A["blick"] > 0:
                A["blick"] -= S.get("_dt", dt)
                try:
                    o = tv(unreal.GameplayStatics.get_player_camera_manager(S["welt"], 0).get_camera_location())
                    v = norm(sub(d["draw"], o)); k = min(1.0, S.get("_dt", dt) * 9)
                    yw = math.degrees(math.atan2(v[1], v[0])); pt = math.degrees(math.asin(clamp(v[2], -1, 1)))
                    S["yaw"] = S["yaw"] + ((yw - S["yaw"] + 180) % 360 - 180) * k
                    S["pitch"] = clamp(S["pitch"] + (pt - S["pitch"]) * k, -80.0, 80.0)
                except Exception:
                    A["blick"] = 0.0
            if A["fang_t"] >= AL["fang"]:
                d["haelt"] = False; A.update(faenger=None, fang_t=0.0); _geraeumt(S)


def _fang_start(S, d):
    if S.get("sonder") is None: S["sonder"] = "fang"
    v = S["pawn"].get_velocity(); setattr(S["cm"], "velocity", vec(0.0, 0.0, min(v.z, 0.0)))
    A["blick"] = 0.7; A["sek"] = 0
    if isinstance(S.get("toasts"), list): S["toasts"].clear()             # laufende Meldung weg, sie läge über dem Countdown
    K.ereignis("fang", name=d["name"])


def _fang_ende(S):
    if S.get("sonder") == "fang": S["sonder"] = None


def _befreit(S, abgeschossen):
    _fang_ende(S)
    if abgeschossen:
        K.toast("BEFREIT", 1.6); A["pegel"] = max(0.0, A["pegel"] - 0.5)
    else:
        K.toast("ENTKOMMEN", 1.2)
    K.ereignis("befreit", abgeschossen=abgeschossen)


def _geraeumt(S):
    """erwischt: kein Tod – man wird geräumt und wacht am Startpunkt wieder auf"""
    _fang_ende(S)
    gm = K.modul("grappler")
    if gm and gm.GS.get("phase"):
        try: gm.loesen(S, still=True)
        except Exception as e: K.log("drohnen: grappler lösen", e)
    p = D.get("start")
    if p is not None:
        S["pawn"].set_actor_location(p, False, True)
        setattr(S["cm"], "velocity", vec(0, 0, 0))
        S["yaw"] = D.get("start_yaw", S.get("yaw", 0.0))
    K.toast("GERÄUMT", 2.6)
    A.update(pegel=0.0, stufe=0, ruhe_t=0.0, fang_t=0.0, laut_neu=False); D["stufe"] = 0; S["alarm"] = 0.0
    beruhigen(12.0)
    K.ereignis("geraeumt")


# ---------------- Fang-Bild (fang.js) ----------------
def _fang_bild(S, dt, fuss):
    if "Fang_Ring" not in F: return
    F["T"] += dt
    d = A.get("faenger")
    F["an"] += ((1.0 if d else 0.0) - F["an"]) * min(1.0, dt * (12 if d else 5))
    sichtbar = F["an"] > 0.02
    if F["sichtbar"] != sichtbar:
        F["sichtbar"] = sichtbar
        for n in ("Fang_Ring", "Fang_Rand", "Fang_Saeule", "Fang_Strahl"):
            if n in F: F[n]["c"].set_visibility(sichtbar, False)
    if not sichtbar: return
    k = A["fang_t"] / AL["fang"] if d else 1.0
    T = F["T"]; r = 2.1 - 1.35 * k; puls = 0.75 + 0.25 * math.sin(T * (8 + 14 * k))
    fp = vec(fuss[0], fuss[1], fuss[2] + FLECK_HOCH)
    hk = HELL["fang"]; R = ROT_FANG
    def setz(n, loc, rot, sc, col=None, innen=None):
        e = F.get(n)
        if not e: return
        e["c"].set_world_location_and_rotation(loc, rot, False, True); e["c"].set_world_scale3d(sc)
        if e["m"] and col is not None:
            e["m"].set_vector_parameter_value("Farbe", unreal.LinearColor(*col, 1.0))
            if innen is not None: e["m"].set_scalar_parameter_value("Innen", innen)
    a = F["an"] * puls * hk
    setz("Fang_Ring", fp, unreal.Rotator(), vec(r, r, 1.0), (R[0] * a, R[1] * a, R[2] * a), 0.94)
    a = F["an"] * 0.5 * hk
    setz("Fang_Rand", fp, unreal.Rotator(), vec(2.2, 2.2, 1.0), (R[0] * a, R[1] * a, R[2] * a), 0.985)
    a = F["an"] * (0.6 + 0.4 * k) * hk
    setz("Fang_Saeule", vec(fuss[0], fuss[1], fuss[2]), unreal.Rotator(), vec(r, r, 2.6), (R[0] * a, R[1] * a, R[2] * a))
    e = F.get("Fang_Strahl")
    if e:
        if d:
            o = d["auge"]; b = (fuss[0], fuss[1], fuss[2] + 120.0); v = sub(b, o); L = laenge(v)
            w = 0.06 * (1 + 0.4 * puls); a = F["an"] * (0.3 + 0.25 * puls) * hk
            setz("Fang_Strahl", vec(*o), unreal.MathLibrary.make_rot_from_z(vec(*norm(v))), vec(w, w, L / 100.0), (R[0] * a, R[1] * a, R[2] * a))
        else:
            e["c"].set_visibility(False, False)


ROT_FANG = (1.0, 0.1, 0.05)
