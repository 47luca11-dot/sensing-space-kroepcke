# Läuft im Mini-Projekt RollerBau (../RollerBau/mini.sh): Import der FBX + Texturen, Materialien M_Roller / M_RollerLicht / M_RollerDisplay / M_RollerHaut
import unreal, os, glob
D = r"C:\Users\luca\Documents\Sensing Space\Claude Code\output\hannover\unreal\KroepckeUE\Import\Roller" + "\\"
Z = "/Game/Roller"; eal = unreal.EditorAssetLibrary; at = unreal.AssetToolsHelpers.get_asset_tools(); MEL = unreal.MaterialEditingLibrary; MP = unreal.MaterialProperty
unreal.SystemLibrary.execute_console_command(None, "Interchange.FeatureFlags.Import.FBX false")
def imp(datei, name, opt=None):
    t = unreal.AssetImportTask()
    for k, v in (("filename", datei), ("destination_path", Z), ("destination_name", name), ("automated", True), ("save", True), ("replace_existing", True)): t.set_editor_property(k, v)
    if opt: t.set_editor_property("options", opt)
    at.import_asset_tasks([t]); return eal.load_asset(Z + "/" + name)
TEX = {}
for datei, name, komp, srgb in (("b_albedo.png", "T_Roller_b", "TC_BC7", True), ("b_orm.png", "T_Roller_orm", "TC_MASKS", False), ("b_normal.png", "T_Roller_n", "TC_NORMALMAP", False), ("t_display.png", "T_Roller_display", "TC_BC7", True)):
    t = imp(D + datei, name); t.set_editor_property("compression_settings", getattr(unreal.TextureCompressionSettings, komp)); t.set_editor_property("srgb", srgb); eal.save_loaded_asset(t); TEX[name] = t
def mat(name):
    p = Z + "/" + name
    if eal.does_asset_exist(p): m = eal.load_asset(p); MEL.delete_all_material_expressions(m)
    else: m = at.create_asset(name, Z, unreal.Material, unreal.MaterialFactoryNew())
    m.set_editor_property("used_with_nanite", True); return m
def E(m, k, x, y, **kw):
    e = MEL.create_material_expression(m, getattr(unreal, "MaterialExpression" + k), x, y)
    for a, v in kw.items(): e.set_editor_property(a, v)
    return e
