# Ausrüstung zum Sammeln (09.12.2026): Scan-Brille, Grappler, Sprungdüsen, Sprungfedern.
# Modelle: Scripts/ausruestung/<teil>/bau_<teil>.py (Blender) -> passform.py (je Figur angepasst, Skeletal Mesh auf dem Rig
#   der Figur) -> Scripts/ausruestung/ue_aus_import.py -> /Game/Ausruestung/<Name>/SK_Aus_<Teil>_<Name>.
# Im Level (Ordner Spiel_Laufzeit, Scripts/ausruestung/ue_aus_level.py):
#   - 4 SkeletalMeshActors "Aus_Trage_<teil>" (Tag SpielAusruestung + Aus_<teil>): werden an die Spielfigur gehängt und laufen per
#     Leader-Pose mit deren Skelett mit; Mesh wechselt mit der Figur (1-5).
#   - Fundstücke "Aus_Fund_<teil>" (Tag SpielFund + Fund_<teil>): schweben und drehen sich; Berühren = gefunden + angelegt.
# Stand: Saved/ausruestung.json {"gefunden": {teil: bool}}; angelegt/abgelegt bleibt kern.INV (Taste I, parkour.inventar).
# Mech: Brille/Grappler/Düsen sind fest verbaut (immer verfügbar, keine Anbauteile); Sprungfedern muss auch der Mech finden.
# Tests ohne Startmenü (K.TEST["ohne_menue"]) oder K.TEST["alles_frei"]: alles gilt als gefunden.
import unreal, math, time, json, os
K = None
A = {}
TEILE = ("brille", "grappler", "duesen", "federn")
TITEL = {"brille": "SCAN-BRILLE", "grappler": "GRAPPLER", "duesen": "SPRUNGDÜSEN", "federn": "SPRUNGFEDERN"}
HINWEIS = {"brille": "N = SCAN-SICHT", "grappler": "G ZIELEN · R FEUERN", "duesen": "LEERTASTE ×2 · Y SCHUB",
           "federn": "HÖHER SPRINGEN · WEICHER LANDEN"}
MECH_VERBAUT = ("brille", "grappler", "duesen")
FEDER_SPRUNG = 1.42          # Absprung ×1,42 (3,9 -> 5,5 m/s, ~1,1 m hoch statt 0,56 m)
FEDER_LANDUNG = 12.5         # Stolpern erst ab 12,5 m/s Aufprall (~5,8 m), ohne 7,2 / mit Düsen 9,6
FUND_RADIUS, FUND_HOEHE = 150.0, 220.0


def _datei(): return os.path.join(K.PROJ, "Saved", "ausruestung.json")


def vorrat(V):
    for n in getattr(K, "NAMEN", ()):
        for t in TEILE:
            p = "/Game/Ausruestung/%s/SK_Aus_%s_%s" % (n, t.capitalize(), n)
            try: V[("aus", n, t)] = unreal.load_asset(p) if unreal.EditorAssetLibrary.does_asset_exist(p) else None
            except Exception: V[("aus", n, t)] = unreal.load_asset(p)


def laden():
    try: return json.load(open(_datei(), encoding="utf-8")).get("gefunden", {})
    except Exception: return {}


def speichern():
    try: json.dump({"gefunden": A["gefunden"]}, open(_datei(), "w", encoding="utf-8"), ensure_ascii=False)
    except Exception as e: K.log("Ausrüstung speichern", e)


def start(S):
    A.clear()
    A.update(gefunden=laden(), trage={}, fund={}, licht={}, figur=None, t=0.0, mids={}, glut=0.0, jump0=K.P["jump"] * 100)
    welt = S["welt"]
    for a in unreal.GameplayStatics.get_all_actors_with_tag(welt, "SpielAusruestung"):
        t = next((x for x in TEILE if a.actor_has_tag("Aus_" + x)), None)
        if t: A["trage"][t] = dict(a=a, c=a.get_component_by_class(unreal.SkeletalMeshComponent), an=None, mesh=None)
    for a in unreal.GameplayStatics.get_all_actors_with_tag(welt, "SpielFund"):
        t = next((x for x in TEILE if a.actor_has_tag("Fund_" + x)), None)
        if t:
            # Fund-Meshes sind 100-fach zu groß importiert (FBX global_scale 100 + Meter->cm im Import, 09.12.): zur Laufzeit ausgleichen;
            # nach korrektem Neuimport (Ausdehnung < 10 m) bleibt die Skala unverändert
            try:
                sm = a.get_component_by_class(unreal.StaticMeshComponent).static_mesh
                ex = sm.get_bounds().box_extent if sm else None
                if ex and max(ex.x, ex.y, ex.z) > 500.0 and a.get_actor_scale3d().x > 0.5: a.set_actor_scale3d(unreal.Vector(0.01, 0.01, 0.01))
            except Exception as e: K.log("Fund-Skala", e)
            A["fund"].setdefault(t, []).append(dict(a=a, p0=a.get_actor_location(), r0=a.get_actor_rotation().yaw, weg=False))
        t = next((x for x in TEILE if a.actor_has_tag("FundLicht_" + x)), None)
        if t: A["licht"].setdefault(t, []).append(a)
    for t, f in A["fund"].items():
        for x in f:
            if frei(t): x["weg"] = True; x["a"].set_actor_hidden_in_game(True)
        if frei(t):
            for l in A["licht"].get(t, []): l.set_actor_hidden_in_game(True)
    K.log("Ausrüstung: Trage", sorted(A["trage"]), "Funde", {t: len(f) for t, f in A["fund"].items()}, "gefunden", A["gefunden"])


