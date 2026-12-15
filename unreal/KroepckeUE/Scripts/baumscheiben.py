# Baumscheiben schliessen: unter jedem Baum (Ordner "Baeume") eine Erd-/Mulchflaeche 12 cm unter dem Stammfuss, 3,2 m,
# damit man unter Baumrosten nicht ins Leere (Planetenboden) sieht. Wiederholbar (alte Scheiben werden ersetzt).
import unreal
ell = unreal.EditorLevelLibrary; eal = unreal.EditorAssetLibrary
plane = eal.load_asset("/Engine/BasicShapes/Plane")
mat = None
for p in eal.list_assets("/Game/Kroepcke/Kachel_kroepcke", recursive=True, include_folder=False):
    if p.split("/")[-1].split(".")[0] == "Erde_Rinde": mat = eal.load_asset(p); break
alt = [a for a in ell.get_all_level_actors() if a.get_actor_label().startswith("Baumscheibe_")]
for a in alt: a.destroy_actor()
n = 0
for a in ell.get_all_level_actors():
    if str(a.get_folder_path()) != "Baeume": continue
    l = a.get_actor_location()
    if abs(l.x) > 26000 or abs(l.y) > 26000: continue
    s = ell.spawn_actor_from_object(plane, unreal.Vector(l.x, l.y, l.z - 12))
    s.set_actor_scale3d(unreal.Vector(3.2, 3.2, 1)); s.set_actor_label("Baumscheibe_%d" % n); s.set_folder_path("Baumscheiben")
    smc = s.static_mesh_component
    if mat: smc.set_material(0, mat)
    smc.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION); smc.set_editor_property("cast_shadow", False)
    n += 1
unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
print("Baumscheiben:", n, "Material", mat.get_name() if mat else None)
