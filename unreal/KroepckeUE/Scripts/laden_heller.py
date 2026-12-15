# 2.12.: Ladeninnenraeume waren durch innen_dunkler.py zu dunkel (Hugendubel/Sparkasse in den Vergleichsbildern fast schwarz).
# Laeden sind tagsueber beleuchtet: Laden-Waende/-Boeden x1,8 (Marker LadenHell, idempotent). Wohn-/Bueroraeume bleiben dunkel.
def _laden_heller():
    import re, unreal
    eal = unreal.EditorAssetLibrary; mel = unreal.MaterialEditingLibrary
    pat = re.compile(r"^(MI_PBR_)?(Innen_(Wand_Laden|Boden_Hell)|bldg_shop_interior)", re.I); n = 0
    for p in eal.list_assets("/Game/Kroepcke", recursive=True, include_folder=False):
        nm = p.split("/")[-1].split(".")[0]
        if not pat.match(nm): continue
        mi = eal.load_asset(p)
        if not isinstance(mi, unreal.MaterialInstanceConstant): continue
        sc = {str(s.parameter_info.name) for s in mi.scalar_parameter_values}
        if "LadenHell" in sc or "InnenDunkel" not in sc: continue
        for v in mi.vector_parameter_values:
            vn = str(v.parameter_info.name)
            if vn in ("BaseColorFactor", "OrigFactor"):
                c = v.parameter_value
                mel.set_material_instance_vector_parameter_value(mi, vn, unreal.LinearColor(min(1, c.r * 1.8), min(1, c.g * 1.8), min(1, c.b * 1.8), 1))
        mel.set_material_instance_scalar_parameter_value(mi, "LadenHell", 1.0); eal.save_loaded_asset(mi); n += 1
    print("Laden-Innenraeume heller:", n)
_laden_heller()
