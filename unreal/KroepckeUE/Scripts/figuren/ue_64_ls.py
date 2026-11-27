import unreal
eal = unreal.EditorAssetLibrary
for p in eal.list_assets("/Game/Figuren/Carlos", recursive=True, include_folder=False):
    a = eal.find_asset_data(p)
    print(p.split("/")[-1].split(".")[0], a.asset_class_path.asset_name)
w = eal.load_asset("/Game/Figuren/Carlos/A_Carlos_Walk")
print("Walk", w, w.get_skeleton() if w else None)
