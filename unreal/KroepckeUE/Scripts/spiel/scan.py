# Scan (F) und Scan-Brille (N): Punktwolke (LiDAR-Actor "SpielPunkte", Material M_PunkteScan über MPC_Scan).
# F: Welle 42 m/s bis 150 m, 10 s im Gedächtnis, Karte wird aufgedeckt, Geländer leuchten.
# N: Brille aufsetzen -> Punktwolke als leuchtendes Overlay über dem realistischen Bild, Bild leicht abgedunkelt.
import unreal, math, random, time
K = None
SC = {}
HALTEN = 10.0


# 14.12. Enthüllen (Luca): beim Aufsetzen der Brille läuft eine Front R(t) vom Betrachter durch alles Sichtbare: dahinter dunkel mit
# spärlichen Punkten, an der Front ein Scan-Ring, dahinter ein Band feiner weißer Punktwolke, dann das hyperrealistische Bild.
# Shader M_PP_Enthuellen (GS_Test/Scripts/effekte_bau.py), Werte in MPC_Effekte V0/V1/V5, Punktstufe V2 wie holo.PUNKTE.
# Prolog-Haken: enthuellen(S) (Kiosk-Übergabe).
EFFEKTE = "/Game/Spiel/Effekte/v7"
ENTH = dict(vor=0.25, abdunkeln=0.18, dauer=2.1, r0=1.2, rmax=160.0, band0=2.5, band_k=0.22, ring0=0.35, ring_k=0.01,
            dunkel=1.0, dichte_vor=0.10, punkt_hell=1.0, ring_hell=1.6, bild_ab=0.45, aus=0.35,
            zelle=2.4, radius=0.62, dichte=1.0)


# 14.12. nachts (Luca): die Brille ist angeknackst und verschleißt. Sie erzeugt die Illusion der idealen Welt; je kaputter, desto öfter
# reißt sie: Glitches im Brillenbild, Drohnen (gibt es nur mit Brille) flackern als dunkle bläuliche Punktwolke durch, die Code-Ansicht
# blitzt kurz auf. S["brille_verschleiss"] 0..1 (in Saved/inventar.json als INV["brille_verschleiss"]), steigt mit der Tragezeit;
# Story: verschleiss_plus(S, k); Test: K.TEST["verschleiss"] = Wert.
VERSCHLEISS = dict(start=0.12, minuten_bis_voll=150.0, speichern_s=30.0)
GLITCH = dict(abstand=(35.0, 4.0), dauer=(0.07, 0.6), staerke=(0.25, 1.0), block=(0.15, 0.45))       # bei Verschleiß 0 .. 1
DROHNEN = dict(abstand=(28.0, 3.0), dauer=(0.12, 1.4), halten=0.85, ausfall=(0.55, 0.12), hell=2.5)
HOLO_FL = dict(abstand=(15.0, 60.0), dauer=(0.2, 1.5))


def _mix(ab, w): return ab[0] + (ab[1] - ab[0]) * w


def verschleiss(S):
    v = K.TEST.get("verschleiss")
    return float(v) if v is not None else float(S.get("brille_verschleiss", VERSCHLEISS["start"]))


def verschleiss_plus(S, k):
    """Story-Haken: die Brille nimmt Schaden (k z. B. 0.1)"""
    S["brille_verschleiss"] = min(1.0, max(0.0, S.get("brille_verschleiss", VERSCHLEISS["start"]) + k)); _verschleiss_speichern(S)


def _verschleiss_speichern(S):
    import json, os
    K.INV["brille_verschleiss"] = round(S.get("brille_verschleiss", 0.0), 4)
    try: json.dump(K.INV, open(os.path.join(K.PROJ, "Saved", "inventar.json"), "w", encoding="utf-8"))
    except Exception as e: K.log("Verschleiß speichern", e)


