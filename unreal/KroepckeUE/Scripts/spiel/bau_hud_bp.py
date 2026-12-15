# BP_SpielHUD (HUD): BeginPlay -> Widget WBP_SpielHUD erzeugen, in Viewport, in Variable "UI" ablegen. GameMode-HUD setzen.
import unreal
S = r"C:\Users\luca\Documents\Sensing Space\Claude Code\output\hannover\unreal\KroepckeUE\Scripts\figuren"
exec(open(S + r"\ue_bp_tools.py", encoding="utf-8").read())
eal = unreal.EditorAssetLibrary; BEL = unreal.BlueprintEditorLibrary
p = "/Game/Spiel/UI/BP_SpielHUD"
bp = unreal.load_asset(p + ".BP_SpielHUD") or BlueprintTools.create("/Game/Spiel/UI", "BP_SpielHUD", unreal.HUD)
print("bp", bp, "graphen", BEL.find_event_graph(bp))
g = BEL.find_event_graph(bp)
for nd in BlueprintTools.find_nodes(g):
    try: BlueprintTools.delete_node(nd)
    except Exception: pass
ed = unreal.BlueprintGraphEditor.get_graph_editor(g)
IN = unreal.EdGraphPinDirection.EGPD_INPUT; OUT = unreal.EdGraphPinDirection.EGPD_OUTPUT
def n(tid, x): return ed.create_node_from_name(tid, unreal.Vector2D(x, 0), [])
def pin(nd, name, r):
    for p_ in nd.list_all_pins():
        if str(p_.get_pin_name()).lower() == name.lower() and p_.get_pin_direction() == r: return p_
    raise RuntimeError("Pin %s fehlt: %s" % (name, [str(q.get_pin_name()) for q in nd.list_all_pins()]))
bpl = n("Eventhinzufügen|EventBeginPlay", 0)
opc = n("HUD|GetOwningPlayerController", 150)
cw = n("Benutzeroberfläche|Widgeterstellen", 300)
av = n("Benutzeroberfläche|Viewport|AddtoViewport", 600)
print("Pins CreateWidget", [str(q.get_pin_name()) for q in cw.list_all_pins()])
cls_pin = pin(cw, "Class", IN)
print("Klasse gesetzt", cls_pin.set_pin_value("/Game/Spiel/UI/WBP_SpielHUD.WBP_SpielHUD_C"))
print(pin(bpl, "then", OUT).try_create_connection(pin(cw, "execute", IN)))
print(pin(opc, "ReturnValue", OUT).try_create_connection(pin(cw, "OwningPlayer", IN)))
print([str(q.get_pin_name()) for q in cw.list_all_pins()])
print(pin(cw, "then", OUT).try_create_connection(pin(av, "execute", IN)))
print(pin(cw, "ReturnValue", OUT).try_create_connection(pin(av, "self", IN)))
BEL.compile_blueprint(bp); eal.save_loaded_asset(bp)
gm = eal.load_asset("/Game/Figuren/_Basis/BP_FigurenSpielmodus")
cdo = unreal.get_default_object(BEL.generated_class(gm))
cdo.set_editor_property("hud_class", BEL.generated_class(bp)); eal.save_loaded_asset(gm)
print("HUD-Klasse im Spielmodus:", cdo.get_editor_property("hud_class"))
print("gespeichert", eal.save_asset("/Game/Spiel/UI/BP_SpielHUD", only_if_is_dirty=False))
