# Editor-Skript: HUD-Widget WBP_SpielHUD + Kartenmaterial M_Karte + Gedächtnis-Rendertarget + Karten-Textur anlegen.
import unreal, os
eal = unreal.EditorAssetLibrary; MEL = unreal.MaterialEditingLibrary; at = unreal.AssetToolsHelpers.get_asset_tools()
T = unreal.get_default_object(unreal.UMGToolSet)
UI = "/Game/Spiel/UI"
WEB = r"C:\Users\luca\Documents\Sensing Space\Claude Code\output\hannover\web\assets\city\karte\karte.png"

# --- Karten-Textur ---
if not eal.does_asset_exist(UI + "/T_Karte"):
    t = unreal.AssetImportTask(); t.set_editor_property("filename", WEB); t.set_editor_property("destination_path", UI)
    t.set_editor_property("destination_name", "T_Karte"); t.set_editor_property("automated", True); t.set_editor_property("save", True)
    at.import_asset_tasks([t])
tk = eal.load_asset(UI + "/T_Karte")
tk.set_editor_property("lod_group", unreal.TextureGroup.TEXTUREGROUP_UI); tk.set_editor_property("never_stream", True)
tk.set_editor_property("address_x", unreal.TextureAddress.TA_CLAMP); tk.set_editor_property("address_y", unreal.TextureAddress.TA_CLAMP)
eal.save_loaded_asset(tk)
# --- Gedächtnis-Rendertarget (1 m/px) ---
if not eal.does_asset_exist(UI + "/RT_Gedaechtnis"):
    f = unreal.TextureRenderTargetFactoryNew()
    at.create_asset("RT_Gedaechtnis", UI, unreal.TextureRenderTarget2D, f)
rt = eal.load_asset(UI + "/RT_Gedaechtnis")
for k, v in (("size_x", 1824), ("size_y", 2016), ("render_target_format", unreal.TextureRenderTargetFormat.RTF_R8)):
    rt.set_editor_property(k, v)
rt.set_editor_property("clear_color", unreal.LinearColor(0, 0, 0, 1)); rt.set_editor_property("address_x", unreal.TextureAddress.TA_CLAMP)
rt.set_editor_property("address_y", unreal.TextureAddress.TA_CLAMP); eal.save_loaded_asset(rt)

# --- Material M_Karte (UI) ---
mp = UI + "/M_Karte"
if eal.does_asset_exist(mp):
    m = eal.load_asset(mp); MEL.delete_all_material_expressions(m)
else:
    m = at.create_asset("M_Karte", UI, unreal.Material, unreal.MaterialFactoryNew())
m.set_editor_property("material_domain", unreal.MaterialDomain.MD_UI)
m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_TRANSLUCENT)
def par(cls, name, x, y, val=None):
    e = MEL.create_material_expression(m, cls, x, y); e.set_editor_property("parameter_name", name)
    if val is not None: e.set_editor_property("default_value", val)
    return e
tex = par(unreal.MaterialExpressionTextureObjectParameter, "Karte", -900, 0); tex.set_editor_property("texture", tk)
msk = par(unreal.MaterialExpressionTextureObjectParameter, "Maske", -900, 200); msk.set_editor_property("texture", rt)
mitte = par(unreal.MaterialExpressionVectorParameter, "Mitte", -900, 400, unreal.LinearColor(0.526, 0.444, 0, 0))
skala = par(unreal.MaterialExpressionScalarParameter, "Skala", -900, 560, 140.0)       # Meter über die Widgetbreite
rot = par(unreal.MaterialExpressionScalarParameter, "Drehung", -900, 640, 0.0)
kreis = par(unreal.MaterialExpressionScalarParameter, "Kreis", -900, 720, 1.0)
asp = par(unreal.MaterialExpressionScalarParameter, "Seitenverhaeltnis", -900, 800, 1.0)
alles = par(unreal.MaterialExpressionScalarParameter, "AllesZeigen", -900, 880, 0.0)
uv = MEL.create_material_expression(m, unreal.MaterialExpressionTextureCoordinate, -900, -150)
cu = MEL.create_material_expression(m, unreal.MaterialExpressionCustom, -400, 300)
cu.set_editor_property("output_type", unreal.CustomMaterialOutputType.CMOT_FLOAT4)
code = r"""
float2 d = UV - 0.5; d.x *= Asp;
float c = cos(Rot), s = sin(Rot);
float2 r = float2(c*d.x - s*d.y, s*d.x + c*d.y);
float2 m = Mitte.xy + r * Skala / float2(1824.0, 2016.0);
float innen = (m.x > 0 && m.x < 1 && m.y > 0 && m.y < 1) ? 1.0 : 0.0;
float3 col = Texture2DSample(Karte, KarteSampler, m).rgb;
float mk = saturate(Texture2DSample(Maske, MaskeSampler, m).r + Alles);
float a = innen * mk;
float3 grund = float3(0.008, 0.012, 0.016);
float3 o = lerp(grund, col * 1.25, a);
// 100-m-Raster leicht
float2 wm = m * float2(1824.0, 2016.0);
float2 g = abs(frac(wm / 100.0) - 0.5);
float gl = (min(g.x, g.y) < (Skala / 1900.0) * 0.6 / 100.0) ? 0.10 : 0.0;
o += gl * float3(0.4, 0.7, 1.0);
float op = 0.93;
if (Kreis > 0.5) {
  float rr = length(UV - 0.5);
  op = rr < 0.5 ? 0.95 : 0.0;
  float ring = smoothstep(0.47, 0.49, rr) * (rr < 0.5 ? 1.0 : 0.0);
  o = lerp(o, float3(0.55, 0.8, 1.0), ring * 0.6);
}
return float4(o, op);
"""
cu.set_editor_property("code", code)
ins = []
for n in ("UV", "Karte", "Maske", "Mitte", "Skala", "Rot", "Kreis", "Asp", "Alles"):
    ci = unreal.CustomInput(); ci.set_editor_property("input_name", n); ins.append(ci)
