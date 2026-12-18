# Grappler (wie grappler.js, GR-Tabelle): zielen (G/RMT), feuern (R/LMT), Seil mit einseitiger Längenbedingung,
# einholen (Shift), nachlassen (C), schwingen (WASD), lösen (Leertaste), Kante hochziehen. Einheiten intern cm.
# Mos Stand 09.12.2026 (Commit a71a1048, pipeline/grappler/BEWEGUNG.md):
#   Kette: am Seil weiterzielen und umhängen (Fehlschuss löst das haltende Seil nicht: KEIN ZIEL · SEIL BLEIBT), ab dem 2. Haken
#     ohne Bodenkontakt etwas Schwung dazu. Fokus: Zielen in der Luft = Zeitlupe (0,28), Akku 2,6 s, lädt am Boden.
#   Auto-Zug in der Luft (Seil zu lang -> Winde holt von selbst ein), Winde nimmt loses Seil mit, Zug-Assistenz trägt die Schwerkraft,
#     Bremsen vor Fassaden (Ankunft ~3 m/s), Wand-Absprung (Leertaste, Füße an der Wand).
#   Abseilen: R ohne Zielen am Dachrand (Hinweis R · ABSEILEN), rückwärts über die Kante, unten löst sich das Seil.
#   Hochziehen ohne Seil (mantle, aus parkour.py): Kanten-Ablauf mit Hermite-Phase A und Bézier-Phase B wie startLedge/stepLedge.
#   Ausrüstung: Grappler abgelegt (Inventar I) -> Zielen/Schießen aus.
#   Drohnen (drohnen.py, 10.12.): Haken greift Drohnen im Fadenkreuz (fliegt ihnen nach); am Boden Umschalt 0,85 s = herunterreißen,
#     in der Luft zieht die Winde unter die Drohne, Leertaste direkt darunter = abstoßen (sie stürzt ab); festgehalten (Fang):
#     nur Drohnen sind Ziel, ein Treffer holt die haltende Drohne sofort herunter.
# Nicht übertragen: Verlet-Seil (hier gerade Debug-Linie).
import unreal, math, time
K = None
GS = {}
GR = dict(reichweite=7000, hakenv=7000, griff=205, com=100, minL=45, reel=900, reel_acc=1600, payout=250, drag_q=0.0032 / 100,
          drag_l=0.03, pump=360, luft=90, kante_max=450, block_dt=0.1)
FOKUS = dict(tempo=0.28, dauer=2.6)
GRUND = {"weit": "ZU WEIT", "boden": "BODEN", "halt": "KEIN HALT", "verdeckt": "VERDECKT", "kein": "KEIN ZIEL"}
UP = unreal.Vector(0, 0, 1)


def start(S):
    GS.clear()
    GS.update(phase=None, anker=None, anker_n=UP, L=0, reel_v=0, block=0, tblock=0, kante=None, landung=False, kette=0, auto=False,
              autoL=0.0, vom_dach=False, edge_tried=False, LE=None, ab_t=0.0, ab_hinweis=False, gr_hinweis=0.0, luft_t=0.0,
              fokus=dict(k=1.0, akku=1.0, leer=False, an=False, gesetzt=1.0), assist_t=0.0, assist=None, ausblenden=None,
              ziel_drohne=None, hook_drohne=None, drohne=None, zug_t=0.0, dr_luft=False)
    zeit(S, 1.0)


def sitzung_ende():
    GS.clear()


def _vec(x, y, z): return unreal.Vector(x, y, z)
def clamp(x, a, b): return a if x < a else (b if x > b else x)
def smooth(x): x = clamp(x, 0.0, 1.0); return x * x * (3 - 2 * x)
def hnorm(v):
    l = math.hypot(v.x, v.y); return _vec(v.x / l, v.y / l, 0) if l > 1e-6 else None
def nrm(v):
    l = v.length(); return v * (1.0 / l) if l > 1e-9 else v


def zeit(S, k):
    """globale Zeitdehnung (Fokus); Python-Physik rechnet mit dt * k (kern.tick), Kamera in Echtzeit"""
    try: unreal.GameplayStatics.set_global_time_dilation(S["welt"], k)
    except Exception as e: K.log("Zeitdehnung", e)
    S["zeit_k"] = k
    if GS.get("fokus"): GS["fokus"]["gesetzt"] = k


def hand(S):
    m = S["mesh"]
    for b in ("hand_R", "hand.R", "hand_r", "DEF-hand.R"):
        try:
            if m.does_socket_exist(b): return m.get_socket_location(b)
        except Exception: pass
    p = S["pawn"].get_actor_location(); return _vec(p.x, p.y, p.z + 105)


def schulter(S):
    p = S["pawn"].get_actor_location(); return _vec(p.x, p.y, p.z + 50)


SEIL_FARBE = unreal.LinearColor(0.13, 0.13, 0.137, 1)      # Grauton von Aus_Gurt (ue_aus_import.py), heller, weil die Debug-Linie kein Licht bekommt (0,04 wirkt schwarz)


def seil_frei(a, b, nb=None):
    """freie Sichtlinie für das Seil von a nach b (letzte 35 cm am Ziel ausgenommen)"""
    d = b - a
    if nb is not None: d = d + nb * 12
    l = d.length()
    if l < 50: return True
    return K.strahl(a, d * (1.0 / l), l - 35) is None


