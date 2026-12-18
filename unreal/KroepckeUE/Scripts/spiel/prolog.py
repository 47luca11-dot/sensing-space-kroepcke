# Prolog (09.12.2026): Werbeclip -> Kapsel -> Dach -> Lastenaufzug in den Smog -> Kiosk (gecracktes Gerät) -> Login ->
# virtuelle Welt (Ankunft, Lichtsäulen, Glitches, Carlos an der Uhr) -> "Die Tür" (Durchsage, Abmelden weg, Sturz) ->
# erzwungenes Abmelden (O halten) -> Aufwachen in der Kapsel, Nachbar-Lämpchen rot -> Schlusstafel -> freies Spiel.
# Texte/Namen: story.py (Namen sind Platzhalter). Welt-Zustände: welten.py. Kapsel-Assets: Scripts/prolog/ue_prolog_assets.py.
# Startet über den Knopf PROLOG im Startbildschirm (start.py setzt S["prolog_wunsch"]), immer von vorn; BEREIT/SPIELEN = freies Spiel. Saved/prolog_an.flag: nur Tests (eigene Prozessnummer).
# Überspringen: Rücktaste 1,5 s halten. Tests: K.modul("prolog").springe(S, "<phase>").
# Alles wird zur Laufzeit erzeugt (Kolonie, Kapsel, Lift, NPCs) und am Ende wieder entfernt - das Level bleibt unverändert.
import unreal, math, time, random, os, json
K = None
PR = {}
ST = None                         # story-Modul (Texte)
NA = None                         # nachher-Modul (17.12.): Ausstieg ohne Schnitt, freies Spiel nach dem Prolog
SZ = None                         # saetze-Modul (17.12.): jeder Satz aus story.py fällt im normalen Durchlauf

TASTE_E = "E"; TASTE_AB = "O"; TASTE_SKIP = "BackSpace"
# Orte in UE-cm (Ursprung = Kröpcke-Uhr auf Straßenniveau, +X Ost, -Y Nord). DACH wird beim Test bestimmt (dach_suchen()).
DACH = dict(x=-1100.0, y=4950.0, yaw=-90.0,        # Kröpcke-Center, Dach 22,2 m (dach_suchen 09.12.): Reihe entlang -Y, Laufsteg nach Osten
            lift=(-180.0, 4600.0),                 # Lastenaufzug vor der Ostkante, unten Straße z -14. 15.12.: 3 m weiter draußen, bei -480 fuhr er durch das
            lift_kante=-590.0)                     # P&C-Vordach (ragt hier bis x -350); Steg von der Dachkante (lift_kante) zur Plattform
LICHTUNG = (1000.0, 1000.0)                        # Ankunft in der virtuellen Welt: freier Platz zwischen Uhr und Café (10.12.;
                                                   # (2600, 1500) lag im Café-Pavillon, Figur kam nicht hinaus)
UHR = (0.0, 0.0)
FREMDER_ORT = (1000.0, -1150.0)                    # Dachkante 22 m südlich der Ankunft; Absturz auf die Straße von Lichtung/Uhr aus sichtbar
FREMDER_FALL = (1000.0, -980.0)                    # (10.12. per Strahlen gesucht; vorher Pavillondach 2900/2000: Sturz verdeckt, Tester 7/8)
KOL = dict(nx=6, nz=3, feld=(260.0, 160.0, 160.0), spieler=(2, 0),   # Felder entlang der Reihe, Ebenen; Spieler-Kapsel (Feld, Ebene)
           offen=((1, 0), (4, 1)),          # 14.12.: Nachbarn mit offener Luke (Kapsel-2-Inneres mit Toilette, Licht an)
           leitern=(0, 4))                  # 14.12.: Felder mit Leiter außen am Steg (Geländer-Durchstieg), dazu die Leiter an der Stirnseite
KAPSEL_PUNKTE = dict(   # Rückfall, falls Import/kapsel/kapsel.json fehlt (m, relativ zum Pivot der Innenkapsel, Kopf bei -X)
    auge=(-0.55, 0.0, 0.62), tv=(-0.1, 0.58, 0.72), tv_n=(0, -1, 0), fenster=(-1.08, 0.0, 0.66), fenster_n=(1, 0, 0),
    luke=(1.08, 0.0, 0.62), buchse=(-0.95, 0.25, 0.45))
ASSET = "/Game/Prolog"
ZEITLUPE = 0.3                                     # Spielzeit-Faktor, während Mo vom Dach fällt (Luca 10.12.)
RILEY_FIGUR = "Natalia"      # Körper von RILEY an der Uhr: Natalias Scan, gezeichnet von passanten_splat (statist); hier steht nur ein leerer Träger (16.12.)
RILEY_FIGUR_AN = True        # ohne Splat-Level bleibt automatisch der Carlos-Körper
HAENDLER_SPLAT = True        # Verkäufer im Kiosk ist ein Scan (Luca 16.12.: Jan, sonst Leif), gezeichnet von passanten_splat; wer, steht in Import/Splat/npc/kiosk_verkaeufer.txt
LIEGEN_ID = {"Luca1": "bv9", "Luca2": "bv10", "Mo": "bv11", "Carlos": "bv12"}   # Liege-Pose je Figur (Scripts/figuren/bl_liegen.py + ue_93_liegen_pose.py)
KOPF_KNOCHEN = "spine_005"                         # Kopf-Punkte (mit spine_006) am Hals zusammengeklappt: die Ich-Kamera sitzt im Kopf


# ---------------------------------------------------------------- Vorrat / Hilfen
def vorrat(V):
    def lade(p):      # im -game gibt es keine EditorAssetLibrary: direkt laden, fehlt das Asset -> None
        try: return unreal.load_asset(p)
        except Exception: return None
    for n in ("Kapsel_Innen", "Kapsel_Luke", "Kapsel_Aussen_A", "Kapsel_Aussen_B", "Kapsel_Aussen_C", "Kapsel_StatusLED",
              "Kapsel_Regal", "Kapsel_Steg", "Kapsel_Leiter", "Geraet", "Geraet_Kiste",
              "Kapsel_AussenZu_A", "Kapsel_AussenZu_B", "Kapsel_AussenZu_C", "Kapsel_StegTor"):   # 14.12.: Nachbarn mit Luke, Steg mit Durchstieg
        V["pr_" + n] = lade(ASSET + "/Kapsel/SM_" + n)          # Schlüssel pr_<Name> wie in mesh(name)
    for n in ("Schale", "Bett", "Kram"):                       # Kapsel 2 (10.12.): fotorealistisch, vermüllt; ersetzt Kapsel_Innen
        V["pr_Kapsel2_" + n] = lade(ASSET + "/Kapsel2/SM_Kapsel2_" + n)
    for n in ("Gestell", "Trommel", "Rolle", "Buegel"):         # 16.12.: Seilwinde des Lastenaufzugs (Scripts/prolog/winde)
        V["pr_Winde_" + n] = lade(ASSET + "/Winde/SM_WI_" + n)
    V["pr_m_seil"] = lade(ASSET + "/Kapselstadt/MI_KS_Stahl")
    try: V["pr_kapsel2_json"] = json.load(open(os.path.join(K.PROJ, "Import", "kapsel2", "kapsel2.json"), encoding="utf-8"))
    except Exception: V["pr_kapsel2_json"] = None
    for n in getattr(K, "NAMEN", ()):                          # 14.12.: AR-Brille für alle NPCs (angepasstes SK je Figur, Scripts/ausruestung)
        V[("pr_brille", n)] = lade("/Game/Ausruestung/%s/SK_Aus_Brille_%s" % (n, n))
    V["pr_wbp"] = None
    try: V["pr_wbp"] = unreal.load_class(None, ASSET + "/UI/WBP_Prolog.WBP_Prolog_C")
    except Exception: pass
    V["pr_m_tv"] = lade(ASSET + "/Material/M_Prolog_TV")
    V["pr_rt_tv"] = lade(ASSET + "/Material/RT_Prolog_TV")
    V["pr_m_leucht"] = lade("/Game/Figuren/Mech/M_Mech")
    V["pr_wuerfel"] = lade("/Engine/BasicShapes/Cube"); V["pr_zylinder"] = lade("/Engine/BasicShapes/Cylinder")
    try:
        j = json.load(open(os.path.join(K.PROJ, "Import", "kapsel", "kapsel.json"), encoding="utf-8"))
        V["pr_kapsel_json"] = j
    except Exception:
        V["pr_kapsel_json"] = None
    for n in LIEGEN_ID:                                           # eigener Körper in der Kapsel (Luca 10.12.): Clip + Maße aus Blender
        for k_, datei in (("liegen_info", "A_%s_Liegen.json"), ("liegen_pose", "A_%s_Liegen_pose.json")):
            V[(n, k_)] = None
            try:
                with open(os.path.join(K.PROJ, "Import", "Figuren", LIEGEN_ID[n], "clips_einzeln", datei % n), encoding="utf-8") as f_:
                    V[(n, k_)] = json.load(f_)
            except Exception: pass
    V["pr_stimmen"] = {}                                          # Sprachaufnahmen (10.12.): id -> Dauer, aus Import/stimmen/stimmen.json
    try:
        with open(os.path.join(K.PROJ, "Import", "stimmen", "stimmen.json"), encoding="utf-8") as f_:
            V["pr_stimmen"] = {d["id"]: d.get("dauer", 0.0) for d in json.load(f_)["zeilen"] if d.get("dauer")}
    except Exception as e:
        K.log("prolog: keine Stimmen", e)


def _f(fn, *a):
    try: return fn(*a)
    except Exception as e: K.log("prolog", getattr(fn, "__name__", fn), e)


def _sz(name, sonst, *a):
    """Satz-Regie aufrufen; fehlt sie oder wirft sie einen Fehler, gilt sonst (Verhalten wie vor dem 17.12.)"""
    if SZ is None: return sonst
    try: return getattr(SZ, name)(*a)
    except Exception as e:
        if name not in PR.setdefault("sz_fehler", set()): PR["sz_fehler"].add(name); K.log("prolog Sätze", name, repr(e))
        return sonst


def vec(x, y, z): return unreal.Vector(x, y, z)


def txt(s):
    return ST.t(s, PR.get("ich_name", "ICH"))


def boden(x, y, z_von=8000.0, tiefe=12000.0):
    """oberste Fläche unter (x, y) (cm), None wenn nichts"""
    ign = []
    for o in PR.get("ignorieren", []):                              # gelöschte Actors (nach ende/Neustart) ließen den Trace abbrechen
        try:
            if o.get_name(): ign.append(o)
        except Exception: pass
    PR["ignorieren"] = ign
    h = unreal.SystemLibrary.line_trace_single(PR["welt"], vec(x, y, z_von), vec(x, y, z_von - tiefe), unreal.TraceTypeQuery.ECC_VISIBILITY if hasattr(unreal.TraceTypeQuery, "ECC_VISIBILITY") else unreal.TraceTypeQuery.TRACE_TYPE_QUERY1,
                                               False, ign, unreal.DrawDebugTrace.NONE, True)
    try:
        t = h.to_tuple()
        return t[4].z if t[0] else None
    except Exception:
        return None


POOL_LEVEL = ASSET + "/L_PrologPool"
POOL_TAG = {"sm": "PrologSM", "licht": "PrologLicht", "figur": "PrologFigur", "cap": "PrologCap"}


def pool_laden():
    """Python kann im Spiel keine Actors erzeugen: vorbereitetes Level mit versteckten Actors nachladen (ue_prolog_pool.py)"""
    if PR.get("pool_ls"): return
    try:
        r = unreal.LevelStreamingDynamic.load_level_instance(PR["welt"], POOL_LEVEL, vec(0, 0, 0), unreal.Rotator(0, 0, 0))
        ls = r[0] if isinstance(r, tuple) else r
        PR["pool_ls"] = ls; PR["pool_t"] = 0.0
        K.log("prolog Pool lädt", ls)
    except Exception as e:
        K.log("prolog Pool", e); PR["pool_ls"] = None


def pool_bereit():
    ls = PR.get("pool_ls")
    if not ls: return False
    try:
        if not ls.is_level_loaded(): return False
    except Exception: pass
    if "pool" not in PR:
        P = {}
        for k, tag in POOL_TAG.items():
            P[k] = list(unreal.GameplayStatics.get_all_actors_with_tag(PR["welt"], tag))
        if not P["sm"]: return False
        PR["pool"] = P; PR["pool_frei"] = {k: list(v) for k, v in P.items()}
        K.log("prolog Pool bereit", {k: len(v) for k, v in P.items()})
    return True


def teil(cls, ort, yaw=0.0, skala=(1, 1, 1)):
    art = {unreal.StaticMeshComponent: "sm", unreal.PointLightComponent: "licht", unreal.SkeletalMeshComponent: "figur",
           unreal.SceneCaptureComponent2D: "cap"}[cls]
    frei = PR["pool_frei"][art]
    if not frei: raise RuntimeError("Pool leer: " + art)
    a = frei.pop(0)
    a.set_actor_location_and_rotation(ort, unreal.Rotator(roll=0, pitch=0, yaw=yaw), False, True)
    a.set_actor_scale3d(vec(*skala))
    a.set_actor_hidden_in_game(False)
    if art == "sm": a.set_actor_enable_collision(True)
    PR["actors"].append(a)
    return a


def zurueck(a):
    """Pool-Actor sofort zurückgeben (verstecken, weglegen, wieder frei) - für Teile, die mehrfach entstehen (Lichtsäulen)"""
    if a is None: return
    if a.get_name() in PR.get("brillen", {}): _npc_brille_weg(a)      # Brille des NPCs mit zurück
    _ragdoll_aus(a)
    try:
        a.set_actor_hidden_in_game(True); a.set_actor_enable_collision(False); a.set_actor_location(vec(0, 0, -50000), False, True)
        if a in PR.get("pool", {}).get("figur", []): a.skeletal_mesh_component.stop()
        if a in PR.get("pool", {}).get("sm", []): a.static_mesh_component.empty_override_materials()   # Leucht-Material nicht weitervererben
    except Exception: pass
    if a in PR.get("actors", []): PR["actors"].remove(a)
    for art, liste in PR.get("pool", {}).items():
        if a in liste and a not in PR["pool_frei"][art]: PR["pool_frei"][art].append(a)


def _lichtsaeulen_weg():
    for ls in PR.get("lichtsaeulen", []):
        zurueck(ls.get("s")); zurueck(ls.get("f"))
    PR["lichtsaeulen"] = []


def masstab():
    """Kapsel-Assets wurden 100-fach zu groß importiert (FBX global_scale 100 + Meter->cm im Import, 09.12.): Regal 260 m statt 2,6 m.
    Ausgleich zur Laufzeit; nach einem korrekten Neuimport erkennt die Prüfung das selbst und liefert 1."""
    if "masstab" not in PR:
        PR["masstab"] = 1.0
        r = K.V.get("pr_Kapsel_Regal")
        try:
            if r is not None and r.get_bounds().box_extent.x > 1000.0: PR["masstab"] = 0.01
        except Exception: pass
    return PR["masstab"]


def mesh(name, ort, yaw=0.0, skala=(1, 1, 1), ersatz="pr_wuerfel", ersatz_skala=None, kollision=True):
    """Mesh zur Laufzeit; ohne importiertes Asset ein grauer Würfel in Ersatzgröße (Würfel = 1 m, Pivot Mitte -> halbe Höhe anheben)"""
    sm = K.V.get("pr_" + name) if name else None
    sk = skala; ort_ = ort
    if sm is not None:
        m = 1.0 if name.startswith(("Kapsel2", "Winde")) else masstab(); sk = (skala[0] * m, skala[1] * m, skala[2] * m)
    if sm is None:
        sm = K.V.get(ersatz); sk = ersatz_skala or skala
        if ersatz == "pr_wuerfel" or ersatz == "pr_zylinder": ort_ = vec(ort.x, ort.y, ort.z + 50.0 * sk[2])
    a = teil(unreal.StaticMeshComponent, ort_, yaw, sk)
    c = a.static_mesh_component
    _f(c.set_static_mesh, sm)
    if K.V.get("pr_" + (name or "")) is not None: slot_materialien(c)
    if not kollision: a.set_actor_enable_collision(False); PR.setdefault("ohne_koll", set()).add(a.get_name())
    else: PR.setdefault("ohne_koll", set()).discard(a.get_name())
    return a


SLOT_MATS = {   # Slot -> Farbe, Metallic, Rauheit, Leuchtfarbe, Leuchtkraft (Laufzeit-MIDs von M_Mech; Kapsel_TV setzt tv_an)
    "Kapsel_Metall": ((0.10, 0.105, 0.11), 1.0, 0.55, (0, 0, 0), 0.0),
    "Kapsel_Rost": ((0.20, 0.085, 0.035), 0.4, 0.85, (0, 0, 0), 0.0),
    "Kapsel_Kunststoff": ((0.48, 0.42, 0.30), 0.0, 0.6, (0, 0, 0), 0.0),
    "Kapsel_Stoff": ((0.16, 0.19, 0.24), 0.0, 0.95, (0, 0, 0), 0.0),
    "Kapsel_Schlauch": ((0.45, 0.43, 0.30), 0.0, 0.35, (0, 0, 0), 0.0),
    "Kapsel_Glas": ((0.02, 0.025, 0.03), 0.8, 0.08, (0, 0, 0), 0.0),
    "Kapsel_LED": ((0.1, 1.0, 0.25), 0.0, 0.4, (0.1, 1.0, 0.25), 12.0),
    "Kapsel_Plane": ((0.10, 0.22, 0.24), 0.0, 0.9, (0, 0, 0), 0.0),
    "Geraet_Polymer": ((0.02, 0.02, 0.022), 0.0, 0.6, (0, 0, 0), 0.0),
    "Geraet_Leucht": ((0.35, 0.9, 1.0), 0.0, 0.3, (0.35, 0.9, 1.0), 8.0),
}


def slot_materialien(c):
    """Materialslots per Name mit (zwischengespeicherten) MIDs von M_Mech belegen; LED-Slots bekommen eine eigene MID"""
    m = K.V.get("pr_m_leucht")
    if not m: return
    try: namen = [str(n) for n in c.get_material_slot_names()]
    except Exception: return
    cache = PR.setdefault("slot_mids", {})
    for i, n in enumerate(namen):
        key = next((k for k in SLOT_MATS if n.startswith(k)), None)
        if not key: continue
        if key == "Kapsel_LED" or key not in cache:
            farbe, met, rau, glut, kraft = SLOT_MATS[key]
            mid = unreal.MaterialLibrary.create_dynamic_material_instance(PR["welt"], m)
            mid.set_vector_parameter_value("Farbe", unreal.LinearColor(*farbe, 1)); mid.set_scalar_parameter_value("Metallic", met)
            mid.set_scalar_parameter_value("Rauheit", rau); mid.set_vector_parameter_value("Glutfarbe", unreal.LinearColor(*glut, 1))
            mid.set_scalar_parameter_value("Leuchtkraft", kraft)
            if key == "Kapsel_LED": _f(c.set_material, i, mid); PR.setdefault("led_mids", {})[c] = mid; continue
            cache[key] = mid
        _f(c.set_material, i, cache[key])


def leucht_mid(farbe, kraft=8.0):
    m = K.V.get("pr_m_leucht")
    if not m: return None
    mid = unreal.MaterialLibrary.create_dynamic_material_instance(PR["welt"], m)
    mid.set_vector_parameter_value("Farbe", unreal.LinearColor(*farbe, 1)); mid.set_vector_parameter_value("Glutfarbe", unreal.LinearColor(*farbe, 1))
    mid.set_scalar_parameter_value("Leuchtkraft", kraft); mid.set_scalar_parameter_value("Rauheit", 0.4)
    return mid


def licht(ort, farbe=(1.0, 0.75, 0.5), staerke=8.0, radius=600.0, typ=None):
    a = teil(unreal.PointLightComponent, ort)
    lc = a.light_component
    _f(lc.set_intensity, staerke); _f(lc.set_light_color, unreal.LinearColor(*farbe, 1), True)
    _f(lc.set_attenuation_radius, radius)
    _f(lc.set_cast_shadows, False)
    return a


