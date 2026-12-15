# Parkour, Ausrüstung und Mech (Mos Bewegungs-Pakete aus dem Browser-Spiel, Commit a71a1048 vom 09.12.2026;
# Beschreibung in pipeline/grappler/BEWEGUNG.md, Code in web/js/player.js + carlos.js). Einheiten cm, cm/s, Grad.
#   Alle Figuren: Hochziehen ohne Seil (Leertaste vor einer Mauer bis 2,65 m; in der Luft vorwärts gegen die Wand, grappler.mantle),
#     Abrollen (C in der Luft oder gehalten, Aufprall 5,6-13,5 m/s), harte Landung = Stolpern (ab 7,2 m/s, mit Düsen 9,6 m/s),
#     Balancieren auf schmalen Stegen (links und rechts > 0,5 m tief; Q/E halten gegen, beide = ruhig), Weitsprung aus dem Rutschen.
#   Mech (Sprungdüsen, Clips Backflip*/Vault): Doppelsprung (Leertaste in der Luft), Düsen-Schub (Y/Z), Wandlauf (Umschalt + W im
#     Sprung an einer Wand), Stampfer (X in der Luft ab 2,2 m), Salto (T; Richtung relativ zur Figur: vorwärts / seitwärts / Schraube,
#     ohne Richtung rückwärts; auch S + Leertaste im Stand), Übersteigen (Leertaste im Lauf vor 0,45-1,25 m hohem Hindernis),
#     Leuchtteile (Düsenglut bei Zündungen, Auge blitzt beim Scan, Leuchtstreifen = Ausdauer).
#   Inventar (I): 1 Scan-Brille, 2 Grappler, 3 Sprungdüsen an/ab (Saved/inventar.json).
# Nicht übertragen (fehlt in Unreal): Drohnen (Haken an Drohnen, Stampfer blendet Drohnen), Beute/Auftrag/Alarm.
# Mech-Animation (Mos Mixer + alle Rechen-Ebenen: lockere Arme, Federn, Blick, Seil-Haltung, Wand-IK, Flughaltung) in mech_anim.py.
import unreal, math, time, json, os, random
K = None
PK = {}
G = 1350.0           # Schwerkraft cm/s² (kern.P g = 13,5 m/s²)
JUMP = 390.0         # Absprung cm/s (jumpV 3,9 m/s)
ITEMS = (("brille", "SCAN-BRILLE"), ("grappler", "GRAPPLER"), ("duesen", "SPRUNGDÜSEN"), ("federn", "SPRUNGFEDERN"))
MECH_SLOTS = {"Mech_Leuchten": 6.0, "Mech_Duesenglut": 8.0, "Mech_Auge": 12.0}


def _v(x, y, z): return unreal.Vector(x, y, z)
def clamp(x, a, b): return a if x < a else (b if x > b else x)
def smooth(x): x = clamp(x, 0.0, 1.0); return x * x * (3 - 2 * x)
def damp(a, b, k, dt): return a + (b - a) * (1 - math.exp(-k * dt))
def wrap(a):
    while a > 180: a -= 360
    while a < -180: a += 360
    return a


def start(S):
    PK.clear()
    PK.update(air_jump=1, luft_t=0.0, vz=0.0, war_boden=True, rollw=0.0, flip=None, vault=None, roll=None, stampf=None, wl=None,
              wl_cd=0.0, wl_sperre=False, schub=None, schub_cd=0.0, stolpern=None, hocke=0.0, schmal=0.0, schmal_cd=0.0,
              bal=dict(x=0.0, vx=0.0, n=0.0), lean=dict(up=(0.0, 0.0), wl=0.0, off=(0.0, 0.0, 0.0)), glut=0.0, blitz=0.0, mt=0.0,
              mats=None, mats_fig=None, inv_offen=False, mantle_t=0.0, yaw_alt=None, wellen=[], t=0.0)
    m = S.get("mesh")
    if m:
        r_, l_ = m.get_editor_property("relative_rotation"), m.get_editor_property("relative_location")      # Kopien: die Property ist eine
        PK["rel_rot"] = unreal.Rotator(roll=r_.roll, pitch=r_.pitch, yaw=r_.yaw); PK["rel_loc"] = unreal.Vector(l_.x, l_.y, l_.z)   # Referenz, sonst summiert sich die Neigung (Figur kippte weg, 10.12.)


def sitzung_ende():
    PK.clear()


def flip_ok(S): return K.V.get((S["figur"], "Backflip")) is not None
def vault_ok(S): return K.V.get((S["figur"], "Vault")) is not None


def yaw_r(S): return math.radians(S["pawn"].get_actor_rotation().yaw)


def vorn(S):
    a = yaw_r(S); return _v(math.cos(a), math.sin(a), 0)


def hv(S):
    v = S["pawn"].get_velocity(); return math.hypot(v.x, v.y)


