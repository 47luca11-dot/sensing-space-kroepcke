# Grappler (wie grappler.js, GR-Tabelle): zielen (G/RMT), feuern (R/LMT), Seil mit einseitiger Längenbedingung,
# einholen (Shift), nachlassen (C), schwingen (WASD), lösen (Leertaste), Kante hochziehen. Einheiten intern cm.
import unreal, math, time
K = None
GS = {}
GR = dict(reichweite=7000, hakenv=7000, griff=205, com=100, minL=45, reel=900, reel_acc=1600, payout=250, drag_q=0.0032 / 100,
          drag_l=0.03, pump=360, luft=90, kante_max=450, block_dt=0.1)
GRUND = {"weit": "ZU WEIT", "boden": "BODEN", "halt": "KEIN HALT", "verdeckt": "VERDECKT", "kein": "KEIN ZIEL"}


def start(S):
    GS.clear(); GS.update(phase=None, anker=None, L=0, reel_v=0, block=0, tblock=0, kante=None, landung=False)


def _vec(x, y, z): return unreal.Vector(x, y, z)


def hand(S):
    m = S["mesh"]
    for b in ("hand_R", "hand.R", "hand_r", "DEF-hand.R"):
        try:
            if m.does_socket_exist(b): return m.get_socket_location(b)
        except Exception: pass
    p = S["pawn"].get_actor_location(); return _vec(p.x, p.y, p.z + 105)


def kante_suchen(p, n):
    """über Trefferpunkt p (Wand, Normale n) eine Dachkante bis 4,5 m höher suchen -> Punkt auf der Kante oder None"""
    for k in range(0, GR["kante_max"] + 1, 25):
        q = _vec(p.x - n.x * 35, p.y - n.y * 35, p.z + k)
        tr, h, hn, a = K.spur(_vec(q.x, q.y, q.z + 60), _vec(q.x, q.y, q.z - 40))
        if tr and hn.z > 0.8 and h.z > p.z + 20:
            frei, *_ = K.spur(_vec(h.x, h.y, h.z + 20), _vec(h.x, h.y, h.z + 190))
            if not frei:
                return _vec(p.x - n.x * 12, p.y - n.y * 12, h.z)
    return None


def ziel(S):
    cm = unreal.GameplayStatics.get_player_camera_manager(S["welt"], 0)
    o = cm.get_camera_location(); f = cm.get_camera_rotation().get_forward_vector()
    best = None
    for grad in (0.0, 0.5, 1.2, 2.0, 2.6):       # auch knapp unter dem Fadenkreuz nach Kanten suchen
        rr = cm.get_camera_rotation(); rr = unreal.Rotator(roll=0, pitch=rr.pitch - grad, yaw=rr.yaw)
        ff = rr.get_forward_vector()
        tr, p, n, act = K.spur(o, _vec(o.x + ff.x * GR["reichweite"], o.y + ff.y * GR["reichweite"], o.z + ff.z * GR["reichweite"]))
        if not tr:
            if grad == 0.0: best = ("weit", None, False)
            continue
        name = (act.get_actor_label() if act and hasattr(act, "get_actor_label") else str(act)).lower() if act else ""
        if any(w in name for w in ("baum", "tree", "bambus", "foliage", "veg")):
            if grad == 0.0: best = ("halt", p, False)
            continue
        if n.z > 0.75:
            k = None
            if grad == 0.0: best = ("boden", p, False)
            continue
        k = kante_suchen(p, n)
        if k is not None:
            return ("ok", k, True)
        if grad == 0.0: best = ("ok", p, False)
    return best or ("kein", None, False)


def hud_ziel(S, art, p, kante):
    hud = S.get("hud", {}).get("w")
    if not hud: return
    z = hud.get_editor_property("Ziel"); zt = hud.get_editor_property("ZielText")
    an = S.get("zielen", False)
    vis = unreal.SlateVisibility.HIT_TEST_INVISIBLE if an else unreal.SlateVisibility.COLLAPSED
    z.set_visibility(vis); zt.set_visibility(vis)
    if not an: return
    farbe = (1.0, 0.82, 0.3, 1) if kante else ((0.7, 0.92, 1.0, 1) if art == "ok" else (1.0, 0.3, 0.3, 1))
    sc = unreal.SlateColor(); setattr(sc, "specified_color", unreal.LinearColor(*farbe)); z.set_color_and_opacity(sc)
    if art == "ok":
        d = (p - S["pawn"].get_actor_location()).length() / 100
        txt = ("KANTE · %d M" if kante else "%d M") % round(d)
    else:
        txt = GRUND.get(art, "")
    zt.set_text(unreal.Text(txt))