def figur_npc(name, ort, yaw, clip="Idle_Breathing"):
    """Figur als SkeletalMeshComponent; Mesh-Vorderseite = +Y wie im Startbildschirm -> yaw + 90 (Kröpcke-Figuren schauen sonst seitlich)"""
    sk = K.V.get((name, "sk"))
    if not sk: return None
    a = teil(unreal.SkeletalMeshComponent, ort, yaw - 90.0)
    c = a.skeletal_mesh_component
    _f(c.set_skeletal_mesh_asset, sk)
    an = K.V.get((name, clip))
    if an: _f(c.play_animation, an, True)
    a.set_actor_enable_collision(False)
    _f(c.set_bounds_scale, 6.0)                                    # Pool-Bounds waren winzig (4x2x42 cm) -> Händler hinter der Spielerfigur weggeblendet (Tester 8)
    _f(_npc_brille_an, a, name)
    return a


def _riley_da(rolle="carlos"):
    try: pa = K.modul("passanten"); spl = getattr(pa, "SPL", None); return bool(spl) and spl.statist_da(rolle) and not (rolle == "haendler" and pa.PA.get("r_fehler"))
    except Exception as e: K.log("prolog Riley", e); return False


def _riley_traeger(ort, yaw):
    """leere Pool-Figur ohne Mesh: passanten_splat zeichnet Natalias Scan an ihre Stelle (Brille steckt im Scan-Material)"""
    a = teil(unreal.SkeletalMeshComponent, ort, yaw - 90.0); _f(a.skeletal_mesh_component.set_skeletal_mesh_asset, None); a.set_actor_enable_collision(False); return a


# ---------------------------------------------------------------- AR-Brillen der NPCs (Luca 14.12.)
# Alle sind körperlich in der echten (hässlichen) Welt und tragen die Brille, die Brille erzeugt die Illusion. Luca 1s Brille hat einen
# Sprung: im Holo-Modus (Ö, splats.SP["ho"]) sieht er die Brillen der anderen. Regel: in der virtuellen Welt in normaler Sicht unsichtbar,
# sichtbar im Holo-Modus und in der echten Welt (Smog). Eine Pool-Figur (PrologFigur) je Brille, Leader-Pose auf dem NPC-Skelett.
# Der Mech hat kein eigenes Brillen-SK (in ausruestung fest verbaut): er bekommt das von BRILLE_MECH (gleiches Rig, Leader-Pose nach Knochennamen).
BRILLE_MECH = "Mo"
def _npc_brille_an(a, name):
    sk = K.V.get(("pr_brille", name)) or (K.V.get(("pr_brille", BRILLE_MECH)) if name == "Mech" else None)
    if not sk or not PR.get("pool_frei", {}).get("figur"): return
    g = teil(unreal.SkeletalMeshComponent, a.get_actor_location())
    c = g.skeletal_mesh_component
    _f(c.set_skeletal_mesh_asset, sk)
    g.set_actor_enable_collision(False)
    g.attach_to_component(a.skeletal_mesh_component, "", unreal.AttachmentRule.SNAP_TO_TARGET, unreal.AttachmentRule.SNAP_TO_TARGET,
                          unreal.AttachmentRule.SNAP_TO_TARGET, False)
    _f(c.set_leader_pose_component, a.skeletal_mesh_component, True)
    _f(lambda: c.set_relative_location(K.modul("splats").kopfversatz(name), False, True))      # 16.12.: Mos neuer Scan trägt den Kopf anders
    _f(setattr, c, "component_use_fixed_skel_bounds", True); _f(c.set_bounds_scale, 6.0)
    PR.setdefault("brillen", {})[a.get_name()] = dict(npc=a, g=g, an=None)
    _npc_brillen_tick(True)


def _npc_brille_weg(a):
    d = PR.get("brillen", {}).pop(a.get_name(), None) if a is not None else None
    if not d: return
    g = d["g"]
    try: g.detach_from_actor(unreal.DetachmentRule.KEEP_WORLD, unreal.DetachmentRule.KEEP_WORLD, unreal.DetachmentRule.KEEP_WORLD)
    except Exception: pass
    _f(g.skeletal_mesh_component.set_leader_pose_component, None, False)
    zurueck(g)


def npc_brillen_sichtbar(S=None):
    """Regel: in der virtuellen Welt nur im Holo-Modus, sonst (echte Welt) immer. PR["brillen_zwang"] (True/False) überstimmt."""
    if PR.get("brillen_zwang") is not None: return PR["brillen_zwang"]
    we = PR.get("we"); zu = getattr(we, "WE", {}).get("zustand") if we else None
    sp = K.modul("splats"); ho = float(getattr(sp, "SP", {}).get("ho", 0.0) or 0.0) if sp else 0.0
    return zu != "virtuell" or ho > 0.25 or bool(K.S.get("holo_flacker"))


def npc_brillen(S, sichtbar=None):
    """für holo.py/andere: sichtbar=True/False erzwingt, None = wieder nach der Regel (npc_brillen_sichtbar)"""
    PR["brillen_zwang"] = sichtbar; _npc_brillen_tick(True)


# ---------------------------------------------------------------- Holo-Flackern: die anderen merken, dass Luca 1 komisch schaut (14.12.)
# holo.py/scan.py setzen S["holo_flacker"] (True solange es flackert). Nach dem Ende reagiert der nächste NPC (< 4 m) einmal je Prolog
# (ST.HOLO_REAKTION), sonst ein Gedanke (ST.HOLO_GEDANKEN). An der Uhr wird ein Flackern erzwungen, damit Carlos' Frage sicher kommt.
HOLO_NAH = 400.0          # cm
HOLO_GEDANKE_PAUSE = 30.0 # s zwischen zwei Gedanken
_HOLO_NPC = (("haendler_a", "HAENDLER"), ("carlos_a", "CARLOS"), ("fremder_a", "FREMDER"))


def holo_flacker_zwingen(S, dauer=1.3):
    """ein Flackern auslösen (scan.holo_flackern); geht das nicht (Effekte fehlen), reagiert der NPC trotzdem gleich"""
    sc = K.modul("scan")
    try:
        if sc and hasattr(sc, "holo_flackern"): sc.holo_flackern(S, dauer)
    except Exception as e: K.log("prolog holo_flackern", e)
    if not S.get("holo_flacker"): PR["hf_direkt"] = True
    K.log("prolog: Holo-Flackern erzwungen", dauer, "läuft" if S.get("holo_flacker") else "ohne Effekt")


def _holo_reaktion(S):
    fl = bool(S.get("holo_flacker")); war = PR.get("hf_war", False); PR["hf_war"] = fl
    ende_ = (war and not fl) or PR.pop("hf_direkt", False)
    if not ende_: return
    ph = PR.get("phase")
    if PR.get("modus") == "kapsel" or ph in (None, "laden", "werbung", "ende", "abmelden", "tuer"): return
    if PR.get("dialog") is not None: return                       # läuft schon ein Gespräch: nichts dazwischen
    erledigt = PR.setdefault("hf_reagiert", set())
    try: p = S["pawn"].get_actor_location()
    except Exception: return
    best = None
    for key, sp in _HOLO_NPC:
        a = PR.get(key)
        if a is None or sp in erledigt or sp not in getattr(ST, "HOLO_REAKTION", {}): continue
        if sp == "CARLOS" and ph == "uhr" and PR.get("uhr_fertig") is None: continue      # Carlos erst nach dem Uhr-Gespräch
        if sp == "FREMDER" and (PR.get("fremder") or {}).get("fall"): continue
        try:
            if a.get_editor_property("hidden"): continue
        except Exception: pass
        q = a.get_actor_location(); d = math.sqrt((p.x - q.x) ** 2 + (p.y - q.y) ** 2 + ((p.z - q.z) * 0.5) ** 2)
        if d < HOLO_NAH and (best is None or d < best[0]): best = (d, sp)
    if best:
        erledigt.add(best[1]); K.log("prolog: Holo-Reaktion", best[1], "%.1f m" % (best[0] / 100.0))
        sagen(ST.HOLO_REAKTION[best[1]]); return
    g = list(getattr(ST, "HOLO_GEDANKEN", []))
    i = PR.get("hf_gedanke_i", 0); g_ = _sz("gedanke", g[i] if i < len(g) else None)
    if not g_ or PR["t_ges"] - PR.get("hf_gedanke_t", -1e9) < HOLO_GEDANKE_PAUSE: return
    PR["hf_gedanke_i"] = i + 1; PR["hf_gedanke_t"] = PR["t_ges"]
    K.log("prolog: Holo-Gedanke", i); sagen([g_])


def _npc_brillen_tick(sofort=False):
    B = PR.get("brillen")
    if not B: return
    sb = npc_brillen_sichtbar()
    for d in B.values():
        zeigen = sb
        try: zeigen = sb and not d["npc"].get_editor_property("hidden")        # NPC versteckt (Fremder nach dem Sturz) -> Brille auch
        except Exception: pass
        if d["an"] != zeigen or sofort:
            _f(d["g"].set_actor_hidden_in_game, not zeigen); d["an"] = zeigen


# ---------------------------------------------------------------- UI (WBP_Prolog oder Rückfall Toast)
UI_TEXTE = ("Gross", "Klein", "Logo", "Untertitel", "Sprecher", "Ziel", "Hinweis", "Ticker", "Boot", "Durchsage", "Fortschritt")


def ui_bauen():
    """WBP_Prolog erzeugt BP_PrologWirt im Pool-Level (BeginPlay); hier nur suchen und die Textfelder holen"""
    alt = PR.get("ui"); PR["ui"] = None; alle = []
    for o in unreal.ObjectIterator(unreal.UserWidget):
        try:
            if o.get_class().get_name() == "WBP_Prolog_C" and o.get_world() == PR["welt"]: alle.append(o)
        except Exception: pass
    if alt is not None and alt in alle: PR["ui"] = alt
    else:
        for o in alle:
            try:
                if o.is_in_viewport(): PR["ui"] = o; break
            except Exception: pass
        if not PR["ui"] and alle: PR["ui"] = alle[0]
    for o in alle:                                                  # Reste früherer Pools (Kinobalken!) unsichtbar machen
        if o is not PR["ui"]: _f(o.set_visibility, unreal.SlateVisibility.COLLAPSED)
    if not PR["ui"]: K.log("prolog: WBP_Prolog nicht gefunden, Rückfall Toasts"); return
    w = PR["ui"]
    _f(w.set_visibility, unreal.SlateVisibility.HIT_TEST_INVISIBLE)
    PR["uiw"] = {}; PR["ui_text"] = {}
    for n in UI_TEXTE + ("Blende", "BalkenOben", "BalkenUnten"):
        try: PR["uiw"][n] = w.get_editor_property(n)
        except Exception as e: K.log("prolog ui", n, e)
    for n in UI_TEXTE: setz(n, "")
    for n, gr in (("Untertitel", 22), ("Sprecher", 13), ("Klein", 12), ("Hinweis", 16)):      # 17.12.: Kontur, sonst im hellen Kiosk unlesbar; etwas größer für die Leinwand
        t = PR["uiw"].get(n)
        if not t: continue
        try:
            f = t.get_editor_property("font"); o = f.get_editor_property("outline_settings"); o.set_editor_property("outline_size", 3 if gr > 20 else 2); o.set_editor_property("outline_color", unreal.LinearColor(0, 0, 0, 0.75))
            f.set_editor_property("outline_settings", o); f.set_editor_property("size", gr); t.set_font(f)
        except Exception as e: K.log("prolog Schrift", n, e)
    try:                     # alte WBP-Fassung: Versatz -110 doppelt zur Ausrichtung -> Ränder ausdrücklich setzen (unten bündig)
        sl = PR["uiw"]["BalkenUnten"].slot; mg = unreal.Margin(); mg.left = 0; mg.top = 0; mg.right = 0; mg.bottom = 110
        sl.set_alignment(unreal.Vector2D(0, 1)); sl.set_offsets(mg)
    except Exception as e: K.log("prolog Balken", e)
    blende(0.0); balken(0.0)


def setz(n, s, a=1.0):
    w = PR.get("uiw", {}).get(n) if PR.get("ui") else None
    if w is None:
        if s and n in ("Untertitel", "Gross", "Durchsage", "Hinweis", "Ziel"):
            if PR.get("toast_letzt") != s: K.toast(s, 2.5); PR["toast_letzt"] = s
        return
    if PR.setdefault("ui_text", {}).get(n) != s:
        _f(w.set_text, unreal.Text(s)); PR["ui_text"][n] = s
    _f(w.set_render_opacity, a if s else 0.0)


def blende(a, farbe=(0, 0, 0)):
    PR["blende"] = a
    w = PR.get("uiw", {}).get("Blende") if PR.get("ui") else None
    if w: _f(w.set_color_and_opacity, unreal.LinearColor(*farbe, a))


def balken(a):
    for n in ("BalkenOben", "BalkenUnten"):
        w = PR.get("uiw", {}).get(n) if PR.get("ui") else None
        if w: _f(w.set_render_opacity, a)


def _zielpunkt():
    """Zeigt mission.py den Leuchtpunkt mit Metern direkt am Ziel? Dann keine lose Meterzahl in der Bildmitte (Luca 16.12.)"""
    m = K.modul("mission")
    return bool(m and getattr(m, "M", {}).get("ui"))


def ziel(key):
    PR["ziel"] = key
    setz("Ziel", txt(ST.ZIEL[key]).upper() if key else "")


# ---------------------------------------------------------------- Untertitel / Dialoge
def sagen(zeilen, fertig=None):
    """zeilen: Liste von (Sprecher, Text[, Regie]) oder Text (Gedanke der Figur). Weiter mit E/Leertaste oder automatisch.
    Regie (15.12.): dict(pause=s Stille davor, blick="strasse"|"weg" (Händler dreht sich), naeher=cm (Händler kommt näher))"""
    q = []
    for z in _sz("vor", zeilen, zeilen):
        if isinstance(z, tuple): q.append((z[0], z[1], z[2] if len(z) > 2 else {}))
        else: q.append(("", z, {}))
    PR["dialog"] = dict(q=q, i=-1, t=0.0, dauer=0.0, fertig=fertig)
    _naechste()


def _sprecher_name(sp):
    if not sp: return ""
    if sp == "ICH": return PR.get("ich_name", "")
    if sp == "CARLOS": return PR.get("carlos_name", "CARLOS")
    return ST.NAMEN.get(sp, sp)


def _naechste():
    d = PR.get("dialog")
    if not d: return
    d["i"] += 1
    if d["i"] >= len(d["q"]):
        PR["dialog"] = None; setz("Untertitel", ""); setz("Sprecher", ""); stimme_stop("dialog")
        if d["fertig"]: d["fertig"]()
        return
    rg = d["q"][d["i"]][2]
    if rg.get("pause"):                                            # Stille vor der Zeile
        setz("Untertitel", ""); setz("Sprecher", ""); stimme_stop("dialog"); d["warte"] = rg["pause"]; d["t"] = 0.0; _regie(rg); return
    _regie(rg); _zeile_zeigen()


def _regie(rg):
    """Händler: Grundhaltung oder für diese Zeile wegschauen / näher kommen (Bewegung in _regie_tick)"""
    g = PR.get("regie")
    if not g: return
    g["yaw_z"] = {"strasse": 38.0 if PR.get("haendler_alt") else 70.0, "weg": 180.0}.get(rg.get("blick"), 0.0)
    if "naeher" in rg: g["vor_z"] = rg["naeher"]
    if rg.get("zeigen") == "geraet" and PR.get("kiosk_p") and not PR.get("theke"):      # der TORQ liegt auf der Theke, in seiner Kiste
        P = PR["kiosk_p"]; o = P["thekenplatte_uebergabe"]; y = P["yaw_kunde_zur_theke"]
        PR["theke"] = [m for m in (_f(lambda: mesh("Geraet_Kiste", vec(*o), y + 8.0, kollision=False)), _f(lambda: mesh("Geraet", vec(o[0], o[1], o[2] + 13.5), y + 90.0, kollision=False))) if m]; PR["theke_t"] = PR.get("t", 0.0)


def _regie_tick(dt):
    g = PR.get("regie"); a = PR.get("haendler_a")
    if not g or not a: return
    if PR.get("haendler_alt") and not _riley_da("haendler"):         # Scan fällt aus: der Mech übernimmt, der Laden bleibt nie leer
        PR["haendler"] = PR.pop("haendler_alt"); PR["haendler_a"] = None; _f(zurueck, a); _haendler_hin(g["ort"], g["blick0"]); return
    for k_, v_ in (("yaw", 190.0), ("vor", 55.0)):                 # Grad/s, cm/s
        d_ = g[k_ + "_z"] - g[k_]; g[k_] += max(-v_ * dt, min(v_ * dt, d_))
    w = math.radians(g["blick0"]); o = g["ort"]
    a.set_actor_location_and_rotation(vec(o.x + math.cos(w) * g["vor"], o.y + math.sin(w) * g["vor"], o.z), unreal.Rotator(roll=0, pitch=0, yaw=g["yaw0"] + g["yaw"]), False, True)


def _zeile_zeigen():
    d = PR["dialog"]; sp, s, _ = d["q"][d["i"]]
    s = txt(s)
    d["t"] = 0.0; d["dauer"] = 1.6 + 0.055 * len(s)          # bis Higgsfield-Aufnahmen da sind: Lesezeit
    setz("Sprecher", _sprecher_name(sp)); setz("Untertitel", s if sp else "“" + s + "”")
    dv = stimme(sp, s)
    d["dv"] = dv; d["t0"] = time.time(); d["lief"] = False; d["still"] = None   # mit Aufnahme: 0,45 s nach dem echten Abspielende weiter (Tester 11)


def stimme_id(text):
    """gleiche Formel wie Scripts/prolog/stimmen_liste.stimme_id (Schlüssel = angezeigter Text)"""
    import hashlib
    return "V_" + hashlib.md5(text.strip().encode("utf-8")).hexdigest()[:10]


def stimme(sp, s, kanal="dialog", laut=1.0):
    """Sprachaufnahme zur Zeile abspielen (Import/stimmen -> /Game/Prolog/Stimmen/<id>); stoppt die vorige Zeile im selben Kanal.
    Rückgabe: Dauer in s oder None (keine Aufnahme -> nur Untertitel)"""
    stimme_stop(kanal)
    sid = stimme_id(s); dauer = K.V.get("pr_stimmen", {}).get(sid)
    if not dauer: return None
    c = PR.setdefault("st_cache", {})
    if sid not in c:
        try: c[sid] = unreal.load_asset(ASSET + "/Stimmen/" + sid)
        except Exception: c[sid] = None
    snd = c[sid]
    if snd is None: return None
    try:
        sm = K.modul("sound"); f = sm.stumm() if sm and hasattr(sm, "stumm") else 1.0
    except Exception: f = 1.0
    if f <= 0: return dauer
    try:
        comp = unreal.GameplayStatics.spawn_sound2d(K.S["welt"], snd, laut * f, 1.0, 0.0, None, False, True)
        PR.setdefault("st_kanal", {})[kanal] = comp
    except Exception as e:
        K.log("prolog stimme", sid, e); return None
    return dauer


def stimme_stop(kanal=None):
    ka = PR.get("st_kanal", {})
    for k in ([kanal] if kanal else list(ka)):
        c = ka.pop(k, None)
        if c:
            try: c.stop()
            except Exception: pass


def spricht(kanal):
    c = PR.get("st_kanal", {}).get(kanal)
    try: return bool(c and c.is_playing())
    except Exception: return False


def dialog_tick(dt):
    d = PR.get("dialog")
    if not d: return
    d["t"] += dt
    if d.get("warte"):
        if d["t"] >= d["warte"] or (d["t"] > 0.35 and (K.gedrueckt(TASTE_E) or K.gedrueckt("SpaceBar") or K.gedrueckt("Enter"))): d["warte"] = None; _zeile_zeigen()
        return
    if d.get("dv"):                    # Echtzeit; der Ton kann bei Bildraten-Einbruch 2 s später einsetzen
        jetzt = time.time()
        if spricht("dialog"): d["lief"] = True; d["still"] = None
        elif d["still"] is None and (d["lief"] or jetzt - d["t0"] > d["dv"] + 1.0): d["still"] = jetzt
        fertig = (d["still"] is not None and jetzt - d["still"] >= 0.45 and jetzt - d["t0"] >= d["dv"] * 0.6) or jetzt - d["t0"] > d["dv"] + 5.0
    else:
        fertig = d["t"] >= d["dauer"]
    if d["t"] > 0.35 and (K.gedrueckt(TASTE_E) or K.gedrueckt("SpaceBar") or K.gedrueckt("Enter")) or fertig:
        _naechste()