def eingabe_richtung(S):
    """WASD relativ zur Kamera -> Einheitsvektor oder None"""
    fw = K.unten("W") or K.unten("Up"); bw = K.unten("S") or K.unten("Down")
    ix = K.unten("D") - K.unten("A"); iz = fw - bw
    if not ix and not iz: return None
    a = math.radians(S["yaw"]) + math.atan2(ix, iz)
    return _v(math.cos(a), math.sin(a), 0)


def drehe_zu(S, yaw_deg, rate=None, dt=0.0):
    r = S["pawn"].get_actor_rotation()
    y = yaw_deg if rate is None else r.yaw + wrap(yaw_deg - r.yaw) * (1 - math.exp(-rate * dt))
    S["pawn"].set_actor_rotation(unreal.Rotator(roll=0, pitch=0, yaw=y), True)


def launch(S, v):
    S["cm"].set_movement_mode(unreal.MovementMode.MOVE_FALLING, 0)
    setattr(S["cm"], "velocity", v)


def sonder_an(S): S["sonder"] = "parkour"
def sonder_aus(S):
    if S.get("sonder") == "parkour": S["sonder"] = None


# ---------- Inventar (I) ----------
def inventar(S):
    if K.gedrueckt("I") and not S.get("menue"):
        if PK["inv_offen"]:
            PK["inv_offen"] = False
        elif not S.get("ui_sperre") and S.get("sonder") is None:
            PK["inv_offen"] = True; S["ui_sperre"] = True                 # hud.py hält die Sperre über S["inv_offen"]
    S["inv_offen"] = PK["inv_offen"]
    if not PK["inv_offen"]: return
    am = K.modul("ausruestung")
    if am and not hasattr(am, "zustand"): am = None
    for i, (tid, name) in enumerate(ITEMS):
        if K.gedrueckt(("One", "Two", "Three", "Four")[i]):
            if am:
                if am.zustand(S, tid) == "NICHT GEFUNDEN":
                    K.toast(name + " · NICHT GEFUNDEN", 1.4); continue
            elif tid == "duesen" and S["figur"] != "Mech":
                K.toast("SPRUNGDÜSEN · NUR AM MECH VERBAUT", 1.4); continue
            K.INV[tid] = not K.INV.get(tid, True)
            K.toast(name + (" ANGELEGT" if K.INV[tid] else " ABGELEGT"), 1.2)
            try: json.dump(K.INV, open(os.path.join(K.PROJ, "Saved", "inventar.json"), "w", encoding="utf-8"))
            except Exception as e: K.log("Inventar speichern", e)
    teile = []
    for i, (tid, name) in enumerate(ITEMS):
        if am: z = am.zustand(S, tid)                                     # ausruestung.py: AN / AB / NICHT GEFUNDEN
        elif tid == "duesen" and S["figur"] != "Mech": z = "NICHT AN BORD"
        else: z = "AN" if K.INV.get(tid, True) else "AB"
        teile.append("%d %s %s" % (i + 1, name, z))
    S["prompt"] = "AUSRÜSTUNG · " + " · ".join(teile) + " · I ZU"


# ---------- Mech-Leuchtteile ----------
def mech_mats(S):
    if PK.get("mats_fig") == S["figur"] and PK.get("mats_mesh") == S["mesh"].get_skeletal_mesh_asset(): return PK["mats"]
    PK["mats_fig"] = S["figur"]; PK["mats_mesh"] = S["mesh"].get_skeletal_mesh_asset(); PK["mats"] = None
    if S["figur"] != "Mech": return None
    m = S["mesh"]; mats = {}
    try:
        for i, sl in enumerate(PK["mats_mesh"].get_editor_property("materials")):
            n = str(sl.get_editor_property("material_slot_name"))
            k = next((x for x in MECH_SLOTS if n.startswith(x)), None)
            if k: mats[k] = m.create_dynamic_material_instance(i)
    except Exception as e:
        K.log("Mech-Material", e)
    PK["mats"] = mats
    return mats


def mech_licht(S, dt):
    mats = mech_mats(S)
    if not mats: return
    PK["mt"] += dt; t = PK["mt"]
    PK["glut"] = max(0.0, PK["glut"] - dt * 2.4); PK["blitz"] = max(0.0, PK["blitz"] - dt * 1.7)
    werte = {"Mech_Duesenglut": MECH_SLOTS["Mech_Duesenglut"] * (1 + PK["glut"] * 5)}
    puls = 0.14 * math.sin(t * 1.8) if hv(S) < 30 else 0.0
    werte["Mech_Auge"] = MECH_SLOTS["Mech_Auge"] * (1 + puls + PK["blitz"] * 2.4)
    a = S.get("ausdauer", 1.0); fl = 0.3 * (0.5 + 0.5 * math.sin(t * 13)) if a < 0.25 else 0.0
    werte["Mech_Leuchten"] = MECH_SLOTS["Mech_Leuchten"] * (0.25 + 0.75 * a + fl)
    for n, mi in mats.items():
        try: mi.set_scalar_parameter_value("Leuchtkraft", werte[n])
        except Exception: pass


# ---------- Sprung (von kern.bewegung bei Leertaste) ----------
def roll_wunsch():
    if PK: PK["rollw"] = 0.5


