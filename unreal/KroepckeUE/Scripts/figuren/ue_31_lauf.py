AUFRAEUMEN = False
# AnimBPs (Blendspace nach Tempo) + spielbarer Character BP_Figur
import unreal, traceback, math
S = r"C:\Users\luca\Documents\Sensing Space\Claude Code\unreal\KroepckeUE\Scripts\figuren"
eal = unreal.EditorAssetLibrary; at = unreal.AssetToolsHelpers.get_asset_tools(); BEL = unreal.BlueprintEditorLibrary
exec(open(S + r"\ue_bp_tools.py", encoding="utf-8").read())
NAMEN = ["Carlos", "Luca1", "Luca2", "Mo", "Andis"]
IN = unreal.EdGraphPinDirection.EGPD_INPUT
OUT = unreal.EdGraphPinDirection.EGPD_OUTPUT


def pins(node):
    return {str(p.get_pin_name()): p for p in node.list_all_pins()}


def id_suche(graph, k, muss=None):
    r = [x for x in BlueprintTools.find_node_types(graph, k)]
    if muss:
        r = [x for x in r if muss in x]
    return r[0] if r else None


# Altlasten aus abgebrochenen Läufen entfernen (nur in frischer Editor-Sitzung, bevor etwas geladen ist)
if globals().get("AUFRAEUMEN"):
    for alt in ["/Game/Figuren/_Basis/BP_Figur"] + ["/Game/Figuren/%s/ABP_%s" % (n, n) for n in NAMEN]:
        if eal.does_asset_exist(alt):
            try:
                print("entferne", alt, eal.delete_asset(alt))
            except Exception as e:
                print("entfernen fehlgeschlagen", alt, str(e)[:100])
    if eal.does_directory_exist("/Game/Figuren/_Probe"):
        try:
            print("entferne _Probe", eal.delete_directory("/Game/Figuren/_Probe"))
        except Exception as e:
            print("_Probe", str(e)[:100])
IL = unreal.InternationalizationLibrary
SPRACHE_ALT = IL.get_current_language()
pass


def R(graph, last, enthaelt=None):
    """englische Knoten-ID per letztem Segment suchen"""
    r = [x for x in BlueprintTools.find_node_types(graph, last)]
    t = [x for x in r if x.split("|")[-1].lower() == last.lower() and (enthaelt is None or enthaelt in x)]
    if not t:
        raise RuntimeError("Knoten nicht gefunden: %s (Kandidaten %s)" % (last, r[:6]))
    return t[0]


