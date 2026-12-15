# Im Editor (Kernkarte offen): Ringkarten nur fuer Bilder dazuladen. ZEIGEN = ["k_0_344", ...] davor setzen; [] = alle wieder entfernen.
# Danach die Kernkarte NICHT mit geladenen Ringkarten speichern.
def _rz(Z):
    import unreal
    w = unreal.EditorLevelLibrary.get_editor_world(); U = unreal.EditorLevelUtils; n = 0
    for l in list(U.get_levels(w)):
        if "/Maps/Ring/" in l.get_path_name(): U.remove_level_from_world(l); n += 1
    ok = []
    for k in Z:
        ls = U.add_level_to_world(w, "/Game/Maps/Ring/R_" + k.replace("-", "m"), unreal.LevelStreamingDynamic); ok.append(bool(ls))
    for a in unreal.EditorLevelLibrary.get_all_level_actors():
        t = [str(x) for x in a.tags]
        if "FernStadt" in t: a.set_is_temporarily_hidden_in_editor(any(("Fern_" + k) in t for k in Z))
    unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).set_current_level_by_name("Kroepcke"); print("RING entfernt", n, "geladen", list(zip(Z, ok)))
_rz(globals().get("ZEIGEN", []))
