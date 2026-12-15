import unreal
eal=unreal.EditorAssetLibrary
for p in eal.list_assets("/Game/Kroepcke",recursive=True,include_folder=False):
    if p.split("/")[-1].split(".")[0]=="soil":
        mi=eal.load_asset(p); print(p.split("/Game/Kroepcke/")[1][:60], [(str(x.parameter_info.name), x.parameter_value.get_name() if x.parameter_value else None) for x in mi.texture_parameter_values]); break
