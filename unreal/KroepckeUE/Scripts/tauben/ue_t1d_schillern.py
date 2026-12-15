# Unreal: Schillern am Hals dezenter (dunkleres Grün/Violett, geringere Stärke je Variante)
def _taube_schillern():
    import unreal
    eal = unreal.EditorAssetLibrary; MEL = unreal.MaterialEditingLibrary
    for v, st in (("blau", 0.38), ("dunkel", 0.42), ("hell", 0.2), ("rot", 0.3), ("scheck", 0.34)):
        mi = eal.load_asset("/Game/Tauben/MI_Taube_" + v)
        MEL.set_material_instance_scalar_parameter_value(mi, "Schillern", st)
        MEL.set_material_instance_vector_parameter_value(mi, "SchillerGruen", unreal.LinearColor(0.03, 0.17, 0.08, 1))
        MEL.set_material_instance_vector_parameter_value(mi, "SchillerViolett", unreal.LinearColor(0.17, 0.04, 0.16, 1))
        eal.save_loaded_asset(mi)
    print("Schillern angepasst")
_taube_schillern()
