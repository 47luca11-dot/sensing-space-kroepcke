import unreal, os
eal = unreal.EditorAssetLibrary; at = unreal.AssetToolsHelpers.get_asset_tools(); MEL = unreal.MaterialEditingLibrary
BASE = r"C:\Users\luca\Documents\Sensing Space\Claude Code\unreal\KroepckeUE\Import\Figuren"
for fid, name in (("andis", "Andis"),):
    d = "/Game/Figuren/" + name
    tt = unreal.AssetImportTask()
    tt.set_editor_property("filename", os.path.join(BASE, fid, "%s_albedo.png" % fid)); tt.set_editor_property("destination_path", d)
    tt.set_editor_property("destination_name", "T_%s_Albedo" % name)
    tt.set_editor_property("automated", True); tt.set_editor_property("save", True); tt.set_editor_property("replace_existing", True)
    at.import_asset_tasks([tt])
    t = eal.load_asset(d + "/T_%s_Albedo" % name)
    t.set_editor_property("never_stream", True); t.set_editor_property("lod_group", unreal.TextureGroup.TEXTUREGROUP_CHARACTER)
    eal.save_loaded_asset(t)
    mi = eal.load_asset(d + "/MI_" + name)
    MEL.set_material_instance_texture_parameter_value(mi, "Albedo", t); eal.save_loaded_asset(mi)
    print(name, "Textur neu", t.blueprint_get_size_x())
p = "/Game/Figuren/_Basis/ABP_TestWalk"
if eal.does_asset_exist(p):
    print("ABP_TestWalk gelöscht:", eal.delete_asset(p))
