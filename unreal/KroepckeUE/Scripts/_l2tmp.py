FID="bv10"; NAME="Luca2"; SUF="b"
import unreal
eal = unreal.EditorAssetLibrary; at = unreal.AssetToolsHelpers.get_asset_tools(); MEL = unreal.MaterialEditingLibrary
def neu(fid, name, suffix):
    tt = unreal.AssetImportTask()
    tt.set_editor_property("filename", r"C:\Users\luca\Documents\Sensing Space\Claude Code\output\hannover\unreal\KroepckeUE\Import\Figuren\%s\k8\%s_albedo.png" % (fid, fid))
    tt.set_editor_property("destination_path", "/Game/Figuren/" + name); tt.set_editor_property("destination_name", "T_%s_Albedo8K_%s" % (name, suffix))
    tt.set_editor_property("automated", True); tt.set_editor_property("save", False); tt.set_editor_property("replace_existing", True)
    at.import_asset_tasks([tt])
    t = eal.load_asset("/Game/Figuren/%s/T_%s_Albedo8K_%s" % (name, name, suffix))
    t.set_editor_property("lod_group", unreal.TextureGroup.TEXTUREGROUP_CHARACTER); t.set_editor_property("max_texture_size", 8192); t.set_editor_property("never_stream", False)
    eal.save_loaded_asset(t)
    mi = eal.load_asset("/Game/Figuren/%s/MI_%s" % (name, name)); MEL.set_material_instance_texture_parameter_value(mi, "Albedo", t); eal.save_loaded_asset(mi)
    print(name, "Albedo neu", t.get_name())
neu(FID, NAME, SUF)