def weitsprung(S, sl):
    """Leertaste im Rutschen: sofort ab, flach und weit"""
    fw = (sl["v"] + 2.6) * 100
    S["slide"] = None; S["aufstehen"] = None; K.clip_aus()
    launch(S, _v(sl["d"].x * fw, sl["d"].y * fw, JUMP))
    S["ausdauer"] = max(0.0, S["ausdauer"] - 0.07); PK["luft_t"] = 0.0
    return True


def sprung(S, boden):
    if not PK: return False
    if not boden:
        # Sprungdüsen: noch einmal zünden (nicht im Salto, nicht im Stampfer)
        if K.hat("duesen") and not PK["flip"] and not PK["stampf"] and PK["air_jump"] > 0 and PK["luft_t"] > 0.12 and S["ausdauer"] > 0.05:
            PK["air_jump"] -= 1; S["ausdauer"] = max(0.0, S["ausdauer"] - 0.05)
            v = S["pawn"].get_velocity(); f = vorn(S)
            launch(S, _v(v.x + f.x * 90, v.y + f.y * 90, max(v.z * 0.25, 0.0) + JUMP))
            PK["glut"] = 1.0; K.ereignis("duese")                 # Lärm für den Alarm (drohnen.py)
            return True
        return False
    if PK["roll"] or PK["stolpern"] or S["ausdauer"] <= 0.08 or PK["hocke"] > 0: return True
    sp = hv(S) / 100
    # S + Leertaste im Stand: Rückwärtssalto
    if flip_ok(S) and not S["schleichen"] and (K.unten("S") or K.unten("Down")) and not (K.unten("W") or K.unten("Up")) and sp < 1.2:
        flip_start(S, "Backflip"); return True
    # Übersteigen vor niedrigem Hindernis
    if vault_ok(S) and sp > 0.6 and not S["schleichen"]:
        vf = vault_finden(S)
        if vf: vault_start(S, vf); return True
    # Kante in Reichweite (bis 2,65 m): festhalten und hochziehen statt springen
    gm = K.modul("grappler")
    if not S["schleichen"] and gm and gm.mantle(S, False):
        S["ausdauer"] = max(0.0, S["ausdauer"] - 0.06); return True
    return False


# ---------- Salto ----------
def flip_start(S, art):
    jv = JUMP * {"BackflipTwist": 1.36, "BackflipFront": 1.3}.get(art, 1.26)
    f = vorn(S); r = _v(-f.y, f.x, 0); sp = hv(S)
    if art == "BackflipFront": h = f * (sp + 140)
    elif art == "BackflipSideL": h = r * -270 + f * (sp * 0.5)
    elif art == "BackflipSideR": h = r * 270 + f * (sp * 0.5)
    else: h = f * -70
    launch(S, _v(h.x, h.y, jv))
    setattr(S["cm"], "orient_rotation_to_movement", False)        # Blickrichtung bleibt (Seit-/Rückwärtssalto)
    PK["flip"] = dict(t=0.0, dur=(2 * jv / G) * 0.93, clip=art, rest=False)
    S["ausdauer"] = max(0.0, S["ausdauer"] - 0.09); PK["luft_t"] = 0.0; K.ereignis("flip")
    if K.hat("duesen"): PK["glut"] = 1.0


def flip_wahl(S):
    """T: Richtung relativ zur Blickrichtung der Figur wählt den Trick"""
    d = eingabe_richtung(S)
    if d is None: return "Backflip"
    rel = wrap(math.degrees(math.atan2(d.y, d.x)) - S["pawn"].get_actor_rotation().yaw)
    a = abs(rel)
    if a < 50: return "BackflipFront"
    if a > 130: return "BackflipTwist"
    return "BackflipSideR" if rel > 0 else "BackflipSideL"      # UE: Gier wächst im Uhrzeigersinn -> + = rechts


def flip_tick(S, dt, boden):
    F = PK["flip"]
    if F["rest"]:
        F["p"] = min(1.0, F.get("p", 0) + dt * 5)
    else:
        F["t"] += dt; F["p"] = min(1.0, F["t"] / F["dur"])
    K.clip_spielen(F["clip"], False, 0.0, pos=F["p"])
    if F["rest"] and F["p"] >= 0.999:
        PK["flip"] = None; K.clip_aus(); setattr(S["cm"], "orient_rotation_to_movement", True)


