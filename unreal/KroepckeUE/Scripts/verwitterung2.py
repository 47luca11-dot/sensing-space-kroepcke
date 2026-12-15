import unreal
# Verwitterung staerker (Schlieren/Sockel), siehe Skript verwitterung
import unreal
mel = unreal.MaterialEditingLibrary
m = unreal.EditorAssetLibrary.load_asset("/Game/Kroepcke/PBR/M_KroepckePBR")
cu = mel.get_material_property_input_node(m, unreal.MaterialProperty.MP_BASE_COLOR)
c = cu.get_editor_property("code")
c2 = c.replace("saturate(0.80 + 0.12 * s1 + 0.08 * s2)", "saturate(0.66 + 0.2 * s1 + 0.14 * s2)").replace("lerp(0.70, 1, sock)", "lerp(0.6, 1, sock)")
if c2 != c:
    cu.set_editor_property("code", c2); mel.recompile_material(m); unreal.EditorAssetLibrary.save_loaded_asset(m); print("verstaerkt")
else: print("unveraendert")
