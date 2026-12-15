# Baeume (baeume.json) fuer die Ring-Kacheln ausserhalb des alten Bereichs setzen (Labels Baum_R_*, Ordner Baeume), wiederholbar.
def _baeume_ring():
    import unreal, json, math, re
    eal = unreal.EditorAssetLibrary; ell = unreal.EditorLevelLibrary
    BJSON = r"C:\Users\luca\Documents\Sensing Space\Claude Code\output\hannover\web\assets\city\nah\baeume\baeume.json"
    kach = set()
    for a in ell.get_all_level_actors():
        m = re.match(r"Kachel_k_(-?\d+)_(-?\d+)$", str(a.get_folder_path()))
        if m: kach.add((int(m.group(1)), int(m.group(2))))
        if a.get_actor_label().startswith("Baum_R_"): a.destroy_actor()
    M = {v: next(m for m in (eal.load_asset(p) for p in eal.list_assets("/Game/Kroepcke/Baeume/v%d" % v, recursive=True, include_folder=False)) if isinstance(m, unreal.StaticMesh)) for v in range(3)}
    n = 0
    for t in json.load(open(BJSON, encoding="utf-8"))["baeume"]:
        alt = abs(t["x"]) <= 262 and abs(t["z"]) <= 262 or (86 <= t["x"] <= 262 and -434 <= t["z"] <= -258)
        if alt or not any(abs(t["x"] - cx) <= 86 and abs(t["z"] - cz) <= 86 for cx, cz in kach): continue
        sx = t.get("sx") or t.get("r", 1); sy = t.get("sy") or t.get("h", 10); y0 = t.get("y0", t.get("y", 0))
        a = ell.spawn_actor_from_object(M[t.get("v", 0)], unreal.Vector(t["x"] * 100, t["z"] * 100, y0 * 100), unreal.Rotator(0, 0, -math.degrees(t.get("rot", 0))))
        a.set_actor_scale3d(unreal.Vector(sx, sx, sy)); a.set_folder_path("Baeume"); a.set_actor_label("Baum_R_%d" % n)
        a.static_mesh_component.set_collision_profile_name("NoCollision"); n += 1
    unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
    print("Ring-Baeume:", n)
_baeume_ring()
