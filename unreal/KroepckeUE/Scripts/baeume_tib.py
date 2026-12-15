# 09.12. TIB-Baeume Schritt 2: alle Actors im Ordner Baeume (Karte Kroepcke) auf die 21 botaniq-Baeume aus tib_aussen_v17.
# Art aus arten.json (OSM) -> TIB-Varianten der Art; ohne Eintrag Hoehenklassen wie tib_render/scripts/baeume_botaniq.py.
# Robinie (nicht im TIB-Modell) -> Esche. Hoehe aus Tag bq_alt, Baumgitter bleiben. Wiederholbar. Gemeinsame Wahl: baeume_tib_wahl().
TIB = {3: "Tilia-europaea_A", 4: "Acer-pseudoplatanus_A", 5: "Carpinus-betulus_A", 6: "Tilia-cordata_A", 7: "Aesculus-hippocastanum_A",
       8: "Quercus-robur_A", 10: "Fagus-sylvatica_A", 11: "Acer-pseudoplatanus_C", 12: "Tilia-europaea_C", 13: "Acer-pseudoplatanus_B",
       14: "Aesculus-hippocastanum_B", 15: "Carpinus-betulus_B", 16: "Fagus-sylvatica_B", 17: "Fraxinus-excelsior_A", 18: "Fraxinus-excelsior_B",
       19: "Prunus-cerasifera_A", 20: "Prunus-cerasifera_B", 21: "Quercus-robur_B", 22: "Tilia-cordata_B", 23: "Tilia-europaea_B", 24: "Ulmus-minor_A"}
ART_TIB = {'linde': [3, 23, 12], 'ahorn': [4, 13, 11], 'platane': [11, 4, 13], 'kastanie': [7, 14], 'eiche': [8, 21],
           'robinie': [17, 18], 'buche': [10, 16], 'hainbuche': [5, 15]}
GROSS = [4, 13, 11, 7, 14, 8, 21, 24, 3, 10]
MITTEL = [3, 23, 12, 10, 16, 17, 6, 13, 8]
KLEIN = [5, 15, 18, 22, 19, 20]


def baeume_tib_wahl(e, h, hs, BR):
    """e = arten.json-Eintrag oder None, h = Baumhoehe m, hs = Hash-Zahl, BR = {v: Breite/Hoehe}. -> (v, art)"""
    if e is None:
        kand = GROSS if h >= 17 else MITTEL if h >= 11 else KLEIN; art = "mix"; ziel = None
    else:
        art = e["art"]; kand = ART_TIB.get(art, MITTEL)
        if art == "linde" and h < 9: kand = [6, 22]
        ziel = 0.75 * e.get("breit", 1.1) / 1.11
    if ziel is not None:   # Kronenform aus OSM-Breite: nur Varianten nahe an der besten, darunter zufaellig
        sc = {v: abs(BR[v] - ziel) for v in kand}; best = min(sc.values())
        kand = [v for v in kand if sc[v] <= best + 0.12]
    return kand[hs % len(kand)], art


def _baeume_tib():
    import unreal, os, json, math, hashlib
    from collections import Counter
    eal = unreal.EditorAssetLibrary; ell = unreal.EditorLevelLibrary
    IMP = r"C:\Users\luca\Documents\Sensing Space\Claude Code\output\hannover\unreal\KroepckeUE\Import"
    M, BR = {}, {}
    for v in TIB:
        m = next(x for x in (eal.load_asset(p) for p in eal.list_assets("/Game/Kroepcke/Baeume/v%d" % v, recursive=True, include_folder=False)) if isinstance(x, unreal.StaticMesh))
        b = m.get_bounding_box(); sz = b.max - b.min; M[v] = m; BR[v] = max(sz.x, sz.y) / max(sz.z, 1e-3)
    PL = {v: [(i, eal.load_asset("/Game/Kroepcke/Baeume/Mat/MI_Baum_v%d_platane_%d" % (v, i))) for i in range(len(M[v].static_materials))
              if eal.does_asset_exist("/Game/Kroepcke/Baeume/Mat/MI_Baum_v%d_platane_%d" % (v, i))] for v in (4, 11, 13)}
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
    baeume = [a for a in ell.get_all_level_actors() if str(a.get_folder_path()) == "Baeume" and isinstance(a, unreal.StaticMeshActor)]
    n = 0; C = Counter(); CV = Counter()
    for a in baeume:
        tags = [str(t) for t in a.tags]; alt = next((t for t in tags if t.startswith("bq_alt:")), None)
        s = a.get_actor_scale3d()
        if alt: h = float(alt.split(",")[2])
        else: h = s.z; alt = "bq_alt:%s,%.3f,%.3f" % (a.static_mesh_component.static_mesh.get_name(), s.x, s.z)
        l = a.get_actor_location(); hs = int(hashlib.md5(a.get_actor_label().encode()).hexdigest(), 16)
        v, art = baeume_tib_wahl(such(l.x / 100, l.y / 100), h, hs, BR)
        smc = a.static_mesh_component; smc.set_static_mesh(M[v])
        for i in range(len(M[v].static_materials)): smc.set_material(i, None)
        if art == "platane":
            for i, mi in PL.get(v, []): smc.set_material(i, mi)
        a.set_actor_scale3d(unreal.Vector(h, h, h))
        a.set_actor_rotation(unreal.Rotator(0, 0, (hs % 360)), False)
        a.tags = [unreal.Name(t) for t in tags if not t.startswith(("bq_alt:", "art:", "tib:"))] + [unreal.Name(alt), unreal.Name("art:" + art), unreal.Name("tib:" + TIB[v])]
        smc.set_collision_profile_name("NoCollision"); n += 1; C[art] += 1; CV[TIB[v]] += 1
    print("TIB-Baeume:", n, dict(C)); print("Varianten:", dict(CV))
    print("gespeichert", unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level())


import unreal as _u
_w = _u.get_editor_subsystem(_u.UnrealEditorSubsystem).get_editor_world()
if _w and _w.get_path_name().split(".")[0] == "/Game/Maps/Kroepcke":
    _baeume_tib()
else:
    print("Karte Kroepcke nicht geladen:", _w.get_path_name() if _w else None)
