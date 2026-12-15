# Entfernt das beim Clip-Import mit erzeugte Zusatz-Mesh A_Taube_Clips2 + Physics-Asset, falls unbenutzt.
def _taube_aufraeumen():
    import unreal
    eal = unreal.EditorAssetLibrary
    for p in ("/Game/Tauben/Clips/A_Taube_Clips2", "/Game/Tauben/Clips/A_Taube_Clips2_PhysicsAsset"):
        a = eal.load_asset(p)
        if a is None: print("fehlt", p); continue
        ref = [r for r in eal.find_package_referencers_for_asset(p, False) if "A_Taube_Clips2" not in r]
        print(p, type(a).__name__, "Referenzen:", ref)
        if not ref and isinstance(a, (unreal.SkeletalMesh, unreal.PhysicsAsset)): print("geloescht", eal.delete_asset(p))
_taube_aufraeumen()
