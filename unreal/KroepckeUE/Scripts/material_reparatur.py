# Repariert Mesh-Slots, die auf WorldGridMaterial zeigen: nimmt MI_PBR_/MI_GLAS_/Original aus dem Materials-Ordner des Meshes
import unreal
eal = unreal.EditorAssetLibrary
fixed = meshes = fehl = 0
for p in eal.list_assets("/Game/Kroepcke", recursive=True, include_folder=False):
    if "/StaticMeshes/" not in p: continue
    m = eal.load_asset(p)
    if not isinstance(m, unreal.StaticMesh): continue
    mdir = p.split("/StaticMeshes/")[0] + "/Materials/"
    ch = False
    for i, s in enumerate(m.static_materials):
        mi = s.material_interface
        if mi is not None and "WorldGridMaterial" not in mi.get_path_name(): continue
        name = str(s.material_slot_name)
        for cand in ("MI_PBR_" + name, "MI_GLAS_" + name, name):
            if eal.does_asset_exist(mdir + cand):
                m.set_material(i, eal.load_asset(mdir + cand)); ch = True; fixed += 1; break
        else:
            fehl += 1
    if ch:
        eal.save_loaded_asset(m); meshes += 1
print("Slots repariert:", fixed, "in Meshes:", meshes, "ohne Kandidat:", fehl)