# ---------- Übersteigen (Vault) ----------
def vault_finden(S):
    fu = K.fuss(); d = vorn(S); sp = hv(S) / 100
    reach = clamp(55 + sp * 22, 75, 150)
    o = _v(fu.x, fu.y, fu.z + 55); h = K.strahl(o, d, reach)
    if not h: o = _v(fu.x, fu.y, fu.z + 95); h = K.strahl(o, d, reach)
    if not h or abs(h[2].z) > 0.5: return None
    hd = h[0]
    ob = K.strahl(_v(fu.x, fu.y, fu.z + 145), d, hd + 75)
    if ob and ob[0] < hd + 70: return None                       # oben nicht frei -> Wand, kein Zaun
    top = K.boden_bei(fu.x + d.x * (hd + 12), fu.y + d.y * (hd + 12), fu.z + 142, 160)
    if not top: return None
    hgt = top[0] - fu.z
    if hgt < 45 or hgt > 125: return None
    lx, ly = fu.x + d.x * (hd + 105), fu.y + d.y * (hd + 105)
    land = K.boden_bei(lx, ly, top[0] + 45, 400)
    if not land or land[0] > fu.z + 60 or land[0] < fu.z - 240: return None
    w = K.strahl(_v(fu.x, fu.y, top[0] + 42), d, hd + 100)
    if w and w[0] < hd + 95: return None                          # Weg über die Kante frei?
    return dict(top=top[0], dist=hd, land=_v(lx, ly, land[0]))


def vault_start(S, vf):
    sp = hv(S) / 100; fu = K.fuss()
    dur = clamp((vf["dist"] / 100 + 1.05) / max(sp * 1.15, 2.2), 0.55, 0.85)
    PK["vault"] = dict(t=0.0, dur=dur, von=fu, nach=vf["land"], apex=max(vf["top"] - 30, fu.z + 25), sp=max(sp, 2.0), d=vorn(S))
    S["cm"].set_movement_mode(unreal.MovementMode.MOVE_FLYING, 0); setattr(S["cm"], "velocity", _v(0, 0, 0))
    S["ausdauer"] = max(0.0, S["ausdauer"] - 0.05); sonder_an(S)


def vault_tick(S, dt):
    V = PK["vault"]; V["t"] += dt
    p = min(1.0, V["t"] / V["dur"]); pa = 0.45; a, b = V["von"], V["nach"]
    z = a.z + (V["apex"] - a.z) * smooth(p / pa) if p < pa else V["apex"] + (b.z - V["apex"]) * smooth((p - pa) / (1 - pa))
    K.fuss_setzen(_v(a.x + (b.x - a.x) * p, a.y + (b.y - a.y) * p, z))
    K.clip_spielen("Vault", False, 0.0, pos=p)
    S["modus"] = "ÜBERSTEIGEN"
    if p >= 1.0:
        PK["vault"] = None; sonder_aus(S); K.clip_aus()
        S["cm"].set_movement_mode(unreal.MovementMode.MOVE_WALKING, 0)
        setattr(S["cm"], "velocity", V["d"] * (V["sp"] * 90))


# ---------- Landung, Abrollen, Stolpern, Stampfer ----------
def landung(S, aufprall):
    """aufprall in m/s (Fallgeschwindigkeit kurz vor dem Aufsetzen)"""
    st = PK["stampf"]; PK["stampf"] = None
    if PK["flip"]: PK["flip"]["rest"] = True
    if st:
        # Einschlag: gewollt und abgefangen, kurz in der Hocke, Druckwelle
        PK["hocke"] = 0.45; setattr(S["cm"], "velocity", _v(0, 0, 0)); sonder_an(S)
        K.clip_spielen("GrappleLand", False, 1.0)
        PK["wellen"].append([K.fuss(), 0.0]); K.toast("EINSCHLAG", 1.2); K.ereignis("stampf")   # drohnen.py: Störung im Umkreis
        return
    gm = K.modul("grappler"); seil_landung = bool(gm and gm.GS.get("landung"))
    bonus = S.get("landung_bonus", 0.0)                                  # Sprungfedern (ausruestung.py): weichere Landung, m/s
    if (PK["rollw"] > 0 or K.unten("C")) and 5.6 < aufprall <= 13.5 + bonus:
        roll_start(S); return
    if not seil_landung and not PK["flip"] and aufprall > (9.6 if K.hat("duesen") else 7.2) + bonus:
        PK["stolpern"] = dict(t=0.0); sonder_an(S)
        K.clip_spielen("Stumble", False, 1.0); K.toast("HARTE LANDUNG", 1.0); K.ereignis("stumble")


def roll_start(S):
    v = S["pawn"].get_velocity(); h = math.hypot(v.x, v.y)
    d = _v(v.x / h, v.y / h, 0) if h > 100 else vorn(S)
    drehe_zu(S, math.degrees(math.atan2(d.y, d.x)))
    PK["roll"] = dict(t=0.0, T=0.75, v0=clamp(h * 0.9, 460, 900), d=d); PK["rollw"] = 0.0
    S["ausdauer"] = max(0.0, S["ausdauer"] - 0.04); sonder_an(S)
    K.clip_spielen("GrappleRoll", False, 0.0, pos=0.0); K.toast("ABGEROLLT", 0.8)


def roll_tick(S, dt):
    R = PK["roll"]; R["t"] += dt; k = max(0.0, 1 - R["t"] / R["T"])
    v = S["pawn"].get_velocity()
    setattr(S["cm"], "max_walk_speed", max(150.0, R["v0"] * k))          # sonst kappt die Gehgeschwindigkeit das Rolltempo
    setattr(S["cm"], "velocity", _v(R["d"].x * R["v0"] * k, R["d"].y * R["v0"] * k, v.z))
    K.clip_spielen("GrappleRoll", False, 0.0, pos=min(0.999, R["t"] / R["T"]))
    S["modus"] = "ABROLLEN"
    if R["t"] >= R["T"]: PK["roll"] = None; sonder_aus(S); K.clip_aus()


