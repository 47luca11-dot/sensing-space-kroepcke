SICHT='mesh'
def _kh(SICHT):
    import unreal, json
    eal = unreal.EditorAssetLibrary; ell = unreal.EditorLevelLibrary
    fig = next(a for a in ell.get_all_level_actors() if a.get_actor_label() == "Vorschau_Luca1")
    sk = fig.skeletal_mesh_component
    da = [a for a in ell.get_all_level_actors() if str(a.get_folder_path()) == "Splat_Test"]
    if da and da[0].get_attach_parent_actor() != fig:
        for a in da: a.destroy_actor()
        da = []
    if not da:
        liste = json.load(open(r"C:\Users\luca\Documents\Sensing Space\Claude Code\output\hannover\unreal\KroepckeUE\Import\Splat\bv9_knochen\liste.json"))
        import re
        for name, _ in [x for x in liste if not re.match(r"^(hand|palm|thumb|f_)", x[0])]:
            sm = eal.load_asset("/Game/Figuren/_Splat/Luca1K/SMS_bv9_%s/StaticMeshes/SMS_bv9_%s" % (name, name))
            a = ell.spawn_actor_from_object(sm, fig.get_actor_location(), fig.get_actor_rotation())
            a.set_actor_label("SplatK_" + name); a.set_folder_path("Splat_Test")
            c = a.static_mesh_component
            c.set_editor_property("cast_shadow", False); c.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
            c.set_mobility(unreal.ComponentMobility.MOVABLE)
            a.attach_to_component(sk, name, unreal.AttachmentRule.SNAP_TO_TARGET, unreal.AttachmentRule.SNAP_TO_TARGET, unreal.AttachmentRule.KEEP_WORLD, False)
            da.append(a)
    for a in da: a.set_actor_hidden_in_game(SICHT != "splats"); a.set_is_temporarily_hidden_in_editor(SICHT != "splats")
    mi_s = eal.load_asset("/Game/Figuren/_Splat/MI_Luca1_Splat"); mi_n = eal.load_asset("/Game/Figuren/Luca1/MI_Luca1")
    for i, mt in enumerate(sk.get_materials()):
        if mt and mt.get_name() in ("MI_Luca1", "MI_Luca1_Splat"): sk.set_material(i, mi_s if SICHT == "splats" else mi_n)
    print("Splat-Actors", len(da), SICHT)
_kh(SICHT)