# ---------- Kanten ----------
def find_edge(p, n, von=None, max_up=250):
    """Dachkante zum Treffpunkt p (Normale n zum Schützen) -> dict(point, normal waagrecht nach außen, roofY, lip) oder None"""
    if abs(n.z) < 0.55:                                              # Fassade: Kante oberhalb suchen
        nh = hnorm(n)
        if nh is None: return None
        dh = 25
        while dh <= max_up + 1:
            o = _vec(p.x + nh.x * 45, p.y + nh.y * 45, p.z + dh)
            if K.strahl(o, nh * -1, 95): dh += 25; continue          # Wand geht noch weiter hoch
            o = _vec(p.x - nh.x * 30, p.y - nh.y * 30, p.z + dh + 90)
            r = K.boden_bei(o.x, o.y, o.z, dh + 140)
            if not r or r[1].z < 0.6 or r[0] < p.z - 10: return None
            roof = r[0]
            r2 = K.boden_bei(p.x - nh.x * 90, p.y - nh.y * 90, roof + 80, 140)   # Dach geht nach innen weiter (kein Gesims)
            if not r2 or abs(r2[0] - roof) > 60: return None
            return dict(point=_vec(p.x - nh.x * 3, p.y - nh.y * 3, roof), normal=nh, roofY=roof, lip=max(roof, p.z + dh))
        return None
    if n.z > 0.65 and von is not None:                               # Dachfläche: Kante zum Schützen hin
        t = hnorm(_vec(von.x - p.x, von.y - p.y, 0))
        if t is None: return None
        s = 20
        while s <= 301:
            r = K.boden_bei(p.x + t.x * s, p.y + t.y * s, p.z + 60, 180)
            if r and abs(r[0] - p.z) < 80: s += 20; continue
            o = _vec(p.x + t.x * (s + 35), p.y + t.y * (s + 35), p.z - 40)
            f = K.strahl(o, t * -1, 120)
            pt = _vec(f[1].x, f[1].y, p.z) if f else _vec(p.x + t.x * (s - 10), p.y + t.y * (s - 10), p.z)
            nn = hnorm(f[2]) if f and hnorm(f[2]) else t
            return dict(point=_vec(pt.x - nn.x * 3, pt.y - nn.y * 3, pt.z), normal=nn, roofY=p.z, lip=None)
    return None


def find_drop(S):
    """Dachrand vor den Füßen: Boden hört innerhalb 1,5 m auf, dahinter mindestens 3 m tief, 3 m frei zum Hängen"""
    f = K.fuss(); a = math.radians(S["pawn"].get_actor_rotation().yaw); d = _vec(math.cos(a), math.sin(a), 0)
    yK = f.z; sE = -1.0; sd = 25.0
    while sd <= 151:
        g = K.boden_bei(f.x + d.x * sd, f.y + d.y * sd, yK + 50, 140)
        if g and abs(g[0] - yK) < 20: yK = g[0]; sd += 12.5; continue
        if g: return None                                           # Stufe/Absatz, kein freier Rand
        sE = sd; break
    if sE < 0: return None
    tief = K.boden_bei(f.x + d.x * (sE + 50), f.y + d.y * (sE + 50), yK + 30, 8000)
    if tief and yK - tief[0] < 300: return None                      # zu niedrig zum Abseilen
    o = _vec(f.x + d.x * (sE + 60), f.y + d.y * (sE + 60), yK - 45)
    w = K.strahl(o, d * -1, 140)
    point = _vec(f.x + d.x * (sE - 6), f.y + d.y * (sE - 6), yK); normal = d
    if w and abs(w[2].z) < 0.5 and hnorm(w[2]):
        point = _vec(w[1].x, w[1].y, yK); normal = hnorm(w[2])
    if K.boden_bei(point.x + normal.x * 42, point.y + normal.y * 42, yK - 10, 300): return None
    return dict(point=point, normal=normal, roofY=yK, lip=None)


# ---------- Zielen ----------
def _ziel_eval(S, o, f, sch):
    far = GR["reichweite"] + (o - sch).length() + 200
    best = K.strahl(o, f, far)
    edge = find_edge(best[1], best[2], sch) if best else None
    if not edge:                                                     # knapp über die Kante gezielt: leicht unter dem Fadenkreuz
        h = math.hypot(f.x, f.y); pit = math.atan2(f.z, h)
        for grad in (0.5, 1.0, 1.7, 2.6):
            if h < 1e-6: break
            np_ = pit - math.radians(grad)
            d2 = _vec(f.x / h * math.cos(np_), f.y / h * math.cos(np_), math.sin(np_))
            h2 = K.strahl(o, d2, best[0] * 0.92 if best else far)
            if not h2: continue
            e2 = find_edge(h2[1], h2[2], sch)
            if e2 and h2[1].z > K.fuss().z + 150: edge = e2; best = h2; break
    if not best: return ("kein", None, None, None)
    p, n, act = best[1], best[2], best[3]; kante = None
    if edge and (edge["point"] - p).length() <= 260 and seil_frei(sch, edge["point"], nrm(edge["normal"] + UP)):
        kante = edge; p = edge["point"]; n = edge["normal"]
    if (sch - p).length() > GR["reichweite"]: return ("weit", p, n, None)
    if not kante and n.z > 0.75 and p.z < K.fuss().z + 120: return ("boden", p, n, None)
    name = (act.get_actor_label() if act and hasattr(act, "get_actor_label") else str(act)).lower() if act else ""
    if any(w in name for w in ("baum", "tree", "bambus", "foliage", "veg")): return ("halt", p, n, None)
    if not kante and not seil_frei(sch, p, n): return ("verdeckt", p, n, None)
    return ("ok", p, n, kante)


def ziel(S, boden):
    cm = unreal.GameplayStatics.get_player_camera_manager(S["welt"], 0)
    o = cm.get_camera_location(); f = cm.get_camera_rotation().get_forward_vector(); sch = schulter(S)
    r = _ziel_eval(S, o, f, sch)
    dz = _drohne_ziel(o, f, sch, r)
    if dz: return dz
    if S.get("sonder") == "fang": return ("kein", None, None, None)      # festgehalten: nur die Drohne ist ein Ziel
    if r[0] == "ok" or boden: return r
    # in der Luft (Ketten-Schwung): Umkreis 2,5 / 5 / 8° absuchen, zuerst oberhalb -> Ziel rastet ein (alle 0,1 s neu)
    if time.time() < GS["assist_t"]: return GS["assist"] or r
    GS["assist_t"] = time.time() + 0.1; GS["assist"] = None
    right = nrm(f.cross(UP))
    if right.length() < 0.5: return r
    up2 = nrm(right.cross(f))
    if up2.z < 0: up2 = up2 * -1
    for deg in (2.5, 5.0, 8.0):
        rr = math.tan(math.radians(deg))
        for k in range(8):
            a = math.pi / 2 + (-1 if k % 2 else 1) * math.ceil(k / 2) * math.pi / 4
            d = nrm(f + right * (math.cos(a) * rr) + up2 * (math.sin(a) * rr))
            q = _ziel_eval(S, o, d, sch)
            if q[0] == "ok": GS["assist"] = q; return q
    return r


