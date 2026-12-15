_TB = (0, 400)
# Unreal: Tauben-Actors aus schwaerme/g*.json in die Karte (Outliner-Ordner Tauben/G<NNN>), Variante je Tier, Idle-Clips,
# LOD/Abstand/Tick-Optimierung; danach Karte speichern. _TB = (von, bis) Gruppenindex; _TB_NEU = True löscht vorher alle Tauben.
def _taube_setzen(von, bis, neu):
    import unreal, json, os, random, glob, math
    D = r"C:\Users\luca\Documents\Sensing Space\Claude Code\output\hannover\unreal\KroepckeUE\Import\Tauben\schwaerme"
    eal = unreal.EditorAssetLibrary; ell = unreal.EditorLevelLibrary
    if unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).is_in_play_in_editor(): print("PIE_LAEUFT"); return
    if neu:
        for a in ell.get_all_level_actors():
            if str(a.get_folder_path()).startswith("Tauben/"): a.destroy_actor()
    sk = eal.load_asset("/Game/Tauben/SK_Taube"); welt = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    mis = {v: eal.load_asset("/Game/Tauben/MI_Taube2_" + v) for v in ("blau", "dunkel", "hell", "rot", "scheck")}
    clips = {c: eal.load_asset("/Game/Tauben/Clips/A_Taube_" + c) for c in ("Stehen", "Picken", "Umschauen")}
    VAR = [("blau", 0.44), ("dunkel", 0.2), ("scheck", 0.16), ("hell", 0.1), ("rot", 0.1)]
    n = 0
    for f in sorted(glob.glob(os.path.join(D, "g*.json"))):
        gi = int(os.path.basename(f)[1:4])
        if gi < von or gi >= bis: continue
        g = json.load(open(f)); rnd = random.Random(gi * 31 + 5)
        liste = [(x, y, z, yaw, False) for (x, y, z, yaw) in g["plaetze"]]
        # feste Dachtrupps: auf 1–2 Kanten/Simsen 3–6 Tiere nebeneinander (35 cm), Blick nach außen
        if g["n"] >= 12 and g.get("sitz"):
            kand = [p for p in g["sitz"] if 250 < p[4] < 1700]; rnd.shuffle(kand)
            for p in kand[:2 if g["n"] >= 25 else 1]:
                yaw = math.radians(p[3]); tx, ty = -math.sin(yaw), math.cos(yaw)
                for kk in range(rnd.randint(3, 6)):
                    s_ = (kk + 1) // 2 * (1 if kk % 2 else -1) * 36.0 + rnd.uniform(-5, 5)
                    x, y = p[0] + tx * s_, p[1] + ty * s_
                    h = unreal.SystemLibrary.line_trace_single(welt, unreal.Vector(x, y, p[2] + 150), unreal.Vector(x, y, p[2] - 300),
                        unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, True, [], unreal.DrawDebugTrace.NONE, True)
                    t = h.to_tuple() if h else None
                    if not t or not t[0] or abs(t[4].z - p[2]) > 25: continue
                    liste.append((x, y, t[4].z, p[3] + rnd.uniform(-25, 25), True))
        for k, (x, y, z, yaw, auf_sitz) in enumerate(liste):
            a = ell.spawn_actor_from_object(sk, unreal.Vector(x, y, z), unreal.Rotator(0, 0, yaw - 90))
            a.set_actor_label("Taube_%03d_%02d" % (gi, k)); a.set_folder_path("Tauben/G%03d" % gi)
            a.tags = ["SpielTaube", "TaubeG_%d" % gi] + (["TaubeSitz"] if auf_sitz else [])
            s = rnd.uniform(0.9, 1.08); a.set_actor_scale3d(unreal.Vector(s, s, s))
            c = a.skeletal_mesh_component
            r = rnd.random(); acc = 0
            for v, w in VAR:
                acc += w
                if r <= acc: break
            c.set_material(0, mis[v])
            c.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
            a.set_actor_enable_collision(False)
            c.set_editor_property("cast_shadow", True)
            for prop, val in (("ld_max_draw_distance", 9000.0), ("bounds_scale", 2.5), ("component_use_fixed_skel_bounds", True), ("enable_update_rate_optimizations", True),
                              ("visibility_based_anim_tick_option", unreal.VisibilityBasedAnimTickOption.ONLY_TICK_POSE_WHEN_RENDERED)):
                try: c.set_editor_property(prop, val)
                except Exception as e: print("hinweis", prop, e)
            c.set_animation_mode(unreal.AnimationMode.ANIMATION_SINGLE_NODE)
            clip = clips[rnd.choice(["Stehen", "Umschauen"] if auf_sitz else ["Stehen", "Stehen", "Picken", "Picken", "Umschauen"])]
            ad = unreal.SingleAnimationPlayData(); ad.set_editor_property("anim_to_play", clip)
            ad.set_editor_property("saved_looping", True); ad.set_editor_property("saved_playing", True)
            ad.set_editor_property("saved_position", rnd.uniform(0, clip.get_play_length()))
            ad.set_editor_property("saved_play_rate", rnd.uniform(0.85, 1.15))
            c.set_editor_property("animation_data", ad)
            n += 1
    unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
    print("Tauben gesetzt", n)
_taube_setzen(_TB[0], _TB[1], _TB[0] == 0)
