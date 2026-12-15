def _p():
    import unreal
    T = unreal.get_default_object(unreal.UMGToolSet)
    print([m for m in dir(T) if not m.startswith("_")][:80])
    wbp = unreal.EditorAssetLibrary.load_asset("/Game/Spiel/UI/WBP_SpielHUD")
    g = T.call_method("GetWidgets", (wbp,))
    try: print("GetWidgets", g.export_text()[:1500])
    except Exception as e: print("gw", e, g)
    info = T.call_method("AddWidget", (wbp, unreal.CanvasPanel, "WurzelTest", None, -1))
    try: print("Add", info.export_text()[:600])
    except Exception as e: print("add", e, info)
_p()
