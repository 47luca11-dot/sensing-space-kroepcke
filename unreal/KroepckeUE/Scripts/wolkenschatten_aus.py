# Schwarze Kleckse auf dem Pflaster = Wolkenschatten (VolumetricCloud) -> Sonne wirft keine Wolkenschatten mehr
import unreal
out = []
for a in unreal.EditorLevelLibrary.get_all_level_actors():
    if isinstance(a, unreal.DirectionalLight):
        c = a.get_component_by_class(unreal.DirectionalLightComponent)
        for k in ("cast_cloud_shadows", "cast_shadows_on_clouds"):
            try: out.append((k, c.get_editor_property(k))); c.set_editor_property(k, False)
            except Exception as e: out.append((k, "fehlt"))
unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
print("vorher", out)