def sitzung_ende():
    for t, d in A.get("trage", {}).items():
        try:
            d["a"].set_actor_hidden_in_game(True)
            d["a"].detach_from_actor(unreal.DetachmentRule.KEEP_WORLD, unreal.DetachmentRule.KEEP_WORLD, unreal.DetachmentRule.KEEP_WORLD)
        except Exception: pass
    A.clear()


def frei(teil):
    """gefunden (oder Test ohne Menü / alles frei)"""
    if K.TEST.get("alles_frei") or K.TEST.get("ohne_menue"): return True
    if not A or not A.get("fund", {}).get(teil): return True     # (noch) kein Fundstück im Level -> nicht sperren
    return bool(A.get("gefunden", {}).get(teil))


def verfuegbar(S, teil):
    if teil in (S.get("gesperrt") or ()): return False             # Story (prolog.py) sperrt Ausrüstung, bis man sie bekommt
    if S.get("figur") == "Mech" and teil in MECH_VERBAUT: return True
    return frei(teil)


def zustand(S, teil):
    """für parkour.inventar(): 'AN' / 'AB' / 'NICHT GEFUNDEN'"""
    if not verfuegbar(S, teil): return "NICHT GEFUNDEN"
    return "AN" if K.INV.get(teil, True) else "AB"


def traegt(S, teil):
    """für kern.hat(): verfügbar und im Inventar angelegt"""
    return verfuegbar(S, teil) and bool(K.INV.get(teil, True))


def landung_grenze(S):
    """Aufprall (m/s), ab dem man stolpert"""
    if traegt(S, "federn"): return FEDER_LANDUNG
    return 9.6 if traegt(S, "duesen") else 7.2


# ---------------------------------------------------------------- Anbauteile an der Figur
def leiter_setzen(S):
    """Anbauteile an dieselbe Pose-Quelle wie den Körper hängen: Roller-Fahrer (S["pose_quelle"]), sonst Mos Mixer (S["anim_pose"]),
    sonst das Mesh selbst. Unreal löst Leader-Ketten beim Setzen auf: über das Mesh gesetzt blieben die Teile auf dem Roller an der
    eingefrorenen MechPose (Steh-Pose) hängen (16.12.). roller.py ruft das beim Auf-/Absteigen im selben Bild auf."""
    if not A or not S.get("mesh"): return
    q = S.get("pose_quelle") or S.get("anim_pose")
    if q is None or not unreal.SystemLibrary.is_valid(q): q = S["mesh"]
    for d in A["trage"].values():
        c = d["c"]
        if c and d["an"] and c.leader_pose_component != q: c.set_leader_pose_component(q, True)


def _anbau(S):
    fig = S.get("figur"); mesh = S.get("mesh")
    for t, d in A["trage"].items():
        sk = K.V.get(("aus", fig, t))
        zeigen = bool(sk) and traegt(S, t) and not (fig == "Mech" and t in MECH_VERBAUT)
        c = d["c"]
        if not c: continue
        if zeigen and d["mesh"] != sk:
            c.set_skeletal_mesh_asset(sk); d["mesh"] = sk; A["mids"].pop(t, None)
        if zeigen and d["an"] != mesh.get_path_name():
            d["a"].attach_to_component(mesh, "", unreal.AttachmentRule.SNAP_TO_TARGET, unreal.AttachmentRule.SNAP_TO_TARGET,
                                       unreal.AttachmentRule.SNAP_TO_TARGET, False)
            setattr(c, "component_use_fixed_skel_bounds", True)
            d["an"] = mesh.get_path_name(); d["vs"] = None
        if zeigen and t == "brille" and d.get("vs") != fig:            # 16.12.: Mos neuer Scan trägt den Kopf anders als das Spielskelett
            sp = K.modul("splats"); d["vs"] = fig
            if sp and hasattr(sp, "kopfversatz"): d["a"].set_actor_relative_location(sp.kopfversatz(fig), False, True)
        if d.get("zeigen") != zeigen:      # sichtbar <-> unsichtbar umschalten (is_hidden gibt es in Python nicht)
            d["a"].set_actor_hidden_in_game(not zeigen)
        d["zeigen"] = zeigen
    leiter_setzen(S)


