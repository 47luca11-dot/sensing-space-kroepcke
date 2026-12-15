NAME='Mo'; FID='bv11'
# Knochen-Transforms der Referenzpose (Komponentenraum) -> Import/Figuren/<FID>/ue_knochen.json. Erwartet NAME, FID.
def _kn():
    import unreal, json
    ell = unreal.EditorLevelLibrary
    fig = next(a for a in ell.get_all_level_actors() if a.get_actor_label() == "Vorschau_" + NAME)
    c = fig.skeletal_mesh_component
    names = [str(n) for n in c.get_all_socket_names()]
    cs = {}
    def komp(n):
        if n in cs: return cs[n]
        i = c.get_bone_index(n)
        loc = c.get_ref_pose_transform(i) if hasattr(c, "get_ref_pose_transform") else None
        p = str(c.get_parent_bone(n))
        t = loc if (not p or p == "None") else unreal.MathLibrary.compose_transforms(loc, komp(p))
        cs[n] = t; return t
    out = {}
    for n in names:
        t = komp(n); q = t.rotation
        out[n] = [t.translation.x, t.translation.y, t.translation.z, q.x, q.y, q.z, q.w, t.scale3d.x]
    with open(r"C:\Users\luca\Documents\Sensing Space\Claude Code\output\hannover\unreal\KroepckeUE\Import\Figuren\%s\ue_knochen.json" % FID, "w") as f: json.dump(out, f, indent=0)
    print("Knochen", NAME, len(out), "hand_R", [round(v, 1) for v in out["hand_R"][:3]])
_kn()
