# Uhr-Vitrinen: Kunstplakate (Vitrine_Kunst_0..3) wieder mit ihrem Bildmaterial statt MI_GLAS
import unreal
eal = unreal.EditorAssetLibrary; n = 0
for p in eal.list_assets("/Game/Kroepcke", recursive=True, include_folder=False):
    if "/StaticMeshes/" not in p: continue
    m = eal.load_asset(p)
    if not isinstance(m, unreal.StaticMesh): continue
    ch = False
    for i, s in enumerate(m.static_materials):
        sl = str(s.material_slot_name)
        if sl.startswith("Vitrine_Kunst") and s.material_interface and s.material_interface.get_name().startswith("MI_GLAS_"):
            orig = s.material_interface.get_path_name().rsplit("/", 1)[0] + "/" + sl + "." + sl
            o = eal.load_asset(orig)
            if o: m.set_material(i, o); ch = True; n += 1
    if ch: eal.save_loaded_asset(m)
print("Vitrinen-Kunst repariert:", n)
