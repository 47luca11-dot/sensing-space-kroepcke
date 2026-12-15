import unreal, collections
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem); c = collections.Counter(); A = eas.get_all_level_actors()
for a in A: c[str(a.get_folder_path()).split("/")[0]] += 1
print("Actors", len(A), dict(c.most_common(14))); print("Splats", [a.get_actor_label() for a in A if "Splats" in str(a.get_folder_path())])
print("Vorschau", [a.get_actor_label() for a in A if "Vorschau" in str(a.get_folder_path())][:9]); print("ungespeicherte Karten", [p.get_name() for p in unreal.EditorLoadingAndSavingUtils.get_dirty_map_packages()][:6])
