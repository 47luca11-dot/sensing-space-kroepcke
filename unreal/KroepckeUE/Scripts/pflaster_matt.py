# Bodenbeläge matter/heller: weniger Himmelsspiegelung im Schatten (Street View: stumpfes, hellgraues Betonsteinpflaster)
import unreal
eal = unreal.EditorAssetLibrary; mel = unreal.MaterialEditingLibrary
BODEN = ("brick_pavement_02", "concrete_pavement_02", "pavement_04", "granite_tile", "cobblestone_floor_03", "patterned_cobblestone")
def sval(mi, n):
    for p in mi.scalar_parameter_values:
        if str(p.parameter_info.name) == n: return p.parameter_value
    return None
def tname(mi, n):
    for p in mi.texture_parameter_values:
        if str(p.parameter_info.name) == n and p.parameter_value: return p.parameter_value.get_name()
    return ""
n = 0
for p in eal.list_assets("/Game/Kroepcke", recursive=True, include_folder=False):
    if "/MI_PBR_" not in p: continue
    mi = eal.load_asset(p)
    d = tname(mi, "D")
    if not any(b in d for b in BODEN): continue
    if (sval(mi, "Matt") or 0) > 0: continue          # schon bearbeitet
    rk, ro, alb = sval(mi, "RoughK") or 0.7, sval(mi, "RoughO") or 0.0, sval(mi, "AlbedoT") or 0.3
    mel.set_material_instance_scalar_parameter_value(mi, "RoughK", 1.0)
    mel.set_material_instance_scalar_parameter_value(mi, "RoughO", min(ro + 0.12, 0.35))
    mel.set_material_instance_scalar_parameter_value(mi, "AlbedoT", min(alb * 1.12, 0.5))
    mel.set_material_instance_scalar_parameter_value(mi, "Matt", 1.0)
    eal.save_loaded_asset(mi); n += 1
print("Bodenbeläge angepasst:", n)
