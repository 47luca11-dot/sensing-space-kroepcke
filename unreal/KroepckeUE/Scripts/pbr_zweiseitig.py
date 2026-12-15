# PBR-Master zweiseitig: Altkachel-Fassaden mit verdrehten Dreiecken (z. B. k_172_-172 w0) zeigten Streifenluecken
import unreal
mel = unreal.MaterialEditingLibrary
m = unreal.EditorAssetLibrary.load_asset("/Game/Kroepcke/PBR/M_KroepckePBR")
if not m.get_editor_property("two_sided"):
    m.set_editor_property("two_sided", True); mel.recompile_material(m); unreal.EditorAssetLibrary.save_loaded_asset(m); print("zweiseitig gesetzt")
else: print("war schon zweiseitig")
