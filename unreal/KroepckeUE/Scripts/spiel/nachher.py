# Nach dem Prolog (Luca 17.12.): „wenn der prolog aufhört soll man in der open world sein, die noch immer in der realistischen smog welt spielt.
# wenn man zurück nach noon möchte, muss man wieder in die kapsel gehen, um dort sein torq aufzusetzen“ und „keine cutscene zwischen dem
# rausgehen aus der kapsel und der außenwelt, sondern eine flüssige animation von 1st in 3rd person“.
# prolog.py ruft: anfang(S) statt der schwarzen Endtafel, tick(S, dt) solange PR["offen"], hinaus()/gleiten_*() beim Öffnen der Luke.
# Für alle anderen Module gilt der Prolog als beendet (PR["aus"], phase "fertig"): Bahn, Grappler, Missionen laufen wie im freien Spiel.
# PR["offen"]: stadt | rein | kapsel | boot | noon | raus. Kolonie, Kapsel, Aufzug und Pool-Level bleiben geladen.
import math, random, time
import unreal
K = None; pr = None                # setzt prolog.start
NA = {}
AUS_T, GLEIT_T, REIN_T = 1.25, 0.95, 2.3       # s: durch die Luke, Kopf -> Schulter, Schulter -> Bett
AB_T = 2.0                                     # s O halten = abmelden
vec = unreal.Vector


def _sm(x): x = max(0.0, min(1.0, x)); return x * x * (3 - 2 * x)
def _mix(a, b, k): return vec(a.x + (b.x - a.x) * k, a.y + (b.y - a.y) * k, a.z + (b.z - a.z) * k)
def _dw(a, b): return ((b - a + 180.0) % 360.0) - 180.0
def _rot(p, y): return unreal.Rotator(roll=0, pitch=p, yaw=y)
def _hm(): return K.modul("hud")
def _f(fn, *a): return pr._f(fn, *a)


def _linse(fov, pp=None):
    """Brennweite und Gewicht der eigenen Belichtung an der geliehenen Kamera"""
    a = pr.PR.get("kam")
    if a is None: return
    cine = isinstance(a, unreal.CineCameraActor); cc = a.get_cine_camera_component() if cine else a.camera_component
    if cine:
        sw = cc.get_editor_property("filmback").get_editor_property("sensor_width")
        cc.set_editor_property("current_focal_length", sw / (2 * math.tan(math.radians(fov) / 2)))
    else: cc.set_editor_property("field_of_view", fov)
    if pp is not None: cc.set_editor_property("post_process_blend_weight", max(0.0, min(1.0, pp)))


# ---------------------------------------------------------------- hinaus: Ich-Sicht durch die Luke, dann gleitet die Kamera hinter die Figur
def luke(k):
    l = pr.PR.get("luke")
    if l: _f(l.set_actor_rotation, _rot(95.0 * _sm(k), pr.PR["kapsel_yaw"]), False)


def hinaus(S, t):
    """jedes Bild nach E an der Luke (PR["ausstieg"] steht). Maus voll frei, W macht schneller. True = Kopf ist draußen"""
    PR = pr.PR; A = PR.get("ausstieg"); kam = PR.get("kam")
    if not A or kam is None: return True
    jetzt = time.time(); d = min(0.05, jetzt - A.get("tz", jetzt)); A["tz"] = jetzt
    if t > 0.12: A["s"] = A.get("s", 0.0) + d / AUS_T * (1.5 if K.unten("W") else 1.0)
    s = min(1.0, A.get("s", 0.0)); e = 0.55 * s + 0.45 * _sm(s)              # kommt draußen nicht ganz zum Stehen: die Fahrt geht ins Gleiten über
    mx, my = PR["pc"].get_input_mouse_delta(); mf = K.maus_faktor() if hasattr(K, "maus_faktor") else 1.0; tx, ty = K.TEST["maus"]
    A["my"] = A.get("my", 0.0) + (mx * mf + tx * 1.6) * K.P["sens"]; A["mp"] = max(-40.0, min(40.0, A.get("mp", 0.0) + (my * mf + ty * 1.6) * K.P["sens"]))
    kd = _sm(s / 0.8)
    kam.set_actor_location_and_rotation(pr._catmull(A["pts"], e), _rot(A["p0"] + (-6.0 - A["p0"]) * kd + A["mp"], A["y0"] + _dw(A["y0"], A["yaw"]) * kd + A["my"]), False, True)
    _f(_linse, 92.0 - 12.0 * _sm((s - 0.5) / 0.5), 1.0 - _sm((s - 0.45) / 0.55))
    return s >= 1.0