# ---------------------------------------------------------------- Kolonie (prozedural, Laufzeit)
def kapsel_punkte():
    """Punkte aus Import/kapsel/kapsel.json (Blender-Meter je Mesh-Pivot) -> UE-Achsen (x, -y, z), weiter in Metern"""
    j = K.V.get("pr_kapsel_json")
    P = dict(KAPSEL_PUNKTE); P["luke_blick"] = P["luke"]; P["innen_dz"] = 0.065; P["led"] = (1.21, -0.55, 0.69)
    if not j: return P
    ue = lambda v: (v[0], -v[1], v[2])
    try:
        pk = j["punkte"]; pi = pk["SM_Kapsel_Innen"]; pa = pk.get("SM_Kapsel_Aussen_ABC", {})
        P["auge"] = ue(pi["augenpunkt"])
        P["tv"] = ue(pi["bildschirm"]["mitte"]); P["tv_n"] = ue(pi["bildschirm"]["normale"])
        P["fenster"] = ue(pi["bullauge"]["mitte"]); P["fenster_n"] = ue(pi["bullauge"]["normale_in_raum"])
        P["luke"] = ue(pi["luke_scharnier"]["punkt"]); P["luke_blick"] = ue(pi["luke_scharnier"].get("luke_innenflaeche_mitte", pi["luke_scharnier"]["punkt"]))
        P["buchse"] = ue(pi["andockbuchse"]["punkt"])
        if "led_streifen" in pi: P["lampe"] = ue(pi["led_streifen"]["mitte"])
        if pa:
            P["innen_dz"] = pa.get("innen_versatz", [0, 0, 0.065])[2]
            P["led"] = ue(pa["status_led"]["mitte"])
    except Exception as e: K.log("prolog kapsel.json", e)
    j2 = K.V.get("pr_kapsel2_json")
    if j2 and K.V.get("pr_Kapsel2_Schale") is not None:            # Kapsel 2: gleicher Ursprung wie SM_Kapsel_Innen
        try:
            pk = j2["punkte"]; ia = j2.get("interaktion", {})
            P["auge"] = ue(pk["auge"]["punkt"])
            P["tv"] = ue(pk["bildschirm"]["mitte"]); P["tv_n"] = ue(pk["bildschirm"]["normale"])
            P["fenster"] = ue(pk["bullauge_innen"]["mitte"]); P["fenster_n"] = ue(pk["bullauge_innen"]["normale_in_raum"])
            P["luke"] = ue(pk["luke"]["punkt"]); P["luke_blick"] = ue(pk["luke_innenflaeche_mitte"])
            P["buchse"] = ue(pk["andockbuchse"]["punkt"])
            if "schlauch" in ia: P["schlauch"] = ue(ia["schlauch"]["mitte"])
            if "led_streifen_innen" in pk: P["lampe"] = ue(pk["led_streifen_innen"]["mitte"])
            ke = [l["position_m"] for l in j2.get("licht", {}).get("lichter", []) if l.get("name", "").startswith("L_Kette") and "position_m" in l]
            if ke: P["kette"] = ue([sum(v[i] for v in ke) / len(ke) for i in range(3)])
            P["kapsel2"] = True
        except Exception as e: K.log("prolog kapsel2.json", e)
    return P


def lokal(u, v, w):
    """Kolonie-Koordinaten (cm): u entlang der Reihe, v quer (+v = Laufsteg-Seite), w hoch -> Welt"""
    c, s = math.cos(math.radians(PR["kol_yaw"])), math.sin(math.radians(PR["kol_yaw"]))
    o = PR["kol_o"]
    return vec(o.x + u * c - v * s, o.y + u * s + v * c, o.z + w)


def kolonie_bauen():
    PR["ignorieren"] = []
    z = boden(DACH["x"], DACH["y"])
    if z is None: z = 2000.0; K.log("prolog: kein Dach gefunden, z = 20 m angenommen")
    PR["kol_o"] = vec(DACH["x"], DACH["y"], z); PR["kol_yaw"] = DACH["yaw"]
    fu, fv, fw = KOL["feld"]
    kj = (K.V.get("pr_kapsel_json") or {}).get("kolonie") or {}   # größere Kapsel mit Toilette (10.12.): Raster aus kapsel.json
    if kj.get("feld_laenge_m"): fu, fv, fw = 100.0 * kj["feld_laenge_m"], 100.0 * kj["feld_breite_m"], 100.0 * kj["ebenen_hoehe_m"]
    PR["feld"] = (fu, fv, fw)
    nx, nz = KOL["nx"], KOL["nz"]
    rnd = random.Random(71)
    P = kapsel_punkte(); PR["kp"] = P
    luke_vorn = P["luke"][0] > 0                                   # Luke bei +X -> +X zum Laufsteg drehen
    PR["kapseln"] = {}
    kyaw = PR["kol_yaw"] + (90.0 if luke_vorn else -90.0)          # Kapsel-X zeigt zur Laufsteg-Seite (+v)
    for i in range(nx):
        for k in range(nz):
            u = (i - (nx - 1) / 2.0) * fv                         # Feldbreite 1,6 m entlang der Reihe
            ort = lokal(u, 0.0, k * fw)
            mesh("Kapsel_Regal", ort, kyaw, ersatz_skala=(2.6, 1.6, 0.05))
            if (i, k) != KOL["spieler"] and (i, k) not in KOL["offen"] and rnd.random() < 0.12: continue      # leere Felder
            var = rnd.choice("ABC")
            zu = (i, k) != KOL["spieler"] and (i, k) not in KOL["offen"] and K.V.get("pr_Kapsel_AussenZu_" + var) is not None
            a = mesh(("Kapsel_AussenZu_" if zu else "Kapsel_Aussen_") + var, vec(ort.x, ort.y, ort.z + 8), kyaw, ersatz_skala=(2.4, 1.45, 1.4))
            lp = P["led"]; cy, sy = math.cos(math.radians(kyaw)), math.sin(math.radians(kyaw))
            led = mesh("Kapsel_StatusLED", vec(ort.x + 100 * (lp[0] * cy - lp[1] * sy), ort.y + 100 * (lp[0] * sy + lp[1] * cy), ort.z + 8 + 100 * lp[2]),
                       kyaw, ersatz="pr_wuerfel", ersatz_skala=(0.06, 0.06, 0.06), kollision=False)
            mid = leucht_mid((0.1, 1.0, 0.25), 12.0)
            if mid: _f(led.static_mesh_component.set_material, 0, mid)
            PR["kapseln"][(i, k)] = dict(a=a, led=led, mid=mid, u=u, k=k)
            if (i, k) in KOL["offen"]: _f(_nachbar_offen, P, ort, kyaw, k)
        sl = 100.0 * (kj.get("steg_laenge_m") or 0.0) or _laenge_cm("pr_Kapsel_Steg", 260.0)   # Steg-Mesh je Feld (14.12.: 1,8 m, vorher 2,6 gestaucht)
        for k in range(1, nz):                                     # Laufsteg vor jeder Ebene, Leitern außen am Steg
            tor = i in KOL["leitern"] and K.V.get("pr_Kapsel_StegTor") is not None
            mesh("Kapsel_StegTor" if tor else "Kapsel_Steg", lokal((i - (nx - 1) / 2.0) * fv, fu / 2 + 40, k * fw - 2), PR["kol_yaw"], (fv / sl, 1, 1), ersatz_skala=(1.6, 0.8, 0.04))
    _leiter_bauen(fu, fv, fw, nx, nz)
    # Spieler-Kapsel: Innenraum in der Außenschale
    i, k = KOL["spieler"]; sp = PR["kapseln"].get((i, k))
    u = (i - (nx - 1) / 2.0) * fv
    PR["kapsel_o"] = lokal(u, 0.0, k * fw + 8 + 100 * P["innen_dz"]); PR["kapsel_yaw"] = kyaw
    if sp: PR["ignorieren"].append(sp["a"])
    if P.get("kapsel2"):
        PR["innen"] = mesh("Kapsel2_Schale", PR["kapsel_o"], kyaw)
        mesh("Kapsel2_Bett", PR["kapsel_o"], kyaw, kollision=False); mesh("Kapsel2_Kram", PR["kapsel_o"], kyaw, kollision=False)
        if P.get("kette"): PR["kette"] = licht(k_welt(P["kette"]), (1.0, 0.55, 0.2), 4.0, 180.0)       # Lichterkette am Regal
    else:
        PR["innen"] = mesh("Kapsel_Innen", PR["kapsel_o"], kyaw, ersatz_skala=(2.2, 1.3, 0.02))
    PR["luke"] = mesh("Kapsel_Luke", k_welt(P["luke"]), kyaw, ersatz_skala=(0.04, 0.9, 0.9), kollision=False)
    PR["lampe"] = licht(k_welt(P.get("lampe", (0.0, 0.0, 1.05))), (1.0, 0.78, 0.55), 6.0, 320.0)
    tv = P["tv"]; tn = P.get("tv_n", (0, 0, 0))
    PR["tv_licht"] = licht(k_welt((tv[0] + tn[0] * 0.25, tv[1] + tn[1] * 0.25, tv[2] + tn[2] * 0.25)), (0.55, 0.75, 1.0), 12.0, 300.0)  # vor dem Bildschirm
    # Nachbarin rechts neben der Spieler-Kapsel
    PR["nachbar"] = PR["kapseln"].get((i + 1, k)) or PR["kapseln"].get((i - 1, k))
    # Lastenaufzug an der Dachkante (quer zur Reihe auf der Laufsteg-Seite)
    lx, ly = DACH["lift"]; PR["lift_o"] = vec(lx, ly, z)
    PR["lift"] = mesh("Kapsel_Steg", vec(PR["lift_o"].x, PR["lift_o"].y, PR["lift_o"].z + 2), PR["kol_yaw"], (240.0 / _laenge_cm("pr_Kapsel_Steg", 260.0), 2.0, 1.0), ersatz_skala=(2.4, 2.4, 0.1))
    sb = 95.0                                                      # halbe Plattformtiefe quer zur Fassade
    try: sb = 2.0 * K.V["pr_Kapsel_Steg"].get_bounds().box_extent.y * masstab()
    except Exception: pass
    x0, x1 = DACH["lift_kante"], lx - sb + 4.0
    PR["lift_steg"] = mesh("Kapsel_Steg", vec((x0 + x1) / 2.0, ly, z + 1), 180.0, ((x1 - x0) / _laenge_cm("pr_Kapsel_Steg", 260.0), 1.5, 1.0), ersatz_skala=((x1 - x0) / 100.0, 1.2, 0.1))
    st_ = mesh("", vec(x0 - 8.0, ly + 70.0, z), 60.3, ersatz_skala=(3.4, 0.9, 0.24))          # Stufe: die Brüstung (47 cm) ist 2 cm höher als die größte Schritthöhe (45)
    try: st_.static_mesh_component.set_material(0, PR["lift_steg"].static_mesh_component.get_material(0))
    except Exception: pass
    PR["lift_stufe"] = st_
    PR["lift_licht"] = licht(vec(PR["lift_o"].x, PR["lift_o"].y, PR["lift_o"].z + 300), (1.0, 0.55, 0.2), 4.0, 700.0)
    _f(_winde_bauen)
    PR["kolonie"] = [a for a in PR["actors"]]
    for a in PR["kolonie"]:          # Kameraarm der Figur soll an Stegen/Kapseln nicht zusammenklappen (Kamera im Kopf, Tester 10.12.)
        for c in a.get_components_by_class(unreal.PrimitiveComponent):
            _f(c.set_collision_response_to_channel, unreal.CollisionChannel.ECC_CAMERA, unreal.CollisionResponseType.ECR_IGNORE)
    K.log("prolog Kolonie", len(PR["kolonie"]), "Actors, Dach z", round(z))


# ---------------------------------------------------------------- Seilwinde (Luca 16.12.: der Seilzug soll physikalisch halbwegs Sinn ergeben)
WINDE = dict(fuss=(-745.0, 4425.0), L=591.5, ZR=328.0, RR=19.0, trommel=(-62.0, 52.0), TR=17.0, buegel=292.0)      # cm, wie Scripts/prolog/winde/winde.py
LIFT_V, LIFT_AN, LIFT_AB = 260.0, 170.0, 140.0                     # cm/s, Anfahren und Bremsen cm/s²


def _winde_bauen():
    """Dachkran nördlich des Stegs: Trommel -> Mastrolle -> Auslegerspitze -> Seil -> Bügel an der Plattform. Plattform steht danach oben"""
    if PR.get("winde") or not PR.get("lift_o") or K.V.get("pr_Winde_Gestell") is None: return
    o = PR["lift_o"]; fx, fy = WINDE["fuss"]; yaw = math.degrees(math.atan2(o.y - fy, o.x - fx)); c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    ort = lambda x, z: vec(fx + x * c, fy + x * s, o.z + z)
    w = dict(yaw=yaw, neu=[])
    def teil_(k, name, p, y, koll=False):
        w[k] = mesh(name, p, y, ersatz="pr_zylinder", kollision=koll); w["neu"].append(w[k]); return w[k]
    PR["winde"] = w
    teil_("gestell", "Winde_Gestell", ort(0, 0), yaw, True); teil_("trommel", "Winde_Trommel", ort(WINDE["trommel"][0], WINDE["trommel"][1]), yaw)
    teil_("rolle_a", "Winde_Rolle", ort(0, WINDE["ZR"]), yaw); teil_("rolle_b", "Winde_Rolle", ort(WINDE["L"] - WINDE["RR"], WINDE["ZR"]), yaw)
    b = teil_("buegel", "Winde_Buegel", o, 0.0); teil_("seil", None, o, 0.0)
    kl = teil_("sockel", "wuerfel", ort(0, 50.0), yaw, True); _f(kl.set_actor_scale3d, vec(1.4, 2.56, 1.0)); _f(kl.set_actor_hidden_in_game, True)      # unsichtbar: das Gestell selbst hat im Import keine Kollision
    if K.V.get("pr_m_seil"): _f(w["seil"].static_mesh_component.set_material, 0, K.V["pr_m_seil"])
    lm = leucht_mid((1.0, 0.62, 0.28), 14.0); bc = b.static_mesh_component
    for i, n in enumerate(bc.get_material_slot_names()):
        if lm and str(n).startswith("KS_Fenster"): _f(bc.set_material, i, lm)
    if PR.get("kolonie"):                                          # später nachgebaut (Rückkehr in die Kapsel)
        PR["kolonie"] += w["neu"]
    _lift_stellen(0.0)


def _winde_weg():
    """Pool-Actors zurück, solange der Spieler in der virtuellen Welt ist (dort brauchen die Lichtsäulen den Vorrat)"""
    w = PR.pop("winde", None)
    for a in (w or {}).get("neu", []):
        if a in PR.get("kolonie", []): PR["kolonie"].remove(a)
        zurueck(a)


def _lift_stellen(s):
    """Plattform s cm unter der Dachstellung; Licht, Bügel, Seillänge und Drehung von Trommel und Rollen hängen daran"""
    o = PR["lift_o"]; z = o.z - s; PR["lift_s"] = s
    if PR.get("lift"): _f(PR["lift"].set_actor_location, vec(o.x, o.y, z + 2), False, True)
    w = PR.get("winde")
    if PR.get("lift_licht"): _f(PR["lift_licht"].set_actor_location, vec(o.x, o.y - (55.0 if w else 0.0), z + (215.0 if w else 300.0)), False, True)
    if not w: return
    _f(w["buegel"].set_actor_location, vec(o.x, o.y, z + 12), False, True)
    oben, unten = o.z + WINDE["ZR"], z + 12 + WINDE["buegel"]; l = max(1.0, oben - unten)
    _f(w["seil"].set_actor_location, vec(o.x, o.y, (oben + unten) / 2.0), False, True); _f(w["seil"].set_actor_scale3d, vec(0.023, 0.023, l / 100.0))
    for k, r in (("trommel", WINDE["TR"]), ("rolle_a", WINDE["RR"]), ("rolle_b", WINDE["RR"])):
        _f(w[k].set_actor_rotation, unreal.Rotator(roll=0, pitch=-(math.degrees(s / r) % 360.0), yaw=w["yaw"]), False)


def _laenge_cm(key, rueckfall):
    """Länge (X) eines Kapsel-Meshes in cm nach masstab(), aus den Bounds"""
    sm = K.V.get(key)
    try: return max(1.0, 2.0 * sm.get_bounds().box_extent.x * masstab())
    except Exception: return rueckfall


def _nachbar_offen(P, ort, kyaw, k):
    """14.12.: Nachbarkapsel mit offener Luke: Kapsel-2-Inneres (mit Toilette) in der Schale, Luke 70° auf, schwaches Licht innen"""
    o = vec(ort.x, ort.y, ort.z + 8 + 100 * P["innen_dz"])
    cy, sy = math.cos(math.radians(kyaw)), math.sin(math.radians(kyaw))
    w = lambda p: vec(o.x + 100 * (p[0] * cy - p[1] * sy), o.y + 100 * (p[0] * sy + p[1] * cy), o.z + 100 * p[2])
    if K.V.get("pr_Kapsel2_Schale") is not None:
        for n in ("Schale", "Bett", "Kram"): mesh("Kapsel2_" + n, o, kyaw, kollision=False)
    else:
        mesh("Kapsel_Innen", o, kyaw, kollision=False)
    lk = mesh("Kapsel_Luke", w(P["luke"]), kyaw, kollision=False)          # Scharnier wie bei der Spieler-Kapsel (Innen-Pivot + luke)
    _f(lk.set_actor_rotation, unreal.Rotator(roll=0, pitch=70.0 + 8.0 * k, yaw=kyaw), False)
    li = PR.setdefault("nachbar_lichter", [])
    if len(PR.get("pool_frei", {}).get("licht", [])) > 4:          # Lichter für Ablauf/Kiosk übrig lassen
        li.append(licht(w(P.get("lampe", (0.0, 0.0, 1.05))), (1.0, 0.62, 0.35), 2.5, 260.0))


# ---------------------------------------------------------------- Leiter (Luca 10.12.: benutzbar, mit Kletter-Animation)
LEITER_V = 0.75                     # m/s Fußhöhe
LEITER_ABST = 0.33                  # m Fußpunkt vor der Sprossenebene


def _leiter_bauen(fu, fv, fw, nx, nz):
    """Leitern der Kolonie (PR["leitern"]): eine durchgehende Leiter an der Stirnseite der Reihe (Ende +u, man steht außen und schaut
    zur Kolonie) und (14.12., Lucas Wunsch) je eine Leiter außen am Steg vor den Feldern KOL["leitern"] (Geländer-Durchstieg im
    SM_Kapsel_StegTor, man steht außen und schaut zu den Kapseln). Alle vom Dach bis über den obersten Steg, Ausstiege auf jeden Steg."""
    vS = fu / 2 + 40                                                # Steg-Mitte (quer)
    PR["leitern"] = [_leiter_def(nx / 2.0 * fv + 14.0, vS, (1.0, 0.0), (nx / 2.0 * fv - 45, vS), fw, nz, PR["kol_yaw"], "stirn")]
    for i in KOL["leitern"]:
        if i >= nx: continue
        u = (i - (nx - 1) / 2.0) * fv
        PR["leitern"].append(_leiter_def(u, vS + 52.0, (0.0, 1.0), (u, vS - 5.0), fw, nz, PR["kol_yaw"] + 90.0, "steg%d" % i))
    PR["leiter_d"] = PR["leitern"][0]


