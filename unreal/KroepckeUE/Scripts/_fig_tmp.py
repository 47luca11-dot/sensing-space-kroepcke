FIG_YAW = -90.0
# Stellt die 5 Figuren gehend vor Kamera_kroepcke_n auf den Platz (Vorschau-Actors, Ordner Figuren_Vorschau)
import unreal
eal = unreal.EditorAssetLibrary; ell = unreal.EditorLevelLibrary; w = ell.get_editor_world()
for a in ell.get_all_level_actors():
    if str(a.get_folder_path()) == "Figuren_Vorschau": a.destroy_actor()
YAW = globals().get("FIG_YAW", 0.0)
plan = [("Carlos", -260, 900, 0.0), ("Luca1", 60, 700, 0.3), ("Luca2", 330, 1000, 0.6), ("Mo", -90, 1250, 0.15), ("Andis", -480, 1350, 0.45)]
cam = next(a for a in ell.get_all_level_actors() if a.get_actor_label() == "Kamera_kroepcke_n")
cl = cam.get_actor_location(); fw = cam.get_actor_forward_vector(); rt = cam.get_actor_right_vector()
for n, dx, dist, t0 in plan:
    p = unreal.Vector(cl.x + fw.x * dist + rt.x * dx, cl.y + fw.y * dist + rt.y * dx, cl.z + 500)
    hit = unreal.SystemLibrary.line_trace_single(w, p, unreal.Vector(p.x, p.y, p.z - 3000), unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, True, [], unreal.DrawDebugTrace.NONE, True)
    z = next((v for v in hit.to_tuple() if isinstance(v, unreal.Vector)), unreal.Vector(0, 0, cl.z - 150)).z
    sk = eal.load_asset("/Game/Figuren/%s/SK_%s" % (n, n)); an = eal.load_asset("/Game/Figuren/%s/Clips/A_%s_Walk" % (n, n)) or next((eal.load_asset(x) for x in eal.list_assets("/Game/Figuren/" + n, recursive=True) if x.endswith("A_%s_Walk" % n) or "A_%s_Walk." % n in x), None)
    yaw = unreal.MathLibrary.find_look_at_rotation(unreal.Vector(p.x, p.y, 0), unreal.Vector(cl.x, cl.y, 0)).yaw + YAW
    a = ell.spawn_actor_from_class(unreal.SkeletalMeshActor, unreal.Vector(p.x, p.y, z), unreal.Rotator(0, 0, yaw))
    a.set_actor_label("Vorschau_" + n); a.set_folder_path("Figuren_Vorschau")
    c = a.skeletal_mesh_component
    c.set_skeletal_mesh_asset(sk) if hasattr(c, "set_skeletal_mesh_asset") else c.set_editor_property("skeletal_mesh_asset", sk)
    c.set_update_animation_in_editor(True)
    c.set_animation_mode(unreal.AnimationMode.ANIMATION_SINGLE_NODE)
    if an:
        c.play_animation(an, True); c.set_position(t0 * an.get_editor_property("sequence_length") if hasattr(an, "sequence_length") else t0, False)
    print(n, "bei z=%.0f" % z, "Anim", an.get_name() if an else None)
