# Kernkacheln OHNE Kernkarte: alle Kachel-Meshes laden und melden, welche (noch) unstimmige Grenzen haben. Wiederholt aufrufen, bis die Liste steht.
def _km():
    import unreal, time
    eal = unreal.EditorAssetLibrary; n = 0; B = []; t0 = time.time()
    for K in ("kroepcke", "k_172_0", "k_-172_0", "k_0_172", "k_0_-172"):
        for p in eal.list_assets("/Game/Kroepcke/Kachel_" + K, recursive=True, include_folder=False):
            if "/StaticMeshes/" not in p: continue
            m = eal.load_asset(p)
            if not isinstance(m, unreal.StaticMesh): print("  LADEFEHLER", p); continue
            b = m.get_bounding_box(); d = b.max - b.min; r = m.get_bounds().sphere_radius; e = max(d.x, d.y, d.z) / 2; t = m.get_num_triangles(0); n += 1
            mi = [s.material_interface.get_name() for s in m.static_materials if s.material_interface]
            if not (d.x + d.y < 1e6 and min(d.x, d.y, d.z) >= -0.01 and e > 1 and 0.95 * e <= r <= 2 * e + 5 and t > 0): B.append("%s T%d d%.3g/%.3g r%.3g" % (m.get_name(), t, d.x, d.y, r))
            if t > 1000 and not any(x.startswith("MI_PBR") for x in mi): print("  ohne MI_PBR:", m.get_name(), len(mi), "Nanite", m.get_editor_property("nanite_settings").get_editor_property("enabled"))
    print("KERNMESHES", n, "unstimmig", len(B), B, "%.0f s" % (time.time() - t0))
_km()