def getragen(S):
    """Brille auf der Nase (angelegt + N an)"""
    return bool(SC) and SC.get("brille_ziel", 0.0) > 0.5 and K.hat("brille")


def drohnen_sichtbar():
    return bool(SC.get("dr_sicht"))


def holo_flackern(S, dauer):
    """Code-Ansicht kurz aufblitzen lassen (prolog: S["holo_flacker"] / S["holo_flacker_ende"] lesen)"""
    hm = K.modul("holo")
    if hm and hasattr(hm, "flackern"): hm.flackern(S, dauer)


def vorrat(V):
    eal = unreal.EditorAssetLibrary
    V["mpc_scan"] = unreal.load_asset("/Game/Spiel/Punkte/MPC_Scan")
    for k, p in (("mpc_effekte", EFFEKTE + "/MPC_Effekte"), ("m_pp_enth", EFFEKTE + "/M_PP_Enthuellen")):
        try: V[k] = unreal.load_asset(p)
        except Exception: V[k] = None


def mpc_s(name, wert):
    unreal.MaterialLibrary.set_scalar_parameter_value(K.S["welt"], K.V["mpc_scan"], name, float(wert))


def mpc_v(name, v):
    unreal.MaterialLibrary.set_vector_parameter_value(K.S["welt"], K.V["mpc_scan"], name, unreal.LinearColor(v.x, v.y, v.z, 0))


def start(S):
    SC.clear(); SC.update(t_scan=999.0, ort=None, brille=0.0, brille_ziel=0.0, letzt=-10.0, boot=0.0, blitz=0.0)
    welt = S["welt"]
    pa = unreal.GameplayStatics.get_all_actors_with_tag(welt, "SpielPunkte")
    SC["punkte"] = pa[0] if pa else None
    br = unreal.GameplayStatics.get_all_actors_with_tag(welt, "SpielBrille")
    SC["brillenmodell"] = br[0] if br else None
    pp = unreal.GameplayStatics.get_all_actors_of_class(welt, unreal.PostProcessVolume)
    SC["ppv"] = pp[0] if pp else None
    if SC["ppv"]:
        SC["ev0"] = SC["ppv"].settings.auto_exposure_bias
    SC["ppv_u"] = next((v for v in pp if v.unbound), SC["ppv"])
    SC["enth_t"] = None; SC["enth_gew"] = None
    SC.update(gl=0.0, gl_bis=0.0, gl_n=8.0, gl_st=0.0, gl_seed=0.0, dr_sicht=False, dr_bis=0.0, dr_n=6.0, hf_n=random.uniform(*HOLO_FL["abstand"]), uhr=0.0, sp_t=0.0)
    try: S["brille_verschleiss"] = float(K.INV.get("brille_verschleiss", VERSCHLEISS["start"]))
    except Exception: S["brille_verschleiss"] = VERSCHLEISS["start"]
    mpc_s("ScanZeit", 999.0); mpc_s("Brille", 0.0); mpc_s("Nah", 0.0); mpc_s("Halten", HALTEN)
    sichtbar(False)
    if SC["brillenmodell"]:
        SC["brillenmodell"].set_actor_hidden_in_game(True)
        SC["brillenmodell"].set_actor_enable_collision(False)   # sonst prallt der Kameraarm an der Brille ab und landet im Gesicht


# 17.12.: Das LiDAR-Plugin wählt seine Punkte in jedem Bild neu aus. Gemessen mit Brille: 6 Mio. Budget (DefaultEngine.ini) 17,6 ms je Bild,
# 1 Mio. 15,2 ms, ohne Wolke 14,2 ms. Solange die Wolke zu sehen ist, gilt höchstens PUNKT_BUDGET; None = unverändert.
PUNKT_BUDGET = 1000000


