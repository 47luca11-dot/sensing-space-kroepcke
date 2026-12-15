import unreal
sk = unreal.EditorAssetLibrary.load_asset("/Game/Figuren/Carlos/SK_Carlos")
ss = unreal.get_editor_subsystem(unreal.SkeletalMeshEditorSubsystem)
print([m for m in dir(ss) if "bone" in m.lower()])
r = unreal.SkeletalMeshEditorSubsystem
