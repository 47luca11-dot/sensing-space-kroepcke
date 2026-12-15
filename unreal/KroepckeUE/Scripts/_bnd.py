import unreal
eal = unreal.EditorAssetLibrary
for n in ("Luca1", "Carlos", "Luca2", "Mo", "Andis"):
    sk = eal.load_asset("/Game/Figuren/%s/SK_%s" % (n, n))
    b = sk.get_bounds()
    print(n, "min z %.1f max z %.1f" % (b.origin.z - b.box_extent.z, b.origin.z + b.box_extent.z), "imp", sk.get_imported_bounds().origin.z - sk.get_imported_bounds().box_extent.z)
