SICHT='splats'; NAME='Andis'; FID='andis'; ZIEL='Serie_Andis'
# Erwartet SICHT ('splats'|'mesh'), NAME (Figur), FID (bv9 ...). Hängt Knochen-Splats an Vorschau_<NAME>.
def _kh(SICHT, NAME, FID):
    import unreal, json
    eal = unreal.EditorAssetLibrary; ell = unreal.EditorLevelLibrary
    fig = next(a for a in ell.get_all_level_actors() if a.get_actor_label() == globals().get("ZIEL", "Vorschau_" + NAME))
    sk = fig.skeletal_mesh_component
    alle = [a for a in ell.get_all_level_actors() if str(a.get_folder_path()) == "Splat_Test"]
    da = [a for a in alle if a.get_attach_parent_actor() == fig]
    for a in alle:
        if a not in da: a.destroy_actor()
    if not da:
        with open(r"C:\Users\luca\Documents\Sensing Space\Claude Code\output\hannover\unreal\KroepckeUE\Import\Splat\%s_knochen\liste.json" % FID) as f: liste = json.load(f)
        for name, _ in liste:
            sm = eal.load_asset("/Game/Figuren/_Splat/%sK/SMS_%s_%s/StaticMeshes/SMS_%s_%s" % (NAME, FID, name, FID, name))
            a = ell.spawn_actor_from_object(sm, fig.get_actor_location(), fig.get_actor_rotation())
            a.set_actor_label("SplatK_%s_%s" % (NAME, name)); a.set_folder_path("Splat_Test")
            c = a.static_mesh_component
            c.set_editor_property("cast_shadow", False); c.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
            c.set_mobility(unreal.ComponentMobility.MOVABLE); a.set_actor_enable_collision(False)
            a.attach_to_component(sk, name, unreal.AttachmentRule.SNAP_TO_TARGET, unreal.AttachmentRule.SNAP_TO_TARGET, unreal.AttachmentRule.KEEP_WORLD, False)
            da.append(a)
    for a in da: a.set_actor_hidden_in_game(SICHT != "splats"); a.set_is_temporarily_hidden_in_editor(SICHT != "splats")
    mi_s = eal.load_asset("/Game/Figuren/_Splat/MI_%s_Splat" % NAME); mi_n = eal.load_asset("/Game/Figuren/%s/MI_%s" % (NAME, NAME))
    for i, mt in enumerate(sk.get_materials()):
        if mt and mt.get_name() in ("MI_" + NAME, "MI_%s_Splat" % NAME): sk.set_material(i, mi_s if SICHT == "splats" else mi_n)
    print("Splat-Actors", NAME, len(da), SICHT)
_kh(SICHT, NAME, FID)
