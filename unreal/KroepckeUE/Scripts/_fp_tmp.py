FIG='Mo'; CLIP='Idle_Breathing'; T=0.3
# Eine Figur (FIG) in Pose (CLIP, T Anteil, eingefroren) auf den Platz + 4 Kameras Kamera_FP_vorn/hinten/seite/oben (Ordner Figuren_Vorschau)
import unreal, math
eal = unreal.EditorAssetLibrary; ell = unreal.EditorLevelLibrary; w = ell.get_editor_world()
for a in ell.get_all_level_actors():
    if str(a.get_folder_path()) == "Figuren_Vorschau": a.destroy_actor()
N = FIG; CL = globals().get("CLIP", "Idle_Breathing"); T = globals().get("T", 0.3)
cam = next(a for a in ell.get_all_level_actors() if a.get_actor_label() == "Kamera_kroepcke_n")
cl = cam.get_actor_location(); fw = cam.get_actor_forward_vector()
p = unreal.Vector(cl.x + fw.x * 900, cl.y + fw.y * 900, cl.z + 500)
hit = unreal.SystemLibrary.line_trace_single(w, p, unreal.Vector(p.x, p.y, p.z - 3000), unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, True, [], unreal.DrawDebugTrace.NONE, True)
z = next((v for v in hit.to_tuple() if isinstance(v, unreal.Vector)), unreal.Vector(0, 0, cl.z - 150)).z
yaw = unreal.MathLibrary.find_look_at_rotation(unreal.Vector(p.x, p.y, 0), unreal.Vector(cl.x, cl.y, 0)).yaw
a = ell.spawn_actor_from_class(unreal.SkeletalMeshActor, unreal.Vector(p.x, p.y, z), unreal.Rotator(0, 0, yaw - 90))
a.set_actor_label("Vorschau_" + N); a.set_folder_path("Figuren_Vorschau")
c = a.skeletal_mesh_component
c.set_skeletal_mesh_asset(eal.load_asset("/Game/Figuren/%s/SK_%s" % (N, N)))
setattr(c, "component_use_fixed_skel_bounds", True)     # sonst Culling aus der Nähe (Physik-Grenzen der Scan-Figuren zu klein)
an = eal.load_asset("/Game/Figuren/%s/Clips/A_%s_%s" % (N, N, CL))
c.set_update_animation_in_editor(True); c.set_animation_mode(unreal.AnimationMode.ANIMATION_SINGLE_NODE)
c.play_animation(an, True); c.set_position(T * an.get_play_length(), False); c.set_play_rate(0.0)
ziel = unreal.Vector(p.x, p.y, z + 95)
ry = math.radians(yaw)
d = unreal.Vector(math.cos(ry), math.sin(ry), 0)       # Blickrichtung der Figur
s = unreal.Vector(-d.y, d.x, 0)
kopf = None
try:
    c.refresh_bone_transforms() if hasattr(c, "refresh_bone_transforms") else None
    kopf = c.get_socket_location("spine_006")           # Kopf-Kamera zielt auf den echten Kopf in der Pose
except Exception as e: print("Kopf", e)
for name, v, hz, r in (("vorn", d, 115, 390), ("hinten", d * -1.0, 115, 390), ("seite", s, 115, 390), ("oben", d * 0.55 + s * 0.35, 380, 300), ("kopf", d, 165, 95)):
    vv = v.normal()
    pos = unreal.Vector(p.x + vv.x * r, p.y + vv.y * r, z + hz)
    zz = unreal.Vector(p.x, p.y, z + (160 if name == "kopf" else 95))
    if name == "kopf" and kopf is not None and abs(kopf.z - z) > 50:
        zz = unreal.Vector(kopf.x, kopf.y, kopf.z + 6); pos = unreal.Vector(kopf.x + vv.x * r, kopf.y + vv.y * r, kopf.z + 11)
    rot = unreal.MathLibrary.find_look_at_rotation(pos, zz)
    k = ell.spawn_actor_from_class(unreal.CineCameraActor, pos, rot)
    k.set_actor_label("Kamera_FP_" + name); k.set_folder_path("Figuren_Vorschau")
print(N, CL, "z=%.0f" % z, "yaw %.0f" % yaw, "kopf", kopf, "p", p)
