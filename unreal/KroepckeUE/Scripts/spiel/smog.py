# Rauch der echten Welt, Laufzeit (15.12.2026, Luca: „man soll sich wirklich unwohl fühlen, sich dort fortzubewegen“).
# Material M_PP_Smog3 (Scripts/smog). Grundwerte in welten.SMOG["smog"]; hier bewegt sich alles: Drift, Böen, Luftnot, enger Blick, Kiosk-Licht, Gestalt.
# Nach außen: S["atemnot"] 0..1 (sound.koerper: schwerer Atem), S["zaeh"] (kern: Lauftempo), SM["boe"], SM["luft"]. Abschalten: Saved/smog_aus.flag
import unreal, json, math, os, random
K = None
SM = {}
LUFT_AUF = 75.0            # s im Freien bis zur vollen Luftnot
LUFT_AB = 7.0              # s drinnen/oben bis zur Erholung
BOE = (13.0, 24.0, 5.5)    # s Pause von/bis, Dauer


def start(S):
    SM.clear(); SM.update(aus=os.path.exists(os.path.join(K.PROJ, "Saved", "smog_aus.flag")), drift=[0.0, 0.0, 0.0], luft=0.0, boe=0.0, boe_t=random.uniform(7, 11), atem=0.0, gest=0, gest_t=0.0, an=False)
    S["atemnot"] = 0.0; S["zaeh"] = 1.0


def _v(mid, n, *v): mid.set_vector_parameter_value(n, unreal.LinearColor(*(list(v) + [0.0] * (4 - len(v)))))


def _drin(kp, p):
    if not kp: return False
    m = kp["kunde_vor_theke"]; return abs(p.x - m[0] - 50) < 300 and abs(p.y - m[1] - 70) < 250 and abs(p.z - m[2] - 100) < 220


def _gestalt_weg(S):
    g = SM.pop("figur", None)
    if g:
        g["a"].set_actor_hidden_in_game(True); g["c"].set_component_tick_enabled(False)
        if g.get("spl"): g["spl"].zeigen(g["q"], False)


def _gestalt(S, pr, p, dt, dist):
    """am Rand der Sicht steht jemand. Nur stehen. Mit der nächsten Böe ist da niemand mehr."""
    pa = K.modul("passanten"); L = (pa.PA.get("L") if pa else None) or []; g = SM.get("figur")
    if g:
        g["t"] += dt; d = math.hypot(g["x"] - p.x, g["y"] - p.y)
        if not g["geht"] and (d < 620 or g["t"] > 8.0): g["geht"] = True; SM["boe_s"] = 0.0
        if g["geht"] and SM["boe"] > 0.8:
            _gestalt_weg(S); SM["gest_t"] = 0.0
            if SM["gest"] == 1 and pr.PR.get("dialog") is None: pr.sagen(pr.ST.GESTALT)
        return
    SM["gest_t"] += dt
    if not L or SM["gest"] >= 2 or SM["gest_t"] < (13.0 if SM["gest"] == 0 else 24.0) or dist < 14.0 or pr.PR.get("dialog") is not None or SM["boe"] > .05: return
    r = math.radians(float(S.get("yaw", 0.0)) + random.choice((-13.0, 12.0))); ab = 1080.0; x, y = p.x + math.cos(r) * ab, p.y + math.sin(r) * ab
    tr, h, n, a = K.spur(unreal.Vector(p.x, p.y, p.z + 40), unreal.Vector(x, y, p.z + 40))
    if tr: SM["gest_t"] -= 2.0; return                                                   # Wand dazwischen: später noch einmal
    tr, h, n, a = K.spur(unreal.Vector(x, y, p.z + 120), unreal.Vector(x, y, p.z - 260))
    if not tr: return
    q = L[-1]; q["a"].set_actor_location_and_rotation(unreal.Vector(x, y, h.z), unreal.Rotator(roll=0, pitch=0, yaw=math.degrees(r) + 180.0 - 90.0), False, True)
    q["c"].set_scalar_parameter_value_on_materials("Brille", 1.0); q["a"].set_actor_hidden_in_game(False); q["c"].set_component_tick_enabled(True)
    try: q["an"].set_blend_space_position(unreal.Vector(0, 0, 0))
    except Exception: pass
    spl = pa.SPL if pa.PA.get("spl") else None                                          # 16.12.: Splat-Scan statt Platzhalter
    if spl: spl.gestalt(q, x, y, h.z, math.degrees(r) + 180.0); q["a"].set_actor_hidden_in_game(True); q["c"].set_component_tick_enabled(False)
    SM["figur"] = dict(a=q["a"], c=q["c"], q=q, spl=spl, x=x, y=y, t=0.0, geht=False); SM["gest"] += 1; SM["gest_t"] = 0.0; K.log("Smog: Gestalt", SM["gest"], round(x), round(y))