def tick(S, dt):
    if S.get("karte_offen"): return
    ph = GS["phase"]
    zielen = (K.unten("G") or K.unten("RightMouseButton")) and ph is None and S.get("sonder") in (None,)
    S["zielen"] = zielen
    if zielen:
        art, p, kante = ziel(S); GS["ziel"] = (art, p, kante)
        hud_ziel(S, art, p, kante)
        K.clip_spielen("GrappleAim", True, 1.0)
        if p is not None:
            unreal.SystemLibrary.draw_debug_point(S["welt"], p, 10.0, unreal.LinearColor(1, 0.8, 0.3, 1) if kante else unreal.LinearColor(0.6, 0.9, 1, 1), 0.0)
        if (K.gedrueckt("R") or K.gedrueckt("LeftMouseButton")) and art == "ok":
            feuern(S, p, kante)
        return
    hud_ziel(S, None, None, False)
    if ph is None:
        if S.get("clip") == "GrappleAim": K.clip_aus()
        if GS["landung"]: landung(S)
        return
    if ph == "flug": flug(S, dt)
    elif ph == "seil": seil(S, dt)
    elif ph == "kante": kante_phase(S, dt)


def feuern(S, p, kante):
    GS.update(phase="flug", anker=p, kante=kante, t=0.0, dist=(p - hand(S)).length())
    S["zielen"] = False
    K.clip_spielen("GrappleFire", False, 1.0)


def seil_zeichnen(S, ende):
    h = hand(S)
    unreal.SystemLibrary.draw_debug_line(S["welt"], h, ende, unreal.LinearColor(0.85, 0.87, 0.9, 1), 0.0, 1.6)
    # oranger Tracer-Faden leicht versetzt
    unreal.SystemLibrary.draw_debug_line(S["welt"], _vec(h.x, h.y, h.z + 0.8), _vec(ende.x, ende.y, ende.z + 0.8), unreal.LinearColor(1.0, 0.45, 0.1, 1), 0.0, 0.6)


def flug(S, dt):
    GS["t"] += dt
    a = min(1.0, GS["t"] * GR["hakenv"] / max(1.0, GS["dist"]))
    h = hand(S); an = GS["anker"]
    seil_zeichnen(S, _vec(h.x + (an.x - h.x) * a, h.y + (an.y - h.y) * a, h.z + (an.z - h.z) * a))
    if a >= 1.0:
        p = S["pawn"].get_actor_location()
        GS.update(phase="seil", L=max(GR["minL"], (an - p).length()), reel_v=0.0, block=0, tblock=0.0)
        S["seil"] = True; S["sonder"] = "seil"
        K.toast("HAKEN SITZT", 0.8)


def loesen(S, grund=None):
    v = S["pawn"].get_velocity()
    hv = v.length() / 100
    GS.update(phase=None, anker=None); S["seil"] = False; S["sonder"] = None
    if grund: K.toast(grund, 1.6)
    if hv > 13 and v.z > -200: K.clip_spielen("GrappleFlip", False, 1.0)
    else: K.clip_spielen("GrappleRelease", False, 1.0)
    GS["landung"] = True; GS["tl"] = time.time()


def landung(S):
    cm = S["cm"]
    if time.time() - GS.get("tl", 0) > 0.25 and cm.is_moving_on_ground():
        vz = GS.get("vz_letzt", 0) / 100; hv = S["pawn"].get_velocity().length() / 100
        if vz < -11 or (vz < -8 and hv > 7): K.clip_spielen("GrappleRoll", False, 1.0); K.toast("ABROLLEN", 1.0)
        elif vz < -5.5: K.clip_spielen("GrappleLand", False, 1.0)
        GS["landung"] = False; GS["ausblenden"] = time.time() + 0.9
    else:
        GS["vz_letzt"] = S["pawn"].get_velocity().z
    if GS.get("ausblenden") and time.time() > GS["ausblenden"]:
        GS["ausblenden"] = None; K.clip_aus()


