# mo_level.py: kleines Zusatz-Level /Game/Prolog/L_MoSplat mit Mos Splat-Actor (wie bau_splats.py, aber ohne die große Karte anzufassen); splats.py lädt es beim Start
import unreal, traceback
L = r"C:\Users\luca\Documents\Sensing Space\Claude Code\output\hannover\unreal\NPC_Bau\Saved\mo_log.txt"; out = []
try:
    eal = unreal.EditorAssetLibrary; EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem); LES = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem); D = "/Game/Figuren/_Splat/GS2/"; LV = "/Game/Prolog/L_MoSplat"
    if eal.does_asset_exist(LV): LES.load_level(LV); [EAS.destroy_actor(a) for a in EAS.get_all_level_actors() if "SplatFig_Mo" in [str(t) for t in a.tags]]
    else: LES.new_level(LV)
    a = EAS.spawn_actor_from_class(unreal.StaticMeshActor, unreal.Vector(0, 0, -20000)); a.set_actor_label("GS2_Mo"); a.tags = ["SpielSplat2", "SplatFig_Mo"]; c = a.static_mesh_component
    c.set_mobility(unreal.ComponentMobility.MOVABLE); c.set_static_mesh(eal.load_asset(D + "SM_GSQuads")); c.set_material(0, eal.load_asset(D + "M_GS2_Mo")); c.set_cast_shadow(False); c.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
    for k, v in (("affect_dynamic_indirect_lighting", False), ("affect_distance_field_lighting", False), ("visible_in_ray_tracing", False)): c.set_editor_property(k, v)
    a.set_actor_enable_collision(False); a.set_actor_hidden_in_game(True); out.append("gespeichert %s %s %s" % (LES.save_current_level(), c.static_mesh.get_name(), c.get_material(0).get_name()))
except Exception: out.append("FEHLER " + traceback.format_exc())
open(L, "w").write("\n".join(out)); unreal.SystemLibrary.quit_editor()
