# Figur-Darstellung zur Laufzeit (GS2, 3.12.): echte Gauß-Splats der Scans.
#  - Je Figur ein StaticMeshActor (SM_GSQuads + M_GS2_<Name>, Tags SpielSplat2/SplatFig_<Name>, gesetzt von bau_splats.py), hängt an der Spielfigur
#    bzw. im Startbildschirm an StartFigur<i>. Jede Frame: Hautmatrizen aller Knochen + Blickrichtung/Blinzeln in MPC_GS2_<Name>.
#  - Das Mesh selbst ist unsichtbar (kein Haupt-/Tiefenpass), wirft aber Schatten und schreibt Custom Depth (verdeckt Splats, die dahinter liegen).
#  - Taste V: Splats <-> Mesh.  - Blinzeln alle 2–6 s.  - Außer Atem: Clip Idle_Atemlos.   (GS1-Stand: splats_gs1_alt.py)
import unreal, random, math, json, os
K = None
SP = {}
MENUE_SPLATS = False      # Startbildschirm/Porträts: M_PP_Kulisse überdeckt Splats (sie schreiben keine Tiefe), dort bleibt das Mesh
STANDARD = True
HELL = 1.0            # Helligkeit der Splats (1 = Scan-Farben)
TOL = 20.0; TOL_FIG = dict(Luca2=25.0)             # cm, ab hier gilt ein Splat als hinter der Hülle
BILD = os.path.join(unreal.SystemLibrary.get_project_directory(), "Import", "Splat", "gs2")


def vorrat(V):
    eal = unreal.EditorAssetLibrary
    for n in K.NAMEN:
        p = "/Game/Figuren/%s/Clips/A_%s_Idle_Atemlos" % (n, n)
        V[(n, "Idle_Atemlos")] = eal.load_asset(p) if eal.does_asset_exist(p) else None
        V[(n, "mpc_gs2")] = unreal.load_asset("/Game/Figuren/_Splat/GS2/MPC_GS2_" + n) if os.path.exists(os.path.join(BILD, "GS2_%s.json" % n)) else None


def _rot(x, y, z, w):
    return (1 - 2 * (y * y + z * z), 2 * (x * y - w * z), 2 * (x * z + w * y), 2 * (x * y + w * z), 1 - 2 * (x * x + z * z), 2 * (y * z - w * x), 2 * (x * z - w * y), 2 * (y * z + w * x), 1 - 2 * (x * x + y * y))


def start(S):
    SP.clear(); SP.update(an=STANDARD, figur=None, menue=None, gs={}, blink_t=random.uniform(1.5, 4.0), blink=None, bl=0.0, renn=0.0, atem=None, an_komp={})
    for a in unreal.GameplayStatics.get_all_actors_with_tag(S["welt"], "SpielSplat"): a.set_actor_hidden_in_game(True)      # GS1-Reste
    for a in unreal.GameplayStatics.get_all_actors_with_tag(S["welt"], "SpielSplat2"):
        n = next((str(t)[9:] for t in a.tags if str(t).startswith("SplatFig_")), None)
        if not n or not K.V.get((n, "mpc_gs2")): continue
        J = json.load(open(os.path.join(BILD, "GS2_%s.json" % n))); kn = []
        for i, b in enumerate(J["joints"][:64]):
            v = J["bind"].get(b)
            if v: kn.append((i, b, _rot(*v[3:7]), v[:3]))
        try: ton = "B193" in [str(q) for q in K.V[(n, "mpc_gs2")].get_vector_parameter_names()]
        except Exception: ton = False
        SP["gs"][n] = dict(ton=ton, a=a, kn=kn, alt={}, mpc=K.V[(n, "mpc_gs2")], komp=None, chest=next((e for e in kn if e[1] == "spine_003"), None), kopf=next((e for e in kn if e[1] == "spine_006"), None))
        a.set_actor_enable_collision(False); a.set_actor_hidden_in_game(True)
    K.log("GS2-Splats", sorted(SP["gs"]))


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
    for n in SP["gs"]:
        if SP["gs"][n]["komp"] is not None and not _gl(ziel.get(n), SP["gs"][n]["komp"]): _haengen(n, None)
    for n, k in ziel.items(): _haengen(n, k)
    SP["figur"] = fig; SP["menue"] = menue


def _kamera(S):
    cm = unreal.GameplayStatics.get_player_camera_manager(S["welt"], 0); return cm.get_camera_location()


def _licht(S, dt):
    """Farbton der Splats an Sonne/Wetter/Schatten koppeln (die Splats tragen sonst das Scan-Licht und leuchten nachts). Menü: neutral."""
    import sys, time
    if S.get("menue"): return (1.0, 1.0, 1.0)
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
    cam = None; W = S["welt"]; ML = unreal.MaterialLibrary; LC = unreal.LinearColor; KS = unreal.RelativeTransformSpace.RTS_COMPONENT
    for n, G in SP["gs"].items():
        k = G["komp"]
        if k is None: continue
        if cam is None: cam = _kamera(S)
        q_ = S.get("pose_quelle") if _gl(k, S["mesh"]) else None          # Roller: Pose kommt aus der PoseableMeshComponent (gleiche Weltlage)
        if q_ is not None and unreal.SystemLibrary.is_valid(q_): k = q_
        alt, mpc, R_ = G["alt"], G["mpc"], {}
        for i, b, B, t in G["kn"]:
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
        ML.set_vector_parameter_value(W, mpc, "B192", LC(el * 24 + az, SP["bl"], HELL, TOL_FIG.get(n, TOL)))
        if G["ton"]: ML.set_vector_parameter_value(W, mpc, "B193", LC(li[0], li[1], li[2], 1.0))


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
    if SP["atem"] is None:
        if seq and SP["renn"] > 4.0 and hv < 0.15 and not S.get("clip") and not S.get("sonder") and not S.get("slide") \
                and S["cm"].is_moving_on_ground() and not S.get("menue"):
            K.clip_spielen("Idle_Atemlos", loop=False); SP["atem"] = 0.0; SP["renn"] = 0.0
    else:
        SP["atem"] += dt
        if S.get("clip") != "Idle_Atemlos": SP["atem"] = None
        elif hv > 0.3 or SP["atem"] > seq.get_play_length() - 0.4 or S.get("sonder"):
            K.clip_aus(); SP["atem"] = None


def tick(S, dt):
    if K.gedrueckt("V"):
        SP["an"] = not SP["an"]
        K.toast("FIGUR: " + ("SCAN-SPLATS" if SP["an"] else "MESH") + ("" if S["figur"] in SP["gs"] else " (für diese Figur nur Mesh)"), 2.0)
        anwenden(S)
    elif SP.get("figur") != S["figur"] or SP.get("menue") != bool(S.get("menue")): anwenden(S)
    try: _blinzeln(S, dt)
    except Exception as e: K.log("Blinzeln", e)
    try: _atem(S, dt)
    except Exception as e: K.log("Atem", e)
    zeichnen(S, dt)


def menue_tick(S, dt):
    if SP.get("menue") is not True: anwenden(S)
    try: _blinzeln(S, dt)
    except Exception as e: K.log("Blinzeln", e)
    zeichnen(S, dt)
