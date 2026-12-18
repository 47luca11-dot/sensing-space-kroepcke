# Figur-Darstellung zur Laufzeit (GS2, 3.12.): echte Gauß-Splats der Scans.
#  - Je Figur ein StaticMeshActor (SM_GSQuads + M_GS2_<Name>, Tags SpielSplat2/SplatFig_<Name>, gesetzt von bau_splats.py), hängt an der Spielfigur
#    bzw. im Startbildschirm an StartFigur<i>. Jede Frame: Hautmatrizen aller Knochen + Blickrichtung/Blinzeln in MPC_GS2_<Name>.
#  - Das Mesh selbst ist unsichtbar (kein Haupt-/Tiefenpass), wirft aber Schatten und schreibt Custom Depth (verdeckt Splats, die dahinter liegen).
#  - Taste V: Splats <-> Mesh.  - Taste Ö (UE-Taste "ö", deutsche Tastatur; "Tilde" als Ersatz): Hologramm-Modus (MPC B194, Shader in GS_Test/Scripts/gs2_mat.py).  - Blinzeln alle 2–6 s.  - Außer Atem: Clip Idle_Atemlos.   (GS1-Stand: splats_gs1_alt.py)
import unreal, random, math, json, os
K = None
SP = {}
MENUE_SPLATS = True      # Startbildschirm und Porträts als Splat (seit der neuen Maske in M_PP_Kulisse, 3.12. 07:42 angesehen); False = dort Mesh
STANDARD = True
HELL = 1.0            # Helligkeit der Splats (1 = Scan-Farben)
TOL_AERMEL = 6.0; TOL = 20.0; TOL_FIG = dict(Luca2=25.0, Carlos=30.0, Mo=35.0)   # cm, ab hier gilt ein Splat als hinter der Hülle (Carlos: langer Mantel steht hinten weit von der Hülle ab, bei 20 Loch im Rücken, 10.12.)
NUR_SPLAT = ("Mo",)             # 16.12.: neuer Scan, das alte Mesh zeigt noch die alte Person -> V zeigt es nicht mehr
NPC_SPLAT = ("Mo",)              # 16.12.: diese Figuren sind auch als Prolog-NPC Splats (Sturz vom Dach); Riley = Natalia läuft über passanten_splat
BILD = os.path.join(unreal.SystemLibrary.get_project_directory(), "Import", "Splat", "gs2")


def vorrat(V):
    eal = unreal.EditorAssetLibrary
    for n in K.NAMEN:
        p = "/Game/Figuren/%s/Clips/A_%s_Idle_Atemlos" % (n, n)
        V[(n, "Idle_Atemlos")] = eal.load_asset(p) if eal.does_asset_exist(p) else None
        V[(n, "mpc_gs2")] = unreal.load_asset("/Game/Figuren/_Splat/GS2/MPC_GS2_" + n) if os.path.exists(os.path.join(BILD, "GS2_%s.json" % n)) else None


def _rot(x, y, z, w):
    return (1 - 2 * (y * y + z * z), 2 * (x * y - w * z), 2 * (x * z + w * y), 2 * (x * y + w * z), 1 - 2 * (x * x + z * z), 2 * (y * z - w * x), 2 * (x * z - w * y), 2 * (y * z + w * x), 1 - 2 * (x * x + y * y))


def melden(S):
    """Splat-Actors der Karte aufnehmen; nachträglich auch die aus gestreamten Leveln"""
    for a in unreal.GameplayStatics.get_all_actors_with_tag(S["welt"], "SpielSplat2"):
        n = next((str(t)[9:] for t in a.tags if str(t).startswith("SplatFig_")), None)
        if not n or n in SP["gs"]: continue
        if not K.V.get((n, "mpc_gs2")) and os.path.exists(os.path.join(BILD, "GS2_%s.json" % n)): K.V[(n, "mpc_gs2")] = unreal.load_asset("/Game/Figuren/_Splat/GS2/MPC_GS2_" + n)
        if not K.V.get((n, "mpc_gs2")): continue
        J = json.load(open(os.path.join(BILD, "GS2_%s.json" % n))); kn = []
        for i, b in enumerate(J["joints"][:64]):
            v = J["bind"].get(b)
            if v: kn.append((i, b, _rot(*v[3:7]), v[:3]))
        try: vn = [str(q) for q in K.V[(n, "mpc_gs2")].get_vector_parameter_names()]
        except Exception: vn = []
        ton = "B193" in vn
        SP["gs"][n] = dict(versatz=J.get("kopf"), ton=ton, holo="B194" in vn, a=a, kn=kn, alt={}, mpc=K.V[(n, "mpc_gs2")], komp=None, chest=next((e for e in kn if e[1] == "spine_003"), None), kopf=next((e for e in kn if e[1] == "spine_006"), None))
        a.set_actor_enable_collision(False); a.set_actor_hidden_in_game(True)


