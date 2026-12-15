def _au():
    import unreal
    for a in unreal.EditorLevelLibrary.get_all_level_actors():
        if a.get_actor_label() == "Splat_Luca1": a.set_actor_hidden_in_game(True); a.set_is_temporarily_hidden_in_editor(True)
        if a.get_actor_label() == "Vorschau_Luca1": a.set_actor_hidden_in_game(False); a.set_is_temporarily_hidden_in_editor(False)
    print("Splat-Test ausgeblendet")
_au()
