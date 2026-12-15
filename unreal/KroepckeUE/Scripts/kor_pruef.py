# Fassadenkorrekturen, Fuellboden, Moebel, Baeume: Meshes mit unstimmigen Grenzen melden (nur lesen)
def _kor():
    import unreal
    eal = unreal.EditorAssetLibrary; n = 0; B = []
    for D in ("Korrekturen", "Fuellboden", "Moebel", "Baeume"):
        for p in eal.list_assets("/Game/Kroepcke/" + D, recursive=True, include_folder=False):
            if "/StaticMeshes/" not in p and D != "Moebel": continue
            if str(eal.find_asset_data(p).asset_class_path.asset_name) != "StaticMesh": continue
            m = eal.load_asset(p); b = m.get_bounding_box(); d = b.max - b.min; r = m.get_bounds().sphere_radius; e = max(d.x, d.y, d.z) / 2; n += 1
            if not (d.x + d.y < 1e6 and min(d.x, d.y, d.z) >= -0.01 and e > 0.1 and 0.95 * e <= r <= 2 * e + 5 and m.get_num_triangles(0) > 0): B.append("%s T%d d%.3g r%.3g" % (p.split(".")[0][14:], m.get_num_triangles(0), d.x, r))
    print("KORPRUEF", n, "unstimmig", len(B), B)
_kor()
