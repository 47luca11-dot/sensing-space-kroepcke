import unreal
eal = unreal.EditorAssetLibrary
for p in ("/Game/Figuren/Carlos/T_Carlos_Albedo8K", "/Game/Figuren/Luca1/T_Luca1_Albedo8K", "/Game/Figuren/Carlos/T_Carlos_Albedo"):
    t = eal.load_asset(p)
    print(p.split("/")[-1], "Größe", t.blueprint_get_size_x(), [m for m in dir(t) if "mip" in m.lower()][:8])
