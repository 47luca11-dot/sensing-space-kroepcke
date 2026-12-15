# Fuellboden (liegt 4-6 cm unter dem Pflaster, sichtbar nur in Loechern wie Baumscheiben) wurde im Schatten schwarz:
# grobes Mesh-Distanzfeld der grossen Platte verdeckt sich selbst. -> keine Distanzfeld-Beleuchtung, kein Schattenwurf.
import unreal
n = 0
for a in unreal.EditorLevelLibrary.get_all_level_actors():
    if str(a.get_folder_path()) != "Fuellboden": continue
    for c in a.get_components_by_class(unreal.StaticMeshComponent):
        for k, v in (("affect_distance_field_lighting", False), ("cast_shadow", False)):
            try: c.set_editor_property(k, v)
            except Exception as e: print("hinweis", k, e)
        n += 1
unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
print("Fuellboden-Komponenten:", n)
