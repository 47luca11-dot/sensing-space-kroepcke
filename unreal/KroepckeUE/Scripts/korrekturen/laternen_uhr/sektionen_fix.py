# 16.12.2026 (Luca: "Laternen und Kroepcke-Uhr haben Pflastertextur"): verschobene Materialplaetze der Kernkacheln reparieren.
# Ursache: beim Import fielen leere Teilstuecke weg, Sektion i zeigte trotzdem auf Platz i -> alles hinter der ersten Luecke trug ein fremdes Material
#          (Laternen/Vitrinen = Bodenplatten, Pflanzkuebel = Kupferfalz). Richtig ist: Sektion i = i-ter NICHT leerer Platz.
# Nur ueber sektionen_fix.sh starten: Commandlet OHNE Karte, ein Mesh je Prozess. Jede Umsetzung baut das Mesh neu; im Editor mit Karte frass das 92 GB.
import unreal, os
eal = unreal.EditorAssetLibrary; es = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem) or unreal.new_object(unreal.StaticMeshEditorSubsystem); k = os.environ["SF_MESH"]
p = "/Game/Kroepcke/%s/StaticMeshes/%s" % (k, k.split("/")[-1]); m = eal.load_asset(p); md = m.get_static_mesh_description(0)
def stand(): b = m.get_bounds(); return [round(x) for x in (b.origin.x, b.origin.y, b.origin.z, b.box_extent.x, b.box_extent.y, b.box_extent.z)], m.get_num_triangles(0), [str(s.material_slot_name) for s in m.static_materials], [s.material_interface.get_path_name() if s.material_interface else None for s in m.static_materials], m.get_num_sections(0)
vor = stand(); voll = [g for g in range(md.get_polygon_group_count()) if md.get_num_polygon_group_polygons(unreal.PolygonGroupID(g))]
if len(voll) != vor[4]: print("SF UNSTIMMIG", k, len(voll), vor[4])
else:
    n = 0
    for i, g in enumerate(voll):
        if es.get_lod_material_slot(m, 0, i) != g: es.set_lod_material_slot(m, g, 0, i); n += 1
    ok = [es.get_lod_material_slot(m, 0, i) for i in range(len(voll))] == voll and stand() == vor
    print("SF", k, "umgesetzt", n, "/", len(voll), "Grenzen/Dreiecke/Plaetze unveraendert + Zuordnung richtig:", ok, vor[0], vor[1])
    print("SF gespeichert", eal.save_loaded_asset(m, False) if ok and n else "nein")