def npc_ziele(S):
    """Prolog-Figuren, die als Splat erscheinen: Name -> Hülle"""
    import sys
    pr = sys.modules.get("spiel.prolog"); PR = getattr(pr, "PR", None) or {}; Z = {}
    if not SP.get("an") or S.get("menue") or PR.get("aus"): return Z
    for key, n in (("carlos_a", PR.get("carlos")), ("fremder_a", PR.get("fremder_wer"))):
        a = PR.get(key)
        if a is None or n not in NPC_SPLAT or n not in SP["gs"] or n == S.get("figur"): continue
        try:
            if unreal.SystemLibrary.is_valid(a) and not a.get_editor_property("hidden"): Z[n] = a.skeletal_mesh_component
        except Exception: pass
    return Z


def kopfversatz(n):
    """Versatz (cm, Figurraum) für die Brille: der Kopf eines Scans in eigener Haltung sitzt anders als der Kopf des Spielskeletts (Mo, 16.12.)"""
    v = (SP.get("gs", {}).get(n) or {}).get("versatz"); return unreal.Vector(*v) if v else unreal.Vector(0, 0, 0)


def start(S):
    SP.clear(); SP.update(an=STANDARD, figur=None, menue=None, gs={}, blink_t=random.uniform(1.5, 4.0), blink=None, bl=0.0, renn=0.0, atem=None, an_komp={},
              holo=False, ho=0.0, ht=0.0, gl_n=3.0, gl_bis=0.0, gl_st=0.0, fl_n=4.0, fl_bis=0.0, fl_w=1.0, ho_alt=None, schatten=None)
    for a in unreal.GameplayStatics.get_all_actors_with_tag(S["welt"], "SpielSplat"): a.set_actor_hidden_in_game(True)      # GS1-Reste
    melden(S)
    if "Mo" not in SP["gs"] and os.path.exists(os.path.join(K.PROJ, "Content", "Prolog", "L_MoSplat.umap")):      # 17.12.: Mos Splat-Actor steht nicht in der Karte, sondern in diesem kleinen Level
        r = unreal.LevelStreamingDynamic.load_level_instance(S["welt"], "/Game/Prolog/L_MoSplat", unreal.Vector(0, 0, 0), unreal.Rotator(0, 0, 0)); SP["nach_ls"] = r[0] if isinstance(r, tuple) else r
    K.log("GS2-Splats", sorted(SP["gs"]))


def _nachladen(S):
    """Splat-Actor aus L_MoSplat übernehmen, sobald das Level da ist; Porträts ab Mo neu aufnehmen"""
    if not SP.get("nach_ls") or not SP["nach_ls"].is_level_visible(): return
    SP["nach_ls"] = None; melden(S); anwenden(S); K.log("GS2-Splats nachgeladen", sorted(SP["gs"]))
    if S.get("menue"): st = K.modul("start"); st.ST["portrait_n"] = min(st.ST.get("portrait_n", 0), 24)


def _gl(a, b):
    """gleiche Komponente? (in PIE per Pfad vergleichen)"""
    if a is None or b is None: return a is b
    try: return a.get_path_name() == b.get_path_name()
    except Exception: return False


def _huelle(komp, unsichtbar):
    """Mesh nur noch Schatten + Custom Depth"""
    komp.set_render_in_main_pass(not unsichtbar); komp.set_render_in_depth_pass(not unsichtbar); komp.set_render_custom_depth(unsichtbar)
    if unsichtbar:
        try: setattr(komp, "visibility_based_anim_tick_option", unreal.VisibilityBasedAnimTickOption.ALWAYS_TICK_POSE_AND_REFRESH_BONES)      # set_editor_property würde in PIE das Konstruktionsskript neu laufen lassen
        except Exception as e: K.log("Anim-Tick", e)