C = MEL.connect_material_expressions; P = MEL.connect_material_property; ST = unreal.MaterialSamplerType
# --- Hauptmaterial (Atlas)
m = mat("M_Roller")
b = E(m, "TextureSampleParameter2D", -700, -200, parameter_name="Albedo", texture=TEX["T_Roller_b"]); o = E(m, "TextureSampleParameter2D", -700, 100, parameter_name="ORM", texture=TEX["T_Roller_orm"], sampler_type=ST.SAMPLERTYPE_MASKS); n = E(m, "TextureSampleParameter2D", -700, 400, parameter_name="Normal", texture=TEX["T_Roller_n"], sampler_type=ST.SAMPLERTYPE_NORMAL)
P(b, "RGB", MP.MP_BASE_COLOR); P(o, "G", MP.MP_ROUGHNESS); P(o, "B", MP.MP_METALLIC); P(n, "RGB", MP.MP_NORMAL); P(o, "R", MP.MP_AMBIENT_OCCLUSION)
MEL.recompile_material(m); eal.save_loaded_asset(m); M0 = m
# --- Leuchten: Glas in Farbe + Leuchten über Parameter
m = mat("M_RollerLicht")
f = E(m, "VectorParameter", -600, -100, parameter_name="Glas", default_value=unreal.LinearColor(.5, .5, .5, 1)); l = E(m, "VectorParameter", -600, 150, parameter_name="Licht", default_value=unreal.LinearColor(1, 1, 1, 1)); s = E(m, "ScalarParameter", -600, 350, parameter_name="Staerke", default_value=0.0)
x = E(m, "Multiply", -300, 200); C(l, "", x, "A"); C(s, "", x, "B"); P(f, "", MP.MP_BASE_COLOR); P(x, "", MP.MP_EMISSIVE_COLOR); r = E(m, "ScalarParameter", -300, 0, parameter_name="Rauheit", default_value=.12); P(r, "", MP.MP_ROUGHNESS)
MEL.recompile_material(m); eal.save_loaded_asset(m); ML = m
# --- Display: 6x6 Felder, Parameter Feld = 0..25 Tempo, 26 Ruhebild
m = mat("M_RollerDisplay")
uv = E(m, "TextureCoordinate", -1300, 0, coordinate_index=1); fe = E(m, "ScalarParameter", -1300, 200, parameter_name="Feld", default_value=26.0); se = E(m, "Constant", -1300, 350, r=6.0)
mo = E(m, "Fmod", -1100, 200); C(fe, "", mo, "A"); C(se, "", mo, "B"); dv = E(m, "Divide", -1100, 320); C(fe, "", dv, "A"); C(se, "", dv, "B"); fl = E(m, "Floor", -980, 320); C(dv, "", fl, "")
ap = E(m, "AppendVector", -880, 240); C(mo, "", ap, "A"); C(fl, "", ap, "B"); ad = E(m, "Add", -760, 100); C(uv, "", ad, "A"); C(ap, "", ad, "B"); d6 = E(m, "Divide", -640, 100); C(ad, "", d6, "A"); C(se, "", d6, "B")
t = E(m, "TextureSampleParameter2D", -500, 100, parameter_name="Bild", texture=TEX["T_Roller_display"]); C(d6, "", t, "UVs"); s = E(m, "ScalarParameter", -500, 350, parameter_name="Staerke", default_value=1.0); x = E(m, "Multiply", -250, 200); C(t, "RGB", x, "A"); C(s, "", x, "B"); P(x, "", MP.MP_EMISSIVE_COLOR)
k = E(m, "Constant3Vector", -250, 0, constant=unreal.LinearColor(.008, .008, .009, 1)); P(k, "", MP.MP_BASE_COLOR); r = E(m, "Constant", -250, 80, r=.07); P(r, "", MP.MP_ROUGHNESS)
MEL.recompile_material(m); eal.save_loaded_asset(m); MD = m
# --- Haut der Griffhände
m = mat("M_RollerHaut")
v = E(m, "VertexColor", -700, 0); h = E(m, "VectorParameter", -700, 200, parameter_name="Haut", default_value=unreal.LinearColor(.22, .107, .07, 1)); x = E(m, "Multiply", -450, 80); C(v, "", x, "A"); C(h, "", x, "B"); x2 = E(m, "Multiply", -300, 80, const_b=1.25); C(x, "", x2, "A"); hs = E(m, "ScalarParameter", -300, 250, parameter_name="Handschuh", default_value=0.0); l1 = E(m, "LinearInterpolate", -120, 80); C(x2, "", l1, "A"); C(h, "", l1, "B"); C(hs, "", l1, "Alpha"); P(l1, "", MP.MP_BASE_COLOR)
a = E(m, "Constant", -450, 300, r=.52); c2 = E(m, "Constant", -450, 360, r=.30); lp = E(m, "LinearInterpolate", -250, 320); C(a, "", lp, "A"); C(c2, "", lp, "B"); C(v, "A", lp, "Alpha"); c3 = E(m, "Constant", -250, 400, r=.86); l2 = E(m, "LinearInterpolate", -80, 340); C(lp, "", l2, "A"); C(c3, "", l2, "B"); C(hs, "", l2, "Alpha"); P(l2, "", MP.MP_ROUGHNESS); sp = E(m, "Constant", -250, 450, r=.4); P(sp, "", MP.MP_SPECULAR)
MEL.recompile_material(m); eal.save_loaded_asset(m); MH = m
def mi(name, eltern, vek={}, ska={}):
    p = Z + "/" + name; i = eal.load_asset(p) if eal.does_asset_exist(p) else at.create_asset(name, Z, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    MEL.set_material_instance_parent(i, eltern)
    for k, q in vek.items(): MEL.set_material_instance_vector_parameter_value(i, k, unreal.LinearColor(*q, 1))
    for k, q in ska.items(): MEL.set_material_instance_scalar_parameter_value(i, k, q)
    MEL.update_material_instance(i); eal.save_loaded_asset(i); return i
SL = {"ROLLER": M0, "DISPLAY": mi("MI_Roller_Display", MD), "L_FRONT": mi("MI_Roller_Front", ML, dict(Glas=(.75, .77, .8), Licht=(1, .95, .85))), "L_RUECK": mi("MI_Roller_Rueck", ML, dict(Glas=(.35, .008, .006), Licht=(1, .02, .01))),
      "L_BLINKL": mi("MI_Roller_BlinkL", ML, dict(Glas=(.7, .22, .012), Licht=(1, .32, .01))), "L_BLINKR": mi("MI_Roller_BlinkR", ML, dict(Glas=(.7, .22, .012), Licht=(1, .32, .01))), "L_STATUS": mi("MI_Roller_Status", ML, dict(Glas=(.05, .3, .12), Licht=(.1, 1, .35)))}
lin = lambda c: tuple(((q + .055) / 1.055) ** 2.4 for q in c)
# Albedo der Scan-Haende gemessen (Median Handflaeche+Finger): Luca1 .28/.25/.23, Luca2 .63/.50/.46, Mo .39/.31/.27, Carlos .18/.18/.20 = dunkle Handschuhe
HT = {n: mi("MI_Haut_" + n, MH, dict(Haut=lin(c)), dict(Handschuh=1.0 if n == "Carlos" else 0.0)) for n, c in dict(Luca1=(.36, .30, .265), Luca2=(.60, .475, .435), Mo=(.42, .325, .28), Carlos=(.19, .19, .21)).items()}; SL["HAUT"] = HT["Luca1"]
sml = unreal.EditorStaticMeshLibrary
for f in sorted(glob.glob(D + "fbx\\*.fbx")):
    name = os.path.basename(f)[:-4]; ui = unreal.FbxImportUI(); ui.set_editor_property("import_mesh", True); ui.set_editor_property("import_as_skeletal", False); ui.set_editor_property("mesh_type_to_import", unreal.FBXImportType.FBXIT_STATIC_MESH)
    for k in ("import_animations", "import_materials", "import_textures"): ui.set_editor_property(k, False)
    sd = ui.get_editor_property("static_mesh_import_data")
    for k, q in (("combine_meshes", True), ("auto_generate_collision", False), ("generate_lightmap_u_vs", False), ("convert_scene", True), ("build_nanite", True), ("remove_degenerates", False), ("normal_import_method", unreal.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS_AND_TANGENTS), ("vertex_color_import_option", unreal.VertexColorImportOption.REPLACE)):
        try: sd.set_editor_property(k, q)
        except Exception as e: print("Option", k, e)
    sm = imp(f, name, ui); ml = sm.get_editor_property("static_materials"); neu = []
    for s in ml: q = str(s.get_editor_property("imported_material_slot_name")); s.set_editor_property("material_interface", SL.get(q.split(".")[0], M0)); neu.append(s)
    sm.set_editor_property("static_materials", neu)
    if "Park" in name: sml.remove_collisions(sm); print("Kollision", sml.set_convex_decomposition_collisions(sm, 8, 16, 100000))
    eal.save_loaded_asset(sm); bb = sm.get_bounding_box(); print(name, [str(s.get_editor_property("imported_material_slot_name")) for s in neu], "Min", [round(q, 1) for q in (bb.min.x, bb.min.y, bb.min.z)], "Max", [round(q, 1) for q in (bb.max.x, bb.max.y, bb.max.z)], sm.get_num_triangles(0))
print("BAU FERTIG")
