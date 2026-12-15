import unreal
eal=unreal.EditorAssetLibrary
hits=[p for p in eal.list_assets("/Game",recursive=True,include_folder=False) if "ambus" in p or "uebel" in p.lower() or "Uhr" in p.split("/")[-1]]
print(hits[:30])
for a in unreal.EditorLevelLibrary.get_all_level_actors():
    l=a.get_actor_label()
    if "uhr" in l.lower() or "Uhr" in l: print("ACT",l,a.get_actor_location())
