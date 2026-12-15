import unreal
eal = unreal.EditorAssetLibrary
for n in ("Luca1", "Carlos", "Luca2", "Mo", "Andis"):
    mi = eal.load_asset("/Game/Figuren/%s/MI_%s" % (n, n))
    tv = {str(p.parameter_info.name): p.parameter_value for p in mi.get_editor_property("texture_parameter_values")}
    print(n, {k: (v.get_name(), v.get_editor_property("never_stream")) for k, v in tv.items()})
