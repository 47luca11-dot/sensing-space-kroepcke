import unreal
S = r"C:\Users\luca\Documents\Sensing Space\Claude Code\unreal\KroepckeUE\Scripts\figuren"
eal = unreal.EditorAssetLibrary; at = unreal.AssetToolsHelpers.get_asset_tools()
exec(open(S + r"\ue_bp_tools.py", encoding="utf-8").read())
bpc = eal.load_asset("/Game/Figuren/_Basis/BP_Figur")
eg = unreal.BlueprintEditorLibrary.find_event_graph(bpc)
for k in ["SingleNode", "GetAnimInstance", "SetPosition", "SetPlayRate", "PrintString", "EventTick", "Event Tick", "SetSkeletalMesh", "SetAnimInstanceClass", "GetWorldDeltaSeconds", "FInterpTo", "Clamp", "Make Vector", "MakeVector", "SelectFloat", "Select Float", "BooltoFloat", "ToFloat", "GetArrayItem", "Get(acopy)", "Get (a copy)", "Array|Get"]:
    r = BlueprintTools.find_node_types(eg, k)
    print("ID", k, "->", [x for x in r][:8])
# AnimBP für Carlos
skel = eal.load_asset("/Game/Figuren/Carlos/SK_Carlos").get_editor_property("skeleton")
p = "/Game/Figuren/Carlos/ABP_Carlos"
if eal.does_asset_exist(p): abp = eal.load_asset(p)
else:
    af = unreal.AnimBlueprintFactory(); af.set_editor_property("target_skeleton", skel); af.set_editor_property("parent_class", unreal.AnimInstance)
    abp = at.create_asset("ABP_Carlos", "/Game/Figuren/Carlos", unreal.AnimBlueprint, af)
gs = {g.get_name(): g for g in unreal.BlueprintEditorLibrary.list_graphs(abp)}
ag = gs["AnimGraph"]
for k in ["Fortbewegung", "BS_", "BlendSpace", "Blendspace", "Output", "Ausgabe", "Pose"]:
    r = BlueprintTools.find_node_types(ag, k)
    print("AG", k, "->", [x for x in r][:10])
age = unreal.BlueprintEditorLibrary.find_event_graph(abp)
for k in ["TryGetPawnOwner", "UpdateAnimation", "BlueprintUpdateAnimation", "EventBlueprintUpdate"]:
    r = BlueprintTools.find_node_types(age, k)
    print("AE", k, "->", [x for x in r][:8])
try:
    print("AGDSL", BlueprintTools.read_graph_dsl(ag)[:400])
except Exception as e: print("AGDSL ERR", str(e)[:300])
print("NODES AG", [ (n.get_class().get_name(), n.get_name()) for n in BlueprintTools.find_nodes(ag)][:10])
