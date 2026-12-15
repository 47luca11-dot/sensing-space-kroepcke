def _d():
    import unreal, sys
    K = sys.modules["spiel.kern"]; hm = sys.modules["spiel.hud"]; H = hm.H; S = K.S; w = S["welt"]
    print("optw", H.get("optw")); print("fog", H.get("fog"), H.get("fog0"), H["fog"].get_editor_property("fog_density") if H.get("fog") else None)
    print("sky", H.get("mie0"), H["sky"].get_editor_property("mie_scattering_scale") if H.get("sky") else None)
    print("sonne", H.get("sonne"), H.get("I0"), H.get("doy"))
    mpc = H.get("mpc_ui") or unreal.load_asset("/Game/UI/Material/MPC_UI")
    for n in ("Regen", "Staub", "Sonne"): print(n, unreal.KismetMaterialLibrary.get_scalar_parameter_value(w, mpc, n) if hasattr(unreal, "KismetMaterialLibrary") else unreal.MaterialLibrary.get_scalar_parameter_value(w, mpc, n))
    for p in unreal.GameplayStatics.get_all_actors_of_class(w, unreal.PostProcessVolume):
        st = p.settings
        print("PPV", p.get_name(), p.unbound, [ (b.weight, b.object.get_name() if b.object else None) for b in st.weighted_blendables.array])
    print("H keys", [k for k in H if "pp" in k or "wett" in k])
_d()