def hud_ziel(S, art, p, kante):
    """Grappler-Fadenkreuz wie Hud.grapple() im Browser (Ring, Raute am Ziel, Entfernung/Grund)"""
    hm = K.modul("hud")
    if hm is None: return
    if not S.get("zielen"):
        hm.grapple(False); return
    x = y = None; has = False
    if p is not None:
        try:
            r = S["pc"].project_world_location_to_screen(p, False)
            v = next((q for q in (r if isinstance(r, tuple) else (r,)) if hasattr(q, "x")), None)
            vp = unreal.WidgetLayoutLibrary.get_viewport_size(S["welt"])
            if v is not None and vp.x > 0:
                x, y, has = v.x / vp.x * 100.0, v.y / vp.y * 100.0, True
        except Exception:
            pass
    if art == "ok":
        d = (p - S["pawn"].get_actor_location()).length() / 100
        hm.grapple(True, True, bool(kante), has, x, y, d)
    else:
        hm.grapple(True, False, False, has, x, y, 0.0, GRUND.get(art, "KEIN ZIEL"))


# ---------- Fokus (Zeitlupe beim Zielen in der Luft) ----------
def fokus(S, real, zielen, boden):
    F = GS["fokus"]; ph = GS["phase"]
    if boden: GS["luft_t"] = 0.0
    else: GS["luft_t"] += real
    imflug = not boden and ph not in ("kante", "abseil") and (ph in ("seil", "flug") or GS["landung"] or GS["luft_t"] > 0.4)
    if imflug and zielen and ph is None and not GS["landung"]:
        f = K.fuss(); g = K.boden_bei(f.x, f.y, f.z + 10, 5000)
        imflug = not g or f.z - g[0] > 140                             # nicht beim kleinen Hüpfer
    if F["leer"] and (boden or F["akku"] > 0.3): F["leer"] = False
    F["an"] = bool(zielen and imflug and not F["leer"] and not S.get("ui_sperre"))
    if F["an"]:
        F["akku"] = max(0.0, F["akku"] - real / FOKUS["dauer"])
        if F["akku"] <= 0: F["leer"] = True
    else:
        F["akku"] = min(1.0, F["akku"] + real * (0.7 if boden else 0.06))
    F["k"] += ((FOKUS["tempo"] if F["an"] else 1.0) - F["k"]) * (1 - math.exp(-(14 if F["an"] else 6) * real))
    if F["k"] > 0.995: F["k"] = 1.0
    if abs(F["k"] - F["gesetzt"]) > 0.004 or (F["k"] == 1.0 and F["gesetzt"] != 1.0): zeit(S, F["k"])
    if F["an"] or F["akku"] < 0.999 and zielen and not boden:
        S["prompt"] = "FOKUS %d %%" % round(F["akku"] * 100) + (" · ZEITLUPE" if F["an"] else (" · LEER" if F["leer"] else ""))


# ---------- je Frame ----------
def _drohne_ziel(o, f, sch, r):
    """Drohne im Fadenkreuz (vor jeder Wand dahinter): der Haken greift sie (Mos updateAim)"""
    GS["ziel_drohne"] = None
    dm = K.modul("drohnen")
    if not dm or not hasattr(dm, "strahl"): return None
    far = GR["reichweite"] + (o - sch).length() + 200
    dh = dm.strahl(o, f, far)
    if not dh: return None
    d, dist, p = dh
    if r[1] is not None and (r[1] - o).length() < dist: return None
    n = f * -1.0
    if (p - sch).length() > GR["reichweite"]: return ("weit", p, n, None)
    if not seil_frei(sch, p, n): return ("verdeckt", p, n, None)
    GS["ziel_drohne"] = d
    return ("ok", p, n, None)


def tick(S, dt):
    if not GS or S.get("karte_offen"): return
    real = S.get("_dt", dt)
    ph = GS["phase"]; cm = S["cm"]; boden = cm.is_moving_on_ground()
    will = K.unten("G") or K.unten("RightMouseButton")
    feuer = K.gedrueckt("R") or K.gedrueckt("LeftMouseButton")
    if (will or feuer) and not K.hat("grappler"):                      # Grappler abgelegt -> Zielen/Schießen aus
        if time.time() > GS["gr_hinweis"]:
            GS["gr_hinweis"] = time.time() + 4; K.toast("GRAPPLER NICHT ANGELEGT · I = AUSRÜSTUNG", 1.6)
        will = feuer = False
    if boden and ph is None: GS["kette"] = 0
    zielen = bool(will and ph in (None, "seil") and S.get("sonder") in (None, "seil", "fang") and not S.get("ui_sperre"))
    S["zielen"] = zielen
    fokus(S, real, zielen, boden)
    if zielen:
        art, p, n, kante = ziel(S, boden); GS["ziel"] = (art, p, n, kante)
        hud_ziel(S, art, p, kante)
        if ph is None: K.clip_spielen("GrappleAim", True, 1.0)
        if feuer:
            if art == "ok": feuern(S, p, n, kante)
            elif ph == "seil": K.toast("KEIN ZIEL · SEIL BLEIBT", 0.8)
            feuer = False
        if GS["phase"] == "seil": seil(S, dt, True, False)
        elif GS["phase"] == "flug": flug(S, dt)
        ausblenden(S)
        return
    hud_ziel(S, None, None, False)
    if ph is None:
        if S.get("clip") == "GrappleAim": K.clip_aus()
        # R ohne Zielen am Dachrand: Haken an die Kante setzen und abseilen (Hinweis alle 0,2 s prüfen)
        GS["ab_t"] -= real
        if GS["ab_t"] <= 0:
            GS["ab_t"] = 0.2
            v = S["pawn"].get_velocity()
            GS["ab_hinweis"] = bool(K.hat("grappler") and boden and S.get("sonder") is None and math.hypot(v.x, v.y) < 220 and find_drop(S))
        if GS["ab_hinweis"] and not S.get("prompt"): S["prompt"] = "R · ABSEILEN"
        if feuer and boden and S.get("sonder") is None: abseil_start(S)
        if GS["landung"]: landung(S)
        ausblenden(S)
        return
    if ph == "flug": flug(S, dt)
    elif ph == "seil": seil(S, dt, False, feuer)
    elif ph == "kante": kante_phase(S, dt)
    elif ph == "abseil": abseil_phase(S, dt)
    ausblenden(S)


