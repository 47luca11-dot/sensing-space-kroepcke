import unreal
for n in ("Luca1", "Carlos", "Luca2", "Mo", "Andis"):
    print(n, [x.split('.')[-1] for x in unreal.EditorAssetLibrary.list_assets("/Game/Figuren/" + n, recursive=False) if "T_" in x])
