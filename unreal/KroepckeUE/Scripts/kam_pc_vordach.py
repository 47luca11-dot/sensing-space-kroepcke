import json, math, unreal
J = json.load(open(r"C:\Users\luca\Documents\Sensing Space\Claude Code\output\hannover\unreal\KroepckeUE\Import\korrekturen\ersetzen.json", encoding="utf-8"))["eintraege"]
e = next(x for x in J if x.get("glb") == "kroepcke_center_pc.glb")
P = e["grundriss_xz"][0] if isinstance(e["grundriss_xz"][0][0], (list, tuple)) else e["grundriss_xz"]
cx = sum(p[0] for p in P) / len(P); cz = sum(p[1] for p in P) / len(P)
fx, fz = min(P, key=lambda p: p[0] ** 2 + p[1] ** 2)
dx, dz = fx - cx, fz - cz; L = math.hypot(dx, dz); dx, dz = dx / L, dz / L
px, pz = fx + dx * 7 - dz * 4, fz + dz * 7 + dx * 4
ell = unreal.EditorLevelLibrary
for a in ell.get_all_level_actors():
    if a.get_actor_label() == "Kamera_pc_vordach": a.destroy_actor()
p = unreal.Vector(px * 100, pz * 100, 170); t = unreal.Vector(fx * 100, fz * 100, 420)
c = ell.spawn_actor_from_class(unreal.CineCameraActor, p, unreal.MathLibrary.find_look_at_rotation(p, t))
c.set_actor_label("Kamera_pc_vordach"); c.set_folder_path("Kameras")
unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
print("Kamera bei", round(px, 1), round(pz, 1), "Blick auf", fx, fz)
