def _d():
    import unreal, sys
    K = sys.modules["spiel.kern"]
    print("m", K.V.get("m_karte_ui"), "mpc", K.V.get("mpc_ui"))
    print(unreal.EditorAssetLibrary.does_asset_exist("/Game/UI/Material/M_UI_Karte"), unreal.EditorAssetLibrary.list_assets("/Game/UI/Material"))
    w = K.S.get("welt"); print("welt", w)
    try: print("mid", unreal.MaterialLibrary.create_dynamic_material_instance(w, unreal.load_asset("/Game/UI/Material/M_UI_Karte")))
    except Exception as e: print("e", e)
_d()
