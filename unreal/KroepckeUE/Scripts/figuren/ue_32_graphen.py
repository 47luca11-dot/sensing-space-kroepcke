# Graphen direkt aus Knoten bauen (deutscher Editor): AnimBP-Tempo + Character-Steuerung/Figurwechsel
import unreal, traceback, math
S = r"C:\Users\luca\Documents\Sensing Space\Claude Code\unreal\KroepckeUE\Scripts\figuren"
eal = unreal.EditorAssetLibrary; at = unreal.AssetToolsHelpers.get_asset_tools(); BEL = unreal.BlueprintEditorLibrary
exec(open(S + r"\ue_bp_tools.py", encoding="utf-8").read())
NAMEN = ["Carlos", "Luca1", "Luca2", "Mo", "Andis"]
IN = unreal.EdGraphPinDirection.EGPD_INPUT
OUT = unreal.EdGraphPinDirection.EGPD_OUTPUT
FEHLER = []


class Bau:
    def __init__(self, graph):
        self.g = graph
        self.ed = unreal.BlueprintGraphEditor.get_graph_editor(graph)
        self.x = 0

    def id(self, last, enthaelt=None):
        r = [x for x in BlueprintTools.find_node_types(self.g, last)]
        t = [x for x in r if x.split("|")[-1].lower() == last.lower() and (enthaelt is None or enthaelt in x)]
        if not t:
            raise RuntimeError("Knoten nicht gefunden: %s (Kandidaten %s)" % (last, r[:8]))
        return t[0]

    def n(self, last, enthaelt=None):
        tid = self.id(last, enthaelt)
        self.x += 260
        node = self.ed.create_node_from_name(tid, unreal.Vector2D(self.x, (self.x // 260 % 3) * 160), [])
        if node is None:
            raise RuntimeError("nicht erzeugt: " + tid)
        return node

    def get(self, var):
        return self.ed.add_get_member_variable_node(var)

    def set(self, var):
        return self.ed.add_set_member_variable_node(var)

    @staticmethod
    def pin(node, name, richtung=None):
        ps = list(node.list_all_pins())
        for p in ps:
            if str(p.get_pin_name()).lower() == name.lower() and (richtung is None or p.get_pin_direction() == richtung):
                return p
        raise RuntimeError("Pin %s fehlt an %s; vorhanden %s" % (name, node.get_name(), [str(p.get_pin_name()) for p in ps]))

    def c(self, a, an, b, bn):
        pa = self.pin(a, an, OUT); pb = self.pin(b, bn, IN)
        if not pa.try_create_connection(pb):
            FEHLER.append("Verbindung %s.%s -> %s.%s" % (a.get_name(), an, b.get_name(), bn))

    def v(self, node, name, wert):
        if not self.pin(node, name, IN).set_pin_value(str(wert)):
            FEHLER.append("Wert %s.%s = %s" % (node.get_name(), name, wert))

    def ret(self, node):
        """erster Daten-Ausgang"""
        for p in node.list_all_pins():
            if p.get_pin_direction() == OUT and str(p.get_pin_name()) not in ("then", "execute"):
                return str(p.get_pin_name())


def leeren(graph, behalten=("AnimGraphNode_Root",)):
    for nd in BlueprintTools.find_nodes(graph):
        if nd.get_class().get_name() not in behalten:
            BlueprintTools.delete_node(nd)


# ---------- AnimBPs ----------
for name in NAMEN:
    try:
        d = "/Game/Figuren/" + name
        skel = eal.load_asset(d + "/SK_" + name).get_editor_property("skeleton")
        eal.load_asset(d + "/BS_%s_Fortbewegung" % name)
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
        ag, eg = gs["AnimGraph"], BEL.find_event_graph(abp)
        leeren(ag); leeren(eg, ())
        A = Bau(ag)
        kand = [x for x in BlueprintTools.find_node_types(ag, "BS_%s_Fortbewegung" % name)]
        tid = next(x for x in kand if "Spieler" in x or "Player" in x)
        bsn = A.ed.create_node_from_name(tid, unreal.Vector2D(-500, 0), [])
        root = next(nd for nd in BlueprintTools.find_nodes(ag) if nd.get_class().get_name() == "AnimGraphNode_Root")
        outp = next(pp for pp in bsn.list_all_pins() if pp.get_pin_direction() == OUT)
        inp = next(pp for pp in root.list_all_pins() if pp.get_pin_direction() == IN)
        ok1 = outp.try_create_connection(inp)
        gt = A.get("Tempo")
        A.c(gt, A.ret(gt), bsn, "X")
        E = Bau(eg)
        ev = E.n("EventBlueprintUpdateAnimation")
        own = E.n("TryGetPawnOwner")
        isv = E.n("IsValid", "Hilfsmittel|IsValid")
        br = E.n("Verzweigung")
        vel = E.n("GetVelocity", "Transformation")
        ln = E.n("VectorLengthXY")
        st = E.set("Tempo")
        E.c(ev, "then", br, "execute")
        E.c(own, "ReturnValue", isv, "Object")
        E.c(isv, "ReturnValue", br, "Condition")
        E.c(br, "then", st, "execute")
        E.c(own, "ReturnValue", vel, "self")
        E.c(vel, "ReturnValue", ln, "A")
        E.c(ln, "ReturnValue", st, "Tempo")
        BEL.compile_blueprint(abp)
        eal.save_loaded_asset(abp)
        print(name, "ABP fertig, Pose verbunden", ok1)
    except Exception:
        print(name, "ABP FEHLER", traceback.format_exc()[-700:])

# ---------- Character ----------
try:
    p = "/Game/Figuren/_Basis/BP_FigurSpieler"
    bp = eal.load_asset(p) if eal.does_asset_exist(p) else BlueprintTools.create("/Game/Figuren/_Basis", "BP_FigurSpieler", unreal.Character)
    eg = BEL.find_event_graph(bp)
    leeren(eg, ())
    sds = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem)
    SDL = unreal.SubobjectDataBlueprintFunctionLibrary
    handles = sds.k2_gather_subobject_data_for_blueprint(bp)
    vorhanden = {}
    root = None
    for h in handles:
        o = SDL.get_object(SDL.get_data(h))
        if o is not None:
            vorhanden[o.get_name().replace("_GEN_VARIABLE", "")] = (h, o)
            if isinstance(o, unreal.CapsuleComponent):
                root = h

    def neu(parent, cls, nm):
        if nm in vorhanden:
            return vorhanden[nm]
        h, fail = sds.add_new_subobject(unreal.AddNewSubobjectParams(parent_handle=parent, new_class=cls, blueprint_context=bp))
        sds.rename_subobject_member_variable(bp, h, nm)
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
    B = Bau(eg)
    tick = B.n("EventTick")
    pc = B.n("GetPlayerController", "Spiel")
    cm = B.get("CharacterMovement")
    mesh = B.get("Mesh")
    # Maus
    md = B.n("GetInputMouseDelta")
    B.c(pc, "ReturnValue", md, "self")
    yaw = B.n("AddControllerYawInput")
    pit = B.n("AddControllerPitchInput")
    mul = None
    for kand in ("Multiply_DoubleDouble", "Multiply(Float)", "Multiply"):
        try:
            mul = B.n(kand)
            break
        except Exception:
            pass
    B.c(tick, "then", yaw, "execute")
    B.c(md, "DeltaX", yaw, "Val")
    B.c(yaw, "then", pit, "execute")
    if mul is not None:
        B.c(md, "DeltaY", mul, "A")
        B.v(mul, "B", -1.0)
        B.c(mul, "ReturnValue", pit, "Val")
    else:
        B.c(md, "DeltaY", pit, "Val")
        pass
    # Richtung aus der Kamera (nur Gierwinkel)
    cr = B.n("GetControlRotation")
    try:
        B.pin(cr, "self", IN)
        B.c(pc, "ReturnValue", cr, "self")
    except Exception:
        pass
    brk = B.n("BreakRotator", "Mathematik")
    mk = B.n("MakeRotator", "Mathematik")
    fv = B.n("GetForwardVector", "Mathematik")
    rv = B.n("GetRightVector", "Mathematik")
    B.c(cr, "ReturnValue", brk, "InRot")
    B.c(brk, "Yaw", mk, "Yaw")
    B.c(mk, "ReturnValue", fv, "InRot")
    B.c(mk, "ReturnValue", rv, "InRot")
    letzt = pit
    for taste, vec, wert in (("W", fv, 1.0), ("S", fv, -1.0), ("D", rv, 1.0), ("A", rv, -1.0)):
        down = B.n("IsInputKeyDown")
        B.c(pc, "ReturnValue", down, "self"); B.v(down, "Key", taste)
        sel = B.n("SelectFloat")
        B.v(sel, "A", wert); B.v(sel, "B", 0.0)
        B.c(down, "ReturnValue", sel, "bPickA")
        mv = B.n("AddMovementInput")
        B.c(vec, "ReturnValue", mv, "WorldDirection")
        B.c(sel, "ReturnValue", mv, "ScaleValue")
        B.c(letzt, "then", mv, "execute")
        letzt = mv
    # Laufen mit Shift
    sh = B.n("IsInputKeyDown")
    B.c(pc, "ReturnValue", sh, "self"); B.v(sh, "Key", "LeftShift")
    sel = B.n("SelectFloat")
    B.v(sel, "A", 450.0); B.v(sel, "B", 150.0)
    B.c(sh, "ReturnValue", sel, "bPickA")
    mws = B.n("MaxWalkSpeedfestlegen")
    B.c(cm, B.ret(cm), mws, "self")
    B.c(sel, "ReturnValue", mws, "MaxWalkSpeed")
    B.c(letzt, "then", mws, "execute")
    letzt = mws

    def wenn_taste(taste, aktionen):
        """Branch(WasInputKeyJustPressed(taste)) -> aktionen -> weiter; sonst weiter. Gibt (eingang-knoten, ausgangs-knoten-liste) zurück"""
        global letzt
        jp = B.n("WasInputKeyJustPressed")
        B.c(pc, "ReturnValue", jp, "self"); B.v(jp, "Key", taste)
        br = B.n("Verzweigung")
        B.c(jp, "ReturnValue", br, "Condition")
        B.c(letzt, "then", br, "execute")
        vor = (br, "then")
        for a in aktionen:
            B.c(vor[0], vor[1], a, "execute")
            vor = (a, "then")
        return [(br, "else"), vor]

    offen = wenn_taste("SpaceBar", [B.n("Jump", "Charakter")])
    for i, (taste, nm) in enumerate(zip(["One", "Two", "Three", "Four", "Five"], NAMEN)):
        sm = B.n("SetSkeletalMeshAsset")
        B.c(mesh, B.ret(mesh), sm, "self"); B.v(sm, "NewMesh", "/Game/Figuren/%s/SK_%s.SK_%s" % (nm, nm, nm))
        sa = B.n("SetAnimInstanceClass")
        B.c(mesh, B.ret(mesh), sa, "self"); B.v(sa, "NewClass", "/Game/Figuren/%s/ABP_%s.ABP_%s_C" % (nm, nm, nm))
        # offene Ausgänge der vorigen Abfrage an diese anschließen
        jp = B.n("WasInputKeyJustPressed")
        B.c(pc, "ReturnValue", jp, "self"); B.v(jp, "Key", taste)
        br = B.n("Verzweigung")
        B.c(jp, "ReturnValue", br, "Condition")
        for knoten, pinname in offen:
            B.c(knoten, pinname, br, "execute")
        B.c(br, "then", sm, "execute"); B.c(sm, "then", sa, "execute")
        offen = [(br, "else"), (sa, "then")]
    BEL.compile_blueprint(bp)
    # Klassen-Voreinstellungen
    cdo = unreal.get_default_object(BEL.generated_class(bp))
    cdo.set_editor_property("use_controller_rotation_yaw", False)
    cmv = cdo.get_editor_property("character_movement")
    for k, val in (("orient_rotation_to_movement", True), ("rotation_rate", unreal.Rotator(roll=0, pitch=0, yaw=540)), ("max_walk_speed", 150.0),
                   ("max_acceleration", 1200.0), ("braking_deceleration_walking", 1400.0), ("ground_friction", 8.0),
                   ("jump_z_velocity", 450.0), ("air_control", 0.35)):
        try:
            cmv.set_editor_property(k, val)
        except Exception as e:
            FEHLER.append("CM %s %s" % (k, e))
    cap = cdo.get_editor_property("capsule_component")
    cap.set_editor_property("capsule_half_height", 90.0)
    cap.set_editor_property("capsule_radius", 28.0)
    mc = cdo.get_editor_property("mesh")
    mc.set_editor_property("skeletal_mesh_asset", eal.load_asset("/Game/Figuren/Carlos/SK_Carlos"))
    mc.set_editor_property("animation_mode", unreal.AnimationMode.ANIMATION_BLUEPRINT)
    mc.set_editor_property("anim_class", BEL.generated_class(eal.load_asset("/Game/Figuren/Carlos/ABP_Carlos")))
    mc.set_editor_property("relative_location", unreal.Vector(0, 0, -90))
    mc.set_editor_property("relative_rotation", unreal.Rotator(roll=0, pitch=0, yaw=-90))
    BEL.compile_blueprint(bp)
    eal.save_loaded_asset(bp)
    print("BP_FigurSpieler gespeichert, Status", bp.get_editor_property("status"))
except Exception:
    print("CHAR FEHLER", traceback.format_exc()[-1200:])
print("FEHLERLISTE", FEHLER)