def _haengen(n, komp):
    """Splat-Actor der Figur n an Komponente komp hängen (None = verstecken)"""
    G = SP["gs"][n]
    if _gl(G["komp"], komp): return
    if not unreal.SystemLibrary.is_valid(G["a"]): G["komp"] = None; return            # Level des Splats schon entladen
    if G["komp"] is not None and unreal.SystemLibrary.is_valid(G["komp"]): _huelle(G["komp"], False)
    G["komp"] = komp
    if komp is None: G["a"].set_actor_hidden_in_game(True); return
    r = unreal.AttachmentRule.SNAP_TO_TARGET; G["a"].attach_to_component(komp, "", r, r, r, False)
    _huelle(komp, True); G["a"].set_actor_hidden_in_game(False); G["alt"].clear()


def anwenden(S):
    fig = S["figur"]; menue = bool(S.get("menue")); ziel = {}
    if SP["an"]:
        if menue:
            for i in range(5 if MENUE_SPLATS else 0):
                for a in unreal.GameplayStatics.get_all_actors_with_tag(S["welt"], "StartFigur%d" % i):
                    sk = a.skeletal_mesh_component.get_skeletal_mesh_asset(); n = sk.get_name()[3:] if sk else ""
                    if n in SP["gs"] and n != "Andis": ziel[n] = a.skeletal_mesh_component
        elif fig in SP["gs"]: ziel[fig] = S["mesh"]
    SP["npc"] = npc_ziele(S); ziel.update(SP["npc"])
    for n in SP["gs"]:
        if SP["gs"][n]["komp"] is not None and not _gl(ziel.get(n), SP["gs"][n]["komp"]): _haengen(n, None)
    for n, k in ziel.items(): _haengen(n, k)
    SP["figur"] = fig; SP["menue"] = menue


def _kamera(S):
    cm = unreal.GameplayStatics.get_player_camera_manager(S["welt"], 0); return cm.get_camera_location()


def _licht(S, dt):
    """Farbton der Splats an Sonne/Wetter/Schatten koppeln (die Splats tragen sonst das Scan-Licht und leuchten nachts). Menü: neutral."""
    import sys, time
    if S.get("menue"): return (.60, .62, .65)      # Bühne: düstere Winterkulisse
    if S.get("splat_weg"): return (.85, .76, .64)  # Ich-Sicht in der Kapsel (prolog.koerper): Lampenlicht statt Sonne/Schatten draußen
    h = sys.modules.get("spiel.hud"); H = h.H if h else {}; jetzt = time.time()
    if jetzt >= SP.get("licht_t", 0.0):                                   # 4x je Sekunde neu bestimmen, dazwischen weich überblenden
        SP["licht_t"] = jetzt + .25; o = H.get("optw") or {}; w = h.WETTER[max(0, min(4, int(round(o.get("atmo-weather", 0)))))] if h else None
        el = h.sonnenstand(H["doy"], o.get("atmo-time", 15.5))[0] if h and H.get("doy") else 30.0
        tag = max(0.0, min(1.0, (el + 6.0) / 8.0)); sonne = max(0.0, min(1.0, el / 6.0)) * (min(1.0, w[3]) if w else 1.0); tief = max(0.0, min(1.0, 1.0 - el / 14.0))      # tag: 0 Nacht .. 1 hell
        if sonne > .02 and H.get("sonne"):
            p = S["pawn"].get_actor_location(); f = H["sonne"].get_actor_forward_vector(); a = unreal.Vector(p.x, p.y, p.z + 45); b = unreal.Vector(a.x - f.x * 30000, a.y - f.y * 30000, a.z - f.z * 30000)
            t = unreal.SystemLibrary.line_trace_single(S["welt"], a, b, unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, False, [S["pawn"]], unreal.DrawDebugTrace.NONE, True)
            if t is not None and t.to_tuple()[0]: sonne = 0.0
        him = (.50, .54, .60); son = (.50, .46 - .10 * tief, .40 - .20 * tief); nacht = (.33, .30, .265)      # Himmelslicht + Sonne = (1,1,1) bei 15:30 in der Sonne
        SP["licht_z"] = tuple(nacht[i] + (him[i] + son[i] * sonne - nacht[i]) * tag for i in range(3))
    z = SP.get("licht_z", (1.0, 1.0, 1.0)); a = SP.get("licht") or z; k = min(1.0, dt * 3.5); SP["licht"] = tuple(a[i] + (z[i] - a[i]) * k for i in range(3)); return SP["licht"]