# ---------- AnimBPs ----------
if not globals().get("NUR_CHAR"):
    for name in NAMEN:
        try:
            d = "/Game/Figuren/" + name
            skel = eal.load_asset(d + "/SK_" + name).get_editor_property("skeleton")
            p = d + "/ABP_" + name
            if eal.does_asset_exist(p):
                abp = eal.load_asset(p)
            else:
                af = unreal.AnimBlueprintFactory()
                af.set_editor_property("target_skeleton", skel)
                af.set_editor_property("parent_class", unreal.AnimInstance)
                abp = at.create_asset("ABP_" + name, d, unreal.AnimBlueprint, af)
            BEL.add_member_variable(abp, "Tempo", BEL.get_basic_type_by_name("real"))
            BEL.compile_blueprint(abp)
            gs = {g.get_name(): g for g in BEL.list_graphs(abp)}
            print(name, "Graphen", list(gs.keys()))
            ag = gs.get("AnimGraph") or next(g for k, g in gs.items() if "Anim" in k)
            ed = unreal.BlueprintGraphEditor.get_graph_editor(ag)
            for n in BlueprintTools.find_nodes(ag):
                if n.get_class().get_name() != "AnimGraphNode_Root":
                    BlueprintTools.delete_node(n)
            for n in BlueprintTools.find_nodes(BEL.find_event_graph(abp)):
                BlueprintTools.delete_node(n)
            eal.load_asset(d + "/BS_%s_Fortbewegung" % name)
            IL.set_current_language(SPRACHE_ALT, False)
            kand = [x for x in BlueprintTools.find_node_types(ag, "BS_%s_Fortbewegung" % name)]
            tid = next((x for x in kand if "Spieler" in x or "Player" in x), None)
            pass
            print(name, "BS-Knoten", tid)
            bsn = ed.create_node_from_name(tid, unreal.Vector2D(-500, 0), [])
            root = next(n for n in BlueprintTools.find_nodes(ag) if n.get_class().get_name() == "AnimGraphNode_Root")
            pb, pr = pins(bsn), pins(root)
            outp = next(v for v in pb.values() if v.get_pin_direction() == OUT)
            inp = next(v for v in pr.values() if v.get_pin_direction() == IN)
            ok1 = outp.try_create_connection(inp)
            getn = ed.add_get_member_variable_node("Tempo")
            gout = next(v for v in getn.list_all_pins() if v.get_pin_direction() == OUT)
            xpin = pb.get("X")
            ok2 = gout.try_create_connection(xpin) if xpin else False
            eg = BEL.find_event_graph(abp)
            set_id = R(eg, "Tempofestlegen")
            dsl = ("(event EventBlueprintUpdateAnimation (DeltaTimeX)\n"
                   "  (bind pawn (%s))\n"
                   "  (if (%s pawn)\n"
                   "    (%s (%s (%s :self pawn)))))") % (R(eg, "TryGetPawnOwner"), R(eg, "IsValid", "Hilfsmittel"), set_id,
                                                       R(eg, "VectorLengthXY"), R(eg, "GetVelocity", "Transformation"))
            isv = ""
            BlueprintTools.write_graph_dsl(eg, dsl)
            BEL.compile_blueprint(abp)
            eal.save_loaded_asset(abp)
            print(name, "ABP: Pose", ok1, "X", ok2, "Pins", list(pb.keys())[:8])
        except Exception:
            print(name, "ABP FEHLER", traceback.format_exc()[-900:])