def _leiter_def(uL, vL, nr, aus_uv, fw, nz, mesh_yaw, name):
    """eine Leiter: Sprossenebene bei (uL, vL), Kletterseite nr (Kolonie-Richtung u, v), Ausstiege bei aus_uv auf Steg-Höhe"""
    lj = (K.V.get("pr_kapsel_json") or {}).get("leiter") or {}
    for k in range(nz):                                           # ein Abschnitt mehr: ragt über den obersten Steg (Griffe beim Aussteigen)
        mesh("Kapsel_Leiter", lokal(uL, vL, k * fw), mesh_yaw, ersatz_skala=(0.05, 0.5, fw / 100.0), kollision=False)
    sp = [z for z in (lj.get("sprossen_z_m") or [0.30 * i for i in range(1, int(fw / 30.0) + 1)]) if z < fw / 100.0 - 0.01]
    R = sorted(set(round(k * fw / 100.0 + z, 3) for k in range(nz) for z in sp))
    d = sorted(R[i + 1] - R[i] for i in range(len(R) - 1)) or [0.3]
    c, s = math.cos(math.radians(PR["kol_yaw"])), math.sin(math.radians(PR["kol_yaw"]))
    n = vec(nr[0] * c - nr[1] * s, nr[0] * s + nr[1] * c, 0.0)    # von der Leiter zur Kletterseite
    stufen = [(k * fw + 8.0) / 100.0 for k in range(1, nz)]       # Lauffläche der Stege (Steg-Oberkante 0,10 über k*fw - 2)
    b0 = lokal(uL, vL, 0.0); wu = 100 * LEITER_ABST + 30
    un = lokal(uL + nr[0] * wu, vL + nr[1] * wu, 0.0)
    zb = boden(un.x, un.y, b0.z + 120.0, 400.0)                  # Dachfläche am Leiterfuß (kann vom Kolonie-Mittelpunkt abweichen)
    if zb is not None and abs(zb - b0.z) < 60: dz = zb - b0.z; b0 = vec(b0.x, b0.y, zb); un = vec(un.x, un.y, zb); stufen = [h - dz / 100.0 for h in stufen]; R = [r - dz / 100.0 for r in R]
    return dict(name=name, basis=b0, n=n, links=vec(-n.y, n.x, 0.0), R=R, s=d[len(d) // 2], H=stufen[-1], stufen=stufen,
                unten=un, aus=[lokal(aus_uv[0], aus_uv[1], h * 100 + (b0.z - PR["kol_o"].z)) for h in stufen],
                yaw=math.degrees(math.atan2(-n.y, -n.x)))


def _leiter_fuss(h):
    L = PR["leiter_d"]; b = L["basis"]; n = L["n"]
    return vec(b.x + n.x * 100 * LEITER_ABST, b.y + n.y * 100 * LEITER_ABST, b.z + 100 * h)


def _leiter_an(S, h0, von):
    L = PR["leiter_d"]
    S["sonder"] = "leiter"; S["slide"] = None
    _f(setattr, S["cm"], "velocity", vec(0, 0, 0)); S["cm"].set_movement_mode(unreal.MovementMode.MOVE_NONE, 0)
    S["leiter"] = dict(h=h0, s=L["s"], sprossen=L["R"], basis=L["basis"], n=L["n"], links=L["links"])
    PR["l_weg"] = dict(a=von, b=_leiter_fuss(h0), t=0.0, T=0.45, ende=False, y0=S["pawn"].get_actor_rotation().yaw)


def _leiter_aus(S, fallen, ziel=None):
    """ziel = Fußpunkt (Steg/Dach): erst hinübergleiten, dann frei; fallen = loslassen"""
    if ziel is not None:
        PR["l_weg"] = dict(a=K.fuss(), b=ziel, t=0.0, T=0.5, ende=True, y0=S["pawn"].get_actor_rotation().yaw); S["leiter"] = None
        return
    S["leiter"] = None; PR.pop("l_weg", None)
    if S.get("sonder") == "leiter": S["sonder"] = None
    S["cm"].set_movement_mode(unreal.MovementMode.MOVE_FALLING if fallen else unreal.MovementMode.MOVE_WALKING, 0)
    if fallen:
        n = PR.get("leiter_d", {}).get("n")
        if n: _f(setattr, S["cm"], "velocity", vec(n.x * 180, n.y * 180, 0))


def _leiter_tick(S, dt):
    """E unten oder am Steg-Ende = auf die Leiter, W/S klettern, E auf Steg-Höhe = auf den Steg, oben W = auf den obersten Steg,
    unten S = absteigen, Leertaste = loslassen. Rückgabe: Hinweistext oder None (dann gilt der Hinweis der Phase)"""
    L = PR.get("leiter_d")
    if not L or PR.get("modus") != "frei": return None
    w_ = PR.get("l_weg")
    if w_:                                                         # Übergang auf die Leiter / auf Steg oder Dach
        w_["t"] += dt; k = min(1.0, w_["t"] / w_["T"]); e = k * k * (3 - 2 * k); a, b = w_["a"], w_["b"]
        hub = 18.0 * math.sin(math.pi * e) if w_["ende"] else 0.0
        K.fuss_setzen(vec(a.x + (b.x - a.x) * e, a.y + (b.y - a.y) * e, a.z + (b.z - a.z) * e + hub))
        dy = ((L["yaw"] - w_["y0"] + 180.0) % 360.0) - 180.0
        if not w_["ende"]: S["pawn"].set_actor_rotation(unreal.Rotator(roll=0, pitch=0, yaw=w_["y0"] + dy * e), False)
        if k >= 1.0:
            PR.pop("l_weg", None)
            if w_["ende"]: _leiter_aus(S, False)
        return ""
    LT = S.get("leiter")
    if LT is None:
        if S.get("sonder") is not None or not S["cm"].is_moving_on_ground(): return None
        fu_ = K.fuss(); best = None
        for L_ in PR.get("leitern") or [L]:                          # 14.12.: mehrere Leitern, die nächste zählt
            for h0, p in [(0.0, L_["unten"])] + list(zip(L_["stufen"], L_["aus"])):
                dd = math.hypot(fu_.x - p.x, fu_.y - p.y)
                if dd < 75 and abs(fu_.z - p.z) < 45 and (best is None or dd < best[0]): best = (dd, L_, h0)
        if best:
            _, L_, h0 = best
            if K.gedrueckt(TASTE_E): PR["leiter_d"] = L_; _leiter_an(S, h0, fu_)
            return "E · LADDER " + ("UP" if h0 == 0.0 else "DOWN")
        return None
    hoch = (K.unten("W") or K.unten("Up")) - (K.unten("S") or K.unten("Down"))
    if K.gedrueckt("SpaceBar"): _leiter_aus(S, True); return ""
    h = LT["h"]; s2 = 2.0 * LT["s"]
    naechste = min(L["stufen"], key=lambda z: abs(z - h))
    if hoch: h += hoch * LEITER_V * dt
    else:                                                          # Ruhestellung: alle vier auf Sprossen bzw. genau auf Steg-Höhe
        u = h / s2; ziele = [s2 * (math.floor(u) + f) for f in (-0.05, 0.45, 0.95)]
        z = naechste if abs(naechste - h) < 0.15 else min(ziele, key=lambda x: abs(x - h))
        if h < 0.12: z = 0.0
        h += max(-LEITER_V * 0.6 * dt, min(LEITER_V * 0.6 * dt, z - h))
    h = max(0.0, min(L["H"], h)); LT["h"] = h
    K.fuss_setzen(_leiter_fuss(h)); S["pawn"].set_actor_rotation(unreal.Rotator(roll=0, pitch=0, yaw=L["yaw"]), False)
    if h <= 1e-3 and hoch < 0: _leiter_aus(S, False, L["unten"]); return ""
    for hk, p in zip(L["stufen"], L["aus"]):
        if abs(h - hk) < 0.12:
            if K.gedrueckt(TASTE_E) or (hoch > 0 and hk >= L["H"] - 1e-3 and h >= L["H"] - 1e-3):
                _leiter_aus(S, False, p); return ""
            return "E · STEP OFF   W/S · CLIMB"
    return "W/S · CLIMB   SPACE · LET GO"


def k_welt(p):
    """Punkt in Metern relativ zum Pivot der Spieler-Kapsel -> Welt"""
    c, s = math.cos(math.radians(PR["kapsel_yaw"])), math.sin(math.radians(PR["kapsel_yaw"]))
    x, y, z = p[0] * 100, p[1] * 100, p[2] * 100
    o = PR["kapsel_o"]
    return vec(o.x + x * c - y * s, o.y + x * s + y * c, o.z + z)


def k_richt(n):
    c, s = math.cos(math.radians(PR["kapsel_yaw"])), math.sin(math.radians(PR["kapsel_yaw"]))
    return vec(n[0] * c - n[1] * s, n[0] * s + n[1] * c, n[2])


def kolonie_zeigen(an):
    for a in PR.get("kolonie", []):
        _f(a.set_actor_hidden_in_game, not an or a == (PR.get("winde") or {}).get("sockel")); _f(a.set_actor_enable_collision, an and a.get_name() not in PR.get("ohne_koll", ()))      # Luken, Kram: nie Kollision (15.12.)
    if an: kamera_frei()


def kamera_frei():
    """Kameraarm ignoriert die Kolonie. Wird beim Phasenwechsel aufs Dach im selben Bild wieder zurückgesetzt (gemessen 15.12.), deshalb ruft tick() das in den ersten Sekunden erneut auf"""
    for a in PR.get("kolonie", []):
        for c in a.get_components_by_class(unreal.PrimitiveComponent):
            _f(c.set_collision_response_to_channel, unreal.CollisionChannel.ECC_CAMERA, unreal.CollisionResponseType.ECR_IGNORE)


# ---------------------------------------------------------------- Kamera in der Kapsel (Ich-Sicht)
def kapsel_kamera(an):
    S = PR["S"]
    if an:
        PR["kam"] = kamera_holen(92.0)
        P = PR["kp"]
        au = k_welt(P["auge"]); tv = k_welt(P["tv"])
        rot = unreal.MathLibrary.find_look_at_rotation(au, tv)
        PR["kam_yaw0"] = PR["kapsel_yaw"] + 0.0; PR["kam_dy"] = ((rot.yaw - PR["kapsel_yaw"] + 180.0) % 360.0) - 180.0; PR["kam_dp"] = rot.pitch
        PR["kam"].set_actor_location(au, False, True)
        hm = K.modul("hud")
        if hm: _f(hm.mpc, "Staub", 0.0); _f(hm.mpc, "Regen", 0.0)       # keine Staub-/Schneeteilchen im geschlossenen Innenraum
        S["pawn"].set_actor_hidden_in_game(True); S["cm"].set_movement_mode(unreal.MovementMode.MOVE_NONE, 0)
        S["pawn"].set_actor_location(vec(PR["kapsel_o"].x, PR["kapsel_o"].y, PR["kapsel_o"].z + 400), False, True)
        S["pc"].set_view_target_with_blend(PR["kam"], 0.0, unreal.ViewTargetBlendFunction.VT_BLEND_LINEAR, 0.0, False)
        PR["modus"] = "kapsel"
        if PR.get("innen"): _f(PR["innen"].set_actor_hidden_in_game, False)
        _f(koerper, True)
    else:
        _f(koerper, False)
        wb = PR.get("weich", 0.0)
        if not PR.get("gleiten"): S["pc"].set_view_target_with_blend(S["pawn"], wb, unreal.ViewTargetBlendFunction.VT_BLEND_EASE_IN_OUT if wb else unreal.ViewTargetBlendFunction.VT_BLEND_LINEAR, 2.0 if wb else 0.0, False)
        S["pawn"].set_actor_hidden_in_game(False); S["cm"].set_movement_mode(unreal.MovementMode.MOVE_WALKING, 0)
        PR["modus"] = "frei"
        we = PR.get("we")
        if we and we.WE.get("zustand") == "real": _f(we.setzen, S, "real")    # Staub wieder an


def _mesh_cm(b):
    """Blender-Armature-Meter -> Mesh-Raum der UE-Figur in cm (Vorderseite Blender -Y = UE +Y)"""
    return (b[0] * 100.0, -b[1] * 100.0, b[2] * 100.0)


def _figur_welt(ort, yaw_akt, p):
    c, s_ = math.cos(math.radians(yaw_akt)), math.sin(math.radians(yaw_akt))
    return vec(ort.x + p[0] * c - p[1] * s_, ort.y + p[0] * s_ + p[1] * c, ort.z + p[2])


def koerper(an):
    """Eigener Körper in der Ich-Sicht (Luca 10.12.): liegt halb aufgerichtet auf der Matratze, Füße zur Luke, als Punkte (GS2-Splats)
    wie die Spielfigur. Dafür liegt die (versteckte) Spielfigur selbst auf der Matratze: MechPose bekommt die Liege-Pose aus
    A_<Figur>_Liegen_pose.json (ue_93_liegen_pose.py), S["pose_quelle"] pausiert den Mixer wie beim Roller, die Splats folgen MechPose.
    Kopf-Punkte klappt splats.zeichnen am Hals zusammen (S["splat_weg"]): die Kamera sitzt im Kopf.
    (Erster Versuch mit einer Pool-Figur + Clip: im -game zeigte sie oft die Ruhepose, Abspielen blieb bei 0 stehen.)"""
    S = PR["S"]
    if PR.pop("koerper", None):
        S["pose_quelle"] = None; S.pop("splat_weg", None)
        _f(S["pawn"].set_actor_enable_collision, True)
        ko = PR.get("kapsel_o")                                     # zurück an den alten Parkplatz über der Kapsel (wie vor 10.12.)
        if ko: _f(S["pawn"].set_actor_location, vec(ko.x, ko.y, ko.z + 400), False, True)
    if not an: return
    n = PR.get("ich"); info = K.V.get((n, "liegen_info")); pose = K.V.get((n, "liegen_pose")); P = S.get("anim_pose")
    if not info or not pose or P is None or not unreal.SystemLibrary.is_valid(P):
        K.log("prolog: kein liegender Körper für", n, "info", bool(info), "pose", bool(pose), "MechPose", P); return
    E = _mesh_cm(info["auge"]); vor = 100.0 * info.get("kamera_vor", 0.10)
    C = (E[0], E[1] + vor, E[2])                                   # Kamerapunkt im Mesh-Raum (vor dem Halsansatz)
    yaw_m = PR["kapsel_yaw"] - 90.0                                # Mesh-Vorderseite +Y -> Füße zeigen in Kapsel-+X (Luke)
    au = k_welt(PR["kp"]["auge"]); c0 = _figur_welt(vec(0, 0, 0), yaw_m, C)
    PR["koerper"] = dict(ort=vec(au.x - c0.x, au.y - c0.y, au.z - c0.z), yaw=yaw_m, t=0.0,
                         bilder=[[(b[0], vec(b[1], b[2], b[3]), unreal.Quat(b[4], b[5], b[6], b[7])) for b in bild] for bild in pose["bilder"]])
    S["pose_quelle"] = P; S["splat_weg"] = (KOPF_KNOCHEN, "spine_006")
    _f(S["pawn"].set_actor_enable_collision, False)
    _koerper_tick(0.0)


def _koerper_tick(dt):
    """jedes Bild: Spielfigur so legen, dass ihr Mesh am Liegeplatz liegt, und die Pose setzen (langsames Atmen zwischen zwei Posen)"""
    D = PR.get("koerper")
    if not D: return
    S = PR["S"]; P = S.get("anim_pose"); m = S["mesh"]
    if P is None or not unreal.SystemLibrary.is_valid(P): return
    S["pose_quelle"] = P
    rl = m.relative_location; rr = m.relative_rotation
    py = D["yaw"] - rr.yaw                                          # Figur-Yaw, damit das Mesh D["yaw"] hat
    o = _figur_welt(D["ort"], py, (-rl.x, -rl.y, -rl.z))
    S["pawn"].set_actor_location_and_rotation(o, unreal.Rotator(roll=0, pitch=0, yaw=py), False, True)
    D["t"] += dt; B = D["bilder"]
    w = 0.5 - 0.5 * math.cos(D["t"] * 2.0 * math.pi / 4.0) if len(B) > 1 else 0.0      # 4 s je Atemzug
    BS = unreal.BoneSpaces.COMPONENT_SPACE
    for i, (b, t0, q0) in enumerate(B[0]):
        if w > 0.001:
            _, t1, q1 = B[1][i]
            t = vec(t0.x + (t1.x - t0.x) * w, t0.y + (t1.y - t0.y) * w, t0.z + (t1.z - t0.z) * w); q = unreal.Quat.slerp(q0, q1, w) if hasattr(unreal.Quat, "slerp") else q0
        else: t, q = t0, q0
        P.set_bone_transform_by_name(b, unreal.Transform(t, q.rotator(), vec(1, 1, 1)), BS)


def kapsel_blick(dt):
    """Maus dreht den Kopf (begrenzt), Wackeln beim Aufwachen"""
    pc = PR["pc"]; dx, dy = pc.get_input_mouse_delta()
    mf = K.maus_faktor() if hasattr(K, "maus_faktor") else 1.0; tx, ty = K.TEST["maus"]
    dx = dx * mf + tx * 1.6; dy = dy * mf + ty * 1.6
    PR["kam_dy"] = ((PR["kam_dy"] + dx * K.P["sens"] + 180.0) % 360.0) - 180.0      # frei rundum (Bullauge liegt hinter dem Kopf)
    PR["kam_dp"] = max(-70.0, min(70.0, PR["kam_dp"] + dy * K.P["sens"]))
    if PR.get("koerper") and PR["S"].get("splat_weg"):           # 14.12.: Blick zurück zum Bullauge sah das eigene Gesicht (Kinn/Mund-Punkte hängen an spine_004)
        PR["S"]["splat_weg"] = ("spine_004", KOPF_KNOCHEN, "spine_006") if abs(PR["kam_dy"]) > 100.0 else (KOPF_KNOCHEN, "spine_006")
    w = PR.get("wackeln", 0.0); PR["wackeln"] = max(0.0, w - dt * 0.25)
    t = time.time()
    jy = w * 4.0 * math.sin(t * 7.3) + 0.3 * math.sin(t * 0.7); jp = w * 3.0 * math.sin(t * 9.1 + 1) + 0.4 * math.sin(t * 0.5)
    P = PR["kp"]; au = k_welt(P["auge"])
    atem = math.sin(t * (1.9 if w > 0.1 else 1.0)) * (1.2 + 3.0 * w)
    PR["kam"].set_actor_location_and_rotation(vec(au.x, au.y, au.z + atem), unreal.Rotator(roll=0, pitch=PR["kam_dp"] + jp, yaw=PR["kam_yaw0"] + PR["kam_dy"] + jy), False, True)
    _f(_koerper_tick, dt)


def kapsel_ziel(dinge):
    """welches Ding wird angeschaut (Winkel < 14°)? dinge: Schlüssel aus KAPSEL_DINGE -> Weltpunkt"""
    kam = PR["kam"]; f = kam.get_actor_forward_vector(); p = kam.get_actor_location()
    best = None
    for k, ort in dinge.items():
        d = ort - p; L = d.length()
        if L < 1: continue
        w = math.degrees(math.acos(max(-1, min(1, (d.x * f.x + d.y * f.y + d.z * f.z) / L))))
        if w < 20 and (best is None or w < best[1]): best = (k, w)
    return best[0] if best else None


BETT = (-0.45, -0.47, 0.03)                                         # freie Bodenstelle neben der Matratze (Kapsel2, m, UE-Achsen)


def _geraet_bett(an):
    """Luca 16.12.: Der TORQ liegt in der Kapsel auf seiner Kiste direkt neben dem Bett, dort nimmt man ihn auch"""
    g = PR.get("bett")
    if an and not g:
        y = PR["kapsel_yaw"] + 82.0; o = k_welt(BETT); t_ = vec(o.x, o.y, o.z + 15.0)
        ki = mesh("Geraet_Kiste", o, y, kollision=False); ge = mesh("Geraet", t_, y + 20.0, kollision=False); li = _f(lambda: licht(vec(o.x, o.y, o.z + 34.0), (0.35, 0.9, 1.0), 6.0, 110.0))
        PR["bett"] = dict(kiste=ki, geraet=ge, licht=li, ort=t_)
        r = unreal.MathLibrary.find_look_at_rotation(k_welt(PR["kp"]["auge"]), t_); d = ((r.yaw - PR["kapsel_yaw"] + 180.0) % 360.0) - 180.0      # Blick: Fernseher und Gerät im Bild
        PR["kam_dy"] += (((d - PR["kam_dy"] + 180.0) % 360.0) - 180.0) * .5; PR["kam_dp"] = r.pitch * .6
    elif not an and g:
        PR.pop("bett")
        for k in ("kiste", "geraet", "licht"): zurueck(g.get(k))


def _geraet_nehmen(t):
    """Boot: das Gerät kommt vom Bettrand an den Hals"""
    g = PR.get("bett")
    if not g or not g.get("geraet"): return
    k = min(1.0, t / 0.8); e = k * k * (3 - 2 * k); p = PR["kam"].get_actor_location(); a = g["ort"]
    _f(g["geraet"].set_actor_location, vec(a.x + (p.x - a.x) * e, a.y + (p.y - a.y) * e, a.z + (p.z - 24.0 - a.z) * e + 10.0 * math.sin(math.pi * e)), False, True)
    if k >= 1.0: zurueck(g.pop("geraet")); zurueck(g.pop("licht", None))


def kapsel_dinge():
    P = PR["kp"]
    return {**({"geraet": PR["bett"]["ort"]} if PR.get("bett") else {}), "tv": k_welt(P["tv"]), "fenster": k_welt(P["fenster"]), "schlauch": k_welt(P.get("schlauch", P["buchse"])), "luke": k_welt(P["luke_blick"])}


# ---------------------------------------------------------------- Fernseher (SceneCapture auf Rendertarget)
def tv_an(an):
    rt = K.V.get("pr_rt_tv"); m = K.V.get("pr_m_tv")
    if an and not PR.get("tv_cap") and rt and m:
        a = teil(unreal.SceneCaptureComponent2D, vec(0, 0, 500))
        c = a.capture_component2d
        c.set_editor_property("texture_target", rt); c.set_editor_property("capture_every_frame", False); _f(setattr, c, "always_persist_rendering_state", True)
        c.set_editor_property("capture_source", unreal.SceneCaptureSource.SCS_FINAL_COLOR_LDR); c.set_editor_property("fov_angle", 60.0)
        try:
            fl = list(c.get_editor_property("show_flag_settings"))
            for n in ("Fog", "VolumetricFog", "AtmosphericFog", "PostProcessMaterial"):     # Smog-Nachbearbeitung färbte die Werbung braun
                s_ = unreal.EngineShowFlagsSetting(); s_.set_editor_property("show_flag_name", n); s_.set_editor_property("enabled", False); fl.append(s_)
            c.set_editor_property("show_flag_settings", fl)
        except Exception as e: K.log("prolog TV Showflags", e)
        PR["tv_cap"] = a
        try:
            pp = c.get_editor_property("post_process_settings")
            for k_, v_ in (("color_saturation", unreal.Vector4(1.25, 1.25, 1.25, 1)), ("color_gain", unreal.Vector4(1, 1, 1, 1)),
                           ("vignette_intensity", 0.0), ("film_grain_intensity", 0.0),
                           ("scene_color_tint", unreal.LinearColor(1, 1, 1, 1)), ("white_temp", 6500.0), ("color_gamma", unreal.Vector4(1, 1, 1, 1)),
                           ("color_contrast", unreal.Vector4(1, 1, 1, 1)), ("color_offset", unreal.Vector4(0, 0, 0, 0))):
                pp.set_editor_property("override_" + k_, True); pp.set_editor_property(k_, v_)
            c.set_editor_property("post_process_settings", pp); c.set_editor_property("post_process_blend_weight", 1.0)
        except Exception as e: K.log("prolog TV-Farbe", e)
        if PR.get("innen"):
            mid = unreal.MaterialLibrary.create_dynamic_material_instance(PR["welt"], m)
            PR["tv_mid"] = mid
            sm = PR["innen"].static_mesh_component
            try:
                i = list(sm.get_material_slot_names()).index("Kapsel_TV")
                sm.set_material(i, mid)
            except Exception as e: K.log("prolog TV-Slot", e)
    elif not an and PR.get("tv_cap"):
        _f(PR["tv_cap"].capture_component2d.set_editor_property, "capture_every_frame", False)


def tv_tick(dt):
    cap = PR.get("tv_cap")
    if not cap or PR.get("modus") == "frei": return                    # draußen sieht den Fernseher niemand: Dach 45-56 -> 63 fps
    PR["tv_ta"] = PR.get("tv_ta", 1.0) + dt                         # 15.12.: 25 Bilder/s wie ein echter Fernseher statt in jedem Bild (sparte 5-7 ms, Kapsel 55 -> über 60 fps)
    if PR["tv_ta"] < 0.039: return
    PR["tv_ta"] = min(0.039, PR["tv_ta"] - 0.039)
    if PR.get("phase") == "kapsel" and PR.get("k_schritt") == "werbung": ort, rot = werbe_pose(PR.get("wt", 0.0))
    else:
        t = PR["t_ges"] * 0.06
        x = UHR[0] + math.cos(t) * 2600; y = UHR[1] + math.sin(t) * 2600; z = 900 + 300 * math.sin(t * 0.7)
        ort = vec(x, y, z); rot = unreal.MathLibrary.make_rot_from_x(vec(UHR[0] - x, UHR[1] - y, 200 - z))
    _f(cap.set_actor_location_and_rotation, ort, rot, False, True); _f(cap.capture_component2d.capture_scene)


# ---------------------------------------------------------------- Ablauf
PHASEN = ("kapsel", "werbung", "dach", "lift", "smog", "kiosk", "login", "virtuell", "uhr", "tuer", "abmelden", "wach", "ende")


def start(S):
    global ST
    import importlib
    ST = importlib.import_module("spiel.story"); importlib.reload(ST)
    global SZ
    try: SZ = importlib.reload(importlib.import_module("spiel.saetze")); SZ.K = K; SZ.pr = __import__("sys").modules[__name__]
    except Exception as e: SZ = None; K.log("prolog Sätze laden", repr(e))
    global NA
    try: NA = importlib.reload(importlib.import_module("spiel.nachher")); NA.K = K; NA.pr = __import__("sys").modules[__name__]      # 17.12.: freies Spiel in der Smog-Welt
    except Exception as e: NA = None; K.log("prolog nachher laden", repr(e))
    # gleiche Welt (Sitzungs-Neustart): Pool-Level und Oberfläche behalten, sonst bleiben verwaiste Kinobalken und Pools zurück
    behalten = {}
    if PR.get("pool_ls") and PR.get("welt") is not None:
        try:
            if PR["welt"].get_path_name() == S["welt"].get_path_name():
                behalten = {k: PR[k] for k in ("pool_ls", "pool", "ui", "uiw") if k in PR}
        except Exception: behalten = {}
    if not behalten: _aufraeumen(True)
    else: _aufraeumen(); _f(balken, 0.0); _f(blende, 0.0)
    pf = PR.get("pool_frei")
    PR.clear(); PR.update(behalten)
    if behalten and pf is not None: PR["pool_frei"] = pf
    # Solange der Prolog in Arbeit ist, läuft er nur mit Saved/prolog_an.flag (andere Sitzungen testen im selben Projekt)
    # 16.12. (Luca): Den Prolog startet jetzt der Knopf PROLOG im Startbildschirm (start.py, S["prolog_wunsch"]). Von selbst läuft er nur noch,
    # wenn in der Datei die Nummer dieses Prozesses steht (Testläufe, prolog/test/t.sh).
    fl = os.path.join(K.PROJ, "Saved", "prolog_an.flag"); an = False
    try: an = os.path.exists(fl) and open(fl).read().strip() == str(os.getpid())
    except Exception: pass
    PR.update(phase=None, aus=(not an) or bool(K.TEST.get("ohne_prolog")) or bool(K.TEST.get("ohne_menue")),
              actors=[], t=0.0, t_ges=0.0, S=S, welt=S["welt"], pc=S["pc"], dialog=None, skip_t=0.0, modus="frei")


def _schluss(S, sprung=False):
    """Prologende (17.12., Luca): nahtlos ins freie Spiel in der Smog-Welt statt schwarzer Tafel; ohne nachher.py wie früher"""
    try:
        if NA is None or PR.get("phase") in (None, "laden") or not PR.get("lift_o"): raise RuntimeError("nicht bereit")
        (NA.ueberspringen if sprung else NA.anfang)(S)
    except Exception as e:
        K.log("prolog Schluss: alter Weg", repr(e)); PR.pop("offen", None); PR["aus"] = False
        if sprung: ende(S)
        else: springe(S, "ende")


def _nachher(S, dt):
    try: NA.tick(S, dt)
    except Exception as e:
        import traceback
        PR["na_f"] = PR.get("na_f", 0) + 1
        if PR["na_f"] < 6: K.log("nachher Fehler", traceback.format_exc()[-700:])
        if PR["na_f"] == 40: K.log("nachher: aufgegeben, Figur frei"); _f(NA.weiter, S)


def beginnen(S, ab="kapsel"):          # 09.12. abends: Start in der Kapsel, Werbung läuft im Fernseher
    if S.get("figur") != "Luca1" and "Luca1" in K.NAMEN:            # der Prolog wird immer mit Luca 1 gespielt (Luca 10.12.)
        _f(K.figur_setzen, K.NAMEN.index("Luca1"))
    zeitlupe(1.0)
    PR["ich"] = S.get("figur") or "Luca1"
    PR["ich_name"] = {"Luca1": "LUCA 1", "Luca2": "LUCA 2", "Mo": "MO", "Carlos": "CARLOS", "Mech": "MO"}.get(PR["ich"], PR["ich"].upper())
    PR["carlos"] = "Carlos" if PR["ich"] != "Carlos" else "Luca2"
    PR["carlos_name"] = ST.NAMEN.get("CARLOS", "CARLOS")          # 16.12.: RILEY; Körper siehe RILEY_FIGUR
    PR["haendler"] = "Mech" if PR["ich"] != "Mech" else "Luca1"      # der Typ am Kiosk, der Gerät und Brille übergibt, ist der Mech (Luca 10.12.)
    hm = K.modul("hud")
    if hm: hm.phase("prolog")                                   # HUD und Spielstart-Panel aus
    PR["we"] = K.modul("welten")
    if PR.get("pool_ls") and PR.get("actors"):                    # läuft schon: Actors in den Pool zurück, Kamera zurück
        _f(kamera_zurueck); _f(_aufraeumen, False)
    if NA: _f(NA.aus, S)
    PR["aus"] = False; PR.pop("ausstieg", None); PR["modus"] = "frei"; PR["dialog"] = None
    for k_ in ("uhr_flacker", "hf_war", "hf_reagiert", "hf_gedanke_i", "hf_gedanke_t", "hf_direkt", "tuer_2", "uhr_dialog", "uhr_fertig", "rot_gesehen", "fremder", "fremder_a", "erhalten_t", "kiosk_halt", "ka_t"):
        PR.pop(k_, None)                                            # Einmal-Merker: zweiter Durchlauf hing sonst in "tuer" (Tester 9)
    S.pop("blick_frei", None)  # nach ende() wieder startbar (hing sonst in "laden", Tester 10.12.)
    S["gesperrt"] = {"brille", "grappler", "duesen", "federn"}    # neues Spiel: keine Ausrüstung, die Brille gibt es am Kiosk
    _sz("neu", None)
    PR["ab"] = ab; PR["phase"] = "laden"; PR["t"] = 0.0
    pool_laden()
    K.log("Prolog lädt, beginnt bei", ab, "Figur", PR["ich"])


def _nach_laden(S):
    ui_bauen()
    kolonie_bauen()
    K.log("Prolog beginnt bei", PR["ab"])
    springe(S, PR["ab"])


def springe(S, ph):
    """Phase direkt starten (auch für Tests)"""
    _sz("wechsel", None)
    PR["phase"] = ph; PR["t"] = 0.0; PR["dialog"] = None; PR["schritt"] = 0
    setz("Untertitel", ""); setz("Sprecher", ""); setz("Hinweis", ""); setz("Gross", ""); setz("Klein", ""); setz("Logo", "")
    setz("Durchsage", ""); setz("Fortschritt", ""); setz("Boot", ""); setz("Ticker", "")
    if PR.get("k_schritt") == "konto_zeigen": _f(_konto_zu, S)      # Panel nicht in die nächste Phase mitnehmen
    S["plattform"] = False                                         # nur während der Aufzugfahrt an (mech_anim: stehen)
    PR["lift_v"] = 0.0
    if ph != "login": _f(_geraet_bett, False)
    if ph == "login": _f(_winde_weg)
    elif ph in ("dach", "lift", "wach") and not PR.get("winde"): _f(_winde_bauen)
    if ph not in ("kiosk", "kiosk_aus"): _f(_punkte_figur, S, True)          # 15.12.: Phasenwechsel mitten im Thekengespräch ließ die Figur unsichtbar
    if ph not in ("werbung", "kapsel", "login", "boot", "wach") and (PR.get("koerper") or S.get("splat_weg")):      # nie mit Liegehaltung ohne Kopf in eine Phase draußen
        _f(koerper, False); S["pose_quelle"] = None; S.pop("splat_weg", None)
    we = PR["we"]
    if ph == "werbung":
        we.setzen(S, "virtuell"); kolonie_zeigen(False); balken(1.0); blende(1.0)
        _figur_weg(S); werbe_kamera(S, True)
    elif ph in ("kapsel", "login", "wach"):
        werbe_kamera(S, False); we.setzen(S, "real"); kolonie_zeigen(True); balken(0.0)
        _brille_ab(S)                                                # in der Kapsel keine Scan-Brille/Code-Ansicht (Tester 7: blieb an)
        kapsel_kamera(True); tv_an(True)
        if PR.get("luke"): _f(PR["luke"].set_actor_rotation, unreal.Rotator(roll=0, pitch=0, yaw=PR["kapsel_yaw"]), False)   # Luke zu
        ziel({"kapsel": "kapsel", "login": "login", "wach": None}[ph])
        if ph == "kapsel":
            blende(1.0); PR["wackeln"] = 0.6; PR["k_schritt"] = "aufwachen"; PR["wt"] = 0.0; PR["w_i"] = 0; PR.pop("w_t0", None); ziel(None)
            sagen(ST.KAPSEL_START)
        if ph == "login": blende(1.0); _f(_geraet_bett, True); sagen([ST.ZURUECK])
        if ph == "wach":
            blende(1.0); PR["wackeln"] = 1.0
            nb = PR.get("nachbar")
            if nb and nb.get("mid"): nb["mid"].set_vector_parameter_value("Glutfarbe", unreal.LinearColor(1.0, 0.05, 0.02, 1)); nb["mid"].set_vector_parameter_value("Farbe", unreal.LinearColor(1.0, 0.05, 0.02, 1))
            sagen(ST.WACH)
    elif ph == "dach":
        we.setzen(S, "real"); kolonie_zeigen(True); kapsel_kamera(False)
        P = PR["kp"]; l = k_welt(P["luke"]); r = k_richt((1, 0, 0)) if P["luke"][0] > 0 else k_richt((-1, 0, 0))
        PR["dach_start"] = (vec(l.x + r.x * 260, l.y + r.y * 260, l.z + 20), math.degrees(math.atan2(-r.y, -r.x)))   # Blick zurück zur Kapsel
        A_ = PR.pop("ausstieg", None)
        if A_: PR["dach_start"] = (vec(A_["fuss"].x, A_["fuss"].y, A_["fuss"].z + 100.0), A_["yaw"])   # Ausstieg ohne Schnitt (10.12.)
        _setze_figur(S, *PR["dach_start"])
        PR.pop("weich", None)
        ziel("dach"); sagen(ST.DACH)
    elif ph == "lift":
        S["yaw"] = 180.0                                              # Kamera weg von der Fassade (Tester 7: Arm stieß an, Hinterkopf-Bild)
        _f(setattr, S["arm"], "do_collision_test", False)              # Vordach unten drückte die Kamera an den Kopf (Tester 9); setattr, NICHT set_editor_property
        S["plattform"] = True; PR["lift_p0"] = S["pawn"].get_actor_location(); _lift_stellen(0.0)
        ziel(None); PR["lift_z0"] = PR["lift_o"].z; PR["lift_unten"] = boden(PR["lift_o"].x, PR["lift_o"].y, 250.0) or 0.0      # von 2,5 m abwärts: Straße, nicht Vordach
        sagen(ST.LIFT)
    elif ph == "smog":
        _f(setattr, S["arm"], "do_collision_test", True)
        we.setzen(S, "real"); ziel("smog")
        if not PR.get("kiosk"): kiosk_finden(S)
        if not PR.get("kiosk_licht") and PR.get("kiosk"):
            k = PR["kiosk"]; PR["kiosk_licht"] = licht(vec(k.x, k.y, k.z + 280), (1.0, 0.6, 0.25), 160.0, 1400.0)   # Händler war schwarze Silhouette
        sagen(ST.SMOG)
    elif ph == "kiosk":
        ziel("kiosk")
        if not PR.get("kiosk"): kiosk_finden(S)                       # direkter Sprung in die Szene (Test)
        k = PR["kiosk"]; p = S["pawn"].get_actor_location()
        d = vec(p.x - k.x, p.y - k.y, 0); L = max(1.0, d.length())
        if not PR.get("haendler_a"):
            ab = PR.get("kiosk_r", 100.0) + 70.0; hx, hy = k.x + d.x / L * ab, k.y + d.y / L * ab
            hz = boden(hx, hy, k.z + 150.0)
            if hz is None or hz > k.z + 35: hz = boden(hx, hy, k.z + 20.0)          # Sims/Theke getroffen: unterhalb weitersuchen (Straße)
            if hz is None: hz = k.z
            _haendler_hin(vec(hx, hy, hz), math.degrees(math.atan2(d.y, d.x)))
        PR["kiosk_von"] = PR["kiosk_halt"] = S["pawn"].get_actor_location()
        if PR.get("kiosk_p"):
            P = PR["kiosk_p"]; kv = P["kunde_vor_theke"]; PR["kiosk_halt"] = vec(kv[0], kv[1], kv[2] + 2.0 + K.hh()); S["yaw"] = P["yaw_kunde_zur_theke"]; S["pitch"] = -4.0
            S["pawn"].set_actor_rotation(unreal.Rotator(roll=0, pitch=0, yaw=P["yaw_kunde_zur_theke"]), False); _f(_kiosk_kamera, S)
        # Figur bleibt im Gespräch stehen (lief sonst in den Händler)
        sagen(ST.KIOSK, fertig=lambda: _kiosk_fertig(S))
    elif ph == "virtuell":
        werbe_kamera(S, False); kapsel_kamera(False); kolonie_zeigen(False); tv_an(False); balken(0.0)
        x, y = LICHTUNG; z = boden(x, y, 300.0) or 0.0                # von 3 m abwärts: Platz, nicht Pavillondach
        _setze_figur(S, vec(x, y, z + 100), -135.0)
        _datensturm_aufbau(S, "virtuell")
        ziel("virtuell"); PR["glitch_n"] = 6.0; _lichtsaeulen_weg()       # Tester 12: Liste leeren ohne Rückgabe -> Pool leer
        sagen(ST.ANKUNFT)
    elif ph == "uhr":
        ziel("uhr")
        if not PR.get("carlos_a"):
            z = boden(UHR[0] + 300, UHR[1] + 250) or 0.0
            cy = math.degrees(math.atan2(LICHTUNG[1] - (UHR[1] + 250), LICHTUNG[0] - (UHR[0] + 300)))   # zum ankommenden Spieler (Tester: Rücken)
            if RILEY_FIGUR_AN and _riley_da(): PR["carlos"] = RILEY_FIGUR      # Natalia spielt Riley (Luca 16.12.)
            PR["carlos_a"] = (_riley_traeger if PR["carlos"] == RILEY_FIGUR else lambda o_, y_: figur_npc(PR["carlos"], o_, y_))(vec(UHR[0] + 300, UHR[1] + 250, z), cy)
    elif ph == "tuer":
        ziel(None); PR["durch_i"] = -1; PR["durch_n"] = 0.0; PR.pop("durch_fertig", None)
        if PR["we"]: PR["we"].VIRTUELL_SONNE = None
    elif ph == "abmelden":
        ziel("tuer"); PR["ab"] = 0.0
    elif ph == "ende":
        ziel(None); kapsel_kamera(False) if PR.get("modus") == "kapsel" else None
        blende(1.0); setz("Logo", txt(ST.ENDE[0])); setz("Klein", txt(ST.ENDE[1]))
    K.log("Prolog Phase", ph)


def _brille_ab(S):
    sc = K.modul("scan"); sp = K.modul("splats")
    try:
        if sc and getattr(sc, "SC", None) and sc.SC.get("brille_ziel", 0) > 0.5:
            sc.SC["brille_ziel"] = 0.0; sc.SC["boot"] = 0.0; sc.brille_aufsetzen(S, False)
    except Exception as e: K.log("prolog Brille ab", e)
    try:
        if sp and getattr(sp, "SP", None) and sp.SP.get("holo"): sp.SP["holo"] = False
    except Exception as e: K.log("prolog Holo ab", e)


def _halt(S):
    """Figur anhalten. NIE set_editor_property an Pawn-Komponenten: das lässt im Spiel das Konstruktionsskript neu laufen,
    Kamera-Arm & Co. werden ersetzt -> kern startet die Sitzung neu (Testrunde 6: Rückfall auf den Startbildschirm am Kiosk)"""
    try: S["cm"].stop_movement_immediately()
    except Exception: pass


def _figur_weg(S):
    S["pawn"].set_actor_hidden_in_game(True); S["cm"].set_movement_mode(unreal.MovementMode.MOVE_NONE, 0)


def _dach_kamera(S):
    """15.12.: Kolonie blockt die Kamera nicht (sonst klappt der Arm in den Kopf); neben der Kapselreihe stand sie deshalb mit Blick zum Aufzug
    in den Kapseln (Bild schwarz). Arm so kürzen, dass die Kamera vor der Reihe bleibt (Leitern enden bei x -828)"""
    p = S["pawn"].get_actor_location(); a = math.radians(S["yaw"]); cx = math.cos(a) * math.cos(math.radians(S["pitch"]))
    if cx > 0.05 and -950.0 < p.x and 4200.0 < p.y < 5700.0:
        S["arm_max"] = max(45.0, (p.x - 52.0 * math.sin(a) + 830.0) / cx)


def _setze_figur(S, ort, yaw):
    S["pawn"].set_actor_location_and_rotation(ort, unreal.Rotator(roll=0, pitch=0, yaw=yaw), False, True)
    S["yaw"] = yaw; S["pitch"] = -8.0
    S["pawn"].set_actor_hidden_in_game(False); S["cm"].set_movement_mode(unreal.MovementMode.MOVE_WALKING, 0)
    if not PR.get("weich") and not PR.get("gleiten"): S["pc"].set_view_target_with_blend(S["pawn"], 0.0, unreal.ViewTargetBlendFunction.VT_BLEND_LINEAR, 0.0, False)
    PR["modus"] = "frei"


def werbe_kamera(S, an):
    if an:
        PR["werbe_kam"] = kamera_holen(55.0)
        S["pc"].set_view_target_with_blend(PR["werbe_kam"], 0.0, unreal.ViewTargetBlendFunction.VT_BLEND_LINEAR, 0.0, False)
        PR["modus"] = "werbung"
    elif PR.get("modus") == "werbung":
        PR["modus"] = "frei"


def kamera_holen(fov):
    """die Startbildschirm-Kamera (Tag StartKamera) leihen: im Spiel unbenutzt; Lage/Brennweite merken, beim Ende zurück"""
    a = (unreal.GameplayStatics.get_all_actors_with_tag(PR["welt"], "StartKamera") or [None])[0]
    if a is None: raise RuntimeError("StartKamera fehlt")
    cine = isinstance(a, unreal.CineCameraActor)
    cc = a.get_cine_camera_component() if cine else a.camera_component
    if "kam_alt" not in PR:
        PR["kam_alt"] = (a, a.get_actor_location(), a.get_actor_rotation(),
                         cc.get_editor_property("current_focal_length") if cine else cc.get_editor_property("field_of_view"))
        try: PR["kam_pp"] = (cc.get_editor_property("post_process_blend_weight"), cc.get_editor_property("post_process_settings"))
        except Exception: PR["kam_pp"] = None
    # Die StartKamera hat manuelle Belichtung für Tageslicht (Bias -13,5): in der Kapsel ~10 Blenden zu dunkel, auch mit der Welt-
    # Belichtung blieb sie schwarz (Tester 10.12.). Darum eigene Auto-Belichtung (Histogramm, weiter Bereich): passt sich an
    # dunkle Kapsel wie sonnige Werbefahrt an.
    try:
        pp = cc.get_editor_property("post_process_settings")
        for k_, v_ in (("auto_exposure_method", unreal.AutoExposureMethod.AEM_HISTOGRAM), ("auto_exposure_bias", 0.7),
                       ("auto_exposure_min_brightness", -6.0), ("auto_exposure_max_brightness", 16.0),
                       ("auto_exposure_apply_physical_camera_exposure", False), ("auto_exposure_speed_up", 4.0), ("auto_exposure_speed_down", 4.0)):
            try: pp.set_editor_property("override_" + k_, True); pp.set_editor_property(k_, v_)
            except Exception as e: K.log("prolog Belichtung", k_, e)
        cc.set_editor_property("post_process_settings", pp); cc.set_editor_property("post_process_blend_weight", 1.0)
    except Exception as e: K.log("prolog Kamera-PP", e)
    if cine:
        try:
            sw = cc.get_editor_property("filmback").get_editor_property("sensor_width")
            cc.set_editor_property("current_focal_length", sw / (2 * math.tan(math.radians(fov) / 2)))
            fs = cc.get_editor_property("focus_settings"); fs.set_editor_property("focus_method", unreal.CameraFocusMethod.DISABLE)
            cc.set_editor_property("focus_settings", fs)
        except Exception as e: K.log("prolog Kamera", e)
    else:
        _f(cc.set_editor_property, "field_of_view", fov)
    return a


def kamera_zurueck():
    k = PR.pop("kam_alt", None)
    if not k: return
    a, p, r, f = k
    _f(a.set_actor_location_and_rotation, p, r, False, True)
    w = PR.pop("kam_pp", None)
    if w is not None:
        cc = a.get_cine_camera_component() if isinstance(a, unreal.CineCameraActor) else a.camera_component
        _f(cc.set_editor_property, "post_process_settings", w[1]); _f(cc.set_editor_property, "post_process_blend_weight", w[0])
    if isinstance(a, unreal.CineCameraActor): _f(a.get_cine_camera_component().set_editor_property, "current_focal_length", f)
    else: _f(a.camera_component.set_editor_property, "field_of_view", f)


def werbe_fahrt(t):
    """Kamerafahrt: tief über den Platz auf die Uhr zu, dann Aufstieg über die Dächer"""
    ort, rot = werbe_pose(t)
    PR["werbe_kam"].set_actor_location_and_rotation(ort, rot, False, True)


def werbe_pose(t):
    k = min(1.0, t / ST.WERBUNG_DAUER)
    e = k * k * (3 - 2 * k)
    a = math.radians(200 - 110 * e)
    r = 3200 - 2000 * math.sin(e * math.pi * 0.8)
    x = UHR[0] + math.cos(a) * r; y = UHR[1] + math.sin(a) * r
    z = 260 + 4200 * max(0.0, (k - 0.55) / 0.45) ** 1.6 + 120 * math.sin(t * 0.4)
    ziel_ = vec(UHR[0], UHR[1], 250 + 1500 * max(0.0, (k - 0.6) / 0.4))
    rot = unreal.MathLibrary.find_look_at_rotation(vec(x, y, z), ziel_)
    return vec(x, y, z), rot


def kiosk_finden(S):
    """Kiosk-Actor am Kröpcke (Name enthält 'kiosk'): Mitte der Bounds; Rückfall Arkade"""
    best = None; PR["kiosk_p"] = None
    for a in unreal.GameplayStatics.get_all_actors_of_class(PR["welt"], unreal.StaticMeshActor):
        if a.static_mesh_component and a.static_mesh_component.static_mesh and a.static_mesh_component.static_mesh.get_name().lower().startswith("citykiosk_innen"):
            try:                                                   # 15.12.: echter City-Kiosk mit Innenraum eingebaut -> dort spielt die Szene
                P = json.load(open(os.path.join(K.PROJ, "Import", "korrekturen", "citykiosk_innen_info.json"), encoding="utf-8"))["punkte_ue_cm"]
                PR["kiosk_p"] = P; PR["kiosk"] = vec(*P["eingang_mitte"]); PR["kiosk_r"] = 0.0; _haendler_hin(vec(*P["haendler_stand"]), P["yaw_haendler_zum_kunden"])
                K.log("prolog Kiosk: Innenraum"); return
            except Exception as e: K.log("prolog Kiosk innen", e); PR["kiosk_p"] = None
        n = (a.get_name() + " " + (a.static_mesh_component.static_mesh.get_name() if a.static_mesh_component and a.static_mesh_component.static_mesh else "")).lower()
        if "kiosk" in n and "arkade" not in n:
            o, e = a.get_actor_bounds(False)
            if e.length() < 4000 and (best is None or o.length() < best.length()): best = o; PR["kiosk_r"] = max(e.x, e.y); fuss = o.z - e.z
    if best is None: best = vec(-4500.0, 1200.0, 0.0); fuss = 100.0
    z = boden(best.x, best.y, fuss + 80.0)
    if z is None or z > fuss + 100.0: z = fuss
    PR["kiosk"] = vec(best.x, best.y, z)
    K.log("prolog Kiosk bei", round(best.x), round(best.y), round(z))


def _haendler_hin(ort, yaw):
    if not PR.get("haendler_a"):
        if HAENDLER_SPLAT and _riley_da("haendler"): PR["haendler_alt"] = PR["haendler"]; PR["haendler"] = K.modul("passanten").SPL.ROLLEN["haendler"][2]; PR["haendler_a"] = _riley_traeger(ort, yaw)
        else: PR["haendler_a"] = figur_npc(PR["haendler"], ort, yaw)
        K.log("prolog Händler", PR["haendler"])
    a = PR["haendler_a"]
    if a: PR["regie"] = dict(ort=ort, blick0=yaw, yaw0=a.get_actor_rotation().yaw, yaw=0.0, yaw_z=0.0, vor=0.0, vor_z=0.0)


def _kiosk_kamera(S):
    """Gespräch im Laden: ruhige Kamera neben dem Kopf der Figur, leicht von unten auf den Händler"""
    P = PR["kiosk_p"]; k = P["kunde_vor_theke"]; h = P["haendler_stand"]; w = math.radians(P["yaw_kunde_zur_theke"]); c, s = math.cos(w), math.sin(w)
    a = kamera_holen(58.0); o = vec(k[0] - c * 42 - s * 52, k[1] - s * 42 + c * 52, k[2] + 152.0); u = P["thekenplatte_uebergabe"]
    PR["kiosk_blick"] = [a, o, vec(h[0], h[1], h[2] + 150.0), vec(u[0], u[1], u[2] + 10.0), 0.0]; _kiosk_blick(0.0); _f(_punkte_figur, S, False)
    S["pc"].set_view_target_with_blend(a, 0.9, unreal.ViewTargetBlendFunction.VT_BLEND_EASE_IN_OUT, 2.0, False); PR["kiosk_kam"] = True


def _punkte_figur(S, an):
    """eigene Punktwolken-Figur zeigen/verstecken (in der Theken-Kamera ragten die Unterarme als dunkle Wolken ins Bild)"""
    sp = K.modul("splats"); G = sp.SP.get("gs", {}).get(S.get("figur")) if sp else None
    if G and G.get("komp") is not None: G["a"].set_actor_hidden_in_game(not an)
    S["mesh"].set_cast_hidden_shadow(True) if not an and hasattr(S["mesh"], "set_cast_hidden_shadow") else None


def _kiosk_blick(dt):
    """Blick auf den Händler; legt er das Gerät hin, wandert er für ein paar Sekunden auf die Theke"""
    b = PR.get("kiosk_blick")
    if not b or not b[0]: return
    z = 1.0 if PR.get("theke") and PR.get("t", 0.0) - PR.get("theke_t", 0.0) < 5.5 else 0.0
    b[4] += (z - b[4]) * min(1.0, dt * 2.2); g = b[4] * .82
    b[0].set_actor_location_and_rotation(b[1], unreal.MathLibrary.find_look_at_rotation(b[1], vec(*[getattr(b[2], q) + (getattr(b[3], q) - getattr(b[2], q)) * g for q in "xyz"])), False, True)


def _kiosk_fertig(S):
    if PR.pop("kiosk_blick", None): _f(_punkte_figur, S, True)
    for m in PR.pop("theke", None) or []: _f(zurueck, m)          # eingesteckt
    if PR.pop("kiosk_kam", None): S["pc"].set_view_target_with_blend(S["pawn"], 0.8, unreal.ViewTargetBlendFunction.VT_BLEND_EASE_IN_OUT, 2.0, False)
    setz("Gross", txt(ST.KIOSK_ERHALTEN), 0.9); PR["erhalten_t"] = 3.5; ziel("zurueck")
    try: K.INV["brille"] = True
    except Exception: pass
    (S.get("gesperrt") or set()).discard("brille")                 # ab jetzt: Scan (F), Brille (N), Code-Ansicht (Ö)
    am = K.modul("ausruestung")                                    # liegt eine Brille als Fundstück im Level, verlangt ausruestung.frei()
    if am and hasattr(am, "A"):                                    # "gefunden" (Tester 10.12.): Übergabe zählt als gefunden, nur im Speicher
        try: am.A.setdefault("gefunden", {})["brille"] = True
        except Exception as e: K.log("prolog Brille gefunden", e)
    sc = K.modul("scan")                                           # 14.12.: Enthüllung beim Aufsetzen (~2,4 s, Effekte-Agent)
    try:
        if sc and hasattr(sc, "enthuellen"): sc.enthuellen(S)
    except Exception as e: K.log("prolog enthuellen", e)
    PR["phase"] = "kiosk_aus"; PR["t"] = 0.0


def _datensturm_aufbau(S, zustand):
    """Welt setzt sich aus Punkten zusammen (datensturm voll an -> aus)"""
    we = PR["we"]; we.setzen(S, zustand)
    ds = K.modul("datensturm")
    if ds and ds.DS.get("ok"):
        ds.DS["an"] = 1.0; ds.DS["war_an"] = True; ds.DS["ziel"] = False


def _glitch(S):
    """der Crack zeigt kurz die echte Stadt durch: 0,12-0,25 s Smog + Flüstern"""
    we = PR["we"]; we.setzen(S, "real"); PR["glitch_aus"] = random.uniform(0.12, 0.25)
    hm = K.modul("hud")
    if hm: _f(hm.blitz)
    fl = _sz("fluestern", None) if PR.get("dialog") is None else None      # 17.12.: nie in ein laufendes Gespräch, der Satz kommt beim nächsten Glitch
    if fl: sagen(fl[0], fertig=fl[1])                              # der Reihe nach statt zufällig
    elif SZ is None and PR.get("dialog") is None and random.random() < 0.7:
        sagen([("STIMME", random.choice(ST.FLUESTERN))])


def _lichtsaeule(S):
    """ein anderer Spieler kommt an: Lichtsäule + Figur"""
    p = S["pawn"].get_actor_location()
    for _ in range(6):
        a = random.uniform(0, 2 * math.pi); r = random.uniform(900, 3200)
        x, y = p.x + math.cos(a) * r, p.y + math.sin(a) * r
        z = boden(x, y, p.z + 3000)
        if z is not None and abs(z - (p.z - 90)) < 600: break
    else:
        return
    if not PR.get("pool_frei", {}).get("figur") or not PR.get("pool_frei", {}).get("sm"): return     # Pool erschöpft: keine weitere Säule
    if len(PR["pool_frei"]["figur"]) < 2 + 2 * sum(1 for k_ in ("carlos_a", "fremder_a") if not PR.get(k_)): return   # Carlos/Fremder + Brillen freihalten
    s = mesh(None, vec(x, y, z), 0, ersatz="pr_zylinder", ersatz_skala=(0.7, 0.7, 60.0), kollision=False)
    mid = leucht_mid((0.75, 0.95, 1.0), 40.0)
    if mid: _f(s.static_mesh_component.set_material, 0, mid)
    f = figur_npc(random.choice([n for n in K.NAMEN if n not in (PR["ich"], "Mech")]), vec(x, y, z), random.uniform(0, 360))
    PR["lichtsaeulen"].append(dict(s=s, f=f, t=0.0))


def _kapsel_schritt(S, dt, ks):
    """Startszene: aufwachen -> werbung (im Fernseher, Luke zu) -> konto (E am Bildschirm) -> konto_zeigen -> frei (Mission 1)"""
    if ks == "aufwachen":
        if not PR.get("holo_vor"):                                   # Brillenansicht schon im Schwarzbild vorbereiten (sonst 0,8 s Ruck am Kiosk, 17.12.)
            hm = K.modul("holo"); PR["holo_vor"] = not hm or not hasattr(hm, "pkt_bereit") or bool(_f(hm.pkt_bereit, S))
        if PR.get("dialog") is None and PR["t"] > 1.0:
            PR["k_schritt"] = "werbung"; PR["wt"] = 0.0; PR["w_i"] = 0; PR["tv_q"] = []; PR["w_t0"] = time.time(); ziel("werbung_tv")
            if PR.get("we") and hasattr(PR["we"], "smog_pp"): _f(PR["we"].smog_pp, S, 0.0)   # sonst wäre auch das TV-Bild braun
    elif ks == "werbung":
        PR["wt"] = time.time() - PR.setdefault("w_t0", time.time()); wt = PR["wt"]     # Echtzeit wie die Sprache (Tester 11: 68 s statt 27 s)
        while PR["w_i"] < len(ST.WERBUNG) and ST.WERBUNG[PR["w_i"]][0] <= wt:
            t0, s_, stil = ST.WERBUNG[PR["w_i"]]; PR["w_i"] += 1
            if stil == "klein": setz("Klein", txt(s_))
            else: setz("Sprecher", ST.WERBUNG_SPRECHER); setz("Untertitel", txt(s_))
            PR.setdefault("tv_q", []).append(txt(s_))                 # Sprache nacheinander, nie abgeschnitten (Kleingedrucktes zuletzt)
        if PR.get("tv_q") and not spricht("tv"): stimme("TV", PR["tv_q"].pop(0), "tv", 0.85)
        if wt > ST.WERBUNG_DAUER and not spricht("tv") and not PR.get("tv_q"):
            setz("Untertitel", ""); setz("Sprecher", ""); setz("Klein", "")
            PR["k_schritt"] = "nach_werbung"; ziel(None)
            if PR.get("we") and hasattr(PR["we"], "smog_pp"): _f(PR["we"].smog_pp, S, 1.0)
            sagen(ST.NACH_WERBUNG, fertig=lambda: (PR.update(k_schritt="konto"), ziel("konto")))
    elif ks == "konto_zeigen":
        PR["konto_t"] += dt; n = int(PR["konto_t"] / 0.18)
        zeilen = [txt(z) for z in ST.KONTO]
        hm = K.modul("hud")                                       # 14.12.: Liquid-Glass-Panel (UI-Agent) statt Boot-Textfeld
        if hm and hasattr(hm, "glas_konto"): _f(hm.glas_konto, S, zeilen[:min(len(zeilen), n)])
        else: setz("Boot", chr(10).join(zeilen[:min(len(zeilen), n)]))
        if n >= len(zeilen) + 4 and not PR.get("konto_gesagt"):
            PR["konto_gesagt"] = True; sagen(ST.KONTO_GEDANKEN, fertig=lambda: _mission1(S))
    if PR.get("karte_t", 0) > 0:
        PR["karte_t"] -= dt
        if PR["karte_t"] <= 0: setz("Fortschritt", ""); setz("Klein", "")


def _konto_zeigen(S):
    PR["k_schritt"] = "konto_zeigen"; PR["konto_t"] = 0.0; PR["konto_gesagt"] = False; ziel(None); setz("Hinweis", "")


def _konto_zu(S):
    hm = K.modul("hud")
    if hm and hasattr(hm, "glas_konto"): _f(hm.glas_konto, S, None)


def _mission1(S):
    setz("Boot", ""); _konto_zu(S); a, b = ST.MISSION1
    setz("Fortschritt", txt(a)); setz("Klein", txt(b)); PR["karte_t"] = 5.0
    PR["k_schritt"] = "frei"; ziel("kapsel")
    snd = K.modul("sound")
    try:
        if snd and hasattr(snd, "ui"): snd.ui("fund")
    except Exception: pass


def menue_tick(S, dt):              # 17.12.: mitten im Prolog ins Menü zurück -> Zielanzeige und Untertitel nicht über dem Menü stehen lassen
    if not PR.get("ui"): return
    for n in ("Hinweis", "Ziel", "Untertitel", "Sprecher", "Klein", "Gross", "Ticker", "Durchsage", "Fortschritt"):
        if PR.get("ui_text", {}).get(n): setz(n, "")


def _pause_stimmen(an):
    """17.12.: Pausemenü im Prolog: laufende Sprachaufnahmen anhalten / weiterlaufen lassen"""
    if PR.get("st_pausiert", False) == an: return
    PR["st_pausiert"] = an
    for c in list(PR.get("st_kanal", {}).values()):
        try: c.set_paused(an)
        except Exception: pass
    if PR.get("ui"): _f(PR["ui"].set_render_opacity, 0.0 if an else 1.0)      # Untertitel/Hinweise nicht über dem Pausemenü


def tick(S, dt):
    if S.get("menue"): return
    hm_ = K.modul("hud")
    if hm_ and hm_.H.get("pause"): _pause_stimmen(True); return     # Pausemenü offen: Prolog steht (er zählt sonst in Echtzeit weiter)
    _pause_stimmen(False)
    w_ = S.pop("prolog_wunsch", None)
    if w_ == "an": PR["wunsch"] = True
    elif w_ == "aus" and PR.get("offen") and NA: _f(NA.weiter, S)                          # Menü aus der Smog-Welt: bleibt die Smog-Welt
    elif w_ == "aus" and PR.get("phase") not in (None, "fertig") and not PR.get("aus"): ende(S)      # mitten im Prolog ins Menü zurück und dann BEREIT: freies Spiel
    if PR.get("wunsch"):                                           # immer von vorn, auch wenn er schon lief
        hm = K.modul("hud")
        if hm and hm.H.get("phase") in ("spielstart", "spiel", "prolog") and "w" in hm.H: PR.pop("wunsch"); beginnen(S)
        return
    if PR.get("offen") and NA: _nachher(S, dt); return
    if PR.get("aus"): return
    if PR.get("phase") is None:
        hm = K.modul("hud")
        if hm and hm.H.get("phase") in ("spielstart", "spiel") and "w" in hm.H:
            beginnen(S)
        return
    PR["t"] += dt; PR["t_ges"] += dt; t = PR["t"]; ph = PR["phase"]; we = PR["we"]
    if ph in ("dach", "wach_dach") and t < 3.0 and PR.get("kf") != (ph, int(t * 3)): PR["kf"] = (ph, int(t * 3)); kamera_frei()
    if ph == "laden":
        S["ui_sperre"] = True
        if pool_bereit(): _nach_laden(S)
        elif t > 120.0: K.log("prolog: Pool-Level lädt nicht, Abbruch"); ende(S)      # 17.12.: 20 s reichten nicht, wenn Werbung/Glas noch laden
        return
    S["ui_sperre"] = PR.get("modus") != "frei" or ph in ("werbung", "ende")
    if PR.get("gleiten") and NA: NA.gleiten_tick(S, dt)
    # Überspringen
    if K.unten(TASTE_SKIP):
        PR["skip_t"] += dt; setz("Hinweis", "SKIPPING PROLOGUE …")
        if PR["skip_t"] > 1.5: _schluss(S, True); return
    elif PR["skip_t"] > 0: PR["skip_t"] = 0.0; setz("Hinweis", "")
    dialog_tick(dt); _sz("tick", None, S, dt)
    if PR.get("blende_ziel") is not None:
        b = PR["blende"] + max(-dt / 0.8, min(dt / 0.8, PR["blende_ziel"] - PR["blende"])); blende(b, PR.get("blende_farbe", (0, 0, 0)))
        if abs(b - PR["blende_ziel"]) < 1e-3: PR["blende_ziel"] = None
    if PR.get("modus") == "kapsel": kapsel_blick(dt)
    if S.get("sonder") == "leiter" and ph not in ("dach", "wach_dach"): _f(_leiter_aus, S, False)   # Phase gewechselt: Leiter loslassen
    tv_tick(dt)
    _f(_npc_brillen_tick); _f(_holo_reaktion, S)
    if PR.get("erhalten_t", 0) > 0:
        PR["erhalten_t"] -= dt
        if PR["erhalten_t"] <= 0: setz("Gross", "")

    if ph == "werbung":
        if t < 0.2: blende(1.0)
        elif t < 2.0: blende(1.0 - (t - 0.2) / 1.8)
        werbe_fahrt(t)
        for (t0, s, stil) in ST.WERBUNG:
            if t0 <= t < t0 + 0.05 and PR.get("w_last") != (t0, stil):
                PR["w_last"] = (t0, stil)
                setz({"gross": "Gross", "klein": "Klein", "logo": "Logo"}[stil], txt(s))
                if stil == "gross": setz("Logo", "")
                PR.setdefault("tv_q", []).append(txt(s))
        if PR.get("tv_q") and not spricht("tv"): stimme("TV", PR["tv_q"].pop(0), "tv", 0.85)
        for n, (t_aus) in (("Gross", 4.2),):
            pass
        if t > ST.WERBUNG_DAUER - 1.2: blende((t - (ST.WERBUNG_DAUER - 1.2)) / 1.2)
        if (t > ST.WERBUNG_DAUER and not spricht("tv") and not PR.get("tv_q")) or K.gedrueckt("Enter"):
            stimme_stop("tv"); PR.pop("tv_q", None)
            springe(S, "kapsel"); PR["blende_ziel"] = 0.0
    elif ph in ("kapsel", "login", "wach"):
        if PR["blende"] >= 1.0 and PR.get("blende_ziel") is None and t > 0.4: PR["blende_ziel"] = 0.0
        ks = PR.get("k_schritt", "frei") if ph == "kapsel" else "frei"
        if ph == "kapsel": _kapsel_schritt(S, dt, ks); ks = PR.get("k_schritt", "frei")
        frei = {"kapsel": ("tv", "fenster", "schlauch", "luke"), "login": ("geraet", "tv", "fenster", "schlauch"), "wach": ("fenster", "luke")}[ph]
        d = {k: v for k, v in kapsel_dinge().items() if k in frei}
        z = kapsel_ziel(d) if (PR.get("dialog") is None or ks == "werbung") else None
        hin = ST.KAPSEL_DINGE.get(z, ("", ""))[0] if z else ""
        if ph == "kapsel" and ks != "frei":
            hin = {"luke": "HATCH LOCKED", "tv": "E · BALANCE" if ks == "konto" else ""}.get(z, "" if ks in ("werbung", "aufwachen") else hin)
        if PR.get("sperr_t", 0) > 0:
            PR["sperr_t"] -= dt; hin = txt(ST.LUKE_ZU) if ks in ("werbung", "aufwachen") else "HATCH LOCKED · CHECK YOUR BALANCE FIRST"
        if ph == "login" and (z == "geraet" or (z == "schlauch" and not PR.get("bett"))): hin = "E · PUT ON " + txt("{GERAET}")
        if ph == "wach" and z == "luke": hin = "E · OPEN HATCH"
        setz("Hinweis", hin)
        tk = [x for x in txt(ST.WACH_TICKER if ph == "wach" else ST.KAPSEL_TICKER).split(" · ") if x.strip()]      # Meldung für Meldung: die ganze Zeile ragte über den Fernseher
        setz("Ticker", tk[int(time.time() / 2.6) % len(tk)] if z == "tv" and tk else "")
        if z and K.gedrueckt(TASTE_E) and ph == "kapsel" and ks != "frei":
            if z == "luke": PR["sperr_t"] = 2.2
            elif z == "tv" and ks == "konto": _konto_zeigen(S)
            elif z in ("fenster", "schlauch") and ks == "konto" and PR.get("dialog") is None: sagen([ST.KAPSEL_DINGE[z][1]])
        elif z and K.gedrueckt(TASTE_E) and PR.get("dialog") is None:
            if ph == "kapsel" and z == "luke": _luke_auf(S, "dach")
            elif ph == "login" and (z == "geraet" or (z == "schlauch" and not PR.get("bett"))): PR["phase"] = "boot"; PR["t"] = 0.0; setz("Hinweis", "")
            elif ph == "wach" and z == "luke": _luke_auf(S, "wach_dach")
            else: sagen([ST.KAPSEL_DINGE[z][1]])
    elif ph == "luke":
        if NA and PR.get("ausstieg"):                               # 17.12.: eine Bewegung von der Ich-Sicht in die Schulteransicht
            NA.luke(t / 0.5)
            if not NA.hinaus(S, t): return
            PR["gleiten"] = True; nach = PR.get("luke_nach", "dach"); springe(S, "dach" if nach == "wach_dach" else nach); NA.gleiten_an(S)
            if nach == "wach_dach": ziel("wach"); PR["phase"] = "wach_dach"; PR["dialog"] = None; setz("Untertitel", ""); stimme_stop("dialog")
            return
        k = min(1.0, t / 0.7); k = k * k * (3 - 2 * k)
        if PR.get("luke"): _f(PR["luke"].set_actor_rotation, unreal.Rotator(roll=0, pitch=95 * k, yaw=PR["kapsel_yaw"]), False)
        _f(_aussteigen_tick, S, t)
        if t > 1.8 or (t > 0.9 and not PR.get("ausstieg")):
            if PR.get("ausstieg"): PR["weich"] = 0.9                         # weiche Überblendung Kapselkamera -> Figur (kein Schnitt)
            nach = PR.get("luke_nach", "dach")
            if nach == "wach_dach":
                springe(S, "dach"); ziel("wach"); PR["phase"] = "wach_dach"; PR["dialog"] = None; setz("Untertitel", ""); stimme_stop("dialog")
            else:
                springe(S, nach)
    elif ph == "dach":
        _f(_dach_kamera, S)
        p = S["pawn"].get_actor_location(); l = PR["lift_o"]; dist = math.hypot(p.x - l.x, p.y - l.y)
        lh = _f(_leiter_tick, S, dt)
        if lh is not None: setz("Hinweis", lh)
        elif p.z < l.z - 400 and PR.get("dach_start"):                      # vom Dach gefallen: zurück an die Luke
            _setze_figur(S, *PR["dach_start"]); sagen(["Not that way. The lift."])
        elif dist < 150 and abs(p.z - l.z) < 260:
            setz("Hinweis", "E · FREIGHT LIFT")
            if K.gedrueckt(TASTE_E): springe(S, "lift")
        else: setz("Hinweis", "" if _zielpunkt() else "FREIGHT LIFT  %d M" % max(1, round(dist / 100.0)))
        if PR.get("lift_licht"): _f(PR["lift_licht"].light_component.set_intensity, 30.0 * (0.55 + 0.45 * math.sin(PR["t"] * 4.0)))
    elif ph == "lift":
        rest = PR["lift_z0"] - PR.get("lift_s", 0.0) - PR["lift_unten"]          # 16.12.: anfahren und abbremsen statt Ruck
        v = min(LIFT_V, PR.get("lift_v", 0.0) + LIFT_AN * dt, 30.0 + math.sqrt(2.0 * LIFT_AB * max(0.0, rest))) if t > 1.0 else 0.0
        PR["lift_v"] = v; z = max(PR["lift_unten"], PR["lift_z0"] - PR.get("lift_s", 0.0) - v * dt)
        _lift_stellen(PR["lift_z0"] - z)
        hh = K.hh(); lo = PR["lift_o"]
        w = min(1.0, t / 0.9); w = w * w * (3 - 2 * w); p0 = PR.get("lift_p0") or lo          # weich in die Mitte statt Sprung
        S["pawn"].set_actor_location(vec(p0.x + (lo.x - p0.x) * w, p0.y + (lo.y - p0.y) * w, z + 12 + hh), False, True)
        S["cm"].set_movement_mode(unreal.MovementMode.MOVE_FLYING, 0); _halt(S)
        if z <= PR["lift_unten"] + 1:
            S["cm"].set_movement_mode(unreal.MovementMode.MOVE_WALKING, 0); springe(S, "smog")
    elif ph == "smog":
        k = PR["kiosk"]; p = S["pawn"].get_actor_location(); dist = math.hypot(p.x - k.x, p.y - k.y) / 100.0
        setz("Hinweis", "KIOSK  %d M" % dist if dist > 6 and not _zielpunkt() else "")
        if PR.get("kiosk_p"):                                      # erst zur Tür, drinnen bis vor die Theke
            kv = PR["kiosk_p"]["kunde_vor_theke"]
            if dist < 3.0: PR["kiosk"] = vec(*kv)
            if math.hypot(p.x - kv[0], p.y - kv[1]) < 190.0 and abs(p.z - kv[2]) < 200.0 and _sz("weiter", True, "kiosk", 5.0): springe(S, "kiosk")
        elif dist < (PR.get("kiosk_r", 100.0) + 290.0) / 100.0: springe(S, "kiosk")
    elif ph == "kiosk":
        if PR.get("kiosk_halt"):
            k_ = min(1.0, t / 0.6); a_, b_ = PR.get("kiosk_von", PR["kiosk_halt"]), PR["kiosk_halt"]
            _f(S["pawn"].set_actor_location, vec(a_.x + (b_.x - a_.x) * k_, a_.y + (b_.y - a_.y) * k_, a_.z + (b_.z - a_.z) * k_), False, True); _halt(S)
        if PR.get("kiosk_licht"): _f(PR["kiosk_licht"].light_component.set_intensity, 160.0 * (0.25 if t < 2.0 and int(t * 13) % 4 == 1 else 1.0))
        _f(_regie_tick, dt); _f(_kiosk_blick, dt)
    elif ph == "kiosk_aus":                                        # ein paar Sekunden zum Ausprobieren der Brille
        setz("Hinweis", "F · SCAN    N · GLASSES    Ö · CODE VIEW" if t < 8.0 else "")
        if _sz("kiosk_aus_ende", t > 8.5, t) or PR.get("ka_t"): PR.setdefault("ka_t", t)      # erst, wenn beide Sätze zur Brille gefallen sind (höchstens 19 s)
        if PR.get("ka_t") and PR.get("blende_ziel") is None and PR["blende"] < 1: PR["blende_ziel"] = 1.0
        if PR.get("ka_t") and t > PR["ka_t"] + 1.1: PR.pop("ka_t"); setz("Hinweis", ""); springe(S, "login")
    elif ph == "boot":
        n = int(t / 0.9); _f(_geraet_nehmen, t)
        setz("Boot", "\n".join(("" if i_ in (4, 5) and n - i_ < 2 and int(t * 11) % 3 == 0 else txt(z)) for i_, z in enumerate(ST.BOOT[:min(n + 1, len(ST.BOOT))])))
        PR["wackeln"] = min(0.4, t * 0.06)
        if t > len(ST.BOOT) * 0.9 + 0.6 and PR.get("blende_ziel") is None and PR["blende"] < 1:
            PR["blende_farbe"] = (1, 1, 1); PR["blende_ziel"] = 1.0
        if t > len(ST.BOOT) * 0.9 + 1.8:
            setz("Boot", ""); springe(S, "virtuell"); PR["blende_ziel"] = 0.0
    elif ph == "virtuell" or ph == "uhr":
        if PR.get("glitch_aus") is not None:
            PR["glitch_aus"] -= dt
            if PR["glitch_aus"] <= 0: we.setzen(S, "virtuell"); PR["glitch_aus"] = None
        PR["glitch_n"] -= dt
        if PR["glitch_n"] <= 0 and t > 5: _glitch(S); PR["glitch_n"] = random.uniform(9, 20)
        if ph == "virtuell" and len(PR["lichtsaeulen"]) < 8 and random.random() < dt * 0.5: _lichtsaeule(S)
        for ls in PR.get("lichtsaeulen", []):
            ls["t"] += dt; k = max(0.0, 1.0 - ls["t"] / 2.2)
            if ls.get("s"): _f(ls["s"].set_actor_scale3d, vec(0.7 * k + 0.01, 0.7 * k + 0.01, 60.0))
            if k <= 0 and ls.get("s"): zurueck(ls["s"]); ls["s"] = None
        if ph == "virtuell" and _sz("virtuell_ende", t > 22.0 and PR.get("dialog") is None, S, t): springe(S, "uhr")
        if ph == "uhr":
            p = S["pawn"].get_actor_location(); c = PR["carlos_a"].get_actor_location() if PR.get("carlos_a") else vec(*UHR, 0)
            dist = math.hypot(p.x - c.x, p.y - c.y) / 100.0
            if PR.get("uhr_dialog") is None:
                setz("Hinweis", "KRÖPCKE CLOCK  %d M" % dist if dist > 4 else "")
                if dist < 3.5 and _sz("weiter", True, "uhr", 3.5):
                    PR["uhr_dialog"] = True
                    sagen(ST.UHR, fertig=lambda: (PR.update(uhr_fertig=PR["t"])))
            elif PR.get("uhr_fertig") is None:                         # 17.12. Sicherung: Gespräch weg, aber nicht als fertig gemeldet
                PR["uhr_still"] = PR.get("uhr_still", 0.0) + dt if PR.get("dialog") is None else 0.0
                if PR["uhr_still"] > 1.5: PR["uhr_still"] = 0.0; PR["uhr_fertig"] = PR["t"]; K.log("prolog Uhr: Gespräch ging verloren, weiter")
            else:
                if PR.get("uhr_flacker") is None and PR["t"] - PR["uhr_fertig"] > 1.2 and PR.get("dialog") is None:
                    PR["uhr_flacker"] = PR["t"]; holo_flacker_zwingen(S, 1.3)      # 14.12.: Carlos merkt den Blick sicher
                fertig_ = "CARLOS" in PR.get("hf_reagiert", ()) or (PR.get("uhr_flacker") is not None and PR["t"] - PR["uhr_flacker"] > 8.0)
                if fertig_ and PR.get("dialog") is None and PR["t"] - PR["uhr_fertig"] > 3.0 and _sz("uhr_ende", True):
                    springe(S, "tuer")
    elif ph == "tuer":
        # Durchsage: nächste Zeile nach 3,4 s oder wenn die Aufnahme durch ist (10.12.: Stimme der KI)
        if t > 1.0 and PR.get("tuer_2") is None and time.time() >= PR.get("durch_n", 0.0):
            i = PR["durch_i"] + 1
            if i < len(ST.DURCHSAGE):
                PR["durch_i"] = i; setz("Durchsage", txt(ST.DURCHSAGE[i])); setz("Klein", "— " + txt("{KI}"))
                hm = K.modul("hud")
                if hm: _f(hm.blitz)
                dv = stimme("KI", txt(ST.DURCHSAGE[i]), "durchsage")
                PR["durch_n"] = time.time() + max(3.4, (dv or 0.0) + 0.7)
            else: PR["durch_fertig"] = True
        if PR.get("durch_fertig") and PR.get("tuer_2") is None:
            PR.pop("durch_fertig", None)
            setz("Durchsage", ""); setz("Klein", ""); PR["tuer_2"] = t
            _fremder(S)
            sagen(ST.TUER)
        if PR.get("tuer_2") is not None:
            _fremder_tick(S, dt)
    elif ph == "abmelden":
        if K.unten(TASTE_AB):
            PR["ab"] += dt
            hm = K.modul("hud")
            if random.random() < dt * 6 and hm: _f(hm.blitz)
            if random.random() < dt * 3: we.setzen(S, "real" if random.random() < 0.5 else "virtuell")
        else:
            PR["ab"] = max(0.0, PR["ab"] - dt * 0.8)
            if we.WE.get("zustand") != "virtuell": we.setzen(S, "virtuell")
        k = PR["ab"] / 4.0
        if k > 0:
            j = min(len(ST.ABMELDEN) - 1, int(k * len(ST.ABMELDEN)))
            setz("Fortschritt", "%s   %d %%" % (txt(ST.ABMELDEN[j]), int(min(1.0, k) * 100)))
        else: setz("Fortschritt", txt(ST.ABMELDEN[0]) if t > 1.0 else "")
        if k >= 1.0:
            setz("Fortschritt", ""); PR["blende_farbe"] = (0, 0, 0); blende(1.0)
            _lichtsaeulen_weg()
            for n in ("carlos_a", "fremder_a"):
                if PR.get(n): _f(PR[n].set_actor_hidden_in_game, True)
            springe(S, "wach")
    elif ph == "wach_dach":
        _f(_dach_kamera, S); nb = PR.get("nachbar"); p = S["pawn"].get_actor_location()
        lh = _f(_leiter_tick, S, dt); setz("Hinweis", lh or "")
        if nb:
            l = nb["led"].get_actor_location()
            if math.hypot(p.x - l.x, p.y - l.y) < 260 and PR.get("rot_gesehen") is None:
                PR["rot_gesehen"] = t; sagen([ST.NACHBAR_ROT])
        dk = K.modul("dachkapseln"); rt = PR.get("rot_gesehen")
        if rt is not None and dk and dk.DK.get("gruppen"):         # 15.12.: ein Lämpchen nach dem anderen, dann die ganze Stadt
            if PR.get("welle_t") is None and t - rt > 2.6 and PR.get("dialog") is None:
                PR["welle_t"] = t; dk.welle(S); PR["welle_eigen"] = sorted(PR.get("kapseln", {}).values(), key=lambda q: abs(q["u"]) + 10 * q["k"])
            if PR.get("welle_t") is not None:
                w_ = t - PR["welle_t"]; E_ = PR.get("welle_eigen") or []
                while E_ and (PR.get("welle_n", 0)) * 0.09 < w_:
                    q = E_.pop(0); PR["welle_n"] = PR.get("welle_n", 0) + 1
                    if q.get("mid"):
                        for n_ in ("Glutfarbe", "Farbe"): q["mid"].set_vector_parameter_value(n_, unreal.LinearColor(1.0, 0.05, 0.02, 1))
                if w_ > 2.2 and not PR.get("welle_sag") and PR.get("dialog") is None: PR["welle_sag"] = True; sagen(ST.WELLE)
                if w_ > 8.5 and PR.get("dialog") is None: _schluss(S)
        elif rt is not None and t - rt > 4.5 and PR.get("dialog") is None:
            _schluss(S)
        if t > 75: _schluss(S)
    elif ph == "ende":
        if t > 5.0 or (t > 1.5 and K.gedrueckt("Enter")): ende(S)


def _luke_auf(S, nach):
    PR["phase"] = "luke"; PR["t"] = 0.0; PR["luke_nach"] = nach; setz("Hinweis", "")
    _f(_aussteigen_vorbereiten, S)


def _catmull(P, s):
    """Catmull-Rom durch die Punkte P (Vektoren), s 0..1 gleichmäßig über die Abschnitte"""
    n = len(P) - 1; x = max(0.0, min(0.9999, s)) * n; i = int(x); u = x - i
    p0, p1, p2, p3 = P[max(0, i - 1)], P[i], P[i + 1], P[min(n, i + 2)]
    def k(a, b, c, d): return 0.5 * (2 * b + (-a + c) * u + (2 * a - 5 * b + 4 * c - d) * u * u + (-a + 3 * b - 3 * c + d) * u * u * u)
    return vec(k(p0.x, p1.x, p2.x, p3.x), k(p0.y, p1.y, p2.y, p3.y), k(p0.z, p1.z, p2.z, p3.z))


def _aussteigen_vorbereiten(S):
    """Ausstieg ohne Zwischensequenz (Luca 10.12.): die Luke klappt auf, die Ich-Kamera kriecht durch die Luke hinaus und richtet
    sich draußen auf; dann übernimmt die Spielfigur (Blick weg von der Kapsel) mit weicher Kamera-Überblendung."""
    P = PR["kp"]; kam = PR.get("kam")
    if kam is None: return
    r = k_richt((1, 0, 0)) if P["luke"][0] > 0 else k_richt((-1, 0, 0))
    lb = k_welt(P["luke_blick"]); a0 = kam.get_actor_location(); r0 = kam.get_actor_rotation()
    zb = None
    for d_ in (200.0, 150.0, 120.0):                                    # Boden vor der Luke (Dach oder Steg)
        q = vec(lb.x + r.x * d_, lb.y + r.y * d_, lb.z)
        zb = boden(q.x, q.y, lb.z + 60.0, 500.0)
        if zb is not None: break
    if zb is None: zb = PR["kapsel_o"].z - 15.0
    aus = vec(lb.x + r.x * d_, lb.y + r.y * d_, zb)
    l_ = k_richt((0, 1, 0)); li = PR.get("lift_o")                     # 15.12.: Blick an der Kapselreihe entlang Richtung Aufzug, sonst steht die Kamera in der Kapselwand
    if li and (li.x - aus.x) * l_.x + (li.y - aus.y) * l_.y < 0: l_ = vec(-l_.x, -l_.y, 0)
    blick = math.degrees(math.atan2(l_.y + r.y * .25, l_.x + r.x * .25))
    pts = [a0, vec(lb.x - r.x * 40, lb.y - r.y * 40, lb.z - 4), vec(lb.x + r.x * 35, lb.y + r.y * 35, lb.z - 4),
           vec(aus.x, aus.y, zb + 165.0)]
    PR["ausstieg"] = dict(pts=pts, y0=r0.yaw, p0=r0.pitch, yaw=blick, fuss=aus)
    PR["modus"] = "aussteigen"; setz("Ticker", "")
    _f(koerper, False)


def _aussteigen_tick(S, t):
    """Kamerafahrt durch die Luke (Spieler behält die Maus für kleine Blickänderungen)"""
    A_ = PR.get("ausstieg"); kam = PR.get("kam")
    if not A_ or kam is None: return
    s = max(0.0, min(1.0, (t - 0.3) / 1.5)); e = s * s * (3 - 2 * s)
    p = _catmull(A_["pts"], e)
    kd = max(0.0, min(1.0, s / 0.55)); kd = kd * kd * (3 - 2 * kd)
    dy = ((A_["yaw"] - A_["y0"] + 180.0) % 360.0) - 180.0
    pc = PR["pc"]; mx, my = pc.get_input_mouse_delta(); mf = K.maus_faktor() if hasattr(K, "maus_faktor") else 1.0
    A_["my"] = A_.get("my", 0.0) + mx * mf * K.P["sens"] * 0.5; A_["mp"] = max(-25.0, min(25.0, A_.get("mp", 0.0) + my * mf * K.P["sens"] * 0.5))
    pit = A_["p0"] + (-6.0 - A_["p0"]) * kd + 4.0 * math.sin(math.pi * min(1.0, s / 0.6)) * (1 - kd)
    kam.set_actor_location_and_rotation(p, unreal.Rotator(roll=0, pitch=pit + A_["mp"], yaw=A_["y0"] + dy * kd + A_["my"]), False, True)


def zeitlupe(k):
    """globale Zeitdehnung (1.0 = normal); Sprachzeilen laufen nach Echtzeit weiter"""
    if abs(PR.get("zl", 1.0) - k) < 1e-3 and k == 1.0 and not PR.get("zl_gesetzt"): return
    w = PR.get("welt") or (K.S or {}).get("welt")
    if w is None: return
    _f(unreal.GameplayStatics.set_global_time_dilation, w, k); PR["zl"] = k; PR["zl_gesetzt"] = k != 1.0


def _fremder_ort(a):
    """Lage des Fremden: im Ragdoll die Wirbelsäule (die Actor-Lage hinkt sonst hinterher)"""
    try:
        c = a.skeletal_mesh_component
        if c.is_simulating_physics(): return c.get_socket_location("spine_002")
    except Exception: pass
    return a.get_actor_location()


def _ragdoll(a, f):
    """Fremden als Ragdoll über die Kante stoßen; erst ohne Kollision (sonst bleibt er auf dem Dach liegen), Rückgabe: simuliert er?"""
    try:
        c = a.skeletal_mesh_component
        sk = c.get_skinned_asset()
        try: pa = sk.get_editor_property("physics_asset")
        except Exception: pa = "?"
        _f(c.play_animation, K.V.get((PR.get("fremder_wer", "Mo"), "Stumble")) or K.V.get(("Mo", "Stumble")), False)
        a.set_actor_enable_collision(True)
        c.set_collision_profile_name("Ragdoll")
        c.set_collision_enabled(unreal.CollisionEnabled.QUERY_AND_PHYSICS)
        c.set_collision_response_to_all_channels(unreal.CollisionResponseType.ECR_IGNORE)
        c.set_all_bodies_simulate_physics(True); c.set_simulate_physics(True)
        vx, vy = f["vx"] * 0.9, f["vy"] * 0.9; L = max(1.0, math.hypot(vx, vy))
        c.set_all_physics_linear_velocity(vec(vx, vy, 190.0), False)                    # kleiner Absprung nach vorn
        c.set_all_physics_angular_velocity_in_degrees(vec(-vy / L * 110.0, vx / L * 110.0, 25.0), False)   # kippt vornüber
        ok = c.is_simulating_physics()
        K.log("prolog: Sturz als Ragdoll", ok, "PhysicsAsset", pa.get_name() if hasattr(pa, "get_name") else pa)
        if not ok: _ragdoll_aus(a)
        return ok
    except Exception as e:
        K.log("prolog: Ragdoll geht nicht, Rückfall", e); _ragdoll_aus(a); return False


def _ragdoll_tick(S, a, f):
    c = a.skeletal_mesh_component; q = _fremder_ort(a); jetzt = time.time()
    if not f.get("kollision") and q.z < f["dach_z"] - 250.0:        # unter der Dachkante: wieder mit der Welt kollidieren, schlägt auf der Straße auf
        _f(c.set_collision_response_to_all_channels, unreal.CollisionResponseType.ECR_BLOCK)
        _f(c.set_collision_response_to_channel, unreal.CollisionChannel.ECC_PAWN, unreal.CollisionResponseType.ECR_IGNORE)
        f["kollision"] = True
    if f.get("auf_t") is None and (q.z < f["boden"] + 60.0 or jetzt - f["rt0"] > 10.0):
        f["auf_t"] = jetzt; zeitlupe(0.55)                          # Aufprall: Zeitlupe läuft aus
        K.log("prolog: Aufprall nach %.1f s Echtzeit" % (jetzt - f["rt0"]), round(q.z), "Boden", round(f["boden"]))
    if f.get("auf_t") is not None and jetzt - f["auf_t"] > 1.4:
        zeitlupe(1.0); _ragdoll_aus(a); _fremder_weg(S, a, f)


def _ragdoll_aus(a):
    """Physik beenden, Kollision wie im Pool (aus); für Nicht-Figuren ohne Wirkung"""
    try: c = a.skeletal_mesh_component
    except Exception: return
    try:
        if c.is_simulating_physics() or c.get_collision_profile_name() == "Ragdoll":
            c.set_simulate_physics(False); c.set_all_bodies_simulate_physics(False)
            c.set_collision_response_to_all_channels(unreal.CollisionResponseType.ECR_BLOCK)
            c.set_collision_profile_name("NoCollision"); a.set_actor_enable_collision(False)
    except Exception: pass


def _fremder_weg(S, a, f):
    f["weg"] = True; f["weg_t"] = f["t"]
    _f(a.set_actor_hidden_in_game, True)
    hm = K.modul("hud")
    if hm: _f(hm.blitz)
    PR["we"].setzen(S, "real"); PR["glitch_aus"] = 0.4
    sc = K.modul("scan")                                           # 14.12.: Mos Sturz nutzt die Brille ab
    try:
        if sc and hasattr(sc, "verschleiss_plus"): sc.verschleiss_plus(S, 0.05)
    except Exception as e: K.log("prolog verschleiss_plus", e)
    sagen(ST.NACH_STURZ, fertig=lambda: springe(S, "abmelden"))


def _fremder(S):
    x, y = FREMDER_ORT; z = boden(x, y)
    if z is None: z = 500.0
    wer = "Mo" if "Mo" not in (PR["ich"], PR["carlos"]) else random.choice([n for n in ("Luca2", "Luca1") if n not in (PR["ich"], PR["carlos"])])
    PR["fremder_wer"] = wer
    PR["fremder_a"] = figur_npc(wer, vec(x, y, z), 90.0)   # Mo stürzt sich vom Dach (Luca 10.12.); schaut nach Norden zur Uhr
    PR["fremder"] = dict(z=z, v=0.0, fall=False, t=0.0, weg=False)


def _fremder_tick(S, dt):
    f = PR.get("fremder"); a = PR.get("fremder_a")
    if not f or not a: return
    f["t"] += dt
    S["blick_frei"] = (3.5 < f["t"] < 15.5 or f["fall"]) and not f["weg"]   # Kamera darf steiler hoch (Kante ~50° über dem Spieler, Tester 9)
    if (3.5 < f["t"] < 15.5 or f["fall"]) and not f["weg"]:         # Blick sanft zum Fremden ziehen (auch im ganzen Fall), sonst verpasst man den Sturz
        try:
            p = S["pawn"].get_actor_location(); q = _fremder_ort(a)
            zy = math.degrees(math.atan2(q.y - p.y, q.x - p.x)); dy = ((zy - S["yaw"] + 180.0) % 360.0) - 180.0
            zp = math.degrees(math.atan2(q.z - p.z, max(1.0, math.hypot(q.x - p.x, q.y - p.y)))) - 5.0
            k = min(1.0, dt * 1.1); S["yaw"] += dy * k; S["pitch"] += (max(-20.0, min(45.0, zp)) - S["pitch"]) * k
        except Exception: pass
    if PR.get("dialog") is None and f["t"] > 2.0: f.setdefault("still_t", f["t"])
    if not f["fall"] and (f["t"] > f.get("still_t", 1e9) + 0.4 or f["t"] > 15.0):      # 0,4 s nach seiner Zeile (15.12., vorher fest 7,5 s)
        q = a.get_actor_location(); ox, oy = FREMDER_FALL[0] - q.x, FREMDER_FALL[1] - q.y     # über die Kante, frei auf die Straße
        f["fall"] = True; f["boden"] = boden(q.x + ox, q.y + oy, 300.0) or 0.0      # bis auf die Straße
        f["vx"], f["vy"] = ox / 0.7, oy / 0.7                        # Absprung über die Kante in 0,7 s statt seitlich zu teleportieren (Tester 10: schwebte)
        f["dach_z"] = q.z
        if _ragdoll(a, f):                                           # echte Physik (SK_*_PhysicsAsset) statt Starrkörper (Luca 10.12.)
            f["rag"] = True; f["rt0"] = time.time(); zeitlupe(ZEITLUPE)
    if f.get("rag") and not f["weg"]:
        _ragdoll_tick(S, a, f)
    elif f["fall"] and not f["weg"]:
        f["v"] += 981 * dt; p = a.get_actor_location(); nz = p.z - f["v"] * dt
        if f.get("vx") is not None:
            lx, ly = FREMDER_FALL[0] - p.x, FREMDER_FALL[1] - p.y
            ld = math.hypot(lx, ly)
            if ld < 2.0: f["vx"] = None
            else:
                st = min(1.0, math.hypot(f["vx"], f["vy"]) * dt / ld); p = vec(p.x + lx * st, p.y + ly * st, p.z)
        if nz <= f["boden"]:
            _fremder_weg(S, a, f)
        else:
            _f(a.set_actor_location, vec(p.x, p.y, nz), False, True)
    if PR.get("glitch_aus") is not None:
        PR["glitch_aus"] -= dt
        if PR["glitch_aus"] <= 0: PR["we"].setzen(S, "virtuell"); PR["glitch_aus"] = None


def ende(S):
    """Prolog beenden: alles aufräumen, Welt normal, freies Spiel"""
    S["plattform"] = False
    K.log("Prolog Ende")
    S.pop("blick_frei", None); _f(setattr, S["arm"], "do_collision_test", True)
    if S.get("pitch", 0) > 20.0: S["pitch"] = -8.0                 # nach dem Sturz-Blick nicht in den Himmel schauen (Tester 10)
    try: kapsel_kamera(False)
    except Exception: pass
    kamera_zurueck()
    _aufraeumen(entladen=True)
    we = PR.get("we") or K.modul("welten")
    if we: _f(we.setzen, S, "normal")
    if PR.pop("kiosk_blick", None): _f(_punkte_figur, K.S, True)      # mitten im Kiosk übersprungen
    PR["aus"] = True; PR["phase"] = "fertig"
    S["ui_sperre"] = False
    S.pop("gesperrt", None)                                        # freies Spiel: Fundstücke (ausruestung.py) entscheiden wieder
    hm = K.modul("hud")
    if hm: hm.phase("spiel")
    try: open(os.path.join(K.PROJ, "Saved", "prolog_gesehen.txt"), "a").write(time.strftime("%Y-%m-%d %H:%M\n"))
    except Exception: pass


def _aufraeumen(entladen=False):
    """Pool-Actors verstecken und zurücklegen; entladen=True: Pool-Level und Oberfläche ganz weg (Prolog-Ende)"""
    stimme_stop(); PR.pop("tv_q", None); zeitlupe(1.0)
    _f(_konto_zu, K.S)
    for d in list(PR.get("brillen", {}).values()):
        try:
            d["g"].detach_from_actor(unreal.DetachmentRule.KEEP_WORLD, unreal.DetachmentRule.KEEP_WORLD, unreal.DetachmentRule.KEEP_WORLD)
            d["g"].skeletal_mesh_component.set_leader_pose_component(None, False)
        except Exception: pass
    PR["brillen"] = {}; PR.pop("brillen_zwang", None)
    for a in PR.get("actors", []):
        _ragdoll_aus(a)
        try:
            a.set_actor_hidden_in_game(True); a.set_actor_enable_collision(False)
            a.set_actor_location(vec(0, 0, -50000), False, True)
            if a in PR.get("pool", {}).get("figur", []): a.skeletal_mesh_component.stop()
            if a in PR.get("pool", {}).get("licht", []): a.light_component.set_intensity(0.0)
            if a in PR.get("pool", {}).get("cap", []): a.capture_component2d.set_editor_property("capture_every_frame", False)
        except Exception: pass
    if PR.get("pool"): PR["pool_frei"] = {k: list(v) for k, v in PR["pool"].items()}
    if entladen:
        if PR.get("ui"): _f(PR["ui"].remove_from_parent)
        PR["ui"] = None
        ls = PR.pop("pool_ls", None); PR.pop("pool", None); PR.pop("pool_frei", None)
        if ls: _f(ls.set_is_requesting_unload_and_removal, True)
    for k in ("actors", "kolonie", "lichtsaeulen"):
        if k in PR: PR[k] = []
    for k in ("kam", "werbe_kam", "tv_cap", "carlos_a", "fremder_a", "haendler_a", "regie", "theke", "kiosk_blick", "welle_t", "welle_n", "welle_sag", "welle_eigen", "rot_gesehen", "kiosk", "kiosk_p", "kiosk_kam", "kiosk_von", "kiosk_halt", "kiosk_licht", "innen", "luke", "lift", "winde", "lift_s", "lift_v", "bett", "leiter_d", "leitern", "l_weg", "aus", "weich", "nachbar_lichter"):
        PR.pop(k, None)
    S_ = PR.get("S")
    if S_ and S_.get("sonder") == "leiter": S_["sonder"] = None; S_["leiter"] = None


def sitzung_ende():
    _aufraeumen()


# ---------------------------------------------------------------- Hilfe beim Einrichten: Dach suchen
def dach_suchen(S, radius=9000.0, schritt=400.0, min_h=1500.0, max_h=3200.0):
    """Raster von Strahlen um die Uhr: flache Dachflächen 15-32 m hoch, mind. ~12 x 8 m eben. Gibt Liste (x, y, z, Fläche) zurück."""
    PR.setdefault("welt", S["welt"]); PR.setdefault("ignorieren", [])
    n = int(radius / schritt); H = {}
    for i in range(-n, n + 1):
        for j in range(-n, n + 1):
            x, y = i * schritt, j * schritt
            if math.hypot(x, y) > radius: continue
            H[(i, j)] = boden(x, y, 9000.0, 12000.0)
    out = []
    for (i, j), z in H.items():
        if z is None or not (min_h <= z <= max_h): continue
        nb = [H.get((i + a, j + b)) for a in (-1, 0, 1) for b in (-1, 0, 1)]
        if all(v is not None and abs(v - z) < 60 for v in nb):
            out.append((i * schritt, j * schritt, round(z), sum(1 for v in nb if v is not None)))
    return out