def zeichnen(S, dt=0.016):
    """Hautmatrizen + Blickrichtung je sichtbarer Figur in die MPC"""
    try: li = _licht(S, dt)
    except Exception as e: li = (1.0, 1.0, 1.0); (K.log("Splat-Licht", e) if not SP.get("licht_f") else None); SP["licht_f"] = True
    if K.V.get("holo4") and SP.get("ho", 0.0) > 0.0: li = tuple(a + (b - a) * SP["ho"] for a, b in zip(li, (.82, .82, .82)))      # das Hologramm leuchtet selbst: Scan-Details auch nachts und im Schatten
    cam = None; W = S["welt"]; ML = unreal.MaterialLibrary; LC = unreal.LinearColor; KS = unreal.RelativeTransformSpace.RTS_COMPONENT
    for n, G in SP["gs"].items():
        k = G["komp"]
        if k is None: continue
        if cam is None: cam = _kamera(S)
        # Roller: Pose kommt aus der PoseableMeshComponent (gleiche Weltlage). Sonst Mos Mixer (mech_anim, S["anim_pose"]): dessen Pose
        # ist schon die dieses Bildes, die Hülle (Follower) zeigt sie im selben Bild. Aus dem Mesh selbst gelesen hinkte die Splat-Pose
        # ein Bild hinter der Hülle her -> beim Rennen verdeckte die Hülle des vorderen Beins das hintere (Beine "durchsichtig", 10.12.).
        q_ = (S.get("pose_quelle") or S.get("anim_pose")) if _gl(k, S["mesh"]) else None
        if q_ is not None and unreal.SystemLibrary.is_valid(q_): k = q_
        alt, mpc, R_ = G["alt"], G["mpc"], {}
        weg = S.get("splat_weg") if n == S.get("figur") and _gl(G["komp"], S["mesh"]) else None     # Ich-Sicht in der Kapsel (prolog.koerper): Kopf-Punkte am Hals zusammenklappen
        punkt = k.get_socket_transform(weg[0], KS).translation if weg else None
        for i, b, B, t in G["kn"]:
            if weg and b in weg:
                for r, pr in enumerate((punkt.x, punkt.y, punkt.z)):
                    m = (0.0, 0.0, 0.0, pr); kk = i * 3 + r
                    if alt.get(kk) != m: alt[kk] = m; ML.set_vector_parameter_value(W, mpc, "B%03d" % kk, LC(*m))
                continue
            T = k.get_socket_transform(b, KS); l, q = T.translation, T.rotation; C = _rot(q.x, q.y, q.z, q.w)
            # R = C · B^T ; v = l - R·t
            z = []
            for r in (0, 3, 6):
                a0, a1, a2 = C[r], C[r + 1], C[r + 2]
                z += (a0 * B[0] + a1 * B[1] + a2 * B[2], a0 * B[3] + a1 * B[4] + a2 * B[5], a0 * B[6] + a1 * B[7] + a2 * B[8])
            R_[b] = z; p = (l.x, l.y, l.z)
            for r in range(3):
                m = (z[3 * r], z[3 * r + 1], z[3 * r + 2], p[r] - z[3 * r] * t[0] - z[3 * r + 1] * t[1] - z[3 * r + 2] * t[2]); kk = i * 3 + r; o = alt.get(kk)
                if o is None or abs(o[0] - m[0]) + abs(o[1] - m[1]) + abs(o[2] - m[2]) > 2e-4 or abs(o[3] - m[3]) > .01:
                    alt[kk] = m; ML.set_vector_parameter_value(W, mpc, "B%03d" % kk, LC(m[0], m[1], m[2], m[3]))
        # Blickrichtung Figur -> Kamera im Bind-Raum (nah: am Kopf, sonst am Brustkorb ausgerichtet)
        lok = k.get_world_transform().inverse_transform_location(cam); H = k.get_socket_transform("spine_006", KS).translation; nah = math.sqrt((lok.x - H.x) ** 2 + (lok.y - H.y) ** 2 + (lok.z - H.z) ** 2)
        O = H if nah < 160 else k.get_socket_transform("spine_003", KS).translation; z = R_.get("spine_006" if nah < 160 else "spine_003"); v = (lok.x - O.x, lok.y - O.y, lok.z - O.z)
        if z: v = (z[0] * v[0] + z[3] * v[1] + z[6] * v[2], z[1] * v[0] + z[4] * v[1] + z[7] * v[2], z[2] * v[0] + z[5] * v[1] + z[8] * v[2])
        az = round(math.degrees(math.atan2(v[1], v[0])) / 15.0) % 24; el = max(0, min(4, round(math.degrees(math.atan2(v[2], math.hypot(v[0], v[1]))) / 30.0) + 2))
        tol = TOL_FIG.get(n, TOL)
        if _gl(G["komp"], S["mesh"]) and not S.get("menue"):           # 17.12.: Ärmel vor dem Mund ist dünner als die Toleranz -> Gesicht schien durch. Nur von vorn eng (Bind-Raum: +y = vorn)
            ma = K.modul("mech_anim"); aw = float(getattr(ma, "A", {}).get("aermelW", 0.0) or 0.0) if ma else 0.0
            if aw > .01: vn = max(0.0, min(1.0, .5 + 1.6 * v[1] / max(1.0, math.hypot(v[0], v[1])))); tol += (TOL_AERMEL - tol) * aw * vn
        ML.set_vector_parameter_value(W, mpc, "B192", LC(el * 24 + az, SP["bl"], HELL, tol))
        if G["ton"]: ML.set_vector_parameter_value(W, mpc, "B193", LC(li[0], li[1], li[2], 1.0))
        if G.get("holo"):
            hv = SP.get("ho_wert", (0.0, 0.0, 1.0, 0.0)) if not K.V.get("holo4") else (0.0, 0.0, 1.0, 0.0)      # Holo 4 (16.12.): eigenes Figuren-Material, siehe holo.figur4
            if hv[0] > 0.0 or SP.get("ho_alt") != hv: ML.set_vector_parameter_value(W, mpc, "B194", LC(*hv)); SP["ho_alt"] = hv