def sichtbar(an):
    if SC.get("punkte") and SC.get("vis") != an:
        if an and PUNKT_BUDGET:
            alt = unreal.SystemLibrary.get_console_variable_int_value("r.LidarPointBudget")
            if alt > PUNKT_BUDGET: unreal.SystemLibrary.execute_console_command(K.S["welt"], "r.LidarPointBudget %d" % PUNKT_BUDGET)
        SC["punkte"].set_actor_hidden_in_game(not an); SC["vis"] = an


BRILLE_VORN, BRILLE_HOCH = 10.0, 9.0      # Augenpunkt relativ zum Kopf-Bone (cm), am Bild abgeglichen


def kopf_bone(S):
    for b in ("spine_006", "spine.006", "head", "Head", "DEF-spine_006"):
        try:
            if S["mesh"].does_socket_exist(b): return b
        except Exception: pass
    return None


def brille_aufsetzen(S, an):
    m = SC.get("brillenmodell")
    if not m: return
    b = kopf_bone(S)
    if an and b:
        m.detach_from_actor(unreal.DetachmentRule.KEEP_WORLD, unreal.DetachmentRule.KEEP_WORLD, unreal.DetachmentRule.KEEP_WORLD)
        k = S["mesh"].get_socket_location(b); yaw = S["pawn"].get_actor_rotation().yaw
        f = unreal.Rotator(roll=0, pitch=0, yaw=yaw).get_forward_vector()
        pos = unreal.Vector(k.x + f.x * BRILLE_VORN, k.y + f.y * BRILLE_VORN, k.z + BRILLE_HOCH)
        m.set_actor_location_and_rotation(pos, unreal.Rotator(roll=0, pitch=0, yaw=yaw - 90.0), False, True)
        m.set_actor_scale3d(unreal.Vector(0.01, 0.01, 0.01))
        m.attach_to_component(S["mesh"], b, unreal.AttachmentRule.KEEP_WORLD, unreal.AttachmentRule.KEEP_WORLD,
                              unreal.AttachmentRule.KEEP_WORLD, False)
    m.set_actor_hidden_in_game(not an)


