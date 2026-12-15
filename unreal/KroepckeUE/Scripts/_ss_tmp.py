MODUS='splat'
def _ss(modus):
    import unreal
    for a in unreal.EditorLevelLibrary.get_all_level_actors():
        l = a.get_actor_label()
        if l == "Splat_Luca1": a.set_is_temporarily_hidden_in_editor(modus != "splat"); a.set_actor_hidden_in_game(modus != "splat")
        if l == "Vorschau_Luca1": a.set_is_temporarily_hidden_in_editor(modus != "mesh"); a.set_actor_hidden_in_game(modus != "mesh")
    print("Sicht", modus)
_ss(MODUS)
