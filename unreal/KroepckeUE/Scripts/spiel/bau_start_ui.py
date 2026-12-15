# Teil von bau_hud.py (wird dort per exec eingebunden): Widgets des Startbildschirms im WBP_SpielHUD.
# Gegenstück zu startbildschirm/index.html + ui.css im Browser. Erwartet T, wbp, root, anker, eal, UI aus bau_hud.py.
import unreal
F_SCHMAL = eal.load_asset(UI + "/F_Schmal")
F_ROBOTO = eal.load_asset("/Engine/EngineFonts/Roboto")
INK = (0.005, 0.01, 0.017); BONE = (0.83, 0.80, 0.75); CREAM = (0.89, 0.82, 0.39); TEAL = (0.11, 0.65, 0.55); AMBER = (1.0, 0.45, 0.045)
LINIE = BONE + (0.22,)
menue = T.call_method("AddWidget", (wbp, unreal.CanvasPanel, "StartMenue", root, -1))
T.call_method("ToggleWidgetAsVariable", (wbp, menue.widget, True))
anker(menue.slot, 0, 0, 0, 0, 0, 0)
SM = menue.widget


def strecke(slot, amin, amax, l, t, r, b, ali=(0, 0)):
    a = unreal.Anchors(); a.minimum = unreal.Vector2D(*amin); a.maximum = unreal.Vector2D(*amax); slot.set_anchors(a)
    m = unreal.Margin(); m.left = l; m.top = t; m.right = r; m.bottom = b; slot.set_offsets(m); slot.set_alignment(unreal.Vector2D(*ali))


def st_bild(name, farbe=(1, 1, 1, 1), mat=None, res=None, eltern=None):
    info = T.call_method("AddWidget", (wbp, unreal.Image, name, eltern or SM, -1))
    im = info.widget; T.call_method("ToggleWidgetAsVariable", (wbp, im, True))
    if mat: im.set_brush_from_material(mat)
    if res: im.set_brush_resource_object(res)
    im.set_editor_property("color_and_opacity", unreal.LinearColor(*farbe))
    return im, info.slot


def st_text(name, inhalt, groesse, farbe, schmal=False, abstand=0, just=unreal.TextJustify.LEFT, umbruch=0, eltern=None, schatten=0.6):
    info = T.call_method("AddWidget", (wbp, unreal.TextBlock, name, eltern or SM, -1))
    tb = info.widget; T.call_method("ToggleWidgetAsVariable", (wbp, tb, True))
    tb.set_editor_property("text", unreal.Text(inhalt))
    f = tb.get_editor_property("font")
    f.set_editor_property("font_object", F_SCHMAL if schmal else F_ROBOTO)
    f.set_editor_property("typeface_font_name", "Bold")
    f.set_editor_property("size", groesse); f.set_editor_property("letter_spacing", abstand)
    tb.set_editor_property("font", f)
    sc = unreal.SlateColor(); sc.set_editor_property("specified_color", unreal.LinearColor(*farbe)); tb.set_editor_property("color_and_opacity", sc)
    tb.set_editor_property("justification", just)
    tb.set_editor_property("shadow_color_and_opacity", unreal.LinearColor(0, 0, 0, schatten)); tb.set_editor_property("shadow_offset", unreal.Vector2D(1, 2))
    if umbruch:
        tb.set_editor_property("auto_wrap_text", True)
    return tb, info.slot


def punkt(slot, ax, ay, px, py, w, h, ali=(0, 0)):
    anker(slot, ax, ay, px, py, w, h, ali)


_, s = st_bild("StVignette", (1, 1, 1, 1), eal.load_asset(UI + "/M_Vignette")); strecke(s, (0, 0), (1, 1), 0, 0, 0, 0)
_, s = st_bild("StVerlaufOben", (1, 1, 1, 1), eal.load_asset(UI + "/M_VerlaufOben")); strecke(s, (0, 0), (1, 0), 0, 0, 0, 170)
_, s = st_bild("StVerlaufUnten", (1, 1, 1, 1), eal.load_asset(UI + "/M_VerlaufUnten")); strecke(s, (0, 1), (1, 1), 0, -330, 0, 330)
_, s = st_bild("StPanelGrund", (1, 1, 1, 1), eal.load_asset(UI + "/M_VerlaufPanel")); strecke(s, (0.56, 0), (1, 1), 0, 0, 0, 0)
# Leiste oben
_, s = st_bild("StLeiste", INK + (0.86,)); strecke(s, (0, 0), (1, 0), 0, 0, 0, 58)
_, s = st_bild("StLeisteLinie", LINIE); strecke(s, (0, 0), (1, 0), 0, 58, 0, 1)
_, s = st_bild("StEmblemLinie", LINIE); punkt(s, 0, 0, 58, 0, 1, 58)
_, s = st_text("StEmblem", "V", 34, BONE + (0.9,), True, 0, unreal.TextJustify.CENTER); punkt(s, 0, 0, 29, 29, 58, 46, (0.5, 0.5))
for nm, txt, x in (("StNavSpind", "SPIND", -390), ("StNavAuftraege", "AUFTRÄGE", -250), ("StNavOptionen", "OPTIONEN", 300)):
    _, s = st_text(nm, txt, 15, BONE + (0.72,), False, 140, unreal.TextJustify.CENTER); punkt(s, 0.5, 0, x, 29, 160, 24, (0.5, 0.5))
