# Missions-Assets (10.12.2026) für spiel/mission.py. Python kann im Spiel (-game) keine Widgets/Actors erzeugen, deshalb wie beim
# Prolog ein kleines Nachlade-Level mit einem Wirt, der das Widget in den Viewport hängt. Nichts Bestehendes wird verändert.
#   /Game/Mission/Material/M_UI_Leuchtpunkt   leuchtender, pulsierender Zielpunkt (UI)
#   /Game/Mission/Material/M_UI_Zielpfeil     Pfeil am Bildschirmrand, wenn das Ziel nicht im Bild ist (UI)
#   /Game/Mission/Material/M_UI_Verlauf       weicher dunkler Grund hinter der Missionsanzeige (UI)
#   /Game/Mission/Material/M_Mission_Saeule   Lichtsäule über dem Ziel (unlit, additiv, ohne Nebel)
#   /Game/Mission/UI/WBP_Mission              Anzeige oben links, Banner, Zielpunkt, Übersicht (Taste P)
#   /Game/Mission/BP_MissionWirt              BeginPlay: WBP_Mission erzeugen + in den Viewport (ZOrder 45, unter WBP_Prolog 50)
#   /Game/Mission/L_MissionPool               Wirt + Lichtsäule (Zylinder) + Punktlicht, alles versteckt
# Bau im Mini-Projekt Prolog_Bau (Saved/prolog_skript.txt = Pfad dieser Datei, dann bau.ps1), danach Content/Mission nach
# KroepckeUE/Content/Mission kopieren. Geht auch im Kröpcke-Editor (python Scripts/ue_run_pid.py <pid> <diese Datei>).
import unreal
eal = unreal.EditorAssetLibrary; MEL = unreal.MaterialEditingLibrary; at = unreal.AssetToolsHelpers.get_asset_tools()
D = "/Game/Mission"
for d in (D, D + "/Material", D + "/UI"):
    if not eal.does_directory_exist(d): eal.make_directory(d)
BERNSTEIN = (1.0, 0.62, 0.22)


