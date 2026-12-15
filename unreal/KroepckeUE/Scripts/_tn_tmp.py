FID="bv12"; NAME="Carlos"; SUF="c"
# Albedo+Normal einer Figur unter neuem Namen (Suffix SUF) importieren und ins MI setzen. Globals: FID, NAME, SUF
import unreal
eal = unreal.EditorAssetLibrary; at = unreal.AssetToolsHelpers.get_asset_tools(); MEL = unreal.MaterialEditingLibrary
B = r"C:\Users\luca\Documents\Sensing Space\Claude Code\output\hannover\unreal\KroepckeUE\Import\Figuren\%s\k8" % FID
d = "/Game/Figuren/" + NAME; mi = eal.load_asset(d + "/MI_" + NAME)
for datei, art, normal in (("%s_albedo.png" % FID, "Albedo", False), ("%s_normal.png" % FID, "Normal", True)):
    name = "T_%s_%s8K_%s" % (NAME, art, SUF)
    tt = unreal.AssetImportTask(); tt.set_editor_property("filename", B + "\\" + datei); tt.set_editor_property("destination_path", d)
    tt.set_editor_property("destination_name", name); tt.set_editor_property("automated", True); tt.set_editor_property("save", False); tt.set_editor_property("replace_existing", True)
    at.import_asset_tasks([tt])
    t = eal.load_asset(d + "/" + name)
    t.set_editor_property("lod_group", unreal.TextureGroup.TEXTUREGROUP_CHARACTER); t.set_editor_property("never_stream", False)
    if normal:
        t.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_NORMALMAP); t.set_editor_property("srgb", False); t.set_editor_property("flip_green_channel", True)
    eal.save_loaded_asset(t)
    MEL.set_material_instance_texture_parameter_value(mi, art, t)
eal.save_loaded_asset(mi); print(NAME, "neu", SUF)