def seil(S, dt):
    pawn, cm = S["pawn"], S["cm"]
    an = GS["anker"]; p = pawn.get_actor_location(); v = pawn.get_velocity()
    if K.gedrueckt("SpaceBar"): return loesen(S)
    if K.gedrueckt("R") and not S.get("zielen"): return loesen(S)
    # einholen / nachlassen
    if K.unten("LeftShift"):
        GS["reel_v"] = min(GR["reel"], GS["reel_v"] + GR["reel_acc"] * dt)
        GS["L"] = max(GR["minL"], GS["L"] - GS["reel_v"] * dt)
        if cm.is_moving_on_ground():
            cm.set_movement_mode(unreal.MovementMode.MOVE_FALLING, 0)
            v = _vec(v.x, v.y, max(v.z, 460.0))
    else:
        GS["reel_v"] = 0.0
    if K.unten("C"): GS["L"] += GR["payout"] * dt
    d = p - an; dist = d.length(); n = d * (1.0 / max(1.0, dist))
    straff = dist >= GS["L"] - 2
    # schwingen / Luftsteuerung
    rot = unreal.Rotator(roll=0, pitch=0, yaw=S["yaw"]); f = rot.get_forward_vector(); r = rot.get_right_vector()
    ein = f * float(K.unten("W") - K.unten("S")) + r * float(K.unten("D") - K.unten("A"))
    acc = GR["pump"] if straff else GR["luft"]
    v = v + ein * (acc * dt)
    # Luftwiderstand
    sp = v.length()
    if sp > 1:
        brems = (GR["drag_q"] * sp * sp + GR["drag_l"] * sp) * dt
        v = v * max(0.0, 1 - brems / sp)
    # einseitige Bedingung
    if dist > GS["L"]:
        neu = an + n * GS["L"]
        pawn.set_actor_location(neu, False, True)
        rad = v.x * n.x + v.y * n.y + v.z * n.z
        if rad > 0: v = v - n * rad
    if not cm.is_moving_on_ground():
        setattr(cm, "velocity", v)
    # an die Fassade gezogen? -> Kante bis 4,5 m über dem Kopf suchen (wie grappler.js)
    hor = _vec(an.x - p.x, an.y - p.y, 0); hl = hor.length()
    if K.unten("LeftShift") and hl > 1:
        vorn = _vec(p.x + hor.x / hl * 70, p.y + hor.y / hl * 70, p.z)
        tw, wp, wn, _a = K.spur(p, vorn)
        if tw and abs(wn.z) < 0.4:
            kp = kante_suchen(_vec(wp.x, wp.y, p.z + 60), wn)
            if kp is not None and kp.z - p.z < 560:
                GS["anker"] = kp
                return kante_start(S, p, kp)
    # Seil blockiert?
    GS["tblock"] += dt
    if GS["tblock"] > GR["block_dt"]:
        GS["tblock"] = 0
        tr, hp, hn, act = K.spur(hand(S), an)
        if tr and (hp - an).length() > 150 and dist > 300:
            GS["block"] += 1
            if GS["block"] >= 2: return loesen(S, "SEIL BLOCKIERT")
        else: GS["block"] = 0
    seil_zeichnen(S, an)
    # Animation
    if K.unten("LeftShift"): K.clip_spielen("GrappleReel", True, 1.0)
    else:
        rel = (v.x * r.x + v.y * r.y) / 900.0
        K.clip_spielen("GrappleHang", True, 0.0, pos=0.5 + max(-0.5, min(0.5, rel * 0.5)))
    S["modus"] = "SEIL · %.0f M · %.0f KM/H" % (GS["L"] / 100, v.length() * 0.036)
    # Kante erreicht?
    if GS["kante"] and dist < 190:
        kante_start(S, p, an)


def kante_start(S, p, an):
    GS.update(phase="kante", t=0.0, k0=p, ziel=None)
    # Standpunkt 70 cm hinter der Kante (weg von der Figur)
    h = _vec(an.x - p.x, an.y - p.y, 0); hl = h.length() or 1
    GS["ziel"] = _vec(an.x + h.x / hl * 70, an.y + h.y / hl * 70, an.z + 95)
    S["cm"].set_movement_mode(unreal.MovementMode.MOVE_FLYING, 0)
    K.toast("KANTE", 0.8)


def kante_phase(S, dt):
    GS["t"] += dt; t = GS["t"]; p0 = GS["k0"]; an = GS["anker"]; st = GS["ziel"]; pawn = S["pawn"]
    hoch = _vec(an.x - (st.x - an.x) * 0.4, an.y - (st.y - an.y) * 0.4, an.z - 40)
    TA = max(0.35, min(1.4, (hoch - p0).length() / 400.0)); GS["TA"] = TA
    if t < TA:                                    # Phase A: an die Kante ziehen (~4 m/s)
        a = t / TA
        pos = p0 + (hoch - p0) * a
        K.clip_spielen("GrappleReel", True, 1.0)
    else:                                         # Phase B: Bezier auf das Dach
        a = min(1.0, (t - TA) / 0.55)
        c = _vec((hoch.x + st.x) / 2, (hoch.y + st.y) / 2, max(hoch.z, st.z) + 90)
        pos = hoch * ((1 - a) ** 2) + c * (2 * a * (1 - a)) + st * (a * a)
        K.clip_spielen("GrappleLedge", False, 0.0, pos=0.5 + 0.3 * a)
    pawn.set_actor_location(pos, False, True)
    if t >= TA + 0.55:
        S["cm"].set_movement_mode(unreal.MovementMode.MOVE_WALKING, 0)
        setattr(S["cm"], "velocity", _vec(0, 0, 0))
        GS.update(phase=None, anker=None); S["seil"] = False; S["sonder"] = None
        K.clip_aus(); K.toast("AUF DEM DACH", 1.4)
