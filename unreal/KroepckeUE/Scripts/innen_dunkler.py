# Innenräume hinter Glas dunkler (von außen bei Tag realistisch), mit leichter Farbstreuung je Material
import re, random, unreal
eal = unreal.EditorAssetLibrary; mel = unreal.MaterialEditingLibrary
pat = re.compile(r"^(MI_PBR_)?(Innen_(Wand|Decke|Boden|Wand_Laden|Boden_Hell)|bldg_interior|bldg_shop_interior|Cafe_Innen_(Decke|Boden|Wand))", re.I)
n = 0; random.seed(7)
for p in eal.list_assets("/Game/Kroepcke", recursive=True, include_folder=False):
    nm = p.split("/")[-1].split(".")[0]
    if not pat.match(nm): continue
    mi = eal.load_asset(p)
    if not isinstance(mi, unreal.MaterialInstanceConstant): continue
    done = any(str(s.parameter_info.name) == "InnenDunkel" for s in mi.scalar_parameter_values)
    if done: continue
    k = random.uniform(0.32, 0.5)
    for vname in ("BaseColorFactor", "OrigFactor"):
        cur = None
        for v in mi.vector_parameter_values:
            if str(v.parameter_info.name) == vname: cur = v.parameter_value
        if cur is None and vname == "BaseColorFactor" and "MI_PBR_" in nm: continue
        cur = cur or unreal.LinearColor(0.8, 0.8, 0.8, 1)
        tint = (random.uniform(0.95, 1.05), random.uniform(0.95, 1.02), random.uniform(0.9, 1.0))
        mel.set_material_instance_vector_parameter_value(mi, vname, unreal.LinearColor(cur.r * k * tint[0], cur.g * k * tint[1], cur.b * k * tint[2], 1))
    mel.set_material_instance_scalar_parameter_value(mi, "InnenDunkel", 1.0)
    eal.save_loaded_asset(mi); n += 1
print("Innenraum-Materialien abgedunkelt:", n)
