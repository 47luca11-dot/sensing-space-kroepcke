exec(open(r"C:\Users\luca\Documents\Sensing Space\Claude Code\output\hannover\unreal\KroepckeUE\Scripts\figuren\ue_bp_tools.py", encoding="utf-8").read())
import unreal
bp = unreal.EditorAssetLibrary.load_asset("/Game/Spiel/UI/BP_SpielHUD"); g = unreal.BlueprintEditorLibrary.find_event_graph(bp)
for k in ("Widget", "erstellen"):
    print(k, [x for x in BlueprintTools.find_node_types(g, k) if "rstell" in x or "Create" in x][:15])
