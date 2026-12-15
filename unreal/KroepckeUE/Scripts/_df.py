DF_AN = True
# Baeume: keine Mesh-Distanzfeld-Schatten/Beleuchtung (erzeugten schwarze Schatten-Kleckse auf Pflaster und Baumscheiben);
# Schatten kommen weiter aus den Virtual Shadow Maps (echtes Laub).
import unreal
DF_AN = globals().get("DF_AN", False)
n = 0
for a in unreal.EditorLevelLibrary.get_all_level_actors():
    if str(a.get_folder_path()) != "Baeume": continue
    for c in a.get_components_by_class(unreal.PrimitiveComponent):
        try: c.set_editor_property("affect_distance_field_lighting", DF_AN); n += 1
        except Exception as e: pass
unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
print("Baum-Komponenten ohne DF:", n)