cu.set_editor_property("inputs", ins)
for src, pin in ((uv, "UV"), (tex, "Karte"), (msk, "Maske"), (mitte, "Mitte"), (skala, "Skala"), (rot, "Rot"), (kreis, "Kreis"), (asp, "Asp"), (alles, "Alles")):
    MEL.connect_material_expressions(src, "", cu, pin)
rgb = MEL.create_material_expression(m, unreal.MaterialExpressionComponentMask, -150, 250)
rgb.set_editor_property("r", True); rgb.set_editor_property("g", True); rgb.set_editor_property("b", True); rgb.set_editor_property("a", False)
aa = MEL.create_material_expression(m, unreal.MaterialExpressionComponentMask, -150, 400)
for k in "rgb": aa.set_editor_property(k, False)
aa.set_editor_property("a", True)
MEL.connect_material_expressions(cu, "", rgb, ""); MEL.connect_material_expressions(cu, "", aa, "")
MEL.connect_material_property(rgb, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
MEL.connect_material_property(aa, "", unreal.MaterialProperty.MP_OPACITY)
MEL.recompile_material(m); eal.save_loaded_asset(m)
print("M_Karte fertig")

# --- Widget ---
wp = UI + "/WBP_SpielHUD"
if eal.does_asset_exist(wp):
    print("WBP existiert, wird neu aufgebaut"); wbp = eal.load_asset(wp)
    w = T.call_method("GetWidgets", (wbp,))
    for e in list(w.get_editor_property("widgets"))[::-1] if hasattr(w, "get_editor_property") else []:
        try: T.call_method("RemoveWidget", (wbp, e.get_editor_property("widget")))
        except Exception: pass
else:
    wbp = T.call_method("CreateWidgetBlueprint", (UI, "WBP_SpielHUD", unreal.UserWidget))
root = T.call_method("AddWidget", (wbp, unreal.CanvasPanel, "Wurzel", None, -1)).widget
FONT = None


def anker(slot, ax, ay, px, py, w, h, ali=(0.5, 0.5)):
    if w == 0 and h == 0:
        a = unreal.Anchors(); a.minimum = unreal.Vector2D(0, 0); a.maximum = unreal.Vector2D(1, 1)
        slot.set_anchors(a); m = unreal.Margin(); slot.set_offsets(m); return
    a = unreal.Anchors(); a.minimum = unreal.Vector2D(ax, ay); a.maximum = unreal.Vector2D(ax, ay)
    slot.set_anchors(a); slot.set_alignment(unreal.Vector2D(*ali)); slot.set_position(unreal.Vector2D(px, py)); slot.set_size(unreal.Vector2D(w, h))


def text(name, ax, ay, px, py, w, h, groesse=14, farbe=(0.75, 0.87, 1.0, 1.0), ali=(0.5, 0.5), just=unreal.TextJustify.CENTER, inhalt=""):
    info = T.call_method("AddWidget", (wbp, unreal.TextBlock, name, root, -1))
    tb = info.widget; T.call_method("ToggleWidgetAsVariable", (wbp, tb, True))
    tb.set_editor_property("text", unreal.Text(inhalt))
    f = tb.get_editor_property("font"); f.set_editor_property("size", groesse); tb.set_editor_property("font", f)
    sc = unreal.SlateColor(); sc.set_editor_property("specified_color", unreal.LinearColor(*farbe)); tb.set_editor_property("color_and_opacity", sc)
    tb.set_editor_property("justification", just)
    sh = unreal.LinearColor(0, 0, 0, 0.7); tb.set_editor_property("shadow_color_and_opacity", sh); tb.set_editor_property("shadow_offset", unreal.Vector2D(1, 1))
    anker(info.slot, ax, ay, px, py, w, h, ali)
    return tb


def bild(name, ax, ay, px, py, w, h, ali=(0.5, 0.5), farbe=(1, 1, 1, 1)):
    info = T.call_method("AddWidget", (wbp, unreal.Image, name, root, -1))
    im = info.widget; T.call_method("ToggleWidgetAsVariable", (wbp, im, True))
    im.set_editor_property("color_and_opacity", unreal.LinearColor(*farbe))
    anker(info.slot, ax, ay, px, py, w, h, ali)
    return im


blende = bild("Blende", 0, 0, 0, 0, 0, 0, (0, 0), (0, 0, 0, 0))
a = unreal.Anchors(); a.minimum = unreal.Vector2D(0, 0); a.maximum = unreal.Vector2D(1, 1)
sl = unreal.WidgetLayoutLibrary.slot_as_canvas_slot(blende) if False else None
karte = bild("KarteVoll", 0, 0, 0, 0, 0, 0, (0, 0))
mini = bild("Minikarte", 1, 0, -22, 20, 196, 196, (1, 0))
text("MiniN", 1, 0, -120, 24, 20, 14, 10, (0.62, 0.82, 1, 1), inhalt="N")
text("MiniHinweis", 1, 0, -120, 196, 120, 14, 8, (0.75, 0.86, 1, 0.55), inhalt="M · KARTE")
text("MiniPfeil", 1, 0, -120, 118, 24, 24, 16, (0.62, 0.88, 1, 1), inhalt="▲")
text("KartePfeil", 0.5, 0.5, 0, 0, 30, 30, 20, (0.62, 0.88, 1, 1), inhalt="▲")
text("KarteKopf", 0, 0, 30, 22, 1200, 40, 18, (0.85, 0.93, 1, 1), (0, 0), unreal.TextJustify.LEFT, "KARTE · NUR WAS DU GESCANNT HAST")
text("KarteFuss", 0, 1, 30, -22, 1400, 22, 10, (0.75, 0.86, 1, 0.6), (0, 1), unreal.TextJustify.LEFT, "MAUSRAD ZOOM · W A S D VERSCHIEBEN · M / ESC SCHLIESSEN")
text("Kompass", 0.5, 0, 0, 18, 700, 22, 12, (0.8, 0.9, 1, 0.9))
text("Ort", 0.5, 0, 0, 46, 600, 22, 13, (0.9, 0.95, 1, 0.85))
text("Fadenkreuz", 0.5, 0.5, 0, 0, 20, 20, 12, (1, 1, 1, 0.8), inhalt="·")
text("Ziel", 0.5, 0.5, 0, 0, 60, 60, 34, (0.7, 0.9, 1, 0.0), inhalt="◯")
text("ZielText", 0.5, 0.5, 0, 42, 400, 20, 11, (0.8, 0.92, 1, 0.9))
text("Prompt", 0.5, 0.58, 0, 0, 700, 24, 13, (0.7, 0.92, 1, 1))
text("Toast", 0.5, 0.3, 0, 0, 1000, 30, 16, (0.9, 0.96, 1, 1))
text("Modus", 0, 1, 30, -62, 400, 20, 12, (0.8, 0.9, 1, 0.85), (0, 1), unreal.TextJustify.LEFT)
text("Ausdauer", 0, 1, 30, -38, 400, 20, 12, (0.6, 0.85, 1, 0.85), (0, 1), unreal.TextJustify.LEFT)
text("Hilfe", 1, 0.5, -30, 0, 420, 520, 11, (0.82, 0.9, 1, 0.85), (1, 0.5), unreal.TextJustify.LEFT)
text("Pause", 0.5, 0.5, 0, 0, 900, 500, 15, (0.9, 0.96, 1, 1))
# Startbildschirm-Widgets (eigene Datei, damit dieses Skript übersichtlich bleibt)
exec(open(os.path.join(os.path.dirname(r"C:\Users\luca\Documents\Sensing Space\Claude Code\output\hannover\unreal\KroepckeUE\Scripts\spiel\x"), "bau_start_ui.py"), encoding="utf-8").read())
print("Kompilieren", T.call_method("CompileWidgetBlueprint", (wbp,)))
eal.save_loaded_asset(wbp)
print("WBP fertig")
