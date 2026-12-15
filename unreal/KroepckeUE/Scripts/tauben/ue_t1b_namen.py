# Unreal: Tauben-Clips auf A_Taube_<Clip> umbenennen (FBX-Takes heißen ..._Anim_Armature_Taube_<Clip>), Mesh-Achsen ausgeben
def _taube_namen():
    import unreal
    eal = unreal.EditorAssetLibrary
    for p in eal.list_assets("/Game/Tauben/Clips", recursive=False, include_folder=False):
        n = p.split("/")[-1].split(".")[0]
        if "Armature_Taube_" in n:
            neu = "A_Taube_" + n[n.rindex("Taube_") + 6:]
            ok = eal.rename_asset(p.split(".")[0], "/Game/Tauben/Clips/" + neu)
            print("umbenannt", n, "->", neu, ok)
    skm = eal.load_asset("/Game/Tauben/SK_Taube")
    sk = skm.get_editor_property("skeleton")
    for b in ("root", "koerper", "kopf", "schwanz", "hand.L", "zehe.L"):
        try:
            i = skm.get_bone_index(unreal.Name(b)) if hasattr(skm, "get_bone_index") else None
        except Exception:
            i = None
    print("Clips:", [p.split("/")[-1].split(".")[0] for p in eal.list_assets("/Game/Tauben/Clips", recursive=False, include_folder=False)])
    print("Bounds", skm.get_bounds())
_taube_namen()
