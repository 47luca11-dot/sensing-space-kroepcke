import unreal
w=unreal.EditorLevelLibrary.get_editor_world(); print("Welt", w.get_name())
L=[a.get_actor_label() for a in unreal.EditorLevelLibrary.get_all_level_actors()]
print(len(L), sum(1 for l in L if l.startswith("SV_")), sum(1 for l in L if l.startswith("MOE_")), sum(1 for l in L if l.startswith("KOR_")))
