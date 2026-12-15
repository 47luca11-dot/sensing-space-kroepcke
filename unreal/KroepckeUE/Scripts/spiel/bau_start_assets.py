# Editor-Skript: Assets für den Startbildschirm. Schmalschrift (Roboto Bold Condensed, statt Teko im Browser) und Verlaufs-Materialien.
import unreal, os
eal = unreal.EditorAssetLibrary; MEL = unreal.MaterialEditingLibrary; at = unreal.AssetToolsHelpers.get_asset_tools()
UI = "/Game/Spiel/UI"
QUELLE = os.path.join(os.environ.get("LOCALAPPDATA", ""), "Microsoft", "Windows", "Fonts", "Roboto-BoldCondensed.ttf")

# --- Schrift ---
if not eal.does_asset_exist(UI + "/FF_RobotoSchmal"):
    t = unreal.AssetImportTask(); t.set_editor_property("filename", QUELLE); t.set_editor_property("destination_path", UI)
    t.set_editor_property("destination_name", "FF_RobotoSchmal"); t.set_editor_property("automated", True); t.set_editor_property("save", True)
    at.import_asset_tasks([t])
    print("Import:", t.get_editor_property("imported_object_paths"))
face = eal.load_asset(UI + "/FF_RobotoSchmal")
print("FontFace", face, type(face))
if isinstance(face, unreal.Font):
    font = face
else:
    if not eal.does_asset_exist(UI + "/F_Schmal"):
        at.create_asset("F_Schmal", UI, unreal.Font, unreal.FontFactory())
    font = eal.load_asset(UI + "/F_Schmal")
    font.set_editor_property("font_cache_type", unreal.FontCacheType.RUNTIME)
    cf = font.get_editor_property("composite_font")
    # CompositeFont-Felder sind in Python nicht freigegeben -> über Export-Text setzen
    q = chr(39)
    cf.import_text(('(DefaultTypeface=(Fonts=((Name="Bold",Font=(FontFaceAsset="/Script/Engine.FontFace' + q + '%s' + q + '")))),'
                    'FallbackTypeface=(Typeface=(Fonts=((Name="Regular",Font=(FontFaceAsset="/Script/Engine.FontFace' + q +
                    '/Engine/EngineFonts/Faces/DroidSansFallback.DroidSansFallback' + q + '")))),ScalingFactor=1.000000),'
                    'SubTypefaces=,bEnableAscentDescentOverride=True)') % face.get_path_name())
    font.set_editor_property("composite_font", cf)
    print(font.get_editor_property("composite_font").export_text()[:200])
    eal.save_loaded_asset(font)
print("Schrift", font.get_path_name())


# --- Verläufe (UI-Material, schwarz mit Deckkraft-Verlauf) ---
def verlauf(name, code):
    p = UI + "/" + name
    m = eal.load_asset(p) if eal.does_asset_exist(p) else at.create_asset(name, UI, unreal.Material, unreal.MaterialFactoryNew())
    MEL.delete_all_material_expressions(m)
    m.set_editor_property("material_domain", unreal.MaterialDomain.MD_UI)
    m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_TRANSLUCENT)
    uv = MEL.create_material_expression(m, unreal.MaterialExpressionTextureCoordinate, -600, 0)
    cu = MEL.create_material_expression(m, unreal.MaterialExpressionCustom, -300, 0)
    cu.set_editor_property("output_type", unreal.CustomMaterialOutputType.CMOT_FLOAT1)
    cu.set_editor_property("code", code)
    ci = unreal.CustomInput(); ci.set_editor_property("input_name", "UV"); cu.set_editor_property("inputs", [ci])
    MEL.connect_material_expressions(uv, "", cu, "UV")
    farbe = MEL.create_material_expression(m, unreal.MaterialExpressionConstant3Vector, -300, -150)
    farbe.set_editor_property("constant", unreal.LinearColor(0.0025, 0.003, 0.0045, 1))
    MEL.connect_material_property(farbe, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    MEL.connect_material_property(cu, "", unreal.MaterialProperty.MP_OPACITY)
    MEL.recompile_material(m); eal.save_loaded_asset(m)
    print("Material", name)


# hinter dem Panel: von links transparent nach rechts dunkel (wie #panel::before im Browser)
verlauf("M_VerlaufPanel", "return saturate(UV.x / 0.24) * 0.74;")
# unten hinter dem Roster und oben hinter der Leiste
verlauf("M_VerlaufUnten", "return pow(saturate((UV.y - 0.0) / 1.0), 1.6) * 0.78;")
verlauf("M_VerlaufOben", "return pow(saturate(1.0 - UV.y), 1.4) * 0.7;")
# leichte Vignette über dem ganzen Bild (Kino-Look)
verlauf("M_Vignette", "float2 d = (UV - 0.5) * float2(1.0, 1.15); return saturate(pow(length(d) * 1.35, 2.6)) * 0.55;")
