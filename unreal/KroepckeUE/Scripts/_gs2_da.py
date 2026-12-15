import unreal
A=unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors()
L=[a.get_actor_label() for a in A]
open(r"C:\Users\luca\Documents\Sensing Space\Claude Code\output\hannover\unreal\KroepckeUE\Saved\gs2_da.txt","w").write("%d Actors; Splat/GS: %s; dirty %s"%(len(L),[l for l in L if l.startswith(("GS_","GS2_","Splat_"))][:20],[p.get_name() for p in unreal.EditorLoadingAndSavingUtils.get_dirty_map_packages()]))