def ausblenden(S):
    if GS.get("ausblenden") and time.time() > GS["ausblenden"]:
        GS["ausblenden"] = None
        if (S.get("clip") or "").startswith("Grapple") and GS["phase"] is None and S.get("sonder") is None: K.clip_aus()


def feuern(S, p, n, kante):
    if GS["phase"] == "seil":                                           # umhängen: altes Seil los, Körper fliegt frei weiter
        S["seil"] = False; S["sonder"] = None; _drohne_los()
    GS["hook_drohne"] = GS.get("ziel_drohne")
    GS.update(phase="flug", anker=p, anker_n=n if n is not None else UP, kante=kante, t=0.0, dist=max(1.0, (p - hand(S)).length()))
    S["zielen"] = False
    K.clip_spielen("GrappleFire", False, 1.0)


def seil_zeichnen(S, ende):
    """Seil wie auf der Trommel des Grapplers: dunkelgraues Dyneema (Aus_Gurt)"""
    unreal.SystemLibrary.draw_debug_line(S["welt"], hand(S), ende, SEIL_FARBE, 0.0, 1.6)


def flug(S, dt):
    # Haken fliegt in Echtzeit, auch wenn die Welt in der Zeitlupe läuft
    GS["t"] += dt / max(0.2, S.get("zeit_k", 1.0))
    hd = GS.get("hook_drohne"); dm = K.modul("drohnen")
    if hd is not None:                                                  # Ziel bewegt sich: Haken fliegt der Drohne nach
        if dm and dm.frei(hd): GS["anker"] = dm.anker(hd); GS["anker_n"] = _vec(0, 0, -1)
        else: GS["hook_drohne"] = hd = None
    a = min(1.0, GS["t"] * GR["hakenv"] / GS["dist"])
    h = hand(S); an = GS["anker"]
    seil_zeichnen(S, _vec(h.x + (an.x - h.x) * a, h.y + (an.y - h.y) * a, h.z + (an.z - h.z) * a))
    if a >= 1.0:
        if hd is not None: drohne_getroffen(S, hd, dm)
        else: anhaken(S)


def drohne_getroffen(S, d, dm):
    GS["hook_drohne"] = None
    if dm.faenger() is not None:
        # festgehalten und getroffen: die Drohne stürzt sofort ab (kein Hochziehen nötig)
        GS.update(phase=None, anker=None, kante=None); S["zielen"] = False
        dm.absturz(dm.faenger() if dm.frei(dm.faenger()) else d, 0.0, 0.0, -250.0)
        K.clip_spielen("GrappleRelease", False, 1.0); GS["ausblenden"] = time.time() + 0.6
        return
    anhaken(S)
    boden = S["cm"].is_moving_on_ground()
    GS.update(drohne=d, zug_t=0.0, kante=None, edge_tried=True, dr_luft=False); dm.haken(d, True)
    if not boden:                                                       # in der Luft: bis unter die Drohne ziehen
        GS.update(auto=True, autoL=GR["minL"] + 20, reel_v=max(GS["reel_v"], 250.0), dr_luft=True)
    K.toast("DROHNE AM HAKEN · UMSCHALT: HERUNTERREISSEN" if boden else "DROHNE AM HAKEN", 1.8)


def _drohne_los():
    d = GS.get("drohne")
    if d is not None:
        dm = K.modul("drohnen")
        if dm: dm.haken(d, False)
    GS.update(drohne=None, zug_t=0.0, dr_luft=False)


def drohne_seil(S, dt, d, dm):
    """Seil an einer Drohne (Mos afterMove/Absprung): True = dieser Frame ist erledigt"""
    pawn, cm = S["pawn"], S["cm"]; boden = cm.is_moving_on_ground()
    p = pawn.get_actor_location(); an = GS["anker"]; dist = (an - p).length()
    if boden:
        GS["dr_luft"] = False; GS["auto"] = False
        if K.gedrueckt("SpaceBar") or (K.gedrueckt("R") and not S.get("zielen")): return False     # normal lösen
        GS["L"] = max(dist, GR["minL"])
        if K.unten("LeftShift") or K.unten("RightShift"):
            # Füße am Boden: mit der Winde herunterreißen (~0,85 s Zug), sie wird herangezogen
            GS["zug_t"] += dt; dm.last(d, 1.0)
            k = min(1.0, dt * 0.9); d["x"] += (p.x - d["x"]) * k; d["y"] += (p.y - d["y"]) * k
            K.clip_spielen("GrappleReel", True, 1.0)
            if GS["zug_t"] > 0.85:
                dx, dy = p.x - d["x"], p.y - d["y"]; l = math.hypot(dx, dy) or 1.0
                GS["drohne"] = None; loesen(S, still=True); K.clip_aus()
                dm.absturz(d, dx / l * 250.0, dy / l * 250.0, -300.0)
                K.toast("DROHNE HERUNTERGERISSEN", 1.4); K.ereignis("drohne_runter")
                return True
        else:
            GS["zug_t"] = max(0.0, GS["zug_t"] - dt * 2)
            K.clip_spielen("GrappleAim", True, 1.0)
            if dist > GR["reichweite"]: loesen(S); return True
        seil_zeichnen(S, an)
        S["modus"] = "DROHNE AM HAKEN"
        return True
    if not GS["dr_luft"]:                                               # abgesprungen an der Drohne: hochziehen
        GS.update(dr_luft=True, auto=True, autoL=GR["minL"] + 20, reel_v=max(GS["reel_v"], 250.0))
    if dist >= GS["L"] - 2: dm.last(d, 0.6)                             # hängt man dran, drückt das Gewicht sie tiefer
    if K.gedrueckt("SpaceBar") and dist < GR["minL"] + 160:
        # direkt unter der Drohne: von ihr abstoßen (hoch und in Blickrichtung), die Drohne stürzt ab
        y = math.radians(S["yaw"]); sx, sy = math.cos(y), math.sin(y); v = pawn.get_velocity()
        neu = _vec(v.x * 0.4 + sx * 340, v.y * 0.4 + sy * 340, max(v.z, 0.0) + 640)
        GS["drohne"] = None; loesen(S, still=True)
        cm.set_movement_mode(unreal.MovementMode.MOVE_FALLING, 0); setattr(cm, "velocity", neu)
        K.clip_spielen("GrappleFlip", False, 1.0)
        dm.absturz(d, -sx * 220.0, -sy * 220.0, -250.0)
        K.toast("VON DER DROHNE ABGESTOSSEN", 1.2)
        return True
    return False


