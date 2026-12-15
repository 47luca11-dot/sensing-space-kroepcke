def _mm():
    import unreal
    eal = unreal.EditorAssetLibrary
    sk = eal.load_asset("/Game/Figuren/Mo/SK_Mo")
    print("Slots", [(str(m.material_slot_name), m.material_interface.get_name() if m.material_interface else None) for m in sk.materials])
    mi = eal.load_asset("/Game/Figuren/Mo/MI_Mo"); print("Albedo", unreal.MaterialEditingLibrary.get_material_instance_texture_parameter_value(mi, "Albedo").get_name())
_mm()
