# Ausrüstung nach Unreal: Import/Ausruestung/<id>/SK_Aus_<Teil>_<Name>.fbx -> /Game/Ausruestung/<Name>/ (Skelett der Figur),
# Materialien MI_Aus_<Slot> (Elternmaterial M_Mech: Farbe, Metallic, Rauheit, Glutfarbe, Leuchtkraft – keine neue Kompilierung),
# Fundstück-Meshes Import/Ausruestung/fund/SM_Aus_<Teil>.fbx -> /Game/Ausruestung/Fund/.
# Aufruf: python Scripts/ue_warte_run.py Scripts/ausruestung/ue_aus_import.py
import unreal, os, glob
eal = unreal.EditorAssetLibrary; at = unreal.AssetToolsHelpers.get_asset_tools()
PROJ = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
SRC = os.path.join(PROJ, "Import", "Ausruestung")
FIG = {"bv9": "Luca1", "bv10": "Luca2", "bv11": "Mo", "bv12": "Carlos", "andis": "Andis", "mech": "Mech"}
SKEL = {n: "/Game/Figuren/%s/SK_%s_Skeleton" % (n, n) for n in FIG.values()}
SKEL["Mech"] = "/Game/Figuren/Luca1/SK_Luca1_Skeleton"
# Blender-Werte aus BRIEF.md: Farbe, Metallic, Rauheit, Leuchtfarbe, Leuchtkraft
MATS = {
    "Aus_Metall_Dunkel": ((0.05, 0.052, 0.056), 1.0, 0.35, (0, 0, 0), 0.0),
    "Aus_Metall_Hell":   ((0.6, 0.6, 0.6), 1.0, 0.28, (0, 0, 0), 0.0),
    "Aus_Polymer":       ((0.03, 0.03, 0.032), 0.0, 0.62, (0, 0, 0), 0.0),
    "Aus_Polymer_Grau":  ((0.18, 0.175, 0.165), 0.0, 0.55, (0, 0, 0), 0.0),
    "Aus_Gummi":         ((0.02, 0.02, 0.02), 0.0, 0.85, (0, 0, 0), 0.0),
    "Aus_Gurt":          ((0.04, 0.04, 0.042), 0.0, 0.9, (0, 0, 0), 0.0),
    "Aus_Carbon":        ((0.02, 0.02, 0.022), 0.2, 0.25, (0, 0, 0), 0.0),
    "Aus_Akzent":        ((1.0, 0.33, 0.06), 0.0, 0.5, (0, 0, 0), 0.0),
    "Aus_Glas":          ((0.01, 0.014, 0.02), 0.6, 0.06, (0, 0, 0), 0.0),
    "Aus_Leucht":        ((0.5, 0.85, 1.0), 0.0, 0.3, (0.5, 0.85, 1.0), 6.0),
    "Aus_Duesenglut":    ((1.0, 0.45, 0.1), 0.0, 0.3, (1.0, 0.45, 0.12), 0.3),
}
D = "/Game/Ausruestung"
for d in [D, D + "/Material", D + "/Fund"] + ["%s/%s" % (D, n) for n in FIG.values()]:
    if not eal.does_directory_exist(d): eal.make_directory(d)

