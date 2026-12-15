# 3.12.: Kernkarte = kroepcke + 4 direkte Nachbarn. Alles andere (Diagonalkacheln, deren Fassaden, Baeume, Gitter, Moebel) liegt in
# /Game/Maps/Ring/R_* und fliegt hier raus - nur fuer Zellen, deren Kachelkarte existiert. NavCollision im Kern aus. Wiederholbar.
def _ka():
    import unreal, json, re, os
    ell = unreal.EditorLevelLibrary; eal = unreal.EditorAssetLibrary
    w = ell.get_editor_world().get_path_name()
    if not w.startswith("/Game/Maps/Kroepcke"): print("FALSCHE KARTE", w); return
    Z = json.load(open(r"C:\Users\luca\Documents\Sensing Space\Claude Code\output\hannover\unreal\KroepckeUE\Import\ring_zuordnung.json"))
    KERN = {(0, 0), (1, 0), (-1, 0), (0, 1), (0, -1)}
    da = {(int(m.group(1).replace("m", "-")) // 172, int(m.group(2).replace("m", "-")) // 172) for m in
          (re.search(r"R_k_(m?\d+)_(m?\d+)$", p.split(".")[0]) for p in eal.list_assets("/Game/Maps/Ring", recursive=False, include_folder=False)) if m}
    FN = {n: (int(k.split("_")[1]) // 172, int(k.split("_")[2]) // 172) for k, l in Z.items() if k != "kroepcke" for n in l}
    from collections import Counter; C = Counter(); nav = 0; M = set()
    for a in ell.get_all_level_actors():
        f = str(a.get_folder_path()); L = a.get_actor_label(); c = None
        if f.startswith("Kachel_k_"): q = f.split("_"); c = (int(q[2]) // 172, int(q[3]) // 172)
        elif f == "Korrekturen": m = re.match(r"KOR_(.+)_\d+$", L); c = FN.get(m.group(1)) if m else None
        elif f == "Fuellboden":
            m = re.match(r"fuellboden_k_(-?\d+)_(-?\d+)", L); c = (int(m.group(1)) // 172, int(m.group(2)) // 172) if m else None
        elif f in ("Baeume", "Baumgitter", "Moebel_Ring"): p = a.get_actor_location(); c = (round(p.x / 17200), round(p.y / 17200))
        if c and c not in KERN and c in da: a.destroy_actor(); C[f.split("_k_")[0]] += 1; continue
        if isinstance(a, unreal.StaticMeshActor) and a.static_mesh_component.static_mesh: M.add(a.static_mesh_component.static_mesh)
    for m in []:      # NavCollision nicht mehr aendern: Mesh-Aenderung baut im Hintergrund neu (Absturz 05:37-06:05)
        if m.get_path_name().startswith("/Game/Kroepcke") and m.get_editor_property("has_navigation_data"):
            m.set_editor_property("has_navigation_data", False); eal.save_loaded_asset(m); nav += 1
    print("ENTFERNT", dict(C), "Nav aus", nav, "Kachelkarten", len(da))
_ka()
