import unreal
eal = unreal.EditorAssetLibrary; BEL = unreal.BlueprintEditorLibrary
exec(open(r"C:\Users\luca\Documents\Sensing Space\Claude Code\unreal\KroepckeUE\Scripts\figuren\ue_bp_tools.py", encoding="utf-8").read())
abp = eal.load_asset("/Game/Figuren/Carlos/ABP_Carlos")
gs = {g.get_name(): g for g in BEL.list_graphs(abp)}
for gname in ("AnimGraph", "EventGraph"):
    for n in BlueprintTools.find_nodes(gs[gname]):
        links = []
        for p in n.list_all_pins():
            lk = [str(q.get_pin_name()) + "@" + q.get_owning_node().get_name() for q in p.list_connected_pins()] if hasattr(p, "list_connected_pins") else []
            if lk: links.append((str(p.get_pin_name()), lk))
        extra = ""
        if "BlendSpace" in n.get_class().get_name():
            try:
                extra = str(n.get_editor_property("node").get_editor_property("blend_space"))
            except Exception as e:
                extra = "?" + str(e)[:60]
        print(gname, n.get_class().get_name(), links, extra[:120])
print("Status", abp.get_editor_property("status"))
bp = eal.load_asset("/Game/Figuren/_Basis/BP_FigurSpieler")
cdo = unreal.get_default_object(BEL.generated_class(bp))
mc = cdo.get_editor_property("mesh")
print("BP Mesh", mc.get_editor_property("skeletal_mesh_asset").get_name(), "Modus", mc.get_editor_property("animation_mode"), "Klasse", mc.get_editor_property("anim_class"))