def _blinzeln(S, dt):
    b = SP["blink"]
    if b is None:
        SP["blink_t"] -= dt
        if SP["blink_t"] <= 0:
            d = random.uniform(0.11, 0.15)
            SP["blink"] = dict(t=0.0, d=d, nochmal=random.random() < 0.12)
        return
    b["t"] += dt; x = b["t"] / b["d"]
    v = (x / 0.4) if x < 0.4 else max(0.0, 1.0 - (x - 0.45) / 0.55)      # Oberlid schnell zu, langsamer auf
    v = min(1.0, v) ** 0.8 if x >= 0.4 else min(1.0, v)
    if x >= 1.0:
        v = 0.0
        if b["nochmal"]: SP["blink"] = dict(t=-0.09, d=random.uniform(0.10, 0.13), nochmal=False)
        else:
            SP["blink"] = None
            m = 3.2 if SP.get("atem") else 4.0                              # außer Atem etwas häufiger
            SP["blink_t"] = min(7.0, max(1.6, random.lognormvariate(math.log(m), 0.35)))
    v = max(0.0, v)
    SP["bl"] = v
    if not S.get("menue"): S["mesh"].set_morph_target("Blinzeln", v, False)


def _atem(S, dt):
    v = S["pawn"].get_velocity(); hv = math.hypot(v.x, v.y) / 100.0
    if S.get("modus") == "RENNEN" and hv > 2.0: SP["renn"] += dt
    elif hv > 0.3: SP["renn"] = max(0.0, SP["renn"] - 0.3 * dt)
    seq = K.V.get((S["figur"], "Idle_Atemlos"))
    if S.get("mech_anim") and SP["atem"] is None: return                  # Mos Mixer kennt den Clip nicht (nur UE-Clip), sonst 4 s Sperre ohne Bild
    if SP["atem"] is None:
        if seq and SP["renn"] > 4.0 and hv < 0.15 and not S.get("clip") and not S.get("sonder") and not S.get("slide") \
                and S["cm"].is_moving_on_ground() and not S.get("menue"):
            K.clip_spielen("Idle_Atemlos", loop=False); SP["atem"] = 0.0; SP["renn"] = 0.0
    else:
        SP["atem"] += dt
        if S.get("clip") != "Idle_Atemlos": SP["atem"] = None
        elif hv > 0.3 or SP["atem"] > seq.get_play_length() - 0.4 or S.get("sonder"):
            K.clip_aus(); SP["atem"] = None


