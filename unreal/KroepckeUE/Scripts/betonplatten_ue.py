# Kröpcke-Betonplatten (Scripts/texturen/betonplatten.py) importieren und allen Platten-/Platzbelägen zuweisen
import unreal, os, json
eal = unreal.EditorAssetLibrary; mel = unreal.MaterialEditingLibrary; at = unreal.AssetToolsHelpers.get_asset_tools()
SID = "kroepcke_betonplatten"; SRC = r"C:\Users\luca\Documents\Sensing Space\Claude Code\output\hannover\unreal\KroepckeUE\Import\pbr\%s" % SID
DEST = "/Game/Kroepcke/PBR/" + SID
tex = {}
for k in ("D", "NR"):
    t = unreal.AssetImportTask(); t.filename = os.path.join(SRC, "T_%s_%s.png" % (SID, k)); t.destination_path = DEST
    t.automated = True; t.replace_existing = True; t.save = True
    at.import_asset_tasks([t])
    a = eal.load_asset("%s/T_%s_%s" % (DEST, SID, k))
    if k == "NR":
        a.set_editor_property("srgb", False); a.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_MASKS)
    eal.save_loaded_asset(a); tex[k] = a
meta = json.load(open(os.path.join(SRC, "pbr.json"), encoding="utf-8"))
mean = meta["albedo_mittel"]
ALT = ("T_brick_pavement_02_D", "T_concrete_pavement_02_D", "T_pavement_04_D")
n = 0
for p in eal.list_assets("/Game/Kroepcke", recursive=True, include_folder=False):
    if "/MI_PBR_" not in p: continue
    mi = eal.load_asset(p); d = ""
    for tp in mi.texture_parameter_values:
        if str(tp.parameter_info.name) == "D" and tp.parameter_value: d = tp.parameter_value.get_name()
    if d not in ALT and d != "T_%s_D" % SID: continue
    mel.set_material_instance_texture_parameter_value(mi, "D", tex["D"])
    mel.set_material_instance_texture_parameter_value(mi, "R", tex["NR"])
    for k, v in (("TileCm", 240.0), ("Relief", 0.6), ("Kontrast", 1.0), ("TexFarbe", 0.35), ("ReplaceK", 1.0),
                 ("AlbedoT", 0.29), ("RoughK", 1.0), ("RoughF", 1.0), ("RoughO", 0.0), ("Matt", 2.0)):
        mel.set_material_instance_scalar_parameter_value(mi, k, v)
    mel.set_material_instance_vector_parameter_value(mi, "TexMean", unreal.LinearColor(*mean, 1))
    mel.set_material_instance_vector_parameter_value(mi, "Tint", unreal.LinearColor(1.02, 1.0, 0.97, 1))
    eal.save_loaded_asset(mi); n += 1
print("Betonplatten zugewiesen:", n)
