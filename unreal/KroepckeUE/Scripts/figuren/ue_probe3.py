import unreal, sys, time
eal = unreal.EditorAssetLibrary
at = unreal.AssetToolsHelpers.get_asset_tools()
try:
    exec(open(r"C:\Users\luca\Documents\Sensing Space\Claude Code\unreal\KroepckeUE\Scripts\figuren\ue_bp_tools.py", encoding="utf-8").read()); print("BPTOOLS OK")
except Exception:
    import traceback; print("BPTOOLS FEHLER", traceback.format_exc()[-700:])
print("ASSETS", [p.split('/')[-1].split('.')[0] for p in eal.list_assets("/Game/Figuren/Carlos", recursive=False)][:40])
skm = eal.load_asset("/Game/Figuren/Carlos/SK_Carlos")
skel = skm.get_editor_property("skeleton")
sfx = str(int(time.time()) % 100000)
f = unreal.BlendSpaceFactory1D(); f.set_editor_property("target_skeleton", skel)
bs = at.create_asset("BS_Probe" + sfx, "/Game/Figuren/_Probe", unreal.BlendSpace1D, f)
for prop in ("sample_data", "blend_parameters", "axis_to_scale_animation"):
    try: print("BS", prop, "->", repr(bs.get_editor_property(prop))[:200])
    except Exception as e: print("BS", prop, "ERR", str(e)[:150])
print("BlendSample?", hasattr(unreal, "BlendSample"), "BlendParameter?", hasattr(unreal, "BlendParameter"))
af = unreal.AnimBlueprintFactory(); af.set_editor_property("target_skeleton", skel); af.set_editor_property("parent_class", unreal.AnimInstance)
abp = at.create_asset("ABP_Probe" + sfx, "/Game/Figuren/_Probe", unreal.AnimBlueprint, af)
gs = unreal.BlueprintEditorLibrary.list_graphs(abp)
print("GRAPHS", [g.get_name() for g in gs])
ag = next(g for g in gs if g.get_name() == "AnimGraph")
ed = unreal.BlueprintGraphEditor.get_graph_editor(ag)
avail = list(ed.list_available_nodes([]))
print("ANIMNODES", len(avail), [a for a in avail if 'lend' in a or 'State' in a or 'Slot' in a][:40])
eg = unreal.BlueprintEditorLibrary.find_event_graph(abp)
ed2 = unreal.BlueprintGraphEditor.get_graph_editor(eg)
avail2 = list(ed2.list_available_nodes([]))
print("EVENTNODES", len(avail2), [a for a in avail2 if any(k in a for k in ('Velocity', 'PawnOwner', 'Pawn Owner', 'UpdateAnimation', 'Update Animation', 'VectorLength', 'IsFalling', 'Is Falling'))][:30])
