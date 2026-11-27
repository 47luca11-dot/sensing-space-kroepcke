import unreal
eal = unreal.EditorAssetLibrary
SMS = unreal.get_editor_subsystem(unreal.SkeletalMeshEditorSubsystem)
for n in ["Carlos", "Luca1", "Luca2", "Mo", "Andis"]:
    d = "/Game/Figuren/" + n
    t = eal.load_asset(d + "/T_%s_Albedo" % n)
    t.set_editor_property("never_stream", True)
    t.set_editor_property("mip_gen_settings", unreal.TextureMipGenSettings.TMGS_FROM_TEXTURE_GROUP)
    eal.save_loaded_asset(t)
    skm = eal.load_asset(d + "/SK_" + n)
    print(n, "Ecken LOD0", SMS.get_num_verts(skm, 0), "Textur", t.blueprint_get_size_x(), "nie streamen", t.get_editor_property("never_stream"))
