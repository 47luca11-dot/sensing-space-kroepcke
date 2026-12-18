"""Rauch der echten Welt, Fassung 15.12.2026 -> /Game/Prolog/Material/M_PP_Smog3 (Shader: smog.hlsl, Rauschen: Import/smog/T_Rauschen.png).
Bau im Mini-Projekt: smog/bau.sh. Werte zur Laufzeit: spiel/welten.SMOG["smog"] und spiel/smog.py"""
import unreal, os
U = r"C:\Users\luca\Documents\Sensing Space\Claude Code\output\hannover\unreal\KroepckeUE"; D = "/Game/Prolog/Material"; N = "M_PP_Smog3"
eal = unreal.EditorAssetLibrary; at = unreal.AssetToolsHelpers.get_asset_tools(); MEL = unreal.MaterialEditingLibrary
t = unreal.AssetImportTask(); t.filename = os.path.join(U, "Import", "smog", "T_Rauschen.png"); t.destination_path = D; t.destination_name = "T_Rauschen"; t.automated = True; t.replace_existing = True; t.save = False
at.import_asset_tasks([t]); tx = eal.load_asset(D + "/T_Rauschen")
tx.set_editor_property("srgb", False); tx.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_VECTOR_DISPLACEMENTMAP); tx.set_editor_property("mip_gen_settings", unreal.TextureMipGenSettings.TMGS_NO_MIPMAPS)
tx.set_editor_property("never_stream", True); eal.save_loaded_asset(tx, False)
mp = D + "/" + N
if eal.does_asset_exist(mp): m = eal.load_asset(mp); MEL.delete_all_material_expressions(m)
else: m = at.create_asset(N, D, unreal.Material, unreal.MaterialFactoryNew())
m.set_editor_property("material_domain", unreal.MaterialDomain.MD_POST_PROCESS)
for n_ in ("BL_SCENE_COLOR_AFTER_TONEMAPPING", "BL_AFTER_TONEMAPPING"):
    if hasattr(unreal.BlendableLocation, n_): m.set_editor_property("blendable_location", getattr(unreal.BlendableLocation, n_)); break
ex = lambda c, x, y: MEL.create_material_expression(m, c, x, y)
def st(i, y): e = ex(unreal.MaterialExpressionSceneTexture, -900, y); e.set_editor_property("scene_texture_id", i); return e
EIN = [("Bild", st(unreal.SceneTextureId.PPI_POST_PROCESS_INPUT0, -600), "Color"), ("CD", st(unreal.SceneTextureId.PPI_CUSTOM_DEPTH, -500), "Color"), ("SD", st(unreal.SceneTextureId.PPI_SCENE_DEPTH, -400), "Color"),
       ("WP", ex(unreal.MaterialExpressionWorldPosition, -900, -300), ""), ("CP", ex(unreal.MaterialExpressionCameraPositionWS, -900, -200), ""), ("T", ex(unreal.MaterialExpressionTime, -900, -100), ""),
       ("UV", ex(unreal.MaterialExpressionScreenPosition, -900, -50), "ViewportUV")]
to = ex(unreal.MaterialExpressionTextureObject, -900, 20); to.set_editor_property("texture", tx); to.set_editor_property("sampler_type", unreal.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR); EIN.append(("TX", to, ""))
for i, (n, v) in enumerate(dict(Dichte=.0011, SeeZ=1500, Abfall=420, MaxWeit=30000, Skala=.0016, Brodeln=.5, Kontrast=1.2, Anteil=1, BodenZ=0, Nah=110, BodenSchicht=2.2, Enge=.35, Asche=.8, LampeWeit=1500, Kontur=2.6, HellUnten=.75, Streu=7, Rot=0).items()):
    e = ex(unreal.MaterialExpressionScalarParameter, -900, 100 + i * 60); e.set_editor_property("parameter_name", n); e.set_editor_property("default_value", float(v)); EIN.append((n, e, ""))
for i, (n, v) in enumerate(dict(Farbe=(.50, .42, .27, 1), Dunkel=(.085, .072, .05, 1), Sonne=(.4, .3, .6, 0), SonnenFarbe=(.55, .30, .10, 1), Drift=(0, 0, 0, 0), Lampe=(0, 0, -99999, 0), LampeFarbe=(0, 0, 0, 1), InnenM=(0, 0, -99999, 0), InnenR=(1, 1, 1, 0)).items()):
    e = ex(unreal.MaterialExpressionVectorParameter, -900, 1000 + i * 80); e.set_editor_property("parameter_name", n); e.set_editor_property("default_value", unreal.LinearColor(*[float(x) for x in v])); EIN.append((n, e, ""))
cu = ex(unreal.MaterialExpressionCustom, -400, 0); cu.set_editor_property("output_type", unreal.CustomMaterialOutputType.CMOT_FLOAT3)
cu.set_editor_property("code", open(os.path.join(U, "Scripts", "smog", "smog.hlsl"), encoding="utf-8").read())
ins = []
for n, e, a in EIN: c = unreal.CustomInput(); c.set_editor_property("input_name", n); ins.append(c)
cu.set_editor_property("inputs", ins); print("Anschluesse", all([MEL.connect_material_expressions(e, a, cu, n) for n, e, a in EIN]))
MEL.connect_material_property(cu, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR); MEL.recompile_material(m)
try: s = MEL.get_statistics(m); print("Statistik PS", s.num_pixel_shader_instructions, "Tex", s.num_pixel_texture_samples)
except Exception as e: print("Statistik", e)
print("SMOG3 gespeichert", eal.save_loaded_asset(m, False))
