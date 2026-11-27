import unreal
bp = unreal.EditorAssetLibrary.load_asset("/Game/Figuren/_Basis/BP_FigurSpieler")
unreal.BlueprintEditorLibrary.compile_blueprint(bp)
eg = unreal.BlueprintEditorLibrary.find_event_graph(bp)
ed = unreal.BlueprintGraphEditor.get_graph_editor(eg)
nodes = ed.list_nodes_with_errors()
print("Fehlerknoten", len(nodes))
for n in nodes[:12]:
    try: msg = n.get_editor_property("error_msg")
    except Exception as e: msg = str(e)[:80]
    print(" -", n.get_class().get_name(), n.get_name(), "|", str(msg)[:300])
w = ed.list_nodes_with_warnings()
for n in w[:6]:
    try: msg = n.get_editor_property("error_msg")
    except Exception as e: msg = str(e)[:80]
    print(" W", n.get_class().get_name(), str(msg)[:200])
