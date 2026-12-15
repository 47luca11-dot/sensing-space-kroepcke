import unreal
skm = unreal.load_asset("/Game/Figuren/Luca1/SK_Luca1")
print("morph", [m.get_name() for m in skm.get_editor_property("morph_targets")] if hasattr(skm, "get_editor_property") else None)
try: print("find", skm.find_morph_target("Blinzeln"))
except Exception as e: print("find err", e)
print([p for p in dir(skm) if "morph" in p.lower()])
