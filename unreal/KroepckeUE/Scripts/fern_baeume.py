# Baeume der leichten Stadt (Karte Fernstadt): baeume.json + arten.json, je Zelle ein Actor FBAUM_<k> mit Instanzen je Art (botaniq, Nanite).
# Tags FernStadt + Fern_<k>, damit das Ring-Modul sie mit der Zelle ausblendet. Kernzellen ausgelassen. Wiederholbar.
def _fbm():
    import unreal, json, math, hashlib
    eal = unreal.EditorAssetLibrary; ell = unreal.EditorLevelLibrary; LES = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem); V = unreal.Vector
    H = "C:/Users/luca/Documents/Sensing Space/Claude Code/output/hannover"; KARTE = "/Game/Maps/Ring/Fernstadt"
    if ell.get_editor_world().get_path_name().split(".")[0] != KARTE: LES.load_level(KARTE)
    for a in ell.get_all_level_actors():
        if a.get_actor_label().startswith("FBAUM_"): a.destroy_actor()
    M, BR = {}, {}
    for v in range(3, 13):
        M[v] = next(m for m in (eal.load_asset(p) for p in eal.list_assets("/Game/Kroepcke/Baeume/v%d" % v, recursive=True, include_folder=False)) if isinstance(m, unreal.StaticMesh))
        b = M[v].get_bounding_box(); s = b.max - b.min; BR[v] = max(s.x, s.y) / max(s.z, 1e-3)
    PL = {v: [(i, eal.load_asset("/Game/Kroepcke/Baeume/Mat/MI_Baum_v%d_platane_%d" % (v, i))) for i in range(len(M[v].static_materials)) if eal.does_asset_exist("/Game/Kroepcke/Baeume/Mat/MI_Baum_v%d_platane_%d" % (v, i))] for v in (4, 11)}
    ART = {'linde': [3, 12, 6], 'ahorn': [4, 11], 'platane': [11, 4], 'kastanie': [7], 'eiche': [8], 'robinie': [9], 'buche': [10], 'hainbuche': [5]}
    A = json.load(open(H + "/unreal/KroepckeUE/Import/baeume/arten.json")); B = json.load(open(H + "/web/assets/city/nah/baeume/baeume.json", encoding="utf-8"))["baeume"]
    KERN = {(0, 0), (1, 0), (-1, 0), (0, 1), (0, -1)}; G = {}
    for t in B:
        x, z = t["x"], t["z"]; c = (round(x / 172), round(z / 172))
        if c in KERN: continue
        h = t.get("sy") or t.get("h", 10); hs = int(hashlib.md5(("%.1f_%.1f" % (x, z)).encode()).hexdigest(), 16)
        e = min(A, key=lambda q: (q["x"] - x) ** 2 + (q["z"] - z) ** 2)
        if math.hypot(e["x"] - x, e["z"] - z) > 2: e = {"art": "hainbuche" if h < 8 else ["linde", "ahorn", "linde", "kastanie"][hs % 4], "breit": 1.1}
        kand = [6, 12] if e["art"] == "linde" and h < 9 else ART[e["art"]]; ziel = 0.75 * e.get("breit", 1.1) / 1.11
        v = sorted(kand, key=lambda q: abs(BR[q] - ziel) + 0.08 * ((hs >> q) % 3))[0]
        G.setdefault(c, {}).setdefault((v, e["art"] == "platane"), []).append(unreal.Transform(V(x * 100, z * 100, t.get("y0", t.get("y", 0)) * 100), unreal.Rotator(0, 0, hs % 360), V(h, h, h)))
    SD = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem); n = ni = 0
    for c, D in G.items():
        k = "k_%d_%d" % (c[0] * 172, c[1] * 172); a = ell.spawn_actor_from_class(unreal.StaticMeshActor, V(0, 0, 0)); a.set_actor_label("FBAUM_" + k); a.set_folder_path("Fernbaeume")
        a.root_component.set_editor_property("mobility", unreal.ComponentMobility.STATIC); a.tags = [unreal.Name("FernStadt"), unreal.Name("Fern_" + k)]
        for (v, pl), T in D.items():
            p = unreal.AddNewSubobjectParams(); p.set_editor_property("parent_handle", SD.k2_gather_subobject_data_for_instance(a)[0]); p.set_editor_property("new_class", unreal.InstancedStaticMeshComponent)
            r, f = SD.add_new_subobject(p); o = unreal.SubobjectDataBlueprintFunctionLibrary.get_object(unreal.SubobjectDataBlueprintFunctionLibrary.get_data(r))
            o.set_editor_property("mobility", unreal.ComponentMobility.STATIC); o.set_static_mesh(M[v]); o.set_collision_profile_name("NoCollision")
            if pl:
                for i, mi in PL.get(v, []): o.set_material(i, mi)
            o.add_instances(T, False, True); ni += o.get_instance_count(); n += 1
    print("FERNBAEUME Zellen", len(G), "Komponenten", n, "Baeume", ni, "von", len(B), "gespeichert", LES.save_current_level())
_fbm()
