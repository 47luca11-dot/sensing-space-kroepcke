import unreal
eal = unreal.EditorAssetLibrary; d = "/Game/Figuren/Luca1"
sk = eal.load_asset(d + "/SK_Luca1"); base = eal.load_asset(d + "/MI_Luca1"); mh = eal.load_asset(d + "/MI_Luca1_Haende")
neu = [unreal.SkeletalMaterial(material_interface=(mh if "Haende" in str(sm.material_slot_name) else base), material_slot_name=sm.material_slot_name) for sm in sk.materials]
sk.set_editor_property("materials", neu); eal.save_loaded_asset(sk); print("Slots", [(str(s.material_slot_name), s.material_interface.get_name()) for s in neu])
