import unreal
eal = unreal.EditorAssetLibrary
for n in ["Carlos", "Luca1", "Luca2", "Mo", "Andis"]:
    ps = eal.list_assets("/Game/Figuren/" + n, recursive=True, include_folder=False)
    print(n, [p.split("/")[-1].split(".")[0] for p in ps if "/SK_" in p or "_Gehen" in p or "Walk" in p or "walk" in p or "_Laufen" in p][:8])