# ---- Materialinstanzen ----
eltern = eal.load_asset("/Game/Figuren/Mech/M_Mech")
mis = {}
for slot, (farbe, met, rau, glut, kraft) in MATS.items():
    p = "%s/Material/MI_%s" % (D, slot)
    mi = eal.load_asset(p) if eal.does_asset_exist(p) else at.create_asset("MI_" + slot, D + "/Material",
                                                                           unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    ML = unreal.MaterialEditingLibrary
    ML.set_material_instance_parent(mi, eltern)
    ML.set_material_instance_vector_parameter_value(mi, "Farbe", unreal.LinearColor(*farbe, 1.0))
    ML.set_material_instance_scalar_parameter_value(mi, "Metallic", met)
    ML.set_material_instance_scalar_parameter_value(mi, "Rauheit", rau)
    ML.set_material_instance_vector_parameter_value(mi, "Glutfarbe", unreal.LinearColor(*glut, 1.0))
    ML.set_material_instance_scalar_parameter_value(mi, "Leuchtkraft", kraft)
    eal.save_asset(p); mis[slot] = mi
print("Materialinstanzen", len(mis))


def mats_setzen(asset):
    ok = 0
    if isinstance(asset, unreal.SkeletalMesh):
        sm = list(asset.get_editor_property("materials"))
        for m in sm:
            n = str(m.get_editor_property("material_slot_name"))
            key = next((k for k in MATS if n.startswith(k)), None)
            if key: m.set_editor_property("material_interface", mis[key]); ok += 1
        asset.set_editor_property("materials", sm)
    else:
        for i, m in enumerate(asset.get_editor_property("static_materials")):
            n = str(m.get_editor_property("material_slot_name"))
            key = next((k for k in MATS if n.startswith(k)), None)
            if key: asset.set_material(i, mis[key]); ok += 1
    return ok


unreal.SystemLibrary.execute_console_command(None, "Interchange.FeatureFlags.Import.FBX false")
erg = []
try:
    tasks = []
    for fid, name in FIG.items():
        skel = eal.load_asset(SKEL[name]) if eal.does_asset_exist(SKEL[name]) else None
        if not skel: continue
        for f in sorted(glob.glob(os.path.join(SRC, fid, "SK_Aus_*.fbx"))):
            ui = unreal.FbxImportUI()
            ui.set_editor_property("import_mesh", True); ui.set_editor_property("import_as_skeletal", True)
            ui.set_editor_property("mesh_type_to_import", unreal.FBXImportType.FBXIT_SKELETAL_MESH)
            ui.set_editor_property("import_animations", False); ui.set_editor_property("import_materials", False)
            ui.set_editor_property("import_textures", False); ui.set_editor_property("create_physics_asset", False)
            ui.set_editor_property("skeleton", skel)
            sd = ui.get_editor_property("skeletal_mesh_import_data")
            sd.set_editor_property("import_morph_targets", False); sd.set_editor_property("convert_scene", True)
            sd.set_editor_property("normal_import_method", unreal.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS_AND_TANGENTS)
            t = unreal.AssetImportTask()
            t.set_editor_property("filename", f); t.set_editor_property("destination_path", "%s/%s" % (D, name))
            t.set_editor_property("destination_name", os.path.splitext(os.path.basename(f))[0])
            t.set_editor_property("automated", True); t.set_editor_property("save", False); t.set_editor_property("replace_existing", True)
            t.set_editor_property("options", ui); tasks.append(t)
    for f in sorted(glob.glob(os.path.join(SRC, "fund", "SM_Aus_*.fbx"))):
        ui = unreal.FbxImportUI()
        ui.set_editor_property("import_mesh", True); ui.set_editor_property("import_as_skeletal", False)
        ui.set_editor_property("mesh_type_to_import", unreal.FBXImportType.FBXIT_STATIC_MESH)
        ui.set_editor_property("import_materials", False); ui.set_editor_property("import_textures", False)
        sd = ui.get_editor_property("static_mesh_import_data")
        sd.set_editor_property("combine_meshes", True); sd.set_editor_property("auto_generate_collision", False)
        sd.set_editor_property("normal_import_method", unreal.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS_AND_TANGENTS)
        t = unreal.AssetImportTask()
        t.set_editor_property("filename", f); t.set_editor_property("destination_path", D + "/Fund")
        t.set_editor_property("destination_name", os.path.splitext(os.path.basename(f))[0])
        t.set_editor_property("automated", True); t.set_editor_property("save", False); t.set_editor_property("replace_existing", True)
        t.set_editor_property("options", ui); tasks.append(t)
    at.import_asset_tasks(tasks)
    for t in tasks:
        for p in t.get_editor_property("imported_object_paths"):
            a = eal.load_asset(str(p))
            if isinstance(a, (unreal.SkeletalMesh, unreal.StaticMesh)):
                n = mats_setzen(a)
                eal.save_asset(str(p).split(".")[0])
                erg.append((str(p).split("/")[-1].split(".")[0], n))
finally:
    unreal.SystemLibrary.execute_console_command(None, "Interchange.FeatureFlags.Import.FBX true")
print("importiert", len(erg), erg)

# alte Scan-Brille: Verweis auf fehlendes /Game/Spiel/Brille/AR_Akku_Grau (LoadErrors) -> leere Slots mit Polymer-Grau füllen
alt = eal.load_asset("/Game/Spiel/Brille/SM_Brille")
if alt:
    n = 0
    for i, m in enumerate(alt.get_editor_property("static_materials")):
        if m.get_editor_property("material_interface") is None: alt.set_material(i, mis["Aus_Polymer_Grau"]); n += 1
    if n: eal.save_asset("/Game/Spiel/Brille/SM_Brille")
    print("SM_Brille leere Slots gefüllt:", n)
