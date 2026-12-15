SZENE='bahnhof2'; PLAN=[("Luca1", 60, 550, "Walk", 0.10, 185), ("Carlos", -150, 850, "Walk", 0.55, 175), ("Mo", 120, 1250, "Run", 0.30, 0), ("Luca2", -60, 1600, "Walk", 0.80, 190), ("Andis", 250, 2000, "Walk", 0.35, 5)]
# Mehrere Figuren gehend/laufend in einer Straßenszene vor einer Kamera (SZENE: kroepcke|bahnhof), Pose je Figur eingefroren
import unreal, math
eal = unreal.EditorAssetLibrary; ell = unreal.EditorLevelLibrary; w = ell.get_editor_world()
for a in ell.get_all_level_actors():
    if str(a.get_folder_path()) == "Figuren_Vorschau": a.destroy_actor()
KAM = {"kroepcke": "Kamera_kroepcke_n", "bahnhof": "Kamera_bahnhofstr", "bahnhof2": "Kamera_bahnhofstr"}[SZENE]
cam = next(a for a in ell.get_all_level_actors() if a.get_actor_label() == KAM)
cl = cam.get_actor_location(); fw = cam.get_actor_forward_vector(); rt = cam.get_actor_right_vector()
if SZENE == "bahnhof2":   # eigene Kamera auf Straßenniveau, VORSCHUB cm weiter die Straße hinunter
    vs = globals().get("VORSCHUB", 900.0)
    q = unreal.Vector(cl.x + fw.x * vs, cl.y + fw.y * vs, cl.z + 600)
    h = unreal.SystemLibrary.line_trace_single(w, q, unreal.Vector(q.x, q.y, q.z - 3000), unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, True, [], unreal.DrawDebugTrace.NONE, True).to_tuple()
    cl = unreal.Vector(q.x, q.y, (h[4].z if h[0] else cl.z - 150) + 165)
    k = ell.spawn_actor_from_class(unreal.CineCameraActor, cl, unreal.Rotator(0, -2.0, cam.get_actor_rotation().yaw))
    k.set_actor_label("Kamera_FSB"); k.set_folder_path("Figuren_Vorschau")
cy = math.degrees(math.atan2(fw.y, fw.x))
# (Figur, seitlich cm, Abstand cm, Clip, Phase, Gehrichtung relativ zur Kamera-Blickrichtung in Grad: 180 = auf Kamera zu)
PLAN = globals().get("PLAN") or [("Luca1", -40, 520, "Walk", 0.10, 180), ("Carlos", 170, 800, "Walk", 0.55, 200),
        ("Mo", -260, 1000, "Run", 0.30, 165), ("Luca2", 320, 1250, "Walk", 0.80, 0), ("Andis", -150, 1500, "Walk", 0.35, 90)]
for n, dx, dist, clip, ph, rich in PLAN:
    p = unreal.Vector(cl.x + fw.x * dist + rt.x * dx, cl.y + fw.y * dist + rt.y * dx, cl.z + 400)
    hit = unreal.SystemLibrary.line_trace_single(w, p, unreal.Vector(p.x, p.y, p.z - 3000), unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, True, [], unreal.DrawDebugTrace.NONE, True)
    t = hit.to_tuple(); z = t[4].z if t[0] else cl.z - 140
    a = ell.spawn_actor_from_class(unreal.SkeletalMeshActor, unreal.Vector(p.x, p.y, z), unreal.Rotator(0, 0, cy + rich - 90))
    a.set_actor_label("Stadt_" + n); a.set_folder_path("Figuren_Vorschau")
    c = a.skeletal_mesh_component
    c.set_skeletal_mesh_asset(eal.load_asset("/Game/Figuren/%s/SK_%s" % (n, n)))
    an = eal.load_asset("/Game/Figuren/%s/Clips/A_%s_%s" % (n, n, clip))
    c.set_update_animation_in_editor(True); c.set_animation_mode(unreal.AnimationMode.ANIMATION_SINGLE_NODE)
    c.play_animation(an, True); c.set_position(ph * an.get_play_length(), False); c.set_play_rate(0.0)
    print(n, clip, "z=%.0f" % z)