def _mid(t, slot):
    """dynamische Materialinstanz für einen Slot (Leuchten)"""
    key = (t, slot)
    if key in A["mids"]: return A["mids"][key]
    d = A["trage"].get(t); A["mids"][key] = None
    if not d or not d["c"]: return None
    c = d["c"]
    try:
        i = c.get_material_index(slot)
        if i < 0: return None
        mid = c.create_dynamic_material_instance(i, c.get_material(i))
        A["mids"][key] = mid
    except Exception as e:
        K.log("MID", t, slot, e)
    return A["mids"].get(key)


def _leuchten(S, dt):
    pk = getattr(K.modul("parkour"), "PK", {}) if K.modul("parkour") else {}
    glut = float(pk.get("glut", 0.0) or 0.0)
    A["glut"] = max(glut, A["glut"] - dt * 3.0)
    if A["trage"].get("duesen", {}).get("zeigen"):
        m = _mid("duesen", "Aus_Duesenglut")
        if m: m.set_scalar_parameter_value("Leuchtkraft", 0.3 + 40.0 * A["glut"])
    if A["trage"].get("grappler", {}).get("zeigen"):
        m = _mid("grappler", "Aus_Leucht")
        g = K.modul("grappler"); aim = bool(getattr(g, "G", {}).get("zielen")) if g else False
        if m: m.set_scalar_parameter_value("Leuchtkraft", 14.0 if aim else 5.0)


def _federn(S):
    cm = S.get("cm")
    if not cm: return
    soll = A["jump0"] * (FEDER_SPRUNG if traegt(S, "federn") else 1.0)
    S["landung_bonus"] = FEDER_LANDUNG - 7.2 if traegt(S, "federn") else 0.0     # parkour.landung: Schwelle + Bonus (m/s)
    if abs(getattr(cm, "jump_z_velocity") - soll) > 1.0: setattr(cm, "jump_z_velocity", soll)


# ---------------------------------------------------------------- Fundstücke
def _funde(S, dt):
    A["t"] += dt
    p = S["pawn"].get_actor_location()
    for t, liste in A["fund"].items():
        for i, f in enumerate(liste):
            if f["weg"]: continue
            a = f["a"]; p0 = f["p0"]
            z = p0.z + 8.0 * math.sin(A["t"] * 1.7 + i)
            a.set_actor_location_and_rotation(unreal.Vector(p0.x, p0.y, z),
                                              unreal.Rotator(roll=0, pitch=0, yaw=f["r0"] + A["t"] * 40.0), False, True)
            if math.hypot(p.x - p0.x, p.y - p0.y) < FUND_RADIUS and abs(p.z - p0.z) < FUND_HOEHE:
                finden(S, t)


def finden(S, t):
    neu = not A["gefunden"].get(t)
    A["gefunden"][t] = True; K.INV[t] = True; speichern()
    try: json.dump(K.INV, open(os.path.join(K.PROJ, "Saved", "inventar.json"), "w", encoding="utf-8"))
    except Exception: pass
    for f in A["fund"].get(t, []):
        f["weg"] = True; f["a"].set_actor_hidden_in_game(True)
    for l in A["licht"].get(t, []): l.set_actor_hidden_in_game(True)
    if neu:
        K.toast("%s GEFUNDEN · ANGELEGT · %s" % (TITEL[t], HINWEIS[t]), 3.2)
        snd = K.modul("sound")
        try:
            if snd and hasattr(snd, "ui"): snd.ui("fund")
        except Exception: pass
        K.log("Ausrüstung gefunden", t)


def tick(S, dt):
    """Fehler hier dürfen die anderen Module (gemeinsames try in kern.tick) nicht mitreißen"""
    try:
        _tick(S, dt)
    except Exception as e:
        n = A.get("fehler", 0) + 1 if A else 1
        if A: A["fehler"] = n
        if n <= 3 or n % 600 == 0:
            import traceback
            K.log("Ausrüstung-Fehler", n, e)
            try: open(os.path.join(K.PROJ, "Saved", "spiel_fehler.txt"), "a", encoding="utf-8").write(time.strftime("%H:%M:%S ausruestung ") + traceback.format_exc() + chr(10))
            except Exception: pass


def _tick(S, dt):
    if not A or not S.get("mesh"): return
    dt = S.get("_dt", dt)           # echte Zeit (dt ist mit der Grappler-Zeitlupe skaliert)
    _funde(S, dt)
    _anbau(S)
    _leuchten(S, dt)
    _federn(S)
    # die alte Einzel-Brille (scan.py, Actor SpielBrille) nicht zusätzlich zeigen, wenn die neue getragen wird
    if A["trage"].get("brille", {}).get("zeigen"):
        sc = K.modul("scan")
        m = getattr(sc, "SC", {}).get("brillenmodell") if sc else None
        if m and A.get("scan_brille") is not m: m.set_actor_hidden_in_game(True); A["scan_brille"] = m


# Test: K.modul("ausruestung").zuruecksetzen() -> alles wieder unentdeckt
def zuruecksetzen():
    A["gefunden"] = {}; speichern()
    for liste in A.get("fund", {}).values():
        for f in liste: f["weg"] = False; f["a"].set_actor_hidden_in_game(False)
    for liste in A.get("licht", {}).values():
        for l in liste: l.set_actor_hidden_in_game(False)