def holo(S, dt):
    """Taste Ö: Hologramm an/aus; Flackern und Glitch-Stoesse zufaellig, Werte fuer B194 (Anteil, Zeit, Flackern, Glitch)"""
    t = SP["ht"] = SP["ht"] + dt
    if (K.gedrueckt("ö") or K.gedrueckt("Tilde")) and not S.get("menue") and not SP["holo"] and not K.hat("brille"):
        if not S.get("gesperrt"): K.toast("CODE-ANSICHT BRAUCHT DIE SCAN-BRILLE", 1.6)     # Hologramm = Code-Sicht der Brille
    elif (K.gedrueckt("ö") or K.gedrueckt("Tilde")) and not S.get("menue"):
        SP["holo"] = not SP["holo"]; SP["gl_bis"] = t + 0.45; SP["gl_st"] = 1.0
        if SP["holo"] and not SP["an"]: SP["an"] = True; anwenden(S)
        ok = S["figur"] in SP["gs"] and SP["gs"][S["figur"]].get("holo")
        K.toast(("HOLOGRAMM · F SCANNT DIE UMGEBUNG" if ok else "HOLOGRAMM (nur LUCA 1)") if SP["holo"] else "SCAN-SPLAT", 1.8)
    ziel = 1.0 if SP["holo"] and not S.get("menue") else 0.0
    SP["ho"] += max(-dt * 2.2, min(dt * 2.2, ziel - SP["ho"]))
    if SP["ho"] <= 0.0: SP["ho_wert"] = (0.0, 0.0, 1.0, 0.0)
    else:
        if t > SP["gl_n"]: SP["gl_bis"] = t + random.uniform(0.05, 0.25); SP["gl_st"] = random.uniform(0.25, 0.7); SP["gl_n"] = t + random.uniform(5.0, 13.0)
        if t > SP["fl_n"]: SP["fl_bis"] = t + random.uniform(0.03, 0.12); SP["fl_w"] = random.uniform(0.55, 0.85); SP["fl_n"] = t + random.uniform(4.0, 11.0)
        fl = SP["fl_w"] if t < SP["fl_bis"] else 0.97 + 0.03 * math.sin(t * 53.0) * math.sin(t * 7.3)
        g = SP["gl_st"] if t < SP["gl_bis"] else 0.0
        if ziel != SP["ho"]: g = max(g, 0.8)                                  # beim Umschalten flackert es kurz durch
        SP["ho_wert"] = (round(SP["ho"], 3), round(t % 1000.0, 3), round(fl, 3), round(g, 3))
    sch = SP["ho"] < 0.5                                                       # Hologramm wirft keinen Schatten
    if SP.get("schatten") != sch and S.get("mesh"):
        try: S["mesh"].set_cast_shadow(sch); SP["schatten"] = sch
        except Exception as e: K.log("Holo-Schatten", e); SP["schatten"] = sch


def tick(S, dt):
    _nachladen(S)
    try: holo(S, dt)
    except Exception as e: K.log("Holo", e)
    if K.gedrueckt("V"):
        if S["figur"] in NUR_SPLAT and SP["an"]: K.toast("DIESE FIGUR GIBT ES NUR ALS SCAN-SPLAT", 2.0)
        else: SP["an"] = not SP["an"]; K.toast("FIGUR: " + ("SCAN-SPLATS" if SP["an"] else "MESH") + ("" if S["figur"] in SP["gs"] else " (für diese Figur nur Mesh)"), 2.0)
        anwenden(S)
    elif SP.get("figur") != S["figur"] or SP.get("menue") != bool(S.get("menue")): anwenden(S)
    else:
        Z_, A_ = npc_ziele(S), SP.get("npc") or {}
        if set(Z_) != set(A_) or any(not _gl(Z_[n], A_[n]) for n in Z_): anwenden(S)
    try: _blinzeln(S, dt)
    except Exception as e: K.log("Blinzeln", e)
    try: _atem(S, dt)
    except Exception as e: K.log("Atem", e)
    zeichnen(S, dt)


def menue_tick(S, dt):
    SP["ho_wert"] = (0.0, 0.0, 1.0, 0.0)                                      # im Startbildschirm nie Hologramm
    _nachladen(S)
    if SP.get("menue") is not True: anwenden(S)
    try: _blinzeln(S, dt)
    except Exception as e: K.log("Blinzeln", e)
    zeichnen(S, dt)
