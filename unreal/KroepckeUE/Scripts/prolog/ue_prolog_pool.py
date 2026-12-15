# Prolog-Pool (09.12.2026): Python kann im Spiel (-game) keine Actors/Widgets erzeugen. Deshalb ein eigenes kleines Level
# /Game/Prolog/L_PrologPool mit vorbereiteten, versteckten Actors, das prolog.py zur Laufzeit per LevelStreamingDynamic.load_level_instance
# nachlädt (die Kröpcke-Karte bleibt unverändert):
#   PrologSM   100 StaticMeshActors (beweglich, Würfel)   PrologLicht  10 PointLights      PrologFigur  24 SkeletalMeshActors
#   PrologCap    1 SceneCapture2D                          PrologWirt    1 BP_PrologWirt (BeginPlay: WBP_Prolog erzeugen + in den Viewport)
# Bau im Mini-Projekt unreal/Prolog_Bau (bau.ps1 pool), dann Content/Prolog nach KroepckeUE kopieren.
import unreal, sys
eal = unreal.EditorAssetLibrary; at = unreal.AssetToolsHelpers.get_asset_tools()
EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
LES = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
D = "/Game/Prolog"
ANZ = dict(sm=100, licht=10, figur=24)      # 14.12.: 24 Figuren (jede NPC-Figur trägt eine AR-Brille = zweite Figur mit Leader-Pose)

# ---------------- BP_PrologWirt ----------------
exec(open(r"C:\Users\luca\Documents\Sensing Space\Claude Code\output\hannover\unreal\KroepckeUE\Scripts\figuren\ue_bp_tools.py", encoding="utf-8").read())
BEL = unreal.BlueprintEditorLibrary
bp_p = D + "/BP_PrologWirt"
if eal.does_asset_exist(bp_p): eal.delete_asset(bp_p)
bp = eal.load_asset(bp_p) if eal.does_asset_exist(bp_p) else None      # 14.12.: Löschen scheitert, wenn das Level es geladen hat -> vorhandenes behalten
if bp is not None: print("BP_PrologWirt bleibt (vorhanden)")
else:
    bp = BlueprintTools.create(D, "BP_PrologWirt", unreal.Actor)
    g = BEL.find_event_graph(bp)
    ed = unreal.BlueprintGraphEditor.get_graph_editor(g)
    IN = unreal.EdGraphPinDirection.EGPD_INPUT; OUT = unreal.EdGraphPinDirection.EGPD_OUTPUT


    def knoten(kandidaten, x):
        for tid in kandidaten:
            try:
                n = ed.create_node_from_name(tid, unreal.Vector2D(x, 0), [])
                if n: return n
            except Exception as e:
                print("  Knoten", tid, e)
        # Suche über die letzte ID-Komponente
        for tid in kandidaten:
            last = tid.split("|")[-1]
            for c in BlueprintTools.find_node_types(g, last):
                if c.split("|")[-1] == last:
                    try:
                        n = ed.create_node_from_name(c, unreal.Vector2D(x, 0), [])
                        if n: print("  gefunden", c); return n
                    except Exception: pass
        raise RuntimeError("Knoten nicht gefunden: %s" % kandidaten)


    def pin(nd, name, r):
        for p_ in nd.list_all_pins():
            if str(p_.get_pin_name()).lower() == name.lower() and p_.get_pin_direction() == r: return p_
        raise RuntimeError("Pin %s fehlt: %s" % (name, [str(q.get_pin_name()) for q in nd.list_all_pins()]))


    bpl = knoten(["Eventhinzufügen|EventBeginPlay", "Add Event|EventBeginPlay"], 0)
    cw = knoten(["Benutzeroberfläche|Widgeterstellen", "User Interface|CreateWidget"], 300)
    av = knoten(["Benutzeroberfläche|Viewport|AddtoViewport", "User Interface|Viewport|AddtoViewport"], 650)
    print("Klasse", pin(cw, "Class", IN).set_pin_value(D + "/UI/WBP_Prolog.WBP_Prolog_C"))
    print(pin(bpl, "then", OUT).try_create_connection(pin(cw, "execute", IN)))
    print(pin(cw, "then", OUT).try_create_connection(pin(av, "execute", IN)))
    print(pin(cw, "ReturnValue", OUT).try_create_connection(pin(av, "self", IN)))
    try: print("ZOrder", pin(av, "ZOrder", IN).set_pin_value("50"))
    except Exception as e: print("ZOrder", e)
    BEL.compile_blueprint(bp); eal.save_loaded_asset(bp)
    print("BP_PrologWirt fertig")

# ---------------- Level ----------------
lp = D + "/L_PrologPool"
if eal.does_asset_exist(lp): eal.delete_asset(lp)
if eal.does_asset_exist(lp):                                   # 14.12.: Löschen gescheitert -> vorhandenes Level leeren und neu füllen
    LES.load_level(lp)
    for a_ in EAS.get_all_level_actors(): EAS.destroy_actor(a_)
    print("Level geleert", lp)
else:
    LES.new_level(lp)
wuerfel = unreal.load_asset("/Engine/BasicShapes/Cube")
WEG = unreal.Vector(0, 0, -50000)


def vorbereiten(a, tag, i):
    a.tags = [tag, "%s_%03d" % (tag, i)]
    a.set_actor_label("%s_%03d" % (tag, i))
    a.set_actor_hidden_in_game(True)
    a.set_actor_enable_collision(False)
    rc = a.root_component
    if rc: rc.set_mobility(unreal.ComponentMobility.MOVABLE)


for i in range(ANZ["sm"]):
    a = EAS.spawn_actor_from_class(unreal.StaticMeshActor, WEG)
    c = a.static_mesh_component; c.set_mobility(unreal.ComponentMobility.MOVABLE); c.set_static_mesh(wuerfel)
    vorbereiten(a, "PrologSM", i)
for i in range(ANZ["licht"]):
    a = EAS.spawn_actor_from_class(unreal.PointLight, WEG)
    lc = a.light_component; lc.set_mobility(unreal.ComponentMobility.MOVABLE); lc.set_cast_shadows(False); lc.set_intensity(0.0)
    vorbereiten(a, "PrologLicht", i)
for i in range(ANZ["figur"]):
    a = EAS.spawn_actor_from_class(unreal.SkeletalMeshActor, WEG)
    vorbereiten(a, "PrologFigur", i)
a = EAS.spawn_actor_from_class(unreal.SceneCapture2D, WEG)
c = a.capture_component2d; c.set_editor_property("capture_every_frame", False); c.set_editor_property("capture_on_movement", False)
vorbereiten(a, "PrologCap", 0)
a = EAS.spawn_actor_from_class(BEL.generated_class(bp), WEG)
a.tags = ["PrologWirt"]; a.set_actor_label("PrologWirt")
print("Level gespeichert", LES.save_current_level())
print("Pool fertig", ANZ)