def stolpern_tick(S, dt):
    T = PK["stolpern"]; T["t"] += dt
    v = S["pawn"].get_velocity(); k = math.exp(-4 * dt)
    setattr(S["cm"], "velocity", _v(v.x * k, v.y * k, v.z))
    S["modus"] = "STOLPERN"
    if T["t"] >= 1.42: PK["stolpern"] = None; sonder_aus(S); K.clip_aus()


def stampf_start(S):
    fu = K.fuss(); g = K.boden_bei(fu.x, fu.y, fu.z + 30, 8000)
    if not g or fu.z - g[0] <= 220: return False
    v = S["pawn"].get_velocity()
    launch(S, _v(v.x * 0.2, v.y * 0.2, max(v.z * 0.2, 140.0)))
    PK["stampf"] = dict(t=0.0, h=fu.z - g[0]); PK["rollw"] = 0.0
    S["ausdauer"] = max(0.0, S["ausdauer"] - 0.1); PK["glut"] = 1.0
    return True


def stampf_tick(S, dt):
    st = PK["stampf"]; st["t"] += dt
    v = S["pawn"].get_velocity()
    if st["t"] > 0.18: vz = max(-3000.0, v.z - 8000 * dt)       # nach dem kurzen Halt senkrecht nach unten
    else: vz = v.z + G * dt * 0.8                                   # Halt: Schwerkraft fast aufgehoben
    setattr(S["cm"], "velocity", _v(v.x, v.y, vz))
    K.clip_spielen("GrappleLand", False, 0.0, pos=0.18)            # gestreckt, Knie leicht angezogen
    S["modus"] = "STAMPFER"


def wellen_zeichnen(S, dt):
    """Druckwelle des Stampfers: zwei flache Ringe, die sich in ~0,6 s auf 14 m ausbreiten"""
    rest = []
    for w in PK["wellen"]:
        w[1] += dt
        if w[1] > 0.7: continue
        rest.append(w)
        for k, verz in ((1.0, 0.0), (0.7, 0.12)):
            u = clamp((w[1] - verz) / 0.6, 0, 1)
            if u <= 0: continue
            r = 1400 * k * (1 - (1 - u) ** 2)
            unreal.SystemLibrary.draw_debug_circle(S["welt"], _v(w[0].x, w[0].y, w[0].z + 6), r, 64,
                                                   unreal.LinearColor(0.55, 0.9, 1.0, 1 - u), 0.0, 6.0 * (1 - u) + 1,
                                                   _v(1, 0, 0), _v(0, 1, 0), False)
    PK["wellen"] = rest


# ---------- Düsen-Schub ----------
def schub_start(S, boden):
    d = eingabe_richtung(S) or vorn(S)
    PK["schub"] = dict(t=0.0, d=d, v0=1320.0 if boden else 680.0, boden=boden)
    if not boden:
        v = S["pawn"].get_velocity()
        launch(S, _v(v.x + d.x * 680, v.y + d.y * 680, max(v.z, 200.0)))
    S["schleichen"] = False; PK["schub_cd"] = 0.9
    S["ausdauer"] = max(0.0, S["ausdauer"] - 0.07); PK["glut"] = 1.0; K.ereignis("schub")


def schub_tick(S, dt):
    sb = PK["schub"]; sb["t"] += dt
    if sb["boden"] and S["cm"].is_moving_on_ground():
        # Stoß baut sich über 0,07 s auf und läuft am Boden aus (exp(-6 t) wie der Schwung im Browser)
        extra = sb["v0"] * min(1.0, sb["t"] / 0.07) * math.exp(-6 * max(0.0, sb["t"] - 0.07))
        v = S["pawn"].get_velocity()
        if extra > S["cm"].get_editor_property("max_walk_speed"):
            setattr(S["cm"], "max_walk_speed", extra)
            setattr(S["cm"], "velocity", _v(sb["d"].x * extra, sb["d"].y * extra, v.z))
    if sb["t"] > 0.38: PK["schub"] = None


