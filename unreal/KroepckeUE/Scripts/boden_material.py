# Höhenraster (p0) und Unterlage (pu) bekommen wieder das PBR-Pflaster (nach Reimport stand WorldGridMaterial drin)
import unreal
eal = unreal.EditorAssetLibrary
cands = [p for p in eal.list_assets("/Game/Kroepcke", recursive=True, include_folder=False) if p.split("/")[-1].split(".")[0] == "MI_PBR_KC_Platz_Granit"]
print("Kandidaten:", cands[:3])
mi = eal.load_asset(cands[0]) if cands else None
n = 0
for p in eal.list_assets("/Game/Kroepcke", recursive=True, include_folder=False):
    if "/StaticMeshes/" not in p or not (p.endswith("_nah_p0") or "_nah_p0." in p or "_nah_pu" in p): continue
    m = eal.load_asset(p)
    if not isinstance(m, unreal.StaticMesh): continue
    for i, s in enumerate(m.static_materials):
        if str(s.material_slot_name) == "KC_Platz_Granit" and mi:
            m.set_material(i, mi); n += 1
    eal.save_loaded_asset(m)
print("Slots gesetzt:", n)
