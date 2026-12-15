NUR=['forearm_R']
def _n():
    import unreal
    for a in unreal.EditorLevelLibrary.get_all_level_actors():
        if str(a.get_folder_path()) == "Splat_Test":
            z = any(a.get_actor_label().endswith("_" + b) for b in NUR)
            a.set_actor_hidden_in_game(not z); a.set_is_temporarily_hidden_in_editor(not z)
        if a.get_actor_label() == "Vorschau_Luca1": a.set_actor_hidden_in_game(True)
    print("nur", NUR)
_n()