def anhaken(S):
    pawn = S["pawn"]; p = pawn.get_actor_location(); an = GS["anker"]; v = pawn.get_velocity()
    boden = S["cm"].is_moving_on_ground()
    GS.update(phase="seil", L=max(GR["minL"], (an - p).length()), reel_v=0.0, block=0, tblock=0.0, auto=False, vom_dach=False, edge_tried=False)
    S["seil"] = True; S["sonder"] = "seil"
    GS["kette"] += 1
    if not boden:
        # Kette: ab dem zweiten Haken ohne Bodenkontakt etwas Schwung dazu (max. +2 m/s, leicht nach oben)
        if GS["kette"] >= 2:
            sp = v.length()
            if sp > 100: v = v * (1 + min(0.2, 200.0 / sp))
            v = _vec(v.x, v.y, v.z + 120)
            setattr(S["cm"], "velocity", v)
            F = GS["fokus"]; F["akku"] = min(1.0, F["akku"] + 0.35); F["leer"] = False
            K.toast("KETTE ×%d" % GS["kette"], 0.9)
        # Auto-Zug: Seil so lang, dass der Schwung in den Boden ginge -> Winde holt ein, bis die Füße ~0,8 m frei sind
        f = K.fuss(); n = GS["anker_n"]
        g1 = K.boden_bei(p.x, p.y, f.z + 50, 8000); g2 = K.boden_bei(an.x + n.x * 80, an.y + n.y * 80, an.z - 30, 8000)
        gys = [g[0] for g in (g1, g2) if g]
        if gys:
            GS["autoL"] = max(GR["minL"] + 120, an.z - max(gys) - 180)
            GS["auto"] = GS["L"] > GS["autoL"] + 50
        if GS["auto"]:
            dn = an - p; l = dn.length() or 1
            GS["reel_v"] = clamp((v.x * dn.x + v.y * dn.y + v.z * dn.z) / l, 60, GR["reel"])
    K.toast("HAKEN SITZT", 0.8)


def loesen(S, grund=None, still=False):
    _drohne_los()
    v = S["pawn"].get_velocity()
    hv = v.length() / 100
    GS.update(phase=None, anker=None, auto=False, vom_dach=False, LE=None, kante=None); S["seil"] = False; S["sonder"] = None
    if grund: K.toast(grund, 1.6)
    if not still:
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


def wand_absprung(S, v):
    """Leertaste am Seil mit den Füßen an der Fassade: kräftig schräg weg (true = gesprungen)"""
    an = GS["anker"]; n = GS["anker_n"]; p = S["pawn"].get_actor_location()
    d = hnorm(n * -1) if abs(n.z) <= 0.55 else None
    if d is None: d = hnorm(an - p)
    if d is None: return False
    f = K.fuss(); ok = 0; dist = 0.0; wn = _vec(0, 0, 0)
    for sg in (1, -1):
        o = _vec(f.x - d.y * 15 * sg, f.y + d.x * 15 * sg, f.z + 42)
        h = K.strahl(o, d, 130)
        if h and abs(h[2].z) < 0.5: ok += 1; dist += h[0]; wn = wn + h[2]
    if ok < 2 or dist / 2 >= 95: return False
    wn = hnorm(wn)
    if wn is None: return False
    vn = v.x * wn.x + v.y * wn.y
    if vn < 0: v = _vec(v.x - wn.x * vn, v.y - wn.y * vn, v.z)
    neu = _vec(v.x * 0.5 + wn.x * 620, v.y * 0.5 + wn.y * 620, max(v.z, 0) + 580)
    loesen(S, still=True)
    S["cm"].set_movement_mode(unreal.MovementMode.MOVE_FALLING, 0); setattr(S["cm"], "velocity", neu)
    K.clip_spielen("GrappleFlip", False, 1.0); K.ereignis("wandsprung")
    return True


