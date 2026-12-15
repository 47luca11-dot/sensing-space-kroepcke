DZ = 4.5
# Fuellboden naeher ans Pflaster: Loecher im b-Pflaster zeigten den 6 cm tieferen Fuellboden als schwarze Kleckse
# (Kantenschatten/Lumen-AO in der Mulde). Actor-Offset DZ cm nach oben, absolut gesetzt ueber Marker-Tag.
import unreal
DZ = globals().get("DZ", 4.5); n = 0
for a in unreal.EditorLevelLibrary.get_all_level_actors():
    if str(a.get_folder_path()) != "Fuellboden": continue
    tags = [str(t) for t in a.tags]; alt = next((float(t[6:]) for t in tags if t.startswith("hebung")), 0.0)
    l = a.get_actor_location(); a.set_actor_location(unreal.Vector(l.x, l.y, l.z - alt + DZ), False, False)
    a.tags = [unreal.Name(t) for t in tags if not t.startswith("hebung")] + [unreal.Name("hebung%.2f" % DZ)]; n += 1
unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
print("Fuellboden gehoben:", n, "um", DZ, "cm")
