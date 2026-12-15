# Schatten weniger blau (Street View: neutralgraue Schatten): Himmelslicht leicht warm, PPV-Weissabgleich 7000 K
import unreal
for a in unreal.EditorLevelLibrary.get_all_level_actors():
    if isinstance(a, unreal.SkyLight):
        c = a.get_component_by_class(unreal.SkyLightComponent); c.set_editor_property("light_color", unreal.Color(r=255, g=243, b=228, a=255))
    if isinstance(a, unreal.PostProcessVolume):
        s = a.get_editor_property("settings")
        s.set_editor_property("override_white_temp", True); s.set_editor_property("white_temp", 7000.0)
        a.set_editor_property("settings", s)
unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
print("Weissabgleich gesetzt")
