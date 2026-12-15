import spiel.karte as KA, spiel.kern as K
print("bereit", KA.KA.get("bereit"), "keys", list(KA.KA.keys()))
try:
    import unreal
    print(unreal.MaterialLibrary.create_dynamic_material_instance)
except Exception as e: print(e)
