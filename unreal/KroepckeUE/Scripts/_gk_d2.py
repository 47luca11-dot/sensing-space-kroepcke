def _d():
    import unreal
    eal = unreal.EditorAssetLibrary; MEL = unreal.MaterialEditingLibrary
    mi = eal.load_asset("/Game/Figuren/_Splat/GS/MI_GS_dbg")
    MEL.set_material_instance_scalar_parameter_value(mi, "SigmaSkala", 1.0)
    MEL.set_material_instance_scalar_parameter_value(mi, "DbgZ", 3.0)
    MEL.set_material_instance_scalar_parameter_value(mi, "DbgFarbe", 1.0)
    eal.save_loaded_asset(mi); print("dbg2")
_d()
