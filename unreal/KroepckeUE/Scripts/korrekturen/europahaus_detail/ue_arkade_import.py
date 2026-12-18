# 16.12.2026: freigeraeumte Kacheln (arkade_frei.py) und Europa-Haus mit glattem Arkadenboden neu importieren. Nur Meshes, die Karte bleibt unberuehrt.
# Laeuft als Commandlet (ue_arkade.sh). Materialplaetze werden vorher gemerkt und nachher wiederhergestellt; EH_Pflaster bekommt das Strassenpflaster.
import unreal, os
IMP = r"C:\Users\luca\Documents\Sensing Space\Claude Code\output\hannover\unreal\KroepckeUE\Import"; Z = "/Game/Kroepcke/"
L = [("kroepcke_nah_b0.glb", "Kachel_kroepcke/b0"), ("kroepcke_nah_p0.glb", "Kachel_kroepcke/p0"), ("kroepcke_nah_pu.glb", "Unterlage/kroepcke"),
     ("fuellboden/fuellboden_kroepcke.glb", "Fuellboden/fuellboden_kroepcke"), ("korrekturen/europahaus_georgstr26.glb", "Korrekturen/europahaus_georgstr26")]
eal = unreal.EditorAssetLibrary; at = unreal.AssetToolsHelpers.get_asset_tools()
def meshes(d): return [m for m in (eal.load_asset(p) for p in eal.list_assets(Z + d, recursive=True, include_folder=False) if "/StaticMeshes/" in p) if isinstance(m, unreal.StaticMesh)]
def tris(m): return m.get_num_triangles(0)
if os.environ.get("ARK_NUR"): L = [x for x in L if os.environ["ARK_NUR"] in x[0]]
# Das Strassenpflaster haengt im Level an den Bauteilen (kern_material_setzen), nicht am Mesh b0 - deshalb die Materialinstanz fest
STR = eal.load_asset(Z + "Kachel_kroepcke/b0/kroepcke_nah_b0/Materials/MI_PBR_Ground_slabs_3b6841b3"); ok = STR is not None; print("ARK Strassenpflaster", STR)
# Im Commandlet ist das Subsystem erst da, wenn sein Modul geladen ist; fehlt es trotzdem, reichen die nahe 0 liegenden UVs (Fehler < 1 cm)
SMS = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
if SMS is None:
    try: unreal.load_module("StaticMeshEditor"); SMS = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
    except Exception as e: print("ARK Modul", e)
print("ARK Subsystem", SMS is not None)
for f, d in L:
    vor = {}
    for m in meshes(d):
        vor[m.get_path_name()] = dict(mat={str(s.material_slot_name): s.material_interface for s in m.static_materials}, nan=m.get_editor_property("nanite_settings").get_editor_property("enabled"),
                                      kol=m.get_editor_property("body_setup").get_editor_property("collision_trace_flag"), tri=tris(m), g=m.get_bounds().box_extent)
    t = unreal.AssetImportTask(); t.filename = os.path.join(IMP, f); t.destination_path = Z + d; t.automated = True; t.replace_existing = True; t.save = False
    at.import_asset_tasks([t]); nach = meshes(d)
    if {m.get_path_name() for m in nach} != set(vor): print("ARK FEHLER andere Meshes", d, [m.get_path_name() for m in nach], list(vor)); ok = False; continue
    for m in nach:
        v = vor[m.get_path_name()]; fehlt = []
        for i, s in enumerate(m.static_materials):
            n = str(s.material_slot_name); a = STR if n == "EH_Pflaster" else v["mat"].get(n)
            if a is None: fehlt.append(n)
            else: m.set_material(i, a)
        if SMS and m.get_name() == "europahaus_georgstr26":
            bo = SMS.get_lod_build_settings(m, 0); bo.set_editor_property("use_full_precision_u_vs", True); SMS.set_lod_build_settings(m, 0, bo); print("ARK volle UV-Genauigkeit", SMS.get_lod_build_settings(m, 0).get_editor_property("use_full_precision_u_vs"))
        ns = m.get_editor_property("nanite_settings")
        if ns.get_editor_property("enabled") != v["nan"]: ns.set_editor_property("enabled", v["nan"]); m.set_editor_property("nanite_settings", ns)
        bs = m.get_editor_property("body_setup"); bs.set_editor_property("collision_trace_flag", v["kol"]); g = m.get_bounds().box_extent
        print("ARK", m.get_name(), "Dreiecke", v["tri"], "->", tris(m), "Grenzen", [round(c) for c in (v["g"].x, v["g"].y, v["g"].z)], "->", [round(c) for c in (g.x, g.y, g.z)], "Plaetze", len(m.static_materials), "/", len(v["mat"]), "ohne Material", fehlt, "Nanite", v["nan"], "Kollision", v["kol"])
        if fehlt or max(abs(g.x - v["g"].x), abs(g.y - v["g"].y)) > 60: print("ARK FEHLER unplausibel - nicht gespeichert", m.get_name()); ok = False; continue
        print("ARK gespeichert", eal.save_loaded_asset(m, False))
print("ARK FERTIG", ok)
