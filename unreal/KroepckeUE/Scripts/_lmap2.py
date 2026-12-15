import unreal
sk = unreal.EditorAssetLibrary.load_asset("/Game/Figuren/Luca1/SK_Luca1"); ss = unreal.get_editor_subsystem(unreal.SkeletalMeshEditorSubsystem)
n = ss.get_num_sections(sk, 0); print("Sektionen", n, "Slots je Sektion", [ss.get_lod_material_slot(sk, 0, i) for i in range(n)], "Slotnamen", [str(m.material_slot_name) for m in sk.materials])
