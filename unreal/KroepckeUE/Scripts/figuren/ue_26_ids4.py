import unreal, sys
S = r"C:\Users\luca\Documents\Sensing Space\Claude Code\unreal\KroepckeUE\Scripts\figuren"
exec(open(S + r"\ue_bp_tools.py", encoding="utf-8").read())
dsl = sys.modules['editor_toolset.toolsets.blueprint_dsl']
konst = {k: v for k, v in vars(dsl).items() if isinstance(v, str) and '|' in v}
for k, v in vars(dsl).items():
    if isinstance(v, dict):
        for kk, vv in v.items():
            if isinstance(vv, str) and '|' in vv: konst["%s[%s]" % (k, kk)] = vv
print("KONST", konst)
bp = unreal.EditorAssetLibrary.load_asset("/Game/Figuren/_Basis/BP_FigurSpieler")
eg = unreal.BlueprintEditorLibrary.find_event_graph(bp)
for q in ["Verzweigung", "Branch", "|Select", "Switch", "(+)", "(-)", "(*)", "(/)", "(%)", "(==)", "(!=)", "(<)", "(>)", "(<=)", "(>=)", "BreakRotator", "Referenz", "Sequenz", "NOT", "AND", "OR", "Append", "ForLoop", "MakeLiteral", "ForEach"]:
    r = [x for x in BlueprintTools.find_node_types(eg, q.strip("|"))]
    print("Q", q, [x for x in r if not x.startswith(("Hilfsmittel|Casting", "Klasse|"))][:10])
