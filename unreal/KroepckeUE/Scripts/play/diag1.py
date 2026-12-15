# Diagnose Play-Knopf (alles in Funktion)
def _play_diag():
    import unreal, builtins, sys
    out = []
    w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    out.append("Welt " + w.get_path_name())
    ws = w.get_world_settings()
    out.append("GM-Override " + str(ws.get_editor_property("default_game_mode")))
    gms = unreal.get_default_object(unreal.load_class(None, "/Script/EngineSettings.GameMapsSettings"))
    try: out.append("GlobalDefaultGameMode " + str(gms.get_editor_property("global_default_game_mode")))
    except Exception as e: out.append("gms " + str(e))
    ps = unreal.GameplayStatics.get_all_actors_of_class(w, unreal.PlayerStart)
    for p in ps: out.append("PlayerStart %s %s %s" % (p.get_actor_label(), p.get_actor_location(), p.get_actor_rotation()))
    pawns = unreal.GameplayStatics.get_all_actors_of_class(w, unreal.Pawn)
    out.append("Pawns im Level %d" % len(pawns))
    for p in pawns[:5]:
        try: out.append("  %s auto_possess=%s" % (p.get_actor_label(), p.get_editor_property("auto_possess_player")))
        except Exception: pass
    h = getattr(builtins, "_spiel_handle", None)
    out.append("Tick-Handle " + str(h))
    k = sys.modules.get("spiel.kern")
    if k: out.append("Module " + str([m.__name__ for m in k.MODULE]) + " Vorrat %d" % len(k.V))
    c = unreal.load_class(None, "/Game/Figuren/_Basis/BP_FigurenSpielmodus.BP_FigurenSpielmodus_C")
    cdo = unreal.get_default_object(c)
    for n in ("default_pawn_class", "hud_class", "player_controller_class"):
        out.append("GM %s = %s" % (n, cdo.get_editor_property(n)))
    print("\n".join(out))
_play_diag()
