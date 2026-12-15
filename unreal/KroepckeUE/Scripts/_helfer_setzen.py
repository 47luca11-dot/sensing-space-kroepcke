import unreal
EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
def hat(tag): return [a for a in EAS.get_all_level_actors() if tag in [str(t) for t in a.tags]]
if not hat("SpielAufnahme"):
    a = EAS.spawn_actor_from_class(unreal.SceneCapture2D, unreal.Vector(0, 0, -5000))
    a.set_actor_label("Spiel_Aufnahme"); a.tags = ["SpielAufnahme"]; a.set_folder_path("Spiel_Laufzeit")
    c = a.capture_component2d; c.set_editor_property("capture_every_frame", False); c.set_editor_property("capture_on_movement", False)
    print("Aufnahme-Actor gesetzt")
unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level(); print("gespeichert")