def tick(S, dt):
    jetzt = time.time()
    p = S["pawn"].get_actor_location()
    mpc_v("Spieler", p)
    # F: Scan
    if K.gedrueckt("F") and not K.hat("brille"):                    # Scannen geht nur mit der Scan-Brille (Story: erst vom Kiosk)
        if not S.get("gesperrt"): K.toast("KEIN SCANNER · SCAN-BRILLE FEHLT", 1.6)
    elif K.gedrueckt("F") and SC["t_scan"] > 1.5:
        o = unreal.Vector(p.x, p.y, p.z + 155 - 92)
        SC.update(t_scan=0.0, ort=o, blitz=1.0)
        mpc_v("ScanOrt", o)
        K.toast("SCAN · 10 S IM GEDÄCHTNIS", 2.5)
        for m in K.MODULE:
            if hasattr(m, "scan_aufdecken"):
                try: m.scan_aufdecken(o)
                except Exception as e: K.log("Karte-Scan", e)
        S["scan_bis"] = jetzt + HALTEN
        S["scan_ort"] = o
    SC["t_scan"] += dt
    mpc_s("ScanZeit", SC["t_scan"])
    # N: Brille (09.12., Mos Inventar: nur wenn die Scan-Brille angelegt ist; Ablegen im Inventar setzt sie ab)
    if K.gedrueckt("N") and not K.hat("brille"):
        if not S.get("gesperrt"): K.toast("SCAN-BRILLE NICHT ANGELEGT · I = AUSRÜSTUNG", 1.6)     # Story-Sperre: stumm
    elif SC["brille_ziel"] > 0.5 and not K.hat("brille"):
        SC["brille_ziel"] = 0.0; SC["boot"] = 0.0; brille_aufsetzen(S, False)
    elif K.gedrueckt("N"):
        SC["brille_ziel"] = 0.0 if SC["brille_ziel"] > 0.5 else 1.0
        SC["boot"] = 0.0
        brille_aufsetzen(S, SC["brille_ziel"] > 0.5)
        K.toast("SCAN-BRILLE AUF" if SC["brille_ziel"] > 0.5 else "SCAN-BRILLE AB", 1.4)
        if SC["brille_ziel"] > 0.5: SC["enth_t"] = 0.0                  # 14.12.: Welt baut sich als Punktwolke auf
        else: SC["enth_t"] = None
    ziel = SC["brille_ziel"]
    try: brille_risse(S, dt)
    except Exception as e: K.log("Brillen-Risse", e); SC["gl"] = 0.0
    try: enth_tick(S, dt)
    except Exception as e: K.log("Enthüllen", e); SC["enth_t"] = None; enth_gewicht(S, 0.0)
    # 0,5 s Aufsetzen, dann 0,55 s einblenden mit digitalem Flackern beim Hochfahren; aus in 0,45 s
    # (14.12.: läuft das Enthüllen, kommt das Leucht-Overlay erst, wenn die Front fast durch ist)
    SC["boot"] += dt
    boot_ab = 0.5 if SC.get("enth_t") is None else ENTH["vor"] + ENTH["abdunkeln"] + ENTH["dauer"] * 0.8
    if ziel > 0.5:
        if SC["boot"] > boot_ab:
            SC["brille"] = min(1.0, SC["brille"] + dt / 0.55)
        flacker = 1.0 if SC["boot"] > boot_ab + 0.7 else (0.35 + 0.65 * (math.sin(SC["boot"] * 61) > -0.2))
    else:
        SC["brille"] = max(0.0, SC["brille"] - dt / 0.45); flacker = 1.0
    mpc_s("Brille", SC["brille"] * flacker)
    S["brille"] = SC["brille"]
    # Bild unter der Brille etwas dunkler (wie 0,3 im Browser)
    if SC.get("ppv"):
        wm = K.modul("welten")                                  # echte Welt (welten.SMOG belichtung): dunkler, sonst überschriebe der Scan sie
        ev = SC.get("ev0", 0.0) + ((wm.WE.get("belichtung", 0.0) or 0.0) if wm else 0.0) - 0.55 * SC["brille"]
        SC["ev_n"] = SC.get("ev_n", 0) + 1                      # 15.12.: ganze Settings-Struktur nur bei Änderung kopieren (und 1x je 60 Bilder zur Sicherheit)
        if abs(ev - SC.get("ev_alt", 1e9)) > 1e-3 or SC["ev_n"] % 60 == 0:
            st = SC["ppv"].settings; st.override_auto_exposure_bias = True; st.auto_exposure_bias = ev; SC["ppv"].settings = st; SC["ev_alt"] = ev
    # Punktwolke nur zeigen, wenn etwas zu sehen ist (spart GPU)
    hm5 = K.modul("holo")                                       # 16.12.: im Holo-Modus deckt der Scan dessen eigene 3D-Punkte auf (holo.scan4)
    sichtbar((SC["brille"] > 0.001 or SC["t_scan"] < HALTEN + 0.5) and not (hm5 and hm5.HO.get("pkt_an")))
    # Scan-Blitz auf dem HUD
    if SC.get("blitz", 0) > 0.99:                       # Browser: hud.scanFlash()
        SC["blitz"] = 0.0
        hm = next((m for m in K.MODULE if m.__name__.endswith(".hud")), None)
        if hm: hm.blitz()


# ---------- Enthüllen (14.12.) ----------
def enth_gewicht(S, w):
    v = SC.get("ppv_u"); m = K.V.get("m_pp_enth")
    if not v or not m or SC.get("enth_gew") == w: return
    st = v.settings; wb = st.weighted_blendables; arr = [b for b in list(wb.array) if not (b.object and b.object.get_name() == "M_PP_Enthuellen")]
    if w > 0:
        b = unreal.WeightedBlendable(); b.weight = w; b.object = m; arr.append(b)
        K.tiefe3(S["welt"])     # Splat-Figuren schreiben nur Custom Depth
    wb.array = arr; st.weighted_blendables = wb; v.settings = st; SC["enth_gew"] = w