# ---------- Wandlauf ----------
def wandlauf_finden(S, dx, dy):
    fu = K.fuss(); fl = _v(dx, dy, 0)
    for seite in (1, -1):                                          # +1 = Wand links (UE: links = (dy, -dx))
        d = _v(dy * seite, -dx * seite, 0)
        o = _v(fu.x, fu.y, fu.z + 100)
        h0 = K.strahl(o, d, 90)
        if not h0 or h0[0] >= 85 or abs(h0[2].z) > 0.5: continue
        pa = o + fl * 30; pb = o - fl * 30
        ha = K.strahl(pa, d, 160); hb = K.strahl(pb, d, 160)
        if not ha or not hb or ha[0] >= 150 or hb[0] >= 150: continue          # Wand vor und hinter der Figur
        ko = K.strahl(_v(fu.x, fu.y, fu.z + 175), d, h0[0] + 50)
        fs = K.strahl(_v(fu.x, fu.y, fu.z + 35), d, h0[0] + 50)
        if not ko or ko[0] >= h0[0] + 45 or not fs or fs[0] >= h0[0] + 45: continue   # kopfhoch und bis zu den Füßen
        t = ha[1] - hb[1]; t = _v(t.x, t.y, 0)
        if t.length() < 1: continue
        t = t * (1.0 / t.length())
        if t.x * dx + t.y * dy < 0: t = t * -1
        if t.x * dx + t.y * dy < 0.8: continue                     # zu steil auf die Wand zu
        n = _v(-t.y, t.x, 0)
        if n.x * d.x + n.y * d.y > 0: n = n * -1                    # n zeigt von der Wand weg
        return dict(n=n, dir=t, seite=seite)
    return None


def wandlauf_start(S, wl, h):
    v = S["pawn"].get_velocity()
    PK["wl"] = dict(t=0.0, n=wl["n"], dir=wl["dir"], seite=wl["seite"], v=clamp(h, 560, 850), vz=max(v.z, 240.0))
    S["cm"].set_movement_mode(unreal.MovementMode.MOVE_FLYING, 0); setattr(S["cm"], "velocity", _v(0, 0, 0))
    PK["rollw"] = 0.0; PK["glut"] = 1.0; sonder_an(S)


def wandlauf_ende(S, vel, sperre=True):
    PK["wl"] = None; sonder_aus(S); K.clip_aus()
    launch(S, vel)
    PK["wl_cd"] = 0.4 if sperre else 0.25; PK["wl_sperre"] = sperre


def wandlauf_tick(S, dt):
    W = PK["wl"]; W["t"] += dt; n, t = W["n"], W["dir"]
    W["vz"] -= G * 0.32 * dt
    fu = K.fuss()
    neu = _v(fu.x + t.x * W["v"] * dt, fu.y + t.y * W["v"] * dt, fu.z + W["vz"] * dt)
    dw = K.strahl(_v(neu.x, neu.y, neu.z + 100), n * -1, 140)
    wand_da = bool(dw and dw[0] < 130)
    if wand_da:
        k = (42 - dw[0]) * min(1.0, dt * 12); neu = _v(neu.x + n.x * k, neu.y + n.y * k, neu.z)
    K.fuss_setzen(neu, sweep=True)
    vorne = K.strahl(_v(neu.x, neu.y, neu.z + 100), t, 75)
    g = K.boden_bei(neu.x, neu.y, neu.z + 50, 300)
    drehe_zu(S, math.degrees(math.atan2(t.y, t.x)))
    K.clip_spielen("Run", True, clamp(W["v"] / 450, 0.8, 1.6))
    S["ausdauer"] = max(0.0, S["ausdauer"] - 0.13 * dt); S["modus"] = "WANDLAUF"
    if K.gedrueckt("SpaceBar"):                                     # Absprung von der Wand: schräg weg und hoch
        wandlauf_ende(S, _v(t.x * W["v"] * 0.75 + n.x * 460, t.y * W["v"] * 0.75 + n.y * 460, JUMP * 1.45), sperre=False)
        PK["air_jump"] = 1; PK["luft_t"] = 0.2; S["ausdauer"] = max(0.0, S["ausdauer"] - 0.05); PK["glut"] = 1.0
        return
    if g and neu.z <= g[0] + 3 and W["vz"] <= 0:
        K.fuss_setzen(_v(neu.x, neu.y, g[0]))
        PK["wl"] = None; sonder_aus(S); K.clip_aus()
        S["cm"].set_movement_mode(unreal.MovementMode.MOVE_WALKING, 0)
        setattr(S["cm"], "velocity", t * min(W["v"], 700.0))
        return
    if W["t"] > 1.7 or not wand_da or (vorne and vorne[0] < 70) or not (K.unten("W") or K.unten("Up")) or S["ausdauer"] <= 0.01 or W["vz"] < -550:
        wandlauf_ende(S, _v(t.x * W["v"] * 0.9 + n.x * 130, t.y * W["v"] * 0.9 + n.y * 130, W["vz"]))


