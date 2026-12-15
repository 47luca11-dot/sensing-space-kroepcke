FIG='Andis'; CLIP='Walk'; TEMPO=150; I=11; NF=12; KURS=0
# Bild I von NF: Figur FIG läuft (CLIP, TEMPO cm/s) über den Platz, Verfolgerkamera Kamera_FS schräg hinten (wie Spielmodus)
import unreal, math
eal = unreal.EditorAssetLibrary; ell = unreal.EditorLevelLibrary; w = ell.get_editor_world()
for a in ell.get_all_level_actors():
    if str(a.get_folder_path()) == "Figuren_Vorschau": a.destroy_actor()
cam = next(a for a in ell.get_all_level_actors() if a.get_actor_label() == "Kamera_kroepcke_n")
cl = cam.get_actor_location()
an = eal.load_asset("/Game/Figuren/%s/Clips/A_%s_%s" % (FIG, FIG, CLIP)); L = an.get_play_length()
dt = 0.25 * L                                  # 4 Bilder pro Schrittzyklus
yaw = -90.0 + globals().get("KURS", 0.0)       # auf den Platz hinaus (Spiel -Y)
d = unreal.Vector(math.cos(math.radians(yaw)), math.sin(math.radians(yaw)), 0)
s0 = unreal.Vector(cl.x, cl.y - 300, cl.z)
dist = TEMPO * dt * I
p = unreal.Vector(s0.x + d.x * dist, s0.y + d.y * dist, cl.z + 400)
hit = unreal.SystemLibrary.line_trace_single(w, p, unreal.Vector(p.x, p.y, p.z - 3000), unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, True, [], unreal.DrawDebugTrace.NONE, True)
t = hit.to_tuple(); z = t[4].z if t[0] else cl.z - 140
a = ell.spawn_actor_from_class(unreal.SkeletalMeshActor, unreal.Vector(p.x, p.y, z), unreal.Rotator(0, 0, yaw - 90))
a.set_folder_path("Figuren_Vorschau"); a.set_actor_label("Serie_" + FIG)
c = a.skeletal_mesh_component
c.set_skeletal_mesh_asset(eal.load_asset("/Game/Figuren/%s/SK_%s" % (FIG, FIG)))
c.set_update_animation_in_editor(True); c.set_animation_mode(unreal.AnimationMode.ANIMATION_SINGLE_NODE)
c.play_animation(an, True); c.set_position((I * dt) % L, False); c.set_play_rate(0.0)
seit = unreal.Vector(-d.y, d.x, 0)
kp = unreal.Vector(p.x - d.x * 380 + seit.x * 120, p.y - d.y * 380 + seit.y * 120, z + 210)
rot = unreal.MathLibrary.find_look_at_rotation(kp, unreal.Vector(p.x + d.x * 150, p.y + d.y * 150, z + 110))
k = ell.spawn_actor_from_class(unreal.CineCameraActor, kp, rot); k.set_actor_label("Kamera_FS"); k.set_folder_path("Figuren_Vorschau")
print("Bild", I, "Weg %.0f cm" % dist)
