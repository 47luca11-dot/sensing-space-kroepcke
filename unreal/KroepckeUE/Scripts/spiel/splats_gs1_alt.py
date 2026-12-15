# Figur-Darstellung zur Laufzeit:
#  - Gauß-Splats: je Figur ein geskinntes Splat-Mesh (SKG_<Name>, Material M_GS, Actor mit Tags SpielSplat/SplatGS/SplatFig_<Name>,
#    gesetzt von bau_splats.py), folgt der Spielfigur per Leader Pose. Taste V: Mesh <-> Splats.
#  - Blinzeln: Morph Target "Blinzeln" (Hülle + Splat-Mesh) alle 2–6 s zufällig, ~130 ms, gelegentlich doppelt.
#  - Außer Atem: nach längerem Rennen beim Stehenbleiben Clip Idle_Atemlos (klingt über ~11 s ab).
import unreal, random, math
K = None
SP = {}
STANDARD = True


def vorrat(V):
    eal = unreal.EditorAssetLibrary
    for n in K.NAMEN:
        p = "/Game/Figuren/%s/Clips/A_%s_Idle_Atemlos" % (n, n)
        V[(n, "Idle_Atemlos")] = eal.load_asset(p) if eal.does_asset_exist(p) else None


def start(S):
    SP.clear(); SP.update(an=STANDARD, figur=None, gs={}, blink_t=random.uniform(1.5, 4.0), blink=None, renn=0.0, atem=None)
    for a in unreal.GameplayStatics.get_all_actors_with_tag(S["welt"], "SpielSplat"):
        fig = None
        for t in a.tags:
            if str(t).startswith("SplatFig_"): fig = str(t)[9:]
        if not fig or not isinstance(a, unreal.SkeletalMeshActor): continue
        a.set_actor_enable_collision(False)
        c = a.skeletal_mesh_component; c.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
        setattr(c, "component_use_fixed_skel_bounds", True)
        SP["gs"][fig] = a
    K.log("GS-Splats", sorted(SP["gs"]))


def _material(S, fig, an):
    la = unreal.load_asset
    mi_s = la("/Game/Figuren/_Splat/MI_%s_Splat" % fig); mi_n = la("/Game/Figuren/%s/MI_%s" % (fig, fig))
    if not mi_s or not mi_n: return
    for i, mt in enumerate(S["mesh"].get_materials()):
        if mt and mt.get_name() in ("MI_" + fig, "MI_%s_Splat" % fig): S["mesh"].set_material(i, mi_s if an else mi_n)


def anwenden(S):
    fig = S["figur"]; menue = bool(S.get("menue"))
    if SP.get("figur") not in (None, fig):
        for i in range(S["mesh"].get_num_materials()): S["mesh"].set_material(i, None)
    for f, a in SP["gs"].items():
        zeigen = SP["an"] and f == fig and not menue
        c = a.skeletal_mesh_component
        if zeigen and SP.get("haengt", {}).get(f) != S["mesh"].get_path_name():
            a.attach_to_component(S["mesh"], "", unreal.AttachmentRule.SNAP_TO_TARGET, unreal.AttachmentRule.SNAP_TO_TARGET,
                                  unreal.AttachmentRule.SNAP_TO_TARGET, False)
            c.set_leader_pose_component(S["mesh"], True)
            SP.setdefault("haengt", {})[f] = S["mesh"].get_path_name()
        a.set_actor_hidden_in_game(not zeigen)
    if fig in SP["gs"]: _material(S, fig, SP["an"] and not menue)
    SP["figur"] = fig; SP["menue"] = menue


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
    S["mesh"].set_morph_target("Blinzeln", v, False)
    a = SP["gs"].get(S["figur"])
    if a: a.skeletal_mesh_component.set_morph_target("Blinzeln", v, False)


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
    elif SP.get("figur") != S["figur"] or SP.get("menue") != bool(S.get("menue")):
        anwenden(S)
    try: _blinzeln(S, dt)
    except Exception as e: K.log("Blinzeln", e)
    try: _atem(S, dt)
    except Exception as e: K.log("Atem", e)