# ---------- Balancieren ----------
def balancieren(S, dt, boden):
    B = PK["bal"]
    if not boden or S.get("slide") or S.get("sonder"):
        PK["schmal"] = damp(PK["schmal"], 0.0, 5, dt); B["x"] = damp(B["x"], 0, 3, dt); B["vx"] = 0.0
        return
    fu = K.fuss(); a = yaw_r(S); r = _v(-math.sin(a), math.cos(a), 0)
    gl = K.boden_bei(fu.x - r.x * 34, fu.y - r.y * 34, fu.z + 30, 6000)
    gr = K.boden_bei(fu.x + r.x * 34, fu.y + r.y * 34, fu.z + 30, 6000)
    dl = fu.z - gl[0] if gl else 9999.0; dr = fu.z - gr[0] if gr else 9999.0
    jetzt = dl > 50 and dr > 50
    vor = PK["schmal"]; PK["schmal"] = damp(vor, 1.0 if jetzt else 0.0, 9 if jetzt else 5, dt)
    PK["schmal_cd"] -= dt
    if vor <= 0.5 < PK["schmal"] and PK["schmal_cd"] <= 0:
        PK["schmal_cd"] = 8; K.toast("BALANCIEREN · Q / E HALTEN GEGEN · BEIDE: RUHIG", 2.4)
    if PK["schmal"] <= 0.5:
        B["x"] = damp(B["x"], 0, 3, dt); B["vx"] = 0.0; return
    setattr(S["cm"], "max_walk_speed", min(S["cm"].get_editor_property("max_walk_speed"), 1.5 * 0.85 * 100))
    v = hv(S) / 100
    yaw = S["pawn"].get_actor_rotation().yaw
    yr = math.radians(wrap(yaw - PK["yaw_alt"])) / max(dt, 1e-3) if PK["yaw_alt"] is not None else 0.0
    q = K.unten("Q"); e = K.unten("E")
    ak = math.exp(-6 * dt); B["n"] = B["n"] * ak + (random.random() * 2 - 1) * (1 - ak) * 3.2
    fx = B["n"] * (4.4 + 6.8 * v) + yr * 0.9 + 0.4 * v * yr
    Kf = clamp(10 - 1.55 * v, 3.2, 10); C = 2 * 0.78 * math.sqrt(Kf)
    if q and e: Kf *= 2.6; C *= 2.0; fx *= 0.45                     # beide: stabilisieren
    else:
        if q: fx += 7.5 * min(1.0, -B["x"] * 3 + 0.35) if B["x"] < 0 else 7.5 * 0.12
        if e: fx -= 7.5 * min(1.0, B["x"] * 3 + 0.35) if B["x"] > 0 else 7.5 * 0.12
    ux = 9 * (abs(B["x"]) - 0.6) * (1 if B["x"] > 0 else -1) if abs(B["x"]) > 0.6 else 0.0
    B["vx"] += (fx - Kf * B["x"] - C * B["vx"] + ux) * dt; B["x"] += B["vx"] * dt
    S["modus"] = "BALANCIEREN"
    if abs(B["x"]) > 0.9:                                         # Gleichgewicht verloren: seitlich vom Steg (+ = nach rechts)
        sg = 1 if B["x"] > 0 else -1; vv = S["pawn"].get_velocity()
        launch(S, _v(vv.x + r.x * sg * 260, vv.y + r.y * sg * 260, 80.0))
        B["x"] = 0.0; B["vx"] = 0.0; K.toast("ABGERUTSCHT", 1.0)


# ---------- Neigen der ganzen Figur (Schub, Wandlauf, Gleichgewicht) ----------
def neigen(S, dt):
    m = S.get("mesh")
    if not m or "rel_rot" not in PK: return
    if S.get("mech_anim"):                    # Mech: mech_anim kippt selbst (Mos Kipp-Knoten), Mesh gerade lassen
        if PK["lean"].get("aktiv"):
            m.set_relative_location_and_rotation(PK["rel_loc"], PK["rel_rot"], False, True); PK["lean"]["aktiv"] = False
        return
    L = PK["lean"]
    # Ziel-Neigung im Actor-Rahmen (x vorn, y rechts): Komponenten des "oben"-Vektors
    ux = uy = 0.0; ox = oy = oz = 0.0
    sb = PK["schub"]
    if sb:
        sk = math.sin(math.pi * clamp(sb["t"] / 0.38, 0, 1)); a = yaw_r(S)
        lx = sb["d"].x * math.cos(a) + sb["d"].y * math.sin(a); ly = -sb["d"].x * math.sin(a) + sb["d"].y * math.cos(a)
        ux += lx * 0.34 * sk; uy += ly * 0.40 * sk
        if sb["boden"]: oz -= 17 * sk
    W = PK["wl"]
    L["wl"] = damp(L["wl"], 1.0 if W else 0.0, 12 if W else 8, dt)
    if W: L["wl_n"] = W["n"]
    if L["wl"] > 1e-3 and L.get("wl_n") is not None:
        a = yaw_r(S); n = L["wl_n"]
        nx = n.x * math.cos(a) + n.y * math.sin(a); ny = -n.x * math.sin(a) + n.y * math.cos(a)
        ux += nx * math.sin(0.52) * L["wl"]; uy += ny * math.sin(0.52) * L["wl"]     # Kopf von der Wand weg, Füße zur Wand
        ox -= nx * 30 * L["wl"]; oy -= ny * 30 * L["wl"]
    uy += PK["bal"]["x"] * 0.30 * clamp(PK["schmal"], 0, 1)
    tu = L["up"]; tu = (damp(tu[0], ux, 22, dt), damp(tu[1], uy, 22, dt)); L["up"] = tu
    to = L["off"]; to = (damp(to[0], ox, 18, dt), damp(to[1], oy, 18, dt), damp(to[2], oz, 18, dt)); L["off"] = to
    if abs(tu[0]) + abs(tu[1]) + abs(to[0]) + abs(to[1]) + abs(to[2]) < 1e-3 and not L.get("aktiv"): return
    L["aktiv"] = abs(tu[0]) + abs(tu[1]) + abs(to[0]) + abs(to[1]) + abs(to[2]) > 1e-3
    tilt = unreal.MathLibrary.make_rot_from_zx(_v(tu[0], tu[1], 1.0), _v(1, 0, 0))
    rot = unreal.MathLibrary.compose_rotators(PK["rel_rot"], tilt)
    b = PK["rel_loc"]
    m.set_relative_location_and_rotation(_v(b.x + to[0], b.y + to[1], b.z + to[2]), rot, False, True)


