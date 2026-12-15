import unreal
eal = unreal.EditorAssetLibrary
print([x.split('.')[-1] for x in eal.list_assets("/Game/Figuren/Luca1/Clips")])