def seil(S, dt, zielen, feuer):
    dr = GS.get("drohne")
    if dr is not None:                                                  # Haken sitzt an einer Drohne: der Anker wandert mit ihr
        dm = K.modul("drohnen")
        if not dm or not dm.frei(dr): GS["drohne"] = None; return loesen(S)
        GS["anker"] = dm.anker(dr); GS["anker_n"] = _vec(0, 0, -1)
        if drohne_seil(S, dt, dr, dm): return
    pawn, cm = S["pawn"], S["cm"]
    an = GS["anker"]; p = pawn.get_actor_location(); v = pawn.get_velocity()
    boden = cm.is_moving_on_ground()
    if K.gedrueckt("SpaceBar"):
        if not boden and wand_absprung(S, v): return
        return loesen(S)
    if feuer and not zielen: return loesen(S)                         # R ohne Zielen: Seil lösen
    # einholen (Umschalt oder Auto-Zug) / nachlassen (C)
    if GS["auto"] and (GS["L"] <= GS["autoL"] or K.unten("C")): GS["auto"] = False
    reel = K.unten("LeftShift") or GS["auto"]
    if reel:
        v_end = math.sqrt(2 * 1400 * max(0.0, GS["L"] - GR["minL"])) + 25        # Winde bremst vor dem Anschlag weich ab
        GS["reel_v"] = min(GR["reel"], v_end, GS["reel_v"] + GR["reel_acc"] * dt)
        GS["L"] = max(GR["minL"], GS["L"] - GS["reel_v"] * dt)
        if boden:
            cm.set_movement_mode(unreal.MovementMode.MOVE_FALLING, 0)
            v = _vec(v.x, v.y, max(v.z, 460.0)); boden = False
    else:
        GS["reel_v"] = max(0.0, GS["reel_v"] - 3000 * dt)
    if K.unten("C") and not reel: GS["L"] += GR["payout"] * dt
    d = p - an; dist = d.length(); n = d * (1.0 / max(1.0, dist))
    if reel and dist < GS["L"]: GS["L"] = max(GR["minL"], dist)       # laufende Winde nimmt loses Seil mit
    # Wand voraus: Beine und Winde fangen den Schwung ab (Ankunft ~3 m/s statt Aufprall)
    hs = math.hypot(v.x, v.y)
    if hs > 320 and not boden:
        dh = _vec(v.x / hs, v.y / hs, 0)
        wh = K.strahl(_vec(p.x, p.y, p.z - 25), dh, 360)
        if wh and abs(wh[2].z) < 0.5 and hnorm(wh[2]):
            wn = hnorm(wh[2]); wd = wh[0] - 34
            vn = -(v.x * wn.x + v.y * wn.y)
            if vn > 300:
                dec = min(4500.0, (vn * vn - 90000) / (2 * max(20.0, wd)))
                k = min(vn - 300, dec * dt); v = _vec(v.x + wn.x * k, v.y + wn.y * k, v.z)
    # schwingen / Luftsteuerung (am straffen Seil nur quer zum Seil)
    straff = dist >= GS["L"] - 2
    rot = unreal.Rotator(roll=0, pitch=0, yaw=S["yaw"]); f = rot.get_forward_vector(); r = rot.get_right_vector()
    ein = f * float(K.unten("W") - K.unten("S")) + r * float(K.unten("D") - K.unten("A"))
    if straff:
        en = ein.x * n.x + ein.y * n.y + ein.z * n.z; ein = ein - n * en
    v = v + ein * ((GR["pump"] if straff else GR["luft"]) * dt)
    # Luftwiderstand
    sp = v.length()
    if sp > 1:
        brems = (GR["drag_q"] * sp * sp + GR["drag_l"] * sp) * dt
        v = v * max(0.0, 1 - brems / sp)
    # einseitige Bedingung; beim Einholen gibt die Winde das Tempo zum Anker vor
    if dist > GS["L"] or (reel and dist > GS["L"] - 2):
        if dist > GS["L"]:
            pawn.set_actor_location(an + n * GS["L"], False, True)
        rad = v.x * n.x + v.y * n.y + v.z * n.z; tgt = -GS["reel_v"]
        if rad > tgt: v = v - n * (rad - tgt)
        if GS["reel_v"] > 50 and not boden:
            # Zug-Assistenz: seitliches Pendeln dämpfen und die Schwerkraft quer zum Seil tragen (Bogen statt Absacken)
            kq = 1 - math.exp(-(4.5 if GS["auto"] else 1.3) * dt); trag = 1.0 if GS["auto"] else 0.8
            vr2 = v.x * n.x + v.y * n.y + v.z * n.z; quer = v - n * vr2; v = v - quer * kq
            g = K.P["g"] * 100; gn = -g * n.z
            v = _vec(v.x + gn * n.x * trag * dt, v.y + gn * n.y * trag * dt, v.z + (g + gn * n.z) * trag * dt)
    if not boden:
        setattr(cm, "velocity", v)
    # abgeseilt und unten angekommen: Seil löst sich
    if GS["vom_dach"] and boden and GS["reel_v"] < 50:
        GS.update(phase=None, anker=None, vom_dach=False, kante=None, LE=None); S["seil"] = False; S["sonder"] = None
        K.clip_aus(); K.toast("UNTEN · SEIL GELÖST", 1.2)
        return
    # an der Fassade angekommen: Dachkante bis 4,5 m über dem Anker suchen (einmal je Anker)
    an_n = GS["anker_n"]; griff = _vec(p.x, p.y, p.z + 113)
    if not GS["kante"] and reel and not GS["edge_tried"] and abs(an_n.z) < 0.55 and (griff - an).length() < 160:
        GS["edge_tried"] = True
        GS["kante"] = find_edge(an, an_n, None, 450)
    # Seil blockiert? (nicht beim Abseilen: das Seil liegt dort auf der Kante)
    GS["tblock"] += dt
    if GS["tblock"] > GR["block_dt"] and not GS["vom_dach"]:
        GS["tblock"] = 0
        nb = nrm(GS["kante"]["normal"] + UP) if GS["kante"] else an_n
        if not seil_frei(hand(S), an, nb) and dist > 300:
            GS["block"] += 1
            if GS["block"] >= 2: return loesen(S, "SEIL BLOCKIERT")
        else: GS["block"] = 0
    seil_zeichnen(S, an)
    # Animation
    if reel: K.clip_spielen("GrappleReel", True, 1.0)
    else:
        rel = (v.x * r.x + v.y * r.y) / 900.0
        K.clip_spielen("GrappleHang", True, 0.0, pos=0.5 + max(-0.5, min(0.5, rel * 0.5)))
    S["modus"] = ("ABSEILEN" if GS["vom_dach"] else "SEIL") + " · %.0f M · %.0f KM/H" % (GS["L"] / 100, v.length() * 0.036)
    # Dachkante erreicht? (nur beim Einholen, früh genug übernehmen: die Kurve trägt das Tempo weiter)
    E = GS["kante"]
    if E and reel:
        fu = K.fuss(); hd = math.hypot(fu.x - E["point"].x, fu.y - E["point"].y)
        if ((griff - an).length() < 240 or (fu.z > E["roofY"] - 130 and hd < 260)) and fu.z < E["roofY"] + 60:
            kante_start(S, E, False, v)


