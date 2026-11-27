import unreal
eal = unreal.EditorAssetLibrary; at = unreal.AssetToolsHelpers.get_asset_tools(); BEL = unreal.BlueprintEditorLibrary
exec(open(r"C:\Users\luca\Documents\Sensing Space\Claude Code\unreal\KroepckeUE\Scripts\figuren\ue_bp_tools.py", encoding="utf-8").read())
OUT = unreal.EdGraphPinDirection.EGPD_OUTPUT; IN = unreal.EdGraphPinDirection.EGPD_INPUT
skel = eal.load_asset("/Game/Figuren/Carlos/SK_Carlos_Skeleton")
eal.load_asset("/Game/Figuren/Carlos/Clips/A_Carlos_Walk")
p = "/Game/Figuren/_Basis/ABP_TestWalk"
if eal.does_asset_exist(p):
    abp = eal.load_asset(p)
else:
    af = unreal.AnimBlueprintFactory(); af.set_editor_property("target_skeleton", skel); af.set_editor_property("parent_class", unreal.AnimInstance)
    abp = at.create_asset("ABP_TestWalk", "/Game/Figuren/_Basis", unreal.AnimBlueprint, af)
ag = {g.get_name(): g for g in BEL.list_graphs(abp)}["AnimGraph"]
kand = [x for x in BlueprintTools.find_node_types(ag, "A_Carlos_Walk")]
print("Kandidaten", kand[:6])
tid = next(x for x in kand if "wiedergeben" in x or "Player" in x)
ed = unreal.BlueprintGraphEditor.get_graph_editor(ag)
n = ed.create_node_from_name(tid, unreal.Vector2D(-400, 0), [])
root = next(x for x in BlueprintTools.find_nodes(ag) if x.get_class().get_name() == "AnimGraphNode_Root")
o = next(pp for pp in n.list_all_pins() if pp.get_pin_direction() == OUT)
i = next(pp for pp in root.list_all_pins() if pp.get_pin_direction() == IN)
print("verbunden", o.try_create_connection(i))
BEL.compile_blueprint(abp); eal.save_loaded_asset(abp)
print("Status", abp.get_editor_property("status"))
bs = eal.load_asset("/Game/Figuren/Carlos/BS_Carlos_Fortbewegung")
print("BS Achse", bs.get_editor_property("blend_parameters")[0], [ (s.get_editor_property("sample_value"), s.get_editor_property("rate_scale")) for s in bs.get_editor_property("sample_data")])
