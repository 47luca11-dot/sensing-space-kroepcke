# Baeume auf botaniq-Arten (2.12., v2): Art je Standort aus Import/baeume/arten.json (baeume_arten.py: OSM-Arten, Reihen, Mix),
# Variante nach Kronenform, gleichmaessige Skalierung auf die Baumhoehe, Platanen-Rinde per Material-Override,
# Baumgitter (Ordner Baumgitter, BG_*) im Pflaster, ausgerichtet an der Baumreihe. Materialien vorher: _bq_import.py, _bq_mat.py.
# Tag "bq_alt:<mesh>,<sx>,<sy>" haelt die Ursprungshoehe. Wiederholbar (auch nach neuen Ring-Kacheln).
def _baeume_bq():
    import unreal, os, json, math, hashlib
    eal = unreal.EditorAssetLibrary; ell = unreal.EditorLevelLibrary; at = unreal.AssetToolsHelpers.get_asset_tools()
    IMP = r"C:\Users\luca\Documents\Sensing Space\Claude Code\output\hannover\unreal\KroepckeUE\Import"
    M, BR = {}, {}
    for v in range(3, 13):
        m = next(x for x in (eal.load_asset(p) for p in eal.list_assets("/Game/Kroepcke/Baeume/v%d" % v, recursive=True, include_folder=False)) if isinstance(x, unreal.StaticMesh))
        b = m.get_bounding_box(); sz = b.max - b.min; M[v] = m; BR[v] = max(sz.x, sz.y) / max(sz.z, 1e-3)
    PL = {v: [(i, eal.load_asset("/Game/Kroepcke/Baeume/Mat/MI_Baum_v%d_platane_%d" % (v, i))) for i in range(len(M[v].static_materials))
              if eal.does_asset_exist("/Game/Kroepcke/Baeume/Mat/MI_Baum_v%d_platane_%d" % (v, i))] for v in (4, 11)}
    ART = {'linde': [3, 12, 6], 'ahorn': [4, 11], 'platane': [11, 4], 'kastanie': [7], 'eiche': [8], 'robinie': [9], 'buche': [10], 'hainbuche': [5]}
    A = json.load(open(os.path.join(IMP, "baeume", "arten.json")))
    G = {}
    for e in A: G.setdefault((round(e["x"] / 4), round(e["z"] / 4)), []).append(e)
    def such(x, z):
        best = None
        for dx in (-1, 0, 1):
            for dz in (-1, 0, 1):
                for e in G.get((round(x / 4) + dx, round(z / 4) + dz), []):
                    d = math.hypot(e["x"] - x, e["z"] - z)
                    if d < 2.0 and (best is None or d < best[0]): best = (d, e)
        return best[1] if best else None
    GD = "/Game/Kroepcke/Moebel/baumgitter"
    if not eal.does_directory_exist(GD):
        t = unreal.AssetImportTask(); t.filename = os.path.join(IMP, "moebel", "baumgitter.glb"); t.destination_path = GD
        t.automated = True; t.replace_existing = True; t.save = True; at.import_asset_tasks([t])
    GM = next(x for x in (eal.load_asset(p) for p in eal.list_assets(GD, recursive=True, include_folder=False)) if isinstance(x, unreal.StaticMesh))
    for a in ell.get_all_level_actors():
        if str(a.get_folder_path()) == "Baumgitter": a.destroy_actor()
    baeume = [a for a in ell.get_all_level_actors() if str(a.get_folder_path()) == "Baeume" and isinstance(a, unreal.StaticMeshActor)]
    pos = [(a.get_actor_location().x / 100, a.get_actor_location().y / 100) for a in baeume]
    n = ng = ohne = 0; from collections import Counter; C = Counter()
    for k, a in enumerate(baeume):
        tags = [str(t) for t in a.tags]; alt = next((t for t in tags if t.startswith("bq_alt:")), None)
        s = a.get_actor_scale3d()
        if alt: h = float(alt.split(",")[2])
        else: h = s.z; alt = "bq_alt:%s,%.3f,%.3f" % (a.static_mesh_component.static_mesh.get_name(), s.x, s.z)
        x, z = pos[k]; e = such(x, z); hs = int(hashlib.md5(a.get_actor_label().encode()).hexdigest(), 16)
        if e is None:
            ohne += 1; e = {"art": ("hainbuche" if h < 8 else ["linde", "ahorn", "linde", "kastanie"][hs % 4]), "gitter": False, "breit": 1.1}
        kand = ART[e["art"]]
        if e["art"] == "linde" and h < 9: kand = [6, 12]
        ziel = 0.75 * e.get("breit", 1.1) / 1.11
        kand = sorted(kand, key=lambda v: abs(BR[v] - ziel) + 0.08 * ((hs >> v) % 3))
        v = kand[0]
        smc = a.static_mesh_component; smc.set_static_mesh(M[v])
        for i in range(len(M[v].static_materials)): smc.set_material(i, None)
        if e["art"] == "platane":
            for i, mi in PL.get(v, []): smc.set_material(i, mi)
        a.set_actor_scale3d(unreal.Vector(h, h, h))
        a.set_actor_rotation(unreal.Rotator(0, 0, (hs % 360)), False)
        a.tags = [unreal.Name(t) for t in tags if not t.startswith("bq_alt:") and not t.startswith("art:")] + [unreal.Name(alt), unreal.Name("art:" + e["art"])]
        smc.set_collision_profile_name("NoCollision"); n += 1; C[e["art"]] += 1
        if e.get("gitter"):
            nb = min(((math.hypot(px - x, pz - z), px, pz) for j, (px, pz) in enumerate(pos) if j != k and 3 < math.hypot(px - x, pz - z) < 25), default=None)
            yaw = math.degrees(math.atan2(nb[2] - z, nb[1] - x)) if nb else 0.0
            l = a.get_actor_location()
            g = ell.spawn_actor_from_object(GM, unreal.Vector(l.x, l.y, l.z + 1.0), unreal.Rotator(0, 0, yaw))
            g.set_actor_label("BG_%d" % ng); g.set_folder_path("Baumgitter"); g.static_mesh_component.set_collision_profile_name("NoCollision"); ng += 1
    unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
    print("Baeume botaniq v2:", n, dict(C), "Gitter", ng, "ohne Eintrag", ohne)
_baeume_bq()