# ---------- Hochziehen über eine Kante (mit Seil, ohne Seil, Abseilen rückwärts) ----------
def kante_start(S, E, frei, v0):
    """Ablauf wie startLedge: A) Hermite von der Ankunft bis Hände an der Kante, B) Bézier über die Kante auf den Stehplatz.
    Positionen = Fußpunkt, cm. False, wenn oben kein Platz ist."""
    n = E["normal"]; pt = E["point"]; roof = E["roofY"]
    st = _vec(pt.x - n.x * 70, pt.y - n.y * 70, roof)
    g = K.boden_bei(st.x, st.y, roof + 100, 250)
    if not g or abs(g[0] - roof) > 80: return False
    if K.strahl(_vec(st.x, st.y, g[0] + 25), UP, 170): return False        # Kopffreiheit
    p0 = K.fuss(); standY = g[0]
    top = max(roof, standY, E.get("lip") or -1e9)
    hang = _vec(pt.x + n.x * 36, pt.y + n.y * 36, pt.z - GR["griff"] + 5)
    v0 = _vec(v0.x, v0.y, v0.z)
    if v0.length() > 700: v0 = v0 * (700 / v0.length())
    hang = _vec(hang.x, hang.y, max(hang.z, min(pt.z - GR["griff"] + 50, p0.z + 25 + max(0.0, v0.z) * 0.12)))
    if frei: hang = _vec(hang.x, hang.y, max(hang.z, p0.z))                 # ohne Seil nie tiefer als die Füße
    D = (p0.x - hang.x) * n.x + (p0.y - hang.y) * n.y
    vin = -(v0.x * n.x + v0.y * n.y)
    if D < 8 and vin > 0: v0 = _vec(v0.x + n.x * vin, v0.y + n.y * vin, v0.z)
    tA = clamp((p0 - hang).length() / 450, 0.15, 1.2)
    if D >= 8 and vin > 10: tA = min(tA, max(0.12, 3 * D / vin))
    if frei: tA = max(tA, 0.36)
    tB = clamp(0.42 + 0.13 * (top + 15 - hang.z) / 100, 0.55, 0.85)
    if frei: tB = clamp(0.55 + 0.26 * (top + 15 - hang.z) / 100, 0.75, 1.2)   # aus eigener Kraft: ruhiger
    y0, y3 = hang.z, standY; Y1 = y0 + 320 * tB / (3 * 1.5)
    xf = lambda s: -36 + 106 * smooth((s - 0.35) / 0.65)
    def yb(s, Y2):
        q = 1 - s; return q * q * q * y0 + 3 * q * q * s * Y1 + 3 * q * s * s * Y2 + s * s * s * y3
    Y2 = top
    for _ in range(60):
        if all(not (-12 < xf(i / 24) < 32 and yb(i / 24, Y2) < top + 15) for i in range(25)): break
        Y2 += 10
    GS["LE"] = dict(point=pt, normal=n, roofY=roof, standY=standY, top=top, hang=hang, p0=p0, v0=v0, tA=tA, tB=tB, dur=tA + tB,
                    Y1=Y1, Y2=Y2, t=0.0, frei=frei, stuck=not frei, abseil=False)
    GS["phase"] = "kante"; GS["reel_v"] = 0.0
    S["sonder"] = "seil"
    if not frei: S["seil"] = True
    S["cm"].set_movement_mode(unreal.MovementMode.MOVE_FLYING, 0); setattr(S["cm"], "velocity", _vec(0, 0, 0))
    if not frei: K.toast("KANTE", 0.8)
    return True


def _herm(q, a, va, b, T):
    q2 = q * q; q3 = q2 * q
    return (2 * q3 - 3 * q2 + 1) * a + (q3 - 2 * q2 + q) * T * va + (-2 * q3 + 3 * q2) * b


def _ledge_clip(phase, s, frei):
    """Zuordnung wie carlos.js: A bis 55 % Zug-Pose, dann Kanten-Clip 0,5; B 0,5 -> 0,8 (frei: bis 0,8 hoch, dann 0,8 -> 1)"""
    if phase == "A":
        if s < 0.55 and not frei: K.clip_spielen("GrappleReel", True, 1.0)
        else: K.clip_spielen("GrappleLedge", False, 0.0, pos=0.5)
    else:
        if frei: pos = 0.5 + 0.3 * (s / 0.6) if s < 0.6 else 0.8 + 0.2 * smooth((s - 0.6) / 0.4)
        else: pos = 0.5 + 0.3 * s
        K.clip_spielen("GrappleLedge", False, 0.0, pos=pos)


def _drehe_zur_wand(S, n, rate, dt):
    r = S["pawn"].get_actor_rotation(); ziel = math.degrees(math.atan2(-n.y, -n.x))
    dy = (ziel - r.yaw + 180) % 360 - 180
    S["pawn"].set_actor_rotation(unreal.Rotator(roll=0, pitch=0, yaw=r.yaw + dy * (1 - math.exp(-rate * dt))), True)