def gleiten_an(S):
    """Figur steht jetzt draußen unter der Kamera: Kamera fährt vom Kopf in die Schulteransicht, laufen geht sofort"""
    PR = pr.PR; kam = PR["kam"]; p = kam.get_actor_location(); r = kam.get_actor_rotation(); q = S["pawn"].get_actor_location()
    S["yaw"] = r.yaw; S["pitch"] = max(-50.0, min(35.0, r.pitch))
    S["pawn"].set_actor_rotation(_rot(0, r.yaw), False); S["pawn"].set_actor_hidden_in_game(True)
    NA["gl"] = dict(t=0.0, off=vec(p.x - q.x, p.y - q.y, p.z - q.z), y=r.yaw, p=r.pitch, weg=True)


def gleiten_tick(S, dt):
    PR = pr.PR; g = NA.get("gl"); kam = PR.get("kam")
    if not g or kam is None: gleiten_aus(S); return
    try:
        g["t"] += dt; x = min(1.0, g["t"] / GLEIT_T); k = 0.6 * _sm(x) + 0.4 * (1.0 - (1.0 - x) ** 2); q = S["pawn"].get_actor_location(); cam = S["cam"]
        a = vec(q.x + g["off"].x, q.y + g["off"].y, q.z + g["off"].z); b = cam.get_world_location(); r = cam.get_world_rotation(); p = _mix(a, b, k)
        n = min(1.0, dt * 16.0 + k * k); jung = g["t"] < 0.3      # die Figurenkamera schaut in den ersten Bildern noch in die alte Richtung
        g["y"] += _dw(g["y"], S["yaw"] if jung else r.yaw) * n; g["p"] += ((S["pitch"] if jung else r.pitch) - g["p"]) * n
        kam.set_actor_location_and_rotation(p, _rot(g["p"], g["y"]), False, True)
        f1 = cam.get_editor_property("field_of_view"); _linse(80.0 + (f1 - 80.0) * k, 0.0)
        if g["weg"] and (p - a).length() > 88.0: g["weg"] = False; S["pawn"].set_actor_hidden_in_game(False)
        if g["t"] >= GLEIT_T: gleiten_aus(S)
    except Exception as e: K.log("nachher gleiten", e); gleiten_aus(S)


def gleiten_aus(S):
    pr.PR.pop("gleiten", None); NA.pop("gl", None)
    S["pawn"].set_actor_hidden_in_game(False)
    S["pc"].set_view_target_with_blend(S["pawn"], 0.12, unreal.ViewTargetBlendFunction.VT_BLEND_LINEAR, 0.0, False)


# ---------------------------------------------------------------- Prologende -> freies Spiel in der Smog-Stadt
def anfang(S, titel=True):
    PR = pr.PR
    K.log("nachher: freies Spiel in der Smog-Welt")
    pr.ziel(None)
    for n in ("Untertitel", "Sprecher", "Hinweis", "Gross", "Klein", "Logo", "Durchsage", "Fortschritt", "Boot", "Ticker"): pr.setz(n, "")
    pr.balken(0.0); pr.blende(0.0); PR["blende_ziel"] = None
    PR.update(phase="fertig", aus=True, offen="stadt", skip_t=0.0, modus="frei")
    S["plattform"] = False; S["ui_sperre"] = False; S.pop("blick_frei", None); S.pop("gesperrt", None); _f(setattr, S["arm"], "do_collision_test", True)
    NA.clear(); NA.update(t=0.0, titel=6.0 if titel else 0.0, kf=0.0, kam_t=1.0)
    NA["unten"] = PR.get("lift_unten")
    if NA["unten"] is None: NA["unten"] = pr.boden(PR["lift_o"].x, PR["lift_o"].y, 250.0) or 0.0
    h = _hm()
    if h: h.phase("spiel")
    _f(_mission, S)
    try:
        with open(pr.os.path.join(K.PROJ, "Saved", "prolog_gesehen.txt"), "a") as d: d.write(time.strftime("%Y-%m-%d %H:%M\n"))
    except Exception: pass


