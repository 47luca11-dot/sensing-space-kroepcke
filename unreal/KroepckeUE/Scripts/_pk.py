ZEIGEN = ['Fernstadt', 'k_0_344', 'k_-344_0', 'k_344_0']
KAMS = {}
# Pruefkarte nur fuer Bilder (wird nie gespeichert): neues leeres Level, Licht wie im Kern, Karten aus ZEIGEN als Teillevel, Kameras KAMS (Spiel-m)
def _lp(Z, KAMS):
    import unreal
    ell = unreal.EditorLevelLibrary; LES = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem); U = unreal.EditorLevelUtils
    if "/Maps/" in ell.get_editor_world().get_path_name() and "Pruef" not in ell.get_editor_world().get_path_name(): LES.save_current_level()
    unreal.EditorLoadingAndSavingUtils.new_blank_map(False)
    w = ell.get_editor_world(); V = unreal.Vector
    sun = ell.spawn_actor_from_class(unreal.DirectionalLight, V(0, 0, 3000), unreal.MathLibrary.make_rot_from_x(V(0.52551, -0.55359, -0.64605))); lc = sun.light_component
    lc.set_editor_property("mobility", unreal.ComponentMobility.MOVABLE); lc.set_editor_property("intensity", 75000.0); lc.set_editor_property("atmosphere_sun_light", True)
    ell.spawn_actor_from_class(unreal.SkyAtmosphere, V(0, 0, 0))
    sk = ell.spawn_actor_from_class(unreal.SkyLight, V(0, 0, 500)).get_component_by_class(unreal.SkyLightComponent)
    sk.set_editor_property("mobility", unreal.ComponentMobility.MOVABLE); sk.set_editor_property("real_time_capture", True)
    for k in Z:
        n = "/Game/Maps/Ring/" + (k if not k.startswith("k_") else "R_" + k.replace("-", "m")); print(n, bool(U.add_level_to_world(w, n, unreal.LevelStreamingDynamic)))
    for name, (p, t) in KAMS.items():
        P = V(p[0]*100, p[2]*100, p[1]*100); T = V(t[0]*100, t[2]*100, t[1]*100)
        ell.spawn_actor_from_class(unreal.CineCameraActor, P, unreal.MathLibrary.find_look_at_rotation(P, T)).set_actor_label(name)
    for a in ell.get_all_level_actors():
        t = [str(x) for x in a.tags]
        if "FernStadt" in t: a.set_is_temporarily_hidden_in_editor(any(("Fern_" + k) in t for k in Z))
    import math                                          # je Detailkachel: P_<k>_s schraeg, P_<k>_a Augenhoehe an einer Baumreihe (Hoehe per Strahl)
    for k in Z:
        if not k.startswith("k_"): continue
        cx, cz = [int(v) * 100 for v in k.split("_")[1:]]; r = "R_" + k.replace("-", "m")
        def kam(n, P, T): ell.spawn_actor_from_class(unreal.CineCameraActor, P, unreal.MathLibrary.find_look_at_rotation(P, T)).set_actor_label(n)
        kam("P_%s_s" % k, V(cx, cz + 15000, 9500), V(cx, cz - 1000, 0))
        B = sorted((math.hypot(a.get_actor_location().x - cx, a.get_actor_location().y - cz), i, a.get_actor_location()) for i, a in enumerate(ell.get_all_level_actors())
                   if str(a.get_folder_path()) == "Baeume" and r + "." in a.get_path_name())
        L = [(d, t[2], u[2]) for t in B[:14] for u in B[:40] for d in [math.hypot(t[2].x - u[2].x, t[2].y - u[2].y)] if 900 < d < 3000]
        if L:
            d, t, u = L[0]; e = V((u.x - t.x) / d, (u.y - t.y) / d, 0); q = V(-e.y, e.x, 0)
            if (V(cx, cz, 0) - t).dot(q) < 0: q = V(e.y, -e.x, 0)
            P = t + q * 450 - e * 600; kam("P_%s_a" % k, V(P.x, P.y, t.z + 175), V(P.x + e.x * 1500 - q.x * 300, P.y + e.y * 1500 - q.y * 300, t.z + 420))
        else: kam("P_%s_a" % k, V(cx, cz, 900), V(cx - 5000, cz - 5000, 500)); print("ohne Baumreihe", k)
    print("PRUEFKARTE", len(ell.get_all_level_actors()))
_lp(ZEIGEN, KAMS)
