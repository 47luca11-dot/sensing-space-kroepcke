FIGS=[("bv12","Carlos")]; NSTAERKE=1.0
# 8K-Albedo + Normal-Map je Figur importieren, M_FigurScan um Normal-Eingang erweitern, MIs setzen.
# Vorher im Remote-Globals: FIGS = [("bv9","Luca1"), ...]
import unreal, os
eal = unreal.EditorAssetLibrary; at = unreal.AssetToolsHelpers.get_asset_tools(); MEL = unreal.MaterialEditingLibrary
BASE = r"C:\Users\luca\Documents\Sensing Space\Claude Code\output\hannover\unreal\KroepckeUE\Import\Figuren"
m = eal.load_asset("/Game/Figuren/_Basis/M_FigurScan")
_hat = any(isinstance(e, unreal.MaterialExpressionTextureSampleParameter2D) and str(e.get_editor_property("parameter_name")) == "Normal" for e in MEL.get_material_expressions(m))
if not _hat:
    tn = MEL.create_material_expression(m, unreal.MaterialExpressionTextureSampleParameter2D, -700, 300)
    tn.set_editor_property("parameter_name", "Normal")
    tn.set_editor_property("sampler_type", unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL)
    tn.set_editor_property("texture", eal.load_asset("/Engine/EngineMaterials/FlatNormal"))
    _nst = MEL.create_material_expression(m, unreal.MaterialExpressionScalarParameter, -700, 520)
    _nst.set_editor_property("parameter_name", "NormalStaerke"); _nst.set_editor_property("default_value", 1.0)
    fl = MEL.create_material_expression(m, unreal.MaterialExpressionFunctionInput if False else unreal.MaterialExpressionMaterialFunctionCall, -400, 350)
    fl.set_material_function(eal.load_asset("/Engine/Functions/Engine_MaterialFunctions02/Utility/FlattenNormal"))
    MEL.connect_material_expressions(tn, "RGB", fl, "Normal")
    one_minus = MEL.create_material_expression(m, unreal.MaterialExpressionOneMinus, -550, 520)
    MEL.connect_material_expressions(_nst, "", one_minus, "")
    MEL.connect_material_expressions(one_minus, "", fl, "Flatness")
    MEL.connect_material_property(fl, "", unreal.MaterialProperty.MP_NORMAL)
    MEL.recompile_material(m); eal.save_loaded_asset(m)
    print("M_FigurScan: Normal-Eingang ergänzt")
def imp(datei, ziel, name, normal):
    tt = unreal.AssetImportTask()
    tt.set_editor_property("filename", datei); tt.set_editor_property("destination_path", ziel)
    tt.set_editor_property("destination_name", name)
    tt.set_editor_property("automated", True); tt.set_editor_property("save", False); tt.set_editor_property("replace_existing", True)
    at.import_asset_tasks([tt])
    t = eal.load_asset(ziel + "/" + name)
    t.set_editor_property("lod_group", unreal.TextureGroup.TEXTUREGROUP_CHARACTER)
    t.set_editor_property("max_texture_size", 8192)
    if normal:
        t.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_NORMALMAP)
        t.set_editor_property("srgb", False); t.set_editor_property("flip_green_channel", True)
        t.set_editor_property("never_stream", False)
    else:
        t.set_editor_property("never_stream", True)
    eal.save_loaded_asset(t)
    return t
for fid, name in FIGS:
    d = "/Game/Figuren/" + name; k8 = os.path.join(BASE, fid, "k8")
    mi = eal.load_asset(d + "/MI_" + name)
    a = imp(os.path.join(k8, "%s_albedo.png" % fid), d, "T_%s_Albedo8K" % name, False)
    MEL.set_material_instance_texture_parameter_value(mi, "Albedo", a)
    if os.path.exists(os.path.join(k8, "%s_normal.png" % fid)):
        n = imp(os.path.join(k8, "%s_normal.png" % fid), d, "T_%s_Normal8K" % name, True)
        MEL.set_material_instance_texture_parameter_value(mi, "Normal", n)
        MEL.set_material_instance_scalar_parameter_value(mi, "NormalStaerke", globals().get("NSTAERKE", 1.0))
    eal.save_loaded_asset(mi)
    print(name, "8K gesetzt", a.blueprint_get_size_x())