# ---------------- Materialien ----------------
def material(name, code, eingaenge, ui=True, ausgabe4=True):
    """eingaenge: Liste (Name, Knoten-Erzeuger). Custom-HLSL liefert float4 (rgb + Deckkraft) oder float3 (Leuchten)"""
    p = D + "/Material/" + name
    if eal.does_asset_exist(p):
        m = eal.load_asset(p); MEL.delete_all_material_expressions(m)
    else:
        m = at.create_asset(name, D + "/Material", unreal.Material, unreal.MaterialFactoryNew())
    if ui:
        m.set_editor_property("material_domain", unreal.MaterialDomain.MD_UI)
        m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_TRANSLUCENT)
    cu = MEL.create_material_expression(m, unreal.MaterialExpressionCustom, -400, 0)
    cu.set_editor_property("output_type", unreal.CustomMaterialOutputType.CMOT_FLOAT4 if ausgabe4 else unreal.CustomMaterialOutputType.CMOT_FLOAT3)
    cu.set_editor_property("code", code)
    ins = []
    for n, _ in eingaenge:
        ci = unreal.CustomInput(); ci.set_editor_property("input_name", n); ins.append(ci)
    cu.set_editor_property("inputs", ins)
    for i, (n, mach) in enumerate(eingaenge):
        MEL.connect_material_expressions(mach(m, -900, i * 120), "", cu, n)
    if ausgabe4:
        rgb = MEL.create_material_expression(m, unreal.MaterialExpressionComponentMask, -150, -60)
        for k, v in (("r", True), ("g", True), ("b", True), ("a", False)): rgb.set_editor_property(k, v)
        al = MEL.create_material_expression(m, unreal.MaterialExpressionComponentMask, -150, 80)
        for k, v in (("r", False), ("g", False), ("b", False), ("a", True)): al.set_editor_property(k, v)
        MEL.connect_material_expressions(cu, "", rgb, ""); MEL.connect_material_expressions(cu, "", al, "")
        MEL.connect_material_property(rgb, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
        MEL.connect_material_property(al, "", unreal.MaterialProperty.MP_OPACITY)
    else:
        MEL.connect_material_property(cu, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    return m


def uv(m, x, y): return MEL.create_material_expression(m, unreal.MaterialExpressionTextureCoordinate, x, y)
def zeit(m, x, y): return MEL.create_material_expression(m, unreal.MaterialExpressionTime, x, y)


def skalar(name, wert):
    def mach(m, x, y):
        e = MEL.create_material_expression(m, unreal.MaterialExpressionScalarParameter, x, y)
        e.set_editor_property("parameter_name", name); e.set_editor_property("default_value", wert); return e
    return mach


def farbe(name, rgb):
    def mach(m, x, y):
        e = MEL.create_material_expression(m, unreal.MaterialExpressionVectorParameter, x, y)
        e.set_editor_property("parameter_name", name); e.set_editor_property("default_value", unreal.LinearColor(*rgb, 1)); return e
    return mach


def knoten(cls):
    return lambda m, x, y: MEL.create_material_expression(m, cls, x, y)


def fertig(m):
    MEL.recompile_material(m); eal.save_loaded_asset(m); print("Material", m.get_name())


m_punkt = material("M_UI_Leuchtpunkt", r"""
float2 d = UV - 0.5;
float r = length(d) * 2.0;                                       // 0 Mitte, 1 Rand
float puls = 0.5 + 0.5 * sin(T * 3.4);
float kern = 1.0 - smoothstep(0.12, 0.19, r);
float hof = exp(-r * r * 7.5) * (0.55 + 0.45 * puls);
float ph = frac(T * 0.55);                                       // Ring läuft nach außen und verblasst
float ring = (1.0 - smoothstep(0.0, 0.05, abs(r - (0.22 + 0.72 * ph)))) * (1.0 - ph) * 0.85;
float rand = 1.0 - smoothstep(0.9, 1.0, r);
float a = saturate(kern + hof * 0.9 + ring) * rand * Deckkraft;
float3 c = lerp(Farbe.rgb * (0.65 + 0.7 * hof + ring), Kern.rgb, kern);
return float4(c, a);
""", [("UV", uv), ("T", zeit), ("Farbe", farbe("Farbe", BERNSTEIN)), ("Kern", farbe("Kern", (1.0, 0.95, 0.85))),
      ("Deckkraft", skalar("Deckkraft", 1.0))])
fertig(m_punkt)

m_pfeil = material("M_UI_Zielpfeil", r"""
float2 p = UV - 0.5;                                             // Spitze zeigt nach oben (-V); Drehung macht das Widget
float tri = max((abs(p.x) - (p.y + 0.36) * 0.52) * 0.89, p.y - 0.22);
float kerb = max((abs(p.x) - (p.y - 0.04) * 0.52) * 0.89, p.y - 0.8);
float ch = max(tri, -kerb);
float a = 1.0 - smoothstep(-0.006, 0.012, ch);
float glow = exp(-max(ch, 0.0) * 26.0) * 0.6 * (0.75 + 0.25 * sin(T * 4.4));
float al = saturate(a + glow) * Deckkraft;
return float4(lerp(Farbe.rgb * 1.1, Kern.rgb, a * 0.45), al);
""", [("UV", uv), ("T", zeit), ("Farbe", farbe("Farbe", BERNSTEIN)), ("Kern", farbe("Kern", (1.0, 0.95, 0.85))),
      ("Deckkraft", skalar("Deckkraft", 1.0))])
fertig(m_pfeil)

m_verlauf = material("M_UI_Verlauf", r"""
float a = pow(saturate(1.0 - UV.x), 1.3) * smoothstep(0.0, 0.08, UV.y) * smoothstep(0.0, 0.08, 1.0 - UV.y);
return float4(Farbe.rgb, a * A);
""", [("UV", uv), ("Farbe", farbe("Farbe", (0.0, 0.004, 0.008))), ("A", skalar("A", 0.6))])
fertig(m_verlauf)

m_saeule = material("M_Mission_Saeule", r"""
float h = saturate((W.z - Basis) / max(Hoehe, 1.0));            // 0 unten, 1 oben (Basis/Hoehe setzt mission.py; ObjectBounds war unklar)
float2 d = W.xy - O.xy;
float2 c = normalize(C.xy + float2(0.0001, 0.0));
float quer = abs(d.x * c.y - d.y * c.x) / max(Radius, 1.0);     // Abstand von der Achse quer zur Blickrichtung
float q = pow(saturate(1.0 - quer * quer), 2.5);
float hoch = pow(1.0 - h, 1.8) * smoothstep(0.0, 0.015, h);
float puls = 0.7 + 0.3 * sin(T * 2.6 - h * 22.0);
return Farbe.rgb * Hell * q * hoch * puls;
""", [("W", knoten(unreal.MaterialExpressionWorldPosition)), ("O", knoten(unreal.MaterialExpressionObjectPositionWS)),
      ("Basis", skalar("Basis", 0.0)), ("Hoehe", skalar("Hoehe", 6000.0)), ("Radius", skalar("Radius", 27.5)),
      ("C", knoten(unreal.MaterialExpressionCameraVectorWS)),
      ("T", zeit), ("Farbe", farbe("Farbe", BERNSTEIN)), ("Hell", skalar("Hell", 60.0))], ui=False, ausgabe4=False)
m_saeule.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
m_saeule.set_editor_property("blend_mode", unreal.BlendMode.BLEND_ADDITIVE)
m_saeule.set_editor_property("two_sided", True)
for k, v in (("use_translucency_vertex_fog", False), ("apply_fogging", False), ("compute_fog_per_pixel", False)):
    try: m_saeule.set_editor_property(k, v)
    except Exception as e: print("  Säule", k, "gibt es nicht")
fertig(m_saeule)

# ---------------- Widget ----------------
T = unreal.get_default_object(unreal.UMGToolSet)
wp = D + "/UI/WBP_Mission"
if eal.does_asset_exist(wp): eal.delete_asset(wp)
wbp = T.call_method("CreateWidgetBlueprint", (D + "/UI", "WBP_Mission", unreal.UserWidget))
root = T.call_method("AddWidget", (wbp, unreal.CanvasPanel, "Wurzel", None, -1)).widget


def anker(slot, ax, ay, px, py, w, h, ali=(0.0, 0.0)):
    a = unreal.Anchors()
    if w == 0 and h == 0:      # ganzer Bildschirm
        a.minimum = unreal.Vector2D(0, 0); a.maximum = unreal.Vector2D(1, 1); slot.set_anchors(a); slot.set_offsets(unreal.Margin()); return
    a.minimum = unreal.Vector2D(ax, ay); a.maximum = unreal.Vector2D(ax, ay)
    slot.set_anchors(a); slot.set_alignment(unreal.Vector2D(*ali)); slot.set_position(unreal.Vector2D(px, py)); slot.set_size(unreal.Vector2D(w, h))


def text(name, ax, ay, px, py, w, h, groesse=14, farbe=(0.93, 0.95, 0.97, 1.0), ali=(0.0, 0.0), just=unreal.TextJustify.LEFT,
         abstand=0, fett=False, wrap=False):
    info = T.call_method("AddWidget", (wbp, unreal.TextBlock, name, root, -1))
    tb = info.widget; T.call_method("ToggleWidgetAsVariable", (wbp, tb, True))
    tb.set_editor_property("text", unreal.Text(""))
    f = tb.get_editor_property("font"); f.set_editor_property("size", groesse)
    try: f.set_editor_property("letter_spacing", abstand)
    except Exception: pass
    if fett:
        try: f.set_editor_property("typeface_font_name", "Bold")
        except Exception: pass
    tb.set_editor_property("font", f)
    sc = unreal.SlateColor(); sc.set_editor_property("specified_color", unreal.LinearColor(*farbe)); tb.set_editor_property("color_and_opacity", sc)
    tb.set_editor_property("justification", just)
    tb.set_editor_property("shadow_color_and_opacity", unreal.LinearColor(0, 0, 0, 0.85)); tb.set_editor_property("shadow_offset", unreal.Vector2D(1.2, 1.2))
    try: tb.set_editor_property("auto_wrap_text", wrap)
    except Exception: pass
    tb.set_editor_property("visibility", unreal.SlateVisibility.HIT_TEST_INVISIBLE)
    tb.set_render_opacity(0.0)
    anker(info.slot, ax, ay, px, py, w, h, ali)
    return tb


def bild(name, ax, ay, px, py, w, h, ali=(0.0, 0.0), farbe=(1, 1, 1, 1), mat=None):
    info = T.call_method("AddWidget", (wbp, unreal.Image, name, root, -1))
    im = info.widget; T.call_method("ToggleWidgetAsVariable", (wbp, im, True))
    if mat is not None: im.set_brush_from_material(mat)
    im.set_editor_property("color_and_opacity", unreal.LinearColor(*farbe))
    im.set_editor_property("visibility", unreal.SlateVisibility.HIT_TEST_INVISIBLE)
    im.set_render_opacity(0.0)
    anker(info.slot, ax, ay, px, py, w, h, ali)
    return im


GOLD = (1.0, 0.70, 0.36, 1.0); HELL = (0.94, 0.96, 0.98, 1.0); GRAU = (0.62, 0.68, 0.74, 1.0)
# Übersicht (Taste P) zuunterst, damit Anzeige/Zielpunkt beim Öffnen nicht darunter verschwinden (werden ohnehin ausgeblendet)
bild("P_Grund", 0, 0, 0, 0, 0, 0, farbe=(0.0, 0.006, 0.012, 0.78))
text("P_Kopf", 0.5, 0, 0, 64, 1000, 44, 26, HELL, (0.5, 0), unreal.TextJustify.CENTER, abstand=600, fett=True)
bild("P_Linie", 0.5, 0, 0, 116, 960, 1, (0.5, 0), (GOLD[0], GOLD[1], GOLD[2], 0.55))
bild("P_Wahl", 0.5, 0, -480, 140, 380, 52, (0, 0), (GOLD[0], GOLD[1], GOLD[2], 0.16))
bild("P_WahlStrich", 0.5, 0, -480, 140, 3, 52, (0, 0), GOLD)
for i in range(8):
    text("P_E%d" % i, 0.5, 0, -464, 146 + i * 58, 360, 24, 14, HELL, fett=True, abstand=120)
    text("P_U%d" % i, 0.5, 0, -464, 170 + i * 58, 360, 18, 9, GRAU, abstand=180)
text("P_DTitel", 0.5, 0, -40, 142, 520, 32, 20, HELL, fett=True, abstand=150)
text("P_DArt", 0.5, 0, -40, 176, 520, 18, 9, GOLD, abstand=300)
text("P_DText", 0.5, 0, -40, 200, 520, 70, 12, (0.80, 0.84, 0.88, 1.0), wrap=True)
for i in range(8):
    text("P_S%d" % i, 0.5, 0, -40, 282 + i * 30, 520, 26, 13, HELL)
text("P_Fuss", 0.5, 1, 0, -56, 1000, 22, 10, GRAU, (0.5, 1), unreal.TextJustify.CENTER, abstand=260)
# Anzeige oben links
bild("T_Grund", 0, 0, 18, 18, 470, 84, mat=m_verlauf)
bild("T_Linie", 0, 0, 22, 26, 3, 66, farbe=GOLD)
text("T_Titel", 0, 0, 36, 26, 440, 18, 10, GOLD, abstand=260, fett=True)
text("T_Ziel", 0, 0, 36, 45, 440, 26, 15, HELL, abstand=40)
text("T_Info", 0, 0, 36, 72, 440, 18, 10, GRAU, abstand=160)
# Banner (neue Mission / abgeschlossen)
text("B_Klein", 0.5, 0.2, 0, 0, 1000, 20, 11, GOLD, (0.5, 0.5), unreal.TextJustify.CENTER, abstand=600, fett=True)
text("B_Titel", 0.5, 0.2, 0, 34, 1200, 44, 28, HELL, (0.5, 0.5), unreal.TextJustify.CENTER, abstand=260, fett=True)
# Zielpunkt (Lage setzt mission.py jedes Bild)
bild("Z_Punkt", 0, 0, 0, 0, 110, 110, (0.5, 0.5), mat=m_punkt)
bild("Z_Pfeil", 0, 0, 0, 0, 68, 68, (0.5, 0.5), mat=m_pfeil)
text("Z_Name", 0, 0, 0, 0, 300, 16, 9, GOLD, (0.5, 1.0), unreal.TextJustify.CENTER, abstand=300, fett=True)
text("Z_Dist", 0, 0, 0, 0, 300, 22, 14, HELL, (0.5, 0.0), unreal.TextJustify.CENTER, abstand=80, fett=True)
print("Kompilieren", T.call_method("CompileWidgetBlueprint", (wbp,)))
eal.save_loaded_asset(wbp)
print("WBP_Mission fertig")

# ---------------- BP_MissionWirt ----------------
exec(open(r"C:\Users\luca\Documents\Sensing Space\Claude Code\output\hannover\unreal\KroepckeUE\Scripts\figuren\ue_bp_tools.py", encoding="utf-8").read())
BEL = unreal.BlueprintEditorLibrary
bp_p = D + "/BP_MissionWirt"
if eal.does_asset_exist(bp_p): eal.delete_asset(bp_p)
bp = BlueprintTools.create(D, "BP_MissionWirt", unreal.Actor)
g = BEL.find_event_graph(bp)
ed = unreal.BlueprintGraphEditor.get_graph_editor(g)
IN = unreal.EdGraphPinDirection.EGPD_INPUT; OUT = unreal.EdGraphPinDirection.EGPD_OUTPUT


def bp_knoten(kandidaten, x):
    for tid in kandidaten:
        try:
            n = ed.create_node_from_name(tid, unreal.Vector2D(x, 0), [])
            if n: return n
        except Exception as e:
            print("  Knoten", tid, e)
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


bpl = bp_knoten(["Eventhinzufügen|EventBeginPlay", "Add Event|EventBeginPlay"], 0)
cw = bp_knoten(["Benutzeroberfläche|Widgeterstellen", "User Interface|CreateWidget"], 300)
av = bp_knoten(["Benutzeroberfläche|Viewport|AddtoViewport", "User Interface|Viewport|AddtoViewport"], 650)
print("Klasse", pin(cw, "Class", IN).set_pin_value(D + "/UI/WBP_Mission.WBP_Mission_C"))
print(pin(bpl, "then", OUT).try_create_connection(pin(cw, "execute", IN)))
print(pin(cw, "then", OUT).try_create_connection(pin(av, "execute", IN)))
print(pin(cw, "ReturnValue", OUT).try_create_connection(pin(av, "self", IN)))
try: print("ZOrder", pin(av, "ZOrder", IN).set_pin_value("45"))
except Exception as e: print("ZOrder", e)
BEL.compile_blueprint(bp); eal.save_loaded_asset(bp)
print("BP_MissionWirt fertig")

# ---------------- Level ----------------
EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
LES = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
lp = D + "/L_MissionPool"
if eal.does_asset_exist(lp): eal.delete_asset(lp)
LES.new_level(lp)
WEG = unreal.Vector(0, 0, -50000)


def vorbereiten(a, tag):
    a.tags = [tag]; a.set_actor_label(tag)
    a.set_actor_hidden_in_game(True); a.set_actor_enable_collision(False)
    rc = a.root_component
    if rc: rc.set_mobility(unreal.ComponentMobility.MOVABLE)


a = EAS.spawn_actor_from_class(unreal.StaticMeshActor, WEG)
c = a.static_mesh_component; c.set_mobility(unreal.ComponentMobility.MOVABLE)
c.set_static_mesh(unreal.load_asset("/Engine/BasicShapes/Cylinder")); c.set_material(0, m_saeule)
c.set_cast_shadow(False); c.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
vorbereiten(a, "MissionSaeule")
a = EAS.spawn_actor_from_class(unreal.PointLight, WEG)
lc = a.light_component; lc.set_mobility(unreal.ComponentMobility.MOVABLE); lc.set_cast_shadows(False); lc.set_intensity(0.0)
lc.set_light_color(unreal.LinearColor(*BERNSTEIN, 1))
vorbereiten(a, "MissionLicht")
a = EAS.spawn_actor_from_class(BEL.generated_class(bp), WEG)
a.tags = ["MissionWirt"]; a.set_actor_label("MissionWirt")
print("Level gespeichert", LES.save_current_level())
print("Missions-Assets fertig")