# ---------- je Frame ----------
def tick(S, dt):
    if not PK or S.get("menue"): return
    inventar(S)
    for e in S.pop("ereignisse", []):
        if e["typ"] in ("duese", "wandsprung"): PK["glut"] = 1.0
    if K.gedrueckt("F"): PK["blitz"] = 1.0                       # Scan: Scanner-Auge blitzt
    mech_licht(S, dt)
    wellen_zeichnen(S, dt)
    if PK["inv_offen"] or S.get("ui_sperre"):
        neigen(S, dt); PK["yaw_alt"] = None; return
    cm = S["cm"]; boden = cm.is_moving_on_ground(); v = S["pawn"].get_velocity()
    PK["t"] += dt; PK["schub_cd"] -= dt; PK["wl_cd"] -= dt; PK["rollw"] -= dt; PK["mantle_t"] -= dt
    if PK["hocke"] > 0:
        PK["hocke"] -= dt; setattr(cm, "velocity", _v(0, 0, v.z))
        if PK["hocke"] <= 0: sonder_aus(S); K.clip_aus()
    # laufende Sonderbewegungen
    if PK["vault"]: vault_tick(S, dt)
    elif PK["wl"]: wandlauf_tick(S, dt)
    elif PK["roll"]: roll_tick(S, dt)
    elif PK["stolpern"]: stolpern_tick(S, dt)
    else:
        frei = S.get("sonder") is None
        # Luft / Landung
        if not boden and frei:
            PK["luft_t"] += dt
        if boden and not PK["war_boden"] and frei and PK["t"] > 1.5:     # nicht beim Absetzen nach dem Spawn
            landung(S, -PK["vz"] / 100.0)
        if boden:
            PK["air_jump"] = 1; PK["wl_sperre"] = False
            if PK["flip"] and not PK["flip"]["rest"]: PK["flip"]["rest"] = True
            PK["luft_t"] = 0.0
        if frei and S.get("sonder") is None:
            duesen = K.hat("duesen")
            # T: Salto (Mech) im Stand oder Lauf
            if K.gedrueckt("T") and boden and flip_ok(S) and not S["schleichen"] and S["ausdauer"] > 0.08 and not PK["flip"] and PK["hocke"] <= 0:
                flip_start(S, flip_wahl(S))
            # Y/Z: Düsen-Schub
            if (K.gedrueckt("Y") or K.gedrueckt("Z")) and duesen and PK["schub_cd"] <= 0 and not S.get("slide") and S["ausdauer"] > 0.1 and not PK["stampf"] and PK["hocke"] <= 0:
                schub_start(S, boden)
            if not boden:
                # X in der Luft: Stampfer
                if K.gedrueckt("X") and duesen and not PK["stampf"] and not PK["flip"] and PK["luft_t"] > 0.15 and S["ausdauer"] > 0.1:
                    stampf_start(S)
                # Umschalt + W an einer Wand: Wandlauf
                fwd = K.unten("W") or K.unten("Up"); run = K.unten("LeftShift") or K.unten("RightShift")
                h = math.hypot(v.x, v.y)
                if (duesen and fwd and run and not PK["flip"] and not PK["stampf"] and PK["luft_t"] > 0.08 and v.z > -500
                        and PK["wl_cd"] <= 0 and not PK["wl_sperre"] and S["ausdauer"] > 0.15 and h > 320):
                    wl = wandlauf_finden(S, v.x / h, v.y / h)
                    if wl: wandlauf_start(S, wl, h)
                # vorwärts gegen eine Wand: Kante greifen ohne Seil
                if (not PK["wl"] and fwd and PK["luft_t"] > 0.16 and v.z < 320 and not PK["flip"] and not PK["stampf"] and PK["mantle_t"] <= 0):
                    PK["mantle_t"] = 0.05
                    gm = K.modul("grappler")
                    if gm and gm.mantle(S, True): PK["luft_t"] = 0.0
        if PK["stampf"] and not boden: stampf_tick(S, dt)
        if PK["flip"]: flip_tick(S, dt, boden)
        if PK["schub"]: schub_tick(S, dt)
    PK["war_boden"] = boden or S.get("sonder") is not None
    if not boden: PK["vz"] = v.z
    balancieren(S, dt, boden)
    neigen(S, dt)
    PK["yaw_alt"] = S["pawn"].get_actor_rotation().yaw