def ueberspringen(S):
    """Rücktaste: aus jeder Phase aufs Dach, dann freies Spiel (gleiche Welt wie beim Durchspielen)"""
    PR = pr.PR; pr.stimme_stop(); PR.pop("tv_q", None); pr.zeitlupe(1.0)
    if S.get("sonder") == "leiter": _f(pr._leiter_aus, S, False)
    PR.pop("ausstieg", None); PR.pop("weich", None); PR.pop("gleiten", None)
    _f(pr.werbe_kamera, S, False); _f(pr._lichtsaeulen_weg); pr.springe(S, "dach"); PR["dialog"] = None
    for n in ("carlos_a", "fremder_a", "haendler_a"):
        if PR.get(n): _f(PR[n].set_actor_hidden_in_game, True); _f(PR[n].set_actor_enable_collision, False)
    anfang(S)


def _mission(S):
    m = K.modul("mission")
    if not m: return
    W, G = pr.txt("{WELT}"), pr.txt("{GERAET}")
    m.ORTE["offen_heim"] = _ort_heim
    m._st().MISSION_ORT["offen_heim"] = "CAPSULE"
    m.eigene(S, "offen", "FREE ROAM", [("offen_heim", "Back to %s: put on the %s in your capsule" % (W, G)), ("offen_ab", "Log out – hold O")],
             "The smog is the real world. %s only opens through the %s next to your bed. The freight lift takes you up." % (W, G), "haupt")


def _schritt(S, key):
    m = K.modul("mission")
    if m: _f(m.schritt, S, "offen", key)


def _ort_heim(S):
    """Wegweiser: unten der Aufzug, oben die Luke"""
    PR = pr.PR; o = PR.get("lift_o")
    if PR.get("offen") != "stadt" or o is None: return None
    if S["pawn"].get_actor_location().z > o.z - 400.0: return pr.k_welt(PR["kp"]["luke_blick"])
    return vec(o.x, o.y, NA.get("unten", 0.0) + 150.0)


def aus(S):
    """Prolog beginnt neu oder die Sitzung endet"""
    if not pr.PR.get("offen"): return
    if S.get("sonder") == "aufzug": S["sonder"] = None
    S["plattform"] = False
    for k in ("offen", "gleiten", "ausstieg"): pr.PR.pop(k, None)
    m = K.modul("mission")
    if m: m.M.get("eigene", {}).pop("offen", None)
    NA.clear()


def weiter(S):
    """aus der Smog-Welt ins Menü und BEREIT: gleiche Welt, Figur steht am Startpunkt (kein Seiteneingang nach NOON)"""
    PR = pr.PR; z = PR["offen"]
    PR.pop("gleiten", None); NA.pop("gl", None); NA.pop("lift", None)
    if S.get("sonder") == "aufzug": S["sonder"] = None
    S["plattform"] = False; _f(setattr, S["arm"], "do_collision_test", True)
    if z in ("rein", "kapsel", "boot", "raus"):
        q = S["pawn"].get_actor_location(); y = S["yaw"]; PR.pop("ausstieg", None)
        pr.kapsel_kamera(False); _f(pr._geraet_bett, False); pr._setze_figur(S, q, y); PR["offen"] = "stadt"; luke(0.0)
    for n in ("Hinweis", "Boot", "Fortschritt", "Logo", "Klein", "Ticker"): pr.setz(n, "")
    pr.blende(0.0); PR["blende_ziel"] = None; S["ui_sperre"] = False; PR["ich"] = S.get("figur") or PR.get("ich")
    S["cm"].set_movement_mode(unreal.MovementMode.MOVE_WALKING, 0)


# ---------------------------------------------------------------- jedes Bild
def tick(S, dt):
    PR = pr.PR; NA["t"] = NA.get("t", 0.0) + dt; z = PR["offen"]
    pr.dialog_tick(dt)
    if PR.get("blende_ziel") is not None:
        b = PR["blende"] + max(-dt / 0.8, min(dt / 0.8, PR["blende_ziel"] - PR["blende"])); pr.blende(b, PR.get("blende_farbe", (0, 0, 0)))
        if abs(b - PR["blende_ziel"]) < 1e-3: PR["blende_ziel"] = None
    if PR.get("gleiten"): gleiten_tick(S, dt)
    if NA.get("titel", 0) > 0:
        NA["titel"] -= dt; x = NA["titel"]; a = min(1.0, (6.0 - x) / 0.8, max(0.0, x) / 1.2)
        pr.setz("Logo", pr.txt(pr.ST.ENDE[0]) if x > 0 else "", a); pr.setz("Klein", pr.txt(pr.ST.ENDE[1]) if x > 0 else "", a)
    {"stadt": _stadt, "rein": _rein, "kapsel": _kapsel, "boot": _boot, "noon": _noon, "raus": _raus}[z](S, dt)


