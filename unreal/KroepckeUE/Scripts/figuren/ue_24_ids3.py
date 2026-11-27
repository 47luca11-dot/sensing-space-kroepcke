import unreal
S = r"C:\Users\luca\Documents\Sensing Space\Claude Code\unreal\KroepckeUE\Scripts\figuren"
exec(open(S + r"\ue_bp_tools.py", encoding="utf-8").read())
IL = unreal.InternationalizationLibrary; alt = IL.get_current_language()
bp = unreal.EditorAssetLibrary.load_asset("/Game/Figuren/_Basis/BP_FigurSpieler")
eg = unreal.BlueprintEditorLibrary.find_event_graph(bp)
IL.set_current_language("en", False)
for k in ["CharacterMovement", "GetMesh", "Mesh", "MovementComponent"]:
    r = [x for x in BlueprintTools.find_node_types(eg, k)]
    print("K", k, [x for x in r if x.startswith(("Variables", "Character", "Class|Character", "Pawn", "Components"))][:12])
IL.set_current_language(alt, False)
bs = unreal.EditorAssetLibrary.load_asset("/Game/Figuren/Mo/BS_Mo_Fortbewegung")
abp = unreal.EditorAssetLibrary.load_asset("/Game/Figuren/Mo/ABP_Mo")
ag = [g for g in unreal.BlueprintEditorLibrary.list_graphs(abp) if g.get_name() == "AnimGraph"][0]
print("BS", [x for x in BlueprintTools.find_node_types(ag, "BS_Mo_Fortbewegung")])
