import unreal
S = r"C:\Users\luca\Documents\Sensing Space\Claude Code\unreal\KroepckeUE\Scripts\figuren"
exec(open(S + r"\ue_bp_tools.py", encoding="utf-8").read())
IL = unreal.InternationalizationLibrary
alt = IL.get_current_language()
print("Sprache", alt, IL.get_current_culture())
bp = unreal.EditorAssetLibrary.load_asset("/Game/Figuren/_Basis/BP_Figur")
eg = unreal.BlueprintEditorLibrary.find_event_graph(bp)
IL.set_current_language("en", False)
print("jetzt", IL.get_current_language(), [x for x in BlueprintTools.find_node_types(eg, "Branch")][:3], [x for x in BlueprintTools.find_node_types(eg, "EventTick")][:2], [x for x in BlueprintTools.find_node_types(eg, "IsInputKeyDown")][:2])
IL.set_current_language(alt, False)
print("zurück", IL.get_current_language(), [x for x in BlueprintTools.find_node_types(eg, "Branch")][:2])