def _auge(S, we, pr, dt):
    """Augen gewöhnen sich: im City-Kiosk (12 echte Lampen statt Sonne) geht die Belichtung hoch, draußen wieder runter. Gilt auch im normalen Spiel bei Tag"""
    if "kp" not in SM:
        try: SM["kp"] = json.load(open(os.path.join(K.PROJ, "Import", "korrekturen", "citykiosk_innen_info.json"), encoding="utf-8"))["punkte_ue_cm"]
        except Exception: SM["kp"] = None
    kp = (pr.PR.get("kiosk_p") if pr else None) or SM["kp"]; W = {"real": we.SMOG, "virtuell": we.VIRTUELL}.get(we.WE.get("zustand"), {}); basis = W.get("belichtung", 0.0) or 0.0; ziel = 1.0 if _drin(kp, S["pawn"].get_actor_location()) else 0.0
    h = SM.get("hell", 0.0); neu = h + max(-dt / 1.1, min(dt / 1.6, ziel - h))
    if neu == h == 0.0: return
    SM["hell"] = neu; k = neu * neu * (3 - 2 * neu); we.WE["belichtung"] = basis + (3.1 - basis) * k


def tick(S, dt):
    we = K.modul("welten"); pr = K.modul("prolog")
    if we: _auge(S, we, pr, dt)
    if SM.get("aus") or not we: return
    mid = we.WE.get("smog_mid"); an = bool(mid) and we.WE.get("smog_an", 0.0) > 0
    if not an:
        S["aermel"] = 0.0
        if SM["an"]: S["atemnot"] = 0.0; S["zaeh"] = 1.0; _gestalt_weg(S); SM["an"] = False
        return
    SM["an"] = True; dt = min(dt, .1); W = we.SMOG["smog"]; PR = pr.PR if pr else {}; ph = PR.get("phase"); p = S["pawn"].get_actor_location(); bz = we.WE.get("boden_z", 0.0)
    kp = PR.get("kiosk_p"); drin = _drin(kp, p); tief = max(0.0, min(1.0, (2100.0 - (p.z - bz)) / 600.0)); frei = not S.get("sonder") and ph in ("smog", "kiosk_aus", None)
    S["aermel"] = 1.0 if ph in ("lift", "smog", "kiosk_aus") and not drin and p.z - bz < 1500.0 and not S.get("leiter") else 0.0      # Luca 16.12.: durch den Ärmel atmen (mech_anim.aermel_pose)
    # Böen: der Rauch kommt als Wand
    SM["boe_t"] -= dt
    if SM.get("boe_s") is None and SM["boe_t"] < 0: SM["boe_s"] = 0.0
    if SM.get("boe_s") is not None:
        SM["boe_s"] += dt; x = SM["boe_s"] / BOE[2]; SM["boe"] = math.sin(math.pi * min(1.0, x)) ** 2
        if x >= 1: SM["boe_s"] = None; SM["boe"] = 0.0; SM["boe_t"] = random.uniform(BOE[0], BOE[1])
    SM["auf"] = SM.get("auf", 0.0) + ((1.0 if ph == "wach_dach" and PR.get("rot_gesehen") is not None else 0.0) - SM.get("auf", 0.0)) * min(1.0, dt * .9)     # Prolog-Ende: der Rauch reißt auf, man sieht die Lämpchen der ganzen Stadt
    if SM["auf"] > .05: SM["boe_s"] = None; SM["boe"] = 0.0; SM["boe_t"] = 12.0
    mid.set_scalar_parameter_value("Rot", .25 + .75 * SM["auf"])
    b = SM["boe"]; w = W["Wind"]; k = 1.0 + 2.6 * b
    for i in range(3): SM["drift"][i] += w[i] * k * dt
    _v(mid, "Drift", *SM["drift"]); mid.set_scalar_parameter_value("Dichte", W["Dichte"] * (1.0 + 1.7 * b) * (1.0 - .72 * SM["auf"])); mid.set_scalar_parameter_value("Asche", min(2.2, W["Asche"] * (1.0 + 1.2 * b)))
    # Luftnot
    if frei and tief > .5 and not drin: SM["luft"] = min(1.0, SM["luft"] + dt / LUFT_AUF * (1.0 + 1.5 * b + (.8 if S["pawn"].get_velocity().length() > 260 else 0)))
    else: SM["luft"] = max(0.0, SM["luft"] - dt / LUFT_AB)
    l = SM["luft"]; SM["atem"] = (SM["atem"] + dt / (3.4 - 1.5 * l)) % 1.0; zug = .5 - .5 * math.cos(2 * math.pi * SM["atem"])
    mid.set_scalar_parameter_value("Enge", tief * (.0 if drin else 1.0) * min(1.0, W["Enge"] + .34 * l + (.05 + .13 * l) * zug + .12 * b))
    S["atemnot"] = (.22 + .62 * l) * tief if frei and not drin else 0.0
    S["zaeh"] = 1.0 - (.10 + .26 * l + .16 * b) * tief if frei and not drin else 1.0
    # Kiosk: warmes Licht, das man im Rauch sucht
    if kp or PR.get("kiosk"):
        e = (kp["eingang_aussen"][0], kp["eingang_aussen"][1], kp["eingang_aussen"][2] + 235.0) if kp else (PR["kiosk"].x, PR["kiosk"].y, PR["kiosk"].z + 230.0)
        SM["fl"] = SM.get("fl", 1.0) + ((random.choice((1, 1, 1, 1, .45)) if random.random() < dt * 7 else 1.0) - SM.get("fl", 1.0)) * min(1.0, dt * 12); nah = 1.0 if ph != "smog" else max(0.0, min(1.0, (math.hypot(p.x - e[0], p.y - e[1]) - 180.0) / 900.0)); f = (0.0 if drin or ph == "kiosk" else .12 + .88 * nah) * SM["fl"] * W["LampeKraft"] * (.75 + .25 * math.sin(SM["drift"][0] * .004))
        _v(mid, "Lampe", *e); _v(mid, "LampeFarbe", 1.0 * f, .52 * f, .17 * f, 1.0)
        if kp: m = kp["kunde_vor_theke"]; _v(mid, "InnenM", m[0] + 50, m[1] + 70, m[2] + 120); _v(mid, "InnenR", 300, 240, 150)
    if ph == "smog" and frei and pr:
        k_ = PR.get("kiosk"); dist = math.hypot(p.x - k_.x, p.y - k_.y) / 100 if k_ else 99.0
        _gestalt(S, pr, p, dt, dist)
        if l > .45 and not SM.get("gesagt") and PR.get("dialog") is None: SM["gesagt"] = True; pr.sagen(pr.ST.SMOG_LUFT)
    elif SM.get("figur"): _gestalt_weg(S)


def sitzung_ende():
    S = K.S if K else {}
    if SM.get("figur"):
        try: _gestalt_weg(S)
        except Exception: pass
    if S: S["atemnot"] = 0.0; S["zaeh"] = 1.0; S["aermel"] = 0.0