def kante_phase(S, dt):
    L = GS["LE"]; L["t"] += dt; t = L["t"]; n = L["normal"]; hang = L["hang"]
    if L["stuck"]:                                                    # Seil straff, bis die Hände an der Kante sind
        if K.fuss().z + GR["griff"] >= L["point"].z - 10: L["stuck"] = False
        else: seil_zeichnen(S, GS["anker"] or L["point"])
    if t < L["tA"]:                                                   # A: Ankunftstempo -> Steigtempo (Hermite)
        s = t / L["tA"]; T = L["tA"]; p0 = L["p0"]; v0 = L["v0"]
        pos = _vec(_herm(s, p0.x, v0.x, hang.x, T), _herm(s, p0.y, v0.y, hang.y, T), _herm(s, p0.z, v0.z, hang.z, T) + (s * s * s - s * s) * T * 320)
        _ledge_clip("A", s, L["frei"])
    else:                                                             # B: über Kante/Attika auf den Stehplatz
        s0 = min(1.0, (t - L["tA"]) / L["tB"]); s = 0.5 * s0 + 0.5 * (1 - (1 - s0) ** 2); q = 1 - s
        e = (36 + (-36 + 106 * smooth((s - 0.35) / 0.65))) / 106
        z = q * q * q * hang.z + 3 * q * q * s * L["Y1"] + 3 * q * s * s * L["Y2"] + s * s * s * L["standY"]
        if L["frei"]:                                                 # aus eigener Kraft: gerade hoch bis 16 cm über die Kante, dann nach vorn
            k1 = 0.6; yTop = L["top"] + 16
            z = _herm(s0 / k1, hang.z, 320, yTop, k1 * L["tB"]) if s0 < k1 else yTop + (L["standY"] - yTop) * smooth((s0 - k1) / (1 - k1))
            e = smooth((s0 - 0.52) / 0.48)
        ix, iy = L["point"].x - n.x * 70, L["point"].y - n.y * 70
        pos = _vec(hang.x + (ix - hang.x) * e, hang.y + (iy - hang.y) * e, z)
        _ledge_clip("B", s0, L["frei"])
    K.fuss_setzen(pos)
    _drehe_zur_wand(S, n, 10, dt)
    S["modus"] = "HOCHZIEHEN"
    if t >= L["dur"]:
        K.fuss_setzen(_vec(pos.x, pos.y, L["standY"]))
        S["cm"].set_movement_mode(unreal.MovementMode.MOVE_WALKING, 0)
        setattr(S["cm"], "velocity", _vec(0, 0, 0))
        GS.update(phase=None, anker=None, LE=None, kante=None, auto=False, vom_dach=False); S["seil"] = False; S["sonder"] = None
        K.clip_aus()
        if not L["frei"]: K.toast("AUF DEM DACH", 1.4)


def mantle(S, luft):
    """Hochziehen ohne Seil: Wand direkt vor der Figur, Oberkante in Griffhöhe (Boden 0,85-2,65 m, Luft 0,5-2,3 m über den Füßen)"""
    if not GS or GS["phase"] is not None or S.get("sonder") is not None: return False
    f = K.fuss(); a = math.radians(S["pawn"].get_actor_rotation().yaw); d = _vec(math.cos(a), math.sin(a), 0)
    hit = None
    for hh in ((190, 130, 60) if luft else (120, 50, 190)):
        h = K.strahl(_vec(f.x, f.y, f.z + hh), d, 85 if luft else 95)
        if h and abs(h[2].z) < 0.4: hit = h; break
    if not hit or -(hit[2].x * d.x + hit[2].y * d.y) < 0.55: return False     # keine Wand oder zu schräg davor
    p = hit[1]
    E = find_edge(p, hit[2], None, max(30.0, f.z + (230 if luft else 265) - p.z))
    if not E: return False
    hgt = max(E["roofY"], E.get("lip") or -1e9) - f.z
    if (hgt < 50 or hgt > 230) if luft else (hgt < 85 or hgt > 265): return False
    v0 = S["pawn"].get_velocity() if luft else _vec(d.x * 120, d.y * 120, 360)   # vom Boden: Absprung nach oben zur Kante
    return kante_start(S, E, True, v0)


def abseil_start(S):
    E = find_drop(S)
    if not E: return False
    f = K.fuss(); n = E["normal"]; pt = E["point"]
    hang = _vec(pt.x + n.x * 36, pt.y + n.y * 36, pt.z - GR["griff"] + 5)
    GS["LE"] = dict(point=pt, normal=n, roofY=E["roofY"], standY=f.z, top=max(E["roofY"], f.z), hang=hang, stand=f, tA=0.4, tB=1.05,
                    dur=1.45, t=0.0, frei=True, stuck=False, abseil=True)
    GS.update(phase="abseil", anker=_vec(pt.x - n.x * 4, pt.y - n.y * 4, pt.z), anker_n=nrm(n + UP), vom_dach=True, auto=False,
              reel_v=0.0, block=0, tblock=0.0, edge_tried=True, kante=E)
    S["seil"] = True; S["sonder"] = "seil"
    S["cm"].set_movement_mode(unreal.MovementMode.MOVE_FLYING, 0); setattr(S["cm"], "velocity", _vec(0, 0, 0))
    K.toast("ABSEILEN · C NACHLASSEN · UMSCHALT HOCH · LEERTASTE ABSTOSSEN", 2.6)
    return True


def abseil_phase(S, dt):
    """1) der Kanten-Weg rückwärts (Stehplatz -> über die Kante -> Hände an der Kante), 2) 55 cm ins Seil, dann Seil-Physik"""
    L = GS["LE"]; L["t"] += dt; t = L["t"]; hang = L["hang"]; n = L["normal"]
    if t < L["tB"]:
        s0 = 1 - t / L["tB"]; k1 = 0.6; yTop = L["top"] + 16
        z = _herm(s0 / k1, hang.z, 320, yTop, k1 * L["tB"]) if s0 < k1 else yTop + (L["standY"] - yTop) * smooth((s0 - k1) / (1 - k1))
        e = smooth((s0 - 0.52) / 0.48); st = L["stand"]
        pos = _vec(hang.x + (st.x - hang.x) * e, hang.y + (st.y - hang.y) * e, z)
        _ledge_clip("B", s0, True)
    else:
        u2 = min(1.0, (t - L["tB"]) / L["tA"])
        pos = _vec(hang.x, hang.y, hang.z - 55 * smooth(u2))
        _ledge_clip("A", 1.0, True)
        seil_zeichnen(S, GS["anker"])
    K.fuss_setzen(pos)
    _drehe_zur_wand(S, n, 7, dt)
    S["modus"] = "ABSEILEN"
    if t >= L["dur"]:
        # Übergabe an die Seil-Physik: hängt straff am Haken, Füße an der Wand
        p = S["pawn"].get_actor_location()
        GS.update(phase="seil", L=max(GR["minL"], (GS["anker"] - p).length()), LE=None)
        S["cm"].set_movement_mode(unreal.MovementMode.MOVE_FALLING, 0); setattr(S["cm"], "velocity", _vec(0, 0, 0))
