SG=10.0
def _d():
    import unreal
    eal = unreal.EditorAssetLibrary; at = unreal.AssetToolsHelpers.get_asset_tools(); MEL = unreal.MaterialEditingLibrary
    p = "/Game/Figuren/_Splat/GS/MI_GS_dbg"
    mi = eal.load_asset(p) if eal.does_asset_exist(p) else at.create_asset("MI_GS_dbg", "/Game/Figuren/_Splat/GS", unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    MEL.set_material_instance_parent(mi, eal.load_asset("/Game/Figuren/_Splat/GS/M_GS"))
    MEL.set_material_instance_scalar_parameter_value(mi, "SigmaSkala", SG)
    eal.save_loaded_asset(mi)
    n = 0
    for a in unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors():
        if a.get_actor_label().startswith("GS_Luca1"):
            a.skeletal_mesh_component.set_material(0, mi); n += 1
    print("dbg", SG, n)
_d()
