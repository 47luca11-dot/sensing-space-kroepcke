def _sb():
    import unreal, array, time
    t0 = time.time()
    eal = unreal.EditorAssetLibrary; ell = unreal.EditorLevelLibrary
    for a in ell.get_all_level_actors():
        if str(a.get_folder_path()) == "Splat_Test": a.destroy_actor()
    fig = next(a for a in ell.get_all_level_actors() if a.get_actor_label() == "Vorschau_Luca1")
    c = fig.skeletal_mesh_component
    c.stop(); c.set_animation_mode(unreal.AnimationMode.ANIMATION_CUSTOM_MODE)   # Bind-Pose
    sm = eal.load_asset("/Game/Figuren/_Splat/SM_SplatEllipsoid")
    ext = sm.get_bounding_box().max; print("Quad-Halbmaß", ext)
    hb = max(ext.x, ext.y, ext.z)
    d = array.array("f"); d.frombytes(open(r"C:\Users\luca\Documents\Sensing Space\Claude Code\output\hannover\unreal\KroepckeUE\Import\Figuren\bv9\splats_ue.bin", "rb").read())
    n = len(d) // 16
    act = ell.spawn_actor_from_class(unreal.Actor, fig.get_actor_location(), fig.get_actor_rotation())
    act.set_actor_label("Splat_Luca1"); act.set_folder_path("Splat_Test")
    ism = unreal.SubobjectDataBlueprintFunctionLibrary if False else None
    comp = unreal.InstancedStaticMeshComponent(outer=act, name="Splats")
    act.set_editor_property("root_component", comp)
    comp.set_static_mesh(sm); comp.set_num_custom_data_floats(4)
    comp.set_editor_property("cast_shadow", False); comp.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
    comp.set_world_transform(fig.get_actor_transform(), False, False)
    comp.register_component() if hasattr(comp, "register_component") else None
    k = 2.5 / hb      # Quad-Rand = 2.5 Sigma
    ts = []
    mk = unreal.MathLibrary.make_rot_from_xz
    for i in range(n):
        o = i * 16
        ts.append(unreal.Transform(unreal.Vector(d[o], d[o+1], d[o+2]),
                  mk(unreal.Vector(d[o+3], d[o+4], d[o+5]), unreal.Vector(d[o+6], d[o+7], d[o+8])),
                  unreal.Vector(d[o+9] * k, d[o+10] * k, d[o+11] * k)))
    print("Transforms", n, "%.0fs" % (time.time() - t0))
    comp.add_instances(ts, False, False)
    sv = comp.set_custom_data_value
    print("Instanzen", comp.get_instance_count(), "%.0fs" % (time.time() - t0))
    for i in range(n):
        o = i * 16
        for j in range(4): sv(i, j, d[o+12+j], False)
    o = (n - 1) * 16; sv(n - 1, 3, d[o+15], True)
    print("Splat-Test fertig %.0fs" % (time.time() - t0))
_sb()