def _mpc_e(S, n, v):
    unreal.MaterialLibrary.set_vector_parameter_value(S["welt"], K.V["mpc_effekte"], n, unreal.LinearColor(*v))


def enth_tick(S, dt):
    t = SC.get("enth_t")
    if t is None or not K.V.get("mpc_effekte") or not K.V.get("m_pp_enth"):
        if K.V.get("mpc_effekte") and K.V.get("m_pp_enth") and SC.get("gl", 0.0) > 0.0:     # nur Brillen-Glitch
            enth_gewicht(S, 1.0); _mpc_e(S, "V0", (0.0, 1.0, 0.0, 0.0))
        elif SC.get("enth_gew"): enth_gewicht(S, 0.0)
        return
    E = ENTH; t = SC["enth_fest"] if SC.get("enth_fest") is not None else t + dt; SC["enth_t"] = t     # enth_fest: Test-Standbild
    if SC.get("enth_fest") is not None: SC["boot"] = t
    t1 = t - E["vor"]
    if t1 < 0: return
    an = min(1.0, t1 / max(E["abdunkeln"], 1e-3))
    s = max(0.0, (t1 - E["abdunkeln"]) / E["dauer"])
    if s > 1.0: an = max(0.0, 1.0 - (s - 1.0) * E["dauer"] / E["aus"])
    if an <= 0.0 and s > 1.0:
        SC["enth_t"] = None; enth_gewicht(S, 0.0); return
    R = 0.0 if s <= 0.0 else E["r0"] * (E["rmax"] / E["r0"]) ** min(s, 1.25) * min(1.0, s * 12.0)   # exponentiell: gleichmäßig durch nah und fern
    enth_gewicht(S, 1.0)
    _mpc_e(S, "V0", (R, E["band0"] + E["band_k"] * R, an, t % 1000.0))
    himmel = min(1.0, max(0.0, (s - 0.72) / 0.28)); himmel = himmel * himmel * (3 - 2 * himmel)
    _mpc_e(S, "V1", (E["ring0"] + E["ring_k"] * R, himmel, E["dunkel"], E["dichte_vor"]))
    hm = K.modul("holo")
    kanten = hm.PUNKTE["kanten"] if hm and hasattr(hm, "PUNKTE") else 0.1
    _mpc_e(S, "V2", (E["zelle"], E["radius"], E["dichte"], kanten))
    _mpc_e(S, "V5", (E["punkt_hell"], E["ring_hell"], E["bild_ab"], 0.0))


def enthuellen(S, aufsetzen=True):
    """Prolog-Haken (Kiosk-Übergabe): Welt baut sich als Punktwolke auf; mit aufsetzen=True auch die Brille auf (wie Taste N),
    sofern sie angelegt werden darf (K.hat("brille")); sonst nur der Effekt."""
    if not SC: return
    if aufsetzen and K.hat("brille") and SC.get("brille_ziel", 0) < 0.5:
        SC["brille_ziel"] = 1.0; SC["boot"] = 0.0; brille_aufsetzen(S, True)
    SC["enth_t"] = 0.0


# ---------- verschlissene Brille (14.12. nachts) ----------
def bild_riss(S, dauer, staerke):
    """Brillenbild kurz reißen lassen, auch wenn N aus ist (werbung.py: die Botschaft hinter einem Screen bricht durch)"""
    if SC: SC.update(br_bis=SC.get("uhr", 0.0) + float(dauer), br_st=float(staerke), gl_seed=random.random() * 100)


