import unreal
ell = unreal.EditorLevelLibrary; eal = unreal.EditorAssetLibrary
# Umlandboden: siehe boden_ring.py (Ring um die Kacheln, sonst liegt er über der Passerelle)
for a in ell.get_all_level_actors():
    if isinstance(a, unreal.ExponentialHeightFog):
        fc = a.get_component_by_class(unreal.ExponentialHeightFogComponent)
        fc.set_editor_property("fog_density", 0.03); fc.set_editor_property("fog_height_falloff", 0.08)
        fc.set_editor_property("start_distance", 15000.0)
        fc.set_editor_property("fog_inscattering_luminance", unreal.LinearColor(0.55, 0.65, 0.8, 1))
unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
print("Boden+Dunst ok")