# ---------- Character ----------
try:
    p = "/Game/Figuren/_Basis/BP_FigurSpieler"
    bp = eal.load_asset(p) if eal.does_asset_exist(p) else BlueprintTools.create("/Game/Figuren/_Basis", "BP_FigurSpieler", unreal.Character)
    for n in BlueprintTools.find_nodes(BEL.find_event_graph(bp)):
        BlueprintTools.delete_node(n)
    BEL.add_member_variable(bp, "FigurIndex", BEL.get_basic_type_by_name("int"))
    BEL.add_member_variable(bp, "Geladen", BEL.get_basic_type_by_name("int"))
    sds = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem)
    handles = sds.k2_gather_subobject_data_for_blueprint(bp)
    print("Subobjekte", len(handles), [n for n in dir(sds) if 'gather' in n.lower()])
    SDL = unreal.SubobjectDataBlueprintFunctionLibrary
    root = handles[0]
    for h in handles:
        o = SDL.get_object(SDL.get_data(h))
        if isinstance(o, unreal.CapsuleComponent):
            root = h

    vorhanden = {}
    for h in handles:
        o = SDL.get_object(SDL.get_data(h))
        if o is not None:
            vorhanden[o.get_name().replace("_GEN_VARIABLE", "")] = (h, o)
    print("Komponenten", list(vorhanden.keys()))

    def neu(parent, cls, name):
        if name in vorhanden:
            return vorhanden[name]
        h, fail = sds.add_new_subobject(unreal.AddNewSubobjectParams(parent_handle=parent, new_class=cls, blueprint_context=bp))
        sds.rename_subobject_member_variable(bp, h, name)
        return h, SDL.get_object(SDL.get_data(h))

    h_arm, arm = neu(root, unreal.SpringArmComponent, "Kamerahalter")
    h_cam, cam = neu(h_arm, unreal.CameraComponent, "Kamera")
    arm.set_editor_property("target_arm_length", 310.0)
    arm.set_editor_property("target_offset", unreal.Vector(0, 0, 84))
    arm.set_editor_property("socket_offset", unreal.Vector(0, 38, 0))
    arm.set_editor_property("use_pawn_control_rotation", True)
    arm.set_editor_property("enable_camera_lag", True)
    arm.set_editor_property("camera_lag_speed", 10.0)
    arm.set_editor_property("probe_size", 20.0)
    cam.set_editor_property("field_of_view", 89.0)
    BEL.compile_blueprint(bp)
    gen = BEL.generated_class(bp)
    cdo = unreal.get_default_object(gen)
    cdo.set_editor_property("use_controller_rotation_yaw", False)
    cm = cdo.get_editor_property("character_movement")
    for k, v in (("orient_rotation_to_movement", True), ("rotation_rate", unreal.Rotator(0, 540, 0)), ("max_walk_speed", 150.0),
                 ("max_acceleration", 1200.0), ("braking_deceleration_walking", 1400.0), ("ground_friction", 8.0),
                 ("jump_z_velocity", 450.0), ("air_control", 0.35)):
        try:
            cm.set_editor_property(k, v)
        except Exception as e:
            print("CM", k, e)
    cap = cdo.get_editor_property("capsule_component")
    cap.set_editor_property("capsule_half_height", 90.0)
    cap.set_editor_property("capsule_radius", 28.0)
    mesh = cdo.get_editor_property("mesh")
    skm0 = eal.load_asset("/Game/Figuren/Carlos/SK_Carlos")
    mesh.set_editor_property("skeletal_mesh_asset", skm0)
    mesh.set_editor_property("animation_mode", unreal.AnimationMode.ANIMATION_BLUEPRINT)
    mesh.set_editor_property("anim_class", BEL.generated_class(eal.load_asset("/Game/Figuren/Carlos/ABP_Carlos")))
    # Blickrichtung des importierten Meshes messen (Zehen vor Ferse)
    ea = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    tmp = ea.spawn_actor_from_object(skm0, unreal.Vector(0, 0, -100000))
    sc = tmp.get_component_by_class(unreal.SkeletalMeshComponent)
    bn = [str(sc.get_bone_name(i)) for i in range(sc.get_num_bones())]
    fw = unreal.Vector(0, 0, 0)
    for sd in ("l", "r"):
        toe = next(b for b in bn if b.lower().startswith("toe") and b.lower().endswith(sd))
        foot = next(b for b in bn if b.lower().startswith("foot") and b.lower().endswith(sd))
        fw = fw + (sc.get_socket_location(toe) - sc.get_socket_location(foot))
    ea.destroy_actor(tmp)
    yaw_mesh = round(math.degrees(math.atan2(fw.y, fw.x)) / 90.0) * 90.0
    mesh.set_editor_property("relative_location", unreal.Vector(0, 0, -90))
    mesh.set_editor_property("relative_rotation", unreal.Rotator(0, 0, -yaw_mesh))
    print("Mesh schaut nach %.1f Grad -> Drehung %.1f" % (yaw_mesh, -yaw_mesh), "Knochen", toe, foot, "Beispiele", bn[:5])
    eg = BEL.find_event_graph(bp)
    get_idx = R(eg, "FigurIndexabrufen")
    set_idx = R(eg, "FigurIndexfestlegen")
    get_gel = R(eg, "Geladenabrufen")
    set_gel = R(eg, "Geladenfestlegen")
    K = dict(pc=R(eg, "GetPlayerController", "Spiel"), down=R(eg, "IsInputKeyDown"), just=R(eg, "WasInputKeyJustPressed"),
             mouse=R(eg, "GetInputMouseDelta"), yaw=R(eg, "AddControllerYawInput"), pitch=R(eg, "AddControllerPitchInput"),
             crot=R(eg, "GetControlRotation"), mrot=R(eg, "MakeRotator", "Mathematik"), fwd=R(eg, "GetForwardVector", "Mathematik"),
             right=R(eg, "GetRightVector", "Mathematik"), move=R(eg, "AddMovementInput"), mws=R(eg, "MaxWalkSpeedfestlegen"),
             jump=R(eg, "Jump", "Charakter"), setmesh=R(eg, "SetSkeletalMeshAsset"), setabp=R(eg, "SetAnimInstanceClass"))
    def getter(nm):
        r = [x for x in BlueprintTools.find_node_types(eg, nm)]
        t = [x for x in r if x.split("|")[-1].replace(" ", "") in ("Get" + nm, nm)]
        print("Getter", nm, t[:4], "aus", r[:8])
        return t[0]
    K["gcm"] = getter("CharacterMovement")
    K["gmesh"] = getter("Mesh")
    print("IDs", get_idx, set_idx, get_gel, set_gel, K)
    faelle = ""
    for i, n in enumerate(NAMEN):
        faelle += ('\n      (:%d\n        (%s :self mesh :NewMesh "/Game/Figuren/%s/SK_%s.SK_%s")'
                   '\n        (%s :self mesh :NewClass "/Game/Figuren/%s/ABP_%s.ABP_%s_C"))') % (i, K["setmesh"], n, n, n, K["setabp"], n, n, n)
    taste = ""
    for i, k in enumerate(["One", "Two", "Three", "Four", "Five"]):
        taste += '\n  (if (%s :self pc :Key "%s")\n    (%s %d))' % (K["just"], k, set_idx, i)
    L = []
    L.append("(event EventTick (DeltaSeconds)")
    L.append("  (bind pc (%(pc)s :PlayerIndex 0))" % K)
    L.append("  (bind cm (%(gcm)s))" % K)
    L.append("  (bind mesh (%(gmesh)s))" % K)
    L.append("  (bind (dx dy) (%(mouse)s :self pc))" % K)
    L.append("  (%(yaw)s :Val (* dx 1.2))" % K)
    L.append("  (%(pitch)s :Val (* dy -1.2))" % K)
    L.append('  (bind fw (- (select (%(down)s :self pc :Key "W") 1.0 0.0) (select (%(down)s :self pc :Key "S") 1.0 0.0)))' % K)
    L.append('  (bind rt (- (select (%(down)s :self pc :Key "D") 1.0 0.0) (select (%(down)s :self pc :Key "A") 1.0 0.0)))' % K)
    L.append("  (bind rot (%(crot)s))" % K)
    L.append("  (bind yrot (%(mrot)s :Roll 0.0 :Pitch 0.0 :Yaw (.yaw rot)))" % K)
    L.append("  (%(move)s :WorldDirection (%(fwd)s yrot) :ScaleValue fw)" % K)
    L.append("  (%(move)s :WorldDirection (%(right)s yrot) :ScaleValue rt)" % K)
    L.append('  (%(mws)s :self cm :MaxWalkSpeed (select (%(down)s :self pc :Key "LeftShift") 450.0 150.0))' % K)
    L.append('  (if (%(just)s :self pc :Key "SpaceBar")\n    (%(jump)s))' % K)
    L.append('  (if (' + K["just"] + ' :self pc :Key "Tab")\n    (%s (%% (+ (%s) 1) 5)))' % (set_idx, get_idx))
    L.append(taste)
    L.append("  (bind idx (%s))" % get_idx)
    L.append("  (if (!= idx (%s))\n    (%s idx)\n    (switch int idx%s)))" % (get_gel, set_gel, faelle))
    dsl = "\n".join(L)
    open(S + r"\_bp_figur_dsl.txt", "w", encoding="utf-8").write(dsl)
    BEL.compile_blueprint(bp)
    BlueprintTools.write_graph_dsl(eg, dsl)
    BEL.compile_blueprint(bp)
    cdo = unreal.get_default_object(BEL.generated_class(bp))
    cdo.set_editor_property("geladen", 0) if False else None
    eal.save_loaded_asset(bp)
    print("BP_Figur gespeichert")
except Exception:
    print("CHAR FEHLER", traceback.format_exc()[-1500:])
IL.set_current_language(SPRACHE_ALT, False)
print("Sprache zurück:", IL.get_current_language())