_, s = st_bild("StSpielenGrund", BONE + (1,)); punkt(s, 0.5, 0, 0, 0, 330, 62, (0.5, 0))
_, s = st_text("StSpielen", "SPIELEN", 40, INK + (1,), True, 160, unreal.TextJustify.CENTER, schatten=0); punkt(s, 0.5, 0, 0, 33, 330, 56, (0.5, 0.5))
_, s = st_text("StZahnrad", "⚙", 20, BONE + (0.75,), False, 0, unreal.TextJustify.CENTER); punkt(s, 1, 0, -29, 29, 58, 40, (0.5, 0.5))
_, s = st_bild("StZahnradLinie", LINIE); punkt(s, 1, 0, -58, 0, 1, 58)
# Pfeile links/rechts neben der gewählten Figur
_, s = st_text("StPfeilL", "◀", 60, BONE + (0.75,), False, 0, unreal.TextJustify.CENTER); punkt(s, 0.215, 0.5, 0, 0, 80, 100, (0.5, 0.5))
_, s = st_text("StPfeilR", "▶", 60, BONE + (0.75,), False, 0, unreal.TextJustify.CENTER); punkt(s, 0.47, 0.5, 0, 0, 80, 100, (0.5, 0.5))
# Panel rechts
PX = 0.64; PY = 0.15
_, s = st_text("StRolle", "SPÄHER", 16, BONE + (0.85,), False, 420); punkt(s, PX, PY, 0, 0, 520, 26)
_, s = st_bild("StRolleLinie", LINIE); punkt(s, PX, PY, 250, 12, 300, 1)
_, s = st_text("StName", "LUCA 1", 128, CREAM + (1,), True, 20, schatten=0.35); punkt(s, PX, PY, -4, 18, 760, 150)
_, s = st_bild("StRegel", LINIE); punkt(s, PX, PY, 0, 200, 550, 1)
_, s = st_bild("StRegelAkzent", TEAL + (1,)); punkt(s, PX, PY, 0, 199, 64, 3)
_, s = st_text("StIndex", "01 / 05", 13, BONE + (0.6,), False, 200); punkt(s, PX, PY, 0, 210, 200, 20)
for i in range(4):
    y = 250 + i * 32
    _, s = st_text("StStatName%d" % i, "AUSDAUER", 16, BONE + (0.85,), False, 60); punkt(s, PX, PY, 0, y, 200, 26)
    for k in range(10):          # 10 Segmente wie die Balken im Browser
        _, s = st_bild("StSeg%d_%d" % (i, k), AMBER + (1,)); punkt(s, PX, PY, 205 + k * 33, y + 8, 27, 9)
tb, s = st_text("StBio", "", 17, BONE + (0.82,), False, 10, umbruch=1); punkt(s, PX, PY, 0, 384, 550, 110)
try: tb.set_editor_property("line_height_percentage", 1.12)
except Exception as e: print("Zeilenhöhe", e)
_, s = st_bild("StBereitGrund", CREAM + (1,)); punkt(s, PX, PY, 0, 512, 240, 58)
_, s = st_text("StBereit", "BEREIT", 34, INK + (1,), True, 160, unreal.TextJustify.CENTER, schatten=0); punkt(s, PX, PY, 120, 542, 240, 52, (0.5, 0.5))
_, s = st_bild("StAnpassenGrund", INK + (0.55,)); punkt(s, PX, PY, 258, 512, 210, 58)
_, s = st_bild("StAnpassenRand", LINIE); punkt(s, PX, PY, 258, 569, 210, 1)
_, s = st_text("StAnpassen", "ANPASSEN", 30, BONE + (0.85,), True, 140, unreal.TextJustify.CENTER); punkt(s, PX, PY, 363, 542, 210, 52, (0.5, 0.5))
# Roster unten
_, s = st_bild("StRosterLinie", LINIE); strecke(s, (0, 1), (1, 1), 120, -26 - 108 - 14, 120, 1)
for i in range(5):
    x = (i - 2) * 122
    _, s = st_bild("StKarteRahmen%d" % i, CREAM + (0.0,)); punkt(s, 0.5, 1, x, -24, 112, 112, (0.5, 1))
    _, s = st_bild("StKarteGrund%d" % i, INK + (0.78,)); punkt(s, 0.5, 1, x, -26, 108, 108, (0.5, 1))
    _, s = st_bild("StKartePortrait%d" % i, (1, 1, 1, 1), res=eal.load_asset(UI + "/RT_Portrait%d" % i)); punkt(s, 0.5, 1, x, -26, 108, 108, (0.5, 1))
    _, s = st_bild("StKarteFuss%d" % i, INK + (0.85,)); punkt(s, 0.5, 1, x, -26, 108, 22, (0.5, 1))
    _, s = st_text("StKarteName%d" % i, "NAME", 11, BONE + (1,), False, 180, unreal.TextJustify.LEFT); punkt(s, 0.5, 1, x - 48, -29, 100, 16, (0, 1))
    _, s = st_bild("StKarteStrich%d" % i, TEAL + (1,)); punkt(s, 0.5, 1, x, -25, 88, 3, (0.5, 1))
_, s = st_text("StHinweis", "◀ ▶ ODER PFEILTASTEN ZUM WECHSELN  ·  FIGUR MIT DER MAUS ZIEHEN ZUM DREHEN  ·  ENTER BEREIT", 10, BONE + (0.45,), False, 250, unreal.TextJustify.CENTER)
punkt(s, 0.5, 1, 0, -6, 1400, 16, (0.5, 1))
_, s = st_text("StToast", "", 64, BONE + (1,), True, 180, unreal.TextJustify.CENTER); punkt(s, 0.5, 0.46, 0, 0, 1400, 90, (0.5, 0.5))
# Blende über allem (Übergang ins Spiel)
_, s = st_bild("StBlende", (0, 0, 0, 0), eltern=root); strecke(s, (0, 0), (1, 1), 0, 0, 0, 0)
print("Startbildschirm-Widgets angelegt")