def brille_risse(S, dt):
    jetzt = SC["uhr"] = SC.get("uhr", 0.0) + dt
    auf = getragen(S) and not S.get("menue")
    w = verschleiss(S)
    if auf and K.TEST.get("verschleiss") is None:                     # Tragezeit nutzt die Brille ab
        S["brille_verschleiss"] = min(1.0, S.get("brille_verschleiss", 0.0) + dt / (60.0 * VERSCHLEISS["minuten_bis_voll"]))
        SC["sp_t"] += dt
        if SC["sp_t"] > VERSCHLEISS["speichern_s"]: SC["sp_t"] = 0.0; _verschleiss_speichern(S)
    S["brille_glitch"] = 0.0
    br = SC.get("br_st", 0.0) * (0.55 + 0.45 * random.random()) if jetzt < SC.get("br_bis", 0.0) and not S.get("menue") else 0.0
    if br > 0.0 and not auf and K.V.get("mpc_effekte"):                                              # NOON ohne N: nur dieser eine Riss
        SC["gl"] = SC["gl_alt"] = S["brille_glitch"] = br; SC["dr_sicht"] = False
        _mpc_e(S, "V7", (br, jetzt % 1000.0, SC["gl_seed"], _mix(GLITCH["block"], w))); return
    if not auf:
        if SC.get("gl_alt", 0.0) > 0 and K.V.get("mpc_effekte"): _mpc_e(S, "V7", (0.0, 0.0, 0.0, 0.0))
        SC["gl"] = SC["gl_alt"] = 0.0; SC["dr_sicht"] = False; return
    sp = K.modul("splats"); holo_an = bool(sp and sp.SP.get("ho", 0.0) > 0.0)
    # (b) Glitches im Brillenbild
    if jetzt > SC["gl_n"] and not holo_an and SC.get("enth_t") is None:
        SC["gl_bis"] = jetzt + random.uniform(0.6, 1.3) * _mix(GLITCH["dauer"], w)
        SC["gl_st"] = random.uniform(0.6, 1.0) * _mix(GLITCH["staerke"], w); SC["gl_seed"] = random.random() * 100
        SC["gl_n"] = jetzt + random.uniform(0.4, 1.6) * _mix(GLITCH["abstand"], w)
        if random.random() < 0.3 + 0.7 * w: SC["dr_bis"] = max(SC["dr_bis"], SC["gl_bis"] + 0.1)     # Drohnen reißen mit durch
    g = SC["gl_st"] * (0.55 + 0.45 * random.random()) if jetzt < SC["gl_bis"] else 0.0
    g = max(g, br)
    SC["gl"] = g; S["brille_glitch"] = g
    if (g > 0 or SC.get("gl_alt", 0.0) > 0) and K.V.get("mpc_effekte"):
        _mpc_e(S, "V7", (g, jetzt % 1000.0, SC["gl_seed"], _mix(GLITCH["block"], w)))
    SC["gl_alt"] = g
    # (a) Drohnen flackern durch die Illusion
    if jetzt > SC["dr_n"]:
        SC["dr_bis"] = max(SC["dr_bis"], jetzt + random.uniform(0.5, 1.5) * _mix(DROHNEN["dauer"], w))
        SC["dr_n"] = jetzt + random.uniform(0.4, 1.6) * _mix(DROHNEN["abstand"], w)
    an = jetzt < SC["dr_bis"] or w > 0.92
    SC["dr_sicht"] = bool(an and random.random() < DROHNEN["halten"])                                 # stottert
    if K.V.get("mpc_effekte"):
        _mpc_e(S, "V6", (DROHNEN["hell"], 2.2, 0.65, _mix(DROHNEN["ausfall"], w) * (1.0 if an else 0.0)))
    # Code-Ansicht blitzt auf (prolog liest S["holo_flacker"])
    if not holo_an and jetzt > SC["hf_n"]:
        SC["hf_n"] = jetzt + random.uniform(*HOLO_FL["abstand"]) * (1.0 - 0.6 * w)
        if SC.get("enth_t") is None: holo_flackern(S, random.uniform(HOLO_FL["dauer"][0], 0.6 + 0.9 * w))