def _wechsel(S, z):
    pr.PR["offen"] = z; NA["t"] = 0.0; K.log("nachher:", z)
    h = _hm(); innen = z in ("rein", "kapsel", "boot", "raus")
    if h: h.phase("prolog" if innen else "spiel")
    S["ui_sperre"] = innen


def _fuss():
    """Standplatz vor der Luke (wie _aussteigen_vorbereiten) und Richtung nach draußen"""
    if "fuss" not in NA:
        P = pr.PR["kp"]; r = pr.k_richt((1, 0, 0)) if P["luke"][0] > 0 else pr.k_richt((-1, 0, 0)); lb = pr.k_welt(P["luke_blick"]); z = None
        for d in (200.0, 150.0, 120.0):
            z = pr.boden(lb.x + r.x * d, lb.y + r.y * d, lb.z + 60.0, 500.0)
            if z is not None: break
        NA["fuss"] = (vec(lb.x + r.x * d, lb.y + r.y * d, z if z is not None else pr.PR["kapsel_o"].z - 15.0), r, lb)
    return NA["fuss"]


def _stadt(S, dt):
    PR = pr.PR; p = S["pawn"].get_actor_location(); lo = PR["lift_o"]
    if NA["t"] < 3.0 and NA.get("kf") != int(NA["t"] * 3): NA["kf"] = int(NA["t"] * 3); pr.kamera_frei()
    if NA.get("luke_zu") is not None:
        NA["luke_zu"] -= dt; luke(NA["luke_zu"] / 0.6)
        if NA["luke_zu"] <= 0: NA.pop("luke_zu"); luke(0.0)
    if NA.get("kam_t") is not None and not PR.get("gleiten"):                # geliehene Startkamera zurückgeben, sobald sie nicht mehr im Bild ist
        NA["kam_t"] -= dt
        if NA["kam_t"] <= 0: NA.pop("kam_t"); pr.kamera_zurueck()
    if PR.get("lift_licht"): _f(PR["lift_licht"].light_component.set_intensity, 30.0 * (0.55 + 0.45 * math.sin(time.time() * 4.0)))
    if NA.get("lift"): _lift(S, dt); return
    if p.z > lo.z - 300.0:
        _f(pr._dach_kamera, S); lh = _f(pr._leiter_tick, S, dt)
        if lh: S["prompt"] = lh
        if S.get("sonder") == "leiter" or lh: return
    if PR.get("gleiten") or S.get("sonder") or S.get("prompt"): return
    f, r, lb = _fuss(); fz = p.z - K.hh()
    if math.hypot(p.x - f.x, p.y - f.y) < 190.0 and abs(fz - f.z) < 120.0:
        S["prompt"] = "E · ENTER CAPSULE"
        if K.gedrueckt(pr.TASTE_E): _rein_an(S)
        return
    if math.hypot(p.x - lo.x, p.y - lo.y) < 230.0:
        tief = lo.z - NA["unten"]; oben = abs(fz - lo.z) < 200.0; unten = abs(fz - NA["unten"]) < 200.0
        if not (oben or unten): return
        hier = 0.0 if oben else tief; da = abs(PR.get("lift_s", 0.0) - hier) < 5.0
        S["prompt"] = ("E · FREIGHT LIFT DOWN" if oben else "E · FREIGHT LIFT UP") if da else "E · CALL FREIGHT LIFT"
        if K.gedrueckt(pr.TASTE_E):
            NA["lift"] = dict(ziel=(tief - hier) if da else hier, mit=da, p0=p, t=0.0); PR["lift_v"] = 0.0
            if da: S["sonder"] = "aufzug"; S["plattform"] = True; _f(setattr, S["arm"], "do_collision_test", False); S["cm"].set_movement_mode(unreal.MovementMode.MOVE_FLYING, 0)


