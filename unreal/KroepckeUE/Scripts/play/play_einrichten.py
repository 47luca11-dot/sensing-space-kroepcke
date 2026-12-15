# Play-Einstellungen: Spiel bekommt beim Start sofort die Maus (Maus-Blick ohne Extraklick), PIE im gewählten Viewport
def _pe():
    import unreal
    s = unreal.get_default_object(unreal.LevelEditorPlaySettings)
    for k, v in (("game_gets_mouse_control", True),):
        try: s.set_editor_property(k, v); print(k, s.get_editor_property(k))
        except Exception as e: print("x", k, e)
    try: print("Modus", s.get_editor_property("last_executed_play_mode_type"))
    except Exception as e: print("Modus?", e)
_pe()
