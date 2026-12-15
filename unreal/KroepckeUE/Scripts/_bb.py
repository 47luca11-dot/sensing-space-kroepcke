import unreal
sm = unreal.EditorAssetLibrary.load_asset("/Game/Figuren/_Splat/Luca1K/SMS_bv9_spine_006/StaticMeshes/SMS_bv9_spine_006")
print("ue cm", sm.get_bounding_box())
