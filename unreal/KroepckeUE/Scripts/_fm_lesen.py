import unreal
M=unreal.MaterialEditingLibrary; eal=unreal.EditorAssetLibrary
print("Karten dirty",[p.get_name() for p in unreal.EditorLoadingAndSavingUtils.get_dirty_map_packages()],"PIE",bool(unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()))
for n in ("Luca1","Luca2","Mo","Carlos"):
    for p in eal.list_assets("/Game/Figuren/"+n,True):
        a=p.split(".")[0]
        if "/SK_" in a and "Skeleton" not in a and "Physics" not in a:
            s=eal.load_asset(a)
            if isinstance(s,unreal.SkeletalMesh):
                for m in s.get_editor_property("materials"):
                    i=m.material_interface; print(n,a.split("/")[-1],i.get_path_name() if i else None, "<-", i.get_editor_property("parent").get_path_name() if isinstance(i,unreal.MaterialInstanceConstant) else "")
                    if i and isinstance(i,unreal.MaterialInstanceConstant):
                        print("  S",{str(k):round(M.get_material_instance_scalar_parameter_value(i,k),3) for k in M.get_scalar_parameter_names(i)},"V",{str(k):[round(x,2) for x in M.get_material_instance_vector_parameter_value(i,k).to_tuple()] for k in M.get_vector_parameter_names(i)},"T",{str(k):M.get_material_instance_texture_parameter_value(i,k).get_name() for k in M.get_texture_parameter_names(i)})
