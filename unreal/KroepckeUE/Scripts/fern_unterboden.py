# Spalten im Boden der Fernstadt: Kopie jeder Bodenzelle 30 cm tiefer und 31/17 cm seitlich versetzt, nur bis 516 m (gleiches Mesh, keine Kollision, kein Schatten), Ordner Fernunterboden. Karte Fernstadt. Wiederholbar.
def _fu():
    import unreal
    eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem); W = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world(); assert W.get_name() == "Fernstadt", W.get_name()
    A = eas.get_all_level_actors(); v = len(A)
    for a in A:
        if str(a.get_folder_path()) == "Fernunterboden": a.destroy_actor()
    n = 0
    for a in eas.get_all_level_actors():
        L = a.get_actor_label()
        if not L.startswith("FERNBODEN_"): continue
        k = [str(t) for t in a.tags if str(t).startswith("Fern_k_")][0]; l = a.get_actor_location(); q = k.split('_')
        if max(abs(int(q[2])), abs(int(q[3]))) > 516: continue
        b = eas.spawn_actor_from_object(a.static_mesh_component.static_mesh, unreal.Vector(l.x + 31, l.y + 17, l.z - 30)); b.set_actor_label("UNTER_" + L); b.set_folder_path("Fernunterboden")
        b.tags = [unreal.Name("FernStadt"), unreal.Name(k)]; c = b.static_mesh_component; c.set_collision_profile_name("NoCollision"); c.set_editor_property("cast_shadow", False)
        c.set_editor_property("affect_distance_field_lighting", False); n += 1
    print("UNTERBODEN", n, "Actors", v, "->", len(eas.get_all_level_actors()), "gespeichert", unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level())
_fu()
