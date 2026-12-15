# Kernkarte offen: PBR-Zuordnung aus Import/kern_material_*.json auf die Bauteile (Komponenten) legen. Meshes bleiben unveraendert, kein Neubau.
def _kms():
    import unreal, json, glob
    ell = unreal.EditorLevelLibrary; J = {}
    if not ell.get_editor_world().get_path_name().startswith("/Game/Maps/Kroepcke"): print("FALSCHE KARTE"); return
    for f in glob.glob(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()) + "Import/kern_material_*.json"): J.update(json.load(open(f)))
    C = {}; n = na = 0; fehlt = set(); da = set()
    for a in ell.get_all_level_actors():
        if not isinstance(a, unreal.StaticMeshActor): continue
        c = a.static_mesh_component; m = c.static_mesh
        l = J.get(m.get_path_name().split(".")[0]) if m else None
        if not l: continue
        da.add(m.get_path_name().split(".")[0]); na += 1
        for i, p in enumerate(l):
            if not p: continue
            if p not in C: C[p] = unreal.load_asset(p)
            if C[p] is None: fehlt.add(p); continue
            if c.get_material(i) != C[p]: c.set_material(i, C[p]); n += 1
    print("KERNMATERIAL Meshes in Liste", len(J), "Bauteile", na, "Slots gesetzt", n, "Material fehlt", len(fehlt), list(fehlt)[:3], "nicht in Karte", [x[-30:] for x in J if x not in da][:8])
_kms()