def _lift(S, dt):
    PR = pr.PR; L = NA["lift"]; L["t"] += dt; s = PR.get("lift_s", 0.0); rest = abs(L["ziel"] - s); vm = pr.LIFT_V * (1.0 if L["mit"] else 2.2)
    v = min(vm, PR.get("lift_v", 0.0) + pr.LIFT_AN * dt, 30.0 + math.sqrt(2.0 * pr.LIFT_AB * rest)) if L["t"] > 0.6 else 0.0
    PR["lift_v"] = v; ds = min(rest, v * dt); s += ds if L["ziel"] > s else -ds; pr._lift_stellen(s)
    if L["mit"]:
        lo = PR["lift_o"]; w = _sm(L["t"] / 0.9); a = L["p0"]
        S["pawn"].set_actor_location(vec(a.x + (lo.x - a.x) * w, a.y + (lo.y - a.y) * w, lo.z - s + 12 + K.hh()), False, True); pr._halt(S)
    if abs(L["ziel"] - s) < 0.5 and L["t"] > 0.6:
        pr._lift_stellen(L["ziel"]); NA.pop("lift"); PR["lift_v"] = 0.0
        if L["mit"]: S["sonder"] = None; S["plattform"] = False; S["cm"].set_movement_mode(unreal.MovementMode.MOVE_WALKING, 0); _f(setattr, S["arm"], "do_collision_test", True)


def _rein_an(S):
    """Schulteransicht -> Kopf -> durch die Luke -> Bett, eine Bewegung"""
    PR = pr.PR; cam = S["cam"]; p0 = cam.get_world_location(); r0 = cam.get_world_rotation(); fov = cam.get_editor_property("field_of_view")
    NA.pop("kam_t", None); NA.pop("luke_zu", None); PR["ich"] = S.get("figur") or PR.get("ich")
    pr._brille_ab(S); pr._halt(S); _wechsel(S, "rein")
    kam = PR["kam"] = pr.kamera_holen(fov); _linse(fov, 0.0); kam.set_actor_location_and_rotation(p0, r0, False, True)
    S["pc"].set_view_target_with_blend(kam, 0.0, unreal.ViewTargetBlendFunction.VT_BLEND_LINEAR, 0.0, False)
    f, r, lb = _fuss(); q = S["pawn"].get_actor_location(); au = pr.k_welt(PR["kp"]["auge"])
    tv = unreal.MathLibrary.find_look_at_rotation(au, pr.k_welt(PR["kp"]["tv"]))
    PR["kam_yaw0"] = PR["kapsel_yaw"]; PR["kam_dy"] = _dw(PR["kapsel_yaw"], tv.yaw); PR["kam_dp"] = tv.pitch; _f(pr._geraet_bett, False); _f(pr._geraet_bett, True)
    pr.tv_an(True)
    if PR.get("innen"): _f(PR["innen"].set_actor_hidden_in_game, False)
    kopf = vec(q.x, q.y, q.z - K.hh() + 165.0)
    NA["rein"] = dict(pts=[p0, kopf, vec(lb.x + r.x * 45, lb.y + r.y * 45, lb.z + 4), vec(lb.x - r.x * 40, lb.y - r.y * 40, lb.z), au], kopf=kopf, y0=r0.yaw, p0=r0.pitch, fov=fov,
                      yi=math.degrees(math.atan2(-r.y, -r.x)), y1=PR["kapsel_yaw"] + PR["kam_dy"], p1=PR["kam_dp"], fy=S["pawn"].get_actor_rotation().yaw, weg=False)


def _rein(S, dt):
    PR = pr.PR; R = NA["rein"]; kam = PR["kam"]; s = min(1.0, NA["t"] / REIN_T); e = _sm(s) * 0.6 + s * 0.4
    luke(NA["t"] / 0.5 if s < 0.8 else (1.0 - s) / 0.2)
    p = pr._catmull(R["pts"], e); a = _sm(e / 0.4); b = _sm((e - 0.6) / 0.4)
    y = R["y0"] + _dw(R["y0"], R["yi"]) * a; y += _dw(R["yi"], R["y1"]) * b
    kam.set_actor_location_and_rotation(p, _rot(R["p0"] * (1 - a) + R["p1"] * b, y), False, True); _linse(R["fov"] + (92.0 - R["fov"]) * _sm(e / 0.7), _sm((e - 0.12) / 0.3))      # eigene Belichtung früh, sonst ist der Weg durch die Luke schwarz
    S["pawn"].set_actor_rotation(_rot(0, R["fy"] + _dw(R["fy"], R["yi"]) * _sm(e / 0.22)), False)
    if not R["weg"] and (p - R["kopf"]).length() < 95.0: R["weg"] = True; S["pawn"].set_actor_hidden_in_game(True)
    if s >= 1.0:
        dy, dp = PR["kam_dy"], PR["kam_dp"]; pr.kapsel_kamera(True); PR["kam_dy"], PR["kam_dp"] = dy, dp; luke(0.0); _wechsel(S, "kapsel")


