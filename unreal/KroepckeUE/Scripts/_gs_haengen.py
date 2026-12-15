# Erwartet NAME, SICHT ('splats'|'mesh'): SKG_<NAME> als SkeletalMeshActor an Vorschau_<NAME> hängen (Leader Pose), alte Knochen-Splats weg
def _gh(NAME, SICHT):
    import unreal
    eal = unreal.EditorAssetLibrary; ell = unreal.EditorLevelLibrary
    fig = next(a for a in ell.get_all_level_actors() if a.get_actor_label() == globals().get("ZIEL", "Vorschau_" + NAME))
    sk = fig.skeletal_mesh_component
    for a in ell.get_all_level_actors():
        if str(a.get_folder_path()) == "Splat_Test" and a.get_attach_parent_actor() != fig: a.destroy_actor()
    da = [a for a in ell.get_all_level_actors() if str(a.get_folder_path()) == "Splat_Test"]
    if not da:
        a = ell.spawn_actor_from_class(unreal.SkeletalMeshActor, fig.get_actor_location(), fig.get_actor_rotation())
        a.set_actor_label("GS_" + NAME); a.set_folder_path("Splat_Test")
        c = a.skeletal_mesh_component
        c.set_skeletal_mesh_asset(eal.load_asset(globals().get("SKG", "/Game/Figuren/_Splat/GS/SKG_" + NAME)))
        c.set_editor_property("cast_shadow", False); c.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION); a.set_actor_enable_collision(False)
        setattr(c, "component_use_fixed_skel_bounds", True)
        a.attach_to_component(sk, "", unreal.AttachmentRule.SNAP_TO_TARGET, unreal.AttachmentRule.SNAP_TO_TARGET, unreal.AttachmentRule.SNAP_TO_TARGET, False)
        c.set_leader_pose_component(sk, True)
        da = [a]
    for a in da:                                # Asset immer setzen (Test-Mesh <-> Figur wechseln)
        c = a.skeletal_mesh_component; c.set_skeletal_mesh_asset(eal.load_asset(globals().get("SKG", "/Game/Figuren/_Splat/GS/SKG_" + NAME))); c.set_leader_pose_component(sk, True)
    for a in da: a.set_actor_hidden_in_game(SICHT != "splats"); a.set_is_temporarily_hidden_in_editor(SICHT != "splats")
    mi_s = eal.load_asset("/Game/Figuren/_Splat/MI_%s_Splat" % NAME); mi_n = eal.load_asset("/Game/Figuren/%s/MI_%s" % (NAME, NAME))
    for i, mt in enumerate(sk.get_materials()):
        if mt and mt.get_name() in ("MI_" + NAME, "MI_%s_Splat" % NAME): sk.set_material(i, mi_s if SICHT == "splats" and mi_s else mi_n)
    print("GS-Actor", NAME, len(da), SICHT)
_gh(NAME, SICHT)