def _kapsel(S, dt):
    PR = pr.PR; S["ui_sperre"] = True; pr.kapsel_blick(dt); pr.tv_tick(dt)
    d = {k: v for k, v in pr.kapsel_dinge().items() if k in ("geraet", "fenster", "schlauch", "luke")}; z = pr.kapsel_ziel(d)
    g = z == "geraet" or (z == "schlauch" and not PR.get("bett"))
    pr.setz("Hinweis", "E · PUT ON " + pr.txt("{GERAET}") if g else "E · OPEN HATCH" if z == "luke" else "E · LOOK OUT" if z == "fenster" else "")
    if not z or not K.gedrueckt(pr.TASTE_E) or PR.get("blende", 0.0) > 0.5: return
    if g: pr.setz("Hinweis", ""); _wechsel(S, "boot")
    elif z == "luke": pr.setz("Hinweis", ""); pr._aussteigen_vorbereiten(S); _wechsel(S, "raus")
    elif z == "fenster" and PR.get("dialog") is None: pr.sagen([pr.ST.KAPSEL_DINGE["fenster"][1]])


def _raus(S, dt):
    PR = pr.PR; luke(NA["t"] / 0.5)
    if not hinaus(S, NA["t"]): return
    A = PR.pop("ausstieg", None); f = A["fuss"] if A else _fuss()[0]
    PR["gleiten"] = True; pr.kapsel_kamera(False); pr._setze_figur(S, vec(f.x, f.y, f.z + K.hh() + 2.0), A["yaw"] if A else 0.0); _f(pr._geraet_bett, False)
    gleiten_an(S); _wechsel(S, "stadt"); NA["kam_t"] = 1.0; NA["luke_zu"] = 1.4


def _boot(S, dt):
    PR = pr.PR; t = NA["t"]; B = pr.ST.BOOT; S["ui_sperre"] = True; pr.kapsel_blick(dt); pr.tv_tick(dt); _f(pr._geraet_nehmen, t); n = int(t / 0.55)
    pr.setz("Boot", "\n".join(pr.txt(x) for x in B[:min(n + 1, len(B))])); PR["wackeln"] = min(0.4, t * 0.06); T = len(B) * 0.55
    if t > T + 0.3 and PR.get("blende_ziel") is None and PR["blende"] < 1: PR["blende_farbe"] = (1, 1, 1); PR["blende_ziel"] = 1.0
    if t > T + 1.4: pr.setz("Boot", ""); _noon_an(S)


def _noon_an(S):
    PR = pr.PR; pr.blende(1.0, (1, 1, 1)); pr.kapsel_kamera(False); _f(pr._geraet_bett, False); pr.kolonie_zeigen(False); pr.tv_an(False)
    x, y = pr.LICHTUNG; z = pr.boden(x, y, 300.0) or 0.0; pr._setze_figur(S, vec(x, y, z + 100), -135.0)
    pr._datensturm_aufbau(S, "virtuell"); PR["blende_ziel"] = 0.0; _wechsel(S, "noon"); NA["ab"] = 0.0; NA["kam_t"] = None; _schritt(S, "offen_ab")


def _noon(S, dt):
    PR = pr.PR
    if K.unten(pr.TASTE_AB) and not S.get("ui_sperre"): NA["ab"] = NA.get("ab", 0.0) + dt
    else: NA["ab"] = max(0.0, NA.get("ab", 0.0) - dt * 1.5)
    k = NA["ab"] / AB_T
    if k > 0.05: pr.setz("Fortschritt", "LOG OUT   %d %%" % int(min(1.0, k) * 100))
    else: pr.setz("Fortschritt", "")
    if NA["t"] < 10.0 and not S.get("prompt") and k <= 0.05: S["prompt"] = "HOLD O · LOG OUT"
    if k < 1.0: return
    pr.setz("Fortschritt", ""); PR["blende_farbe"] = (0, 0, 0); pr.blende(1.0)
    if S.get("sonder") == "leiter": S["sonder"] = None
    pr._brille_ab(S); pr._halt(S); PR["ich"] = S.get("figur") or PR.get("ich"); PR["we"].setzen(S, "real"); pr.kolonie_zeigen(True); pr.kapsel_kamera(True); pr.tv_an(True)
    luke(0.0); _f(pr._geraet_bett, False); _f(pr._geraet_bett, True); PR["wackeln"] = 0.8; PR["blende_ziel"] = 0.0; _wechsel(S, "kapsel"); _schritt(S, "offen_heim")
