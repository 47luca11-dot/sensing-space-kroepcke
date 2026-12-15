# WBP_SpielHUD neu aufbauen: UI 1:1 aus der Browserversion (Sprites aus Import/ui/sprites/layout.json).
# Aufbau:  Wurzel (Canvas)
#   StartUI  ScaleBox(ScaleToFill) > StartBox SizeBox 1588x991 > StartRahmen (Canvas, Rahmenkoordinaten des Browser-Startbildschirms)
#   HudSkala ScaleBox(User) > HudBox SizeBox (CSS-Viewport) > Hud (Canvas, CSS-px; Spielstart, HUD, Minikarte, Pause)
#   VollSkala ScaleBox(User) > VollBox SizeBox > Voll (Canvas, CSS-px ohne uiz; große Karte)
#   Blende (schwarz, über allem)
# Laufzeit: Scripts/spiel/hud.py (Zustände, Übergänge, Klicks).
def _ui_bauen():
    import unreal, json, os
    eal = unreal.EditorAssetLibrary
    T = unreal.get_default_object(unreal.UMGToolSet)
    PROJ = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
    L = json.load(open(os.path.join(PROJ, "Import", "ui", "sprites", "layout.json"), encoding="utf-8"))
    SP, INFO = L["sprites"], L["info"]
    UI = "/Game/UI"
    G = 2.2

    def lin(r, g, b, a=1.0):
        return unreal.LinearColor((r / 255.0) ** G, (g / 255.0) ** G, (b / 255.0) ** G, a)

    wp = "/Game/Spiel/UI/WBP_SpielHUD"
    wbp = eal.load_asset(wp)
    # alten Baum leeren: Wurzel (Canvas) behalten, alle direkten Kinder entfernen (mit Unterbäumen)
    ws = list(T.call_method("GetWidgets", (wbp,)).get_editor_property("widgets"))
    root = None
    for e in ws:
        if e.get_editor_property("widget_name") == "Wurzel": root = e.get_editor_property("widget")
    if root is None:
        root = T.call_method("AddWidget", (wbp, unreal.CanvasPanel, "Wurzel", None, -1)).widget
    else:
        rp = root.get_path_name(); n_weg = 0
        for e in ws:
            p = e.get_editor_property("parent")
            if p is not None and p.get_path_name() == rp:
                T.call_method("RemoveWidget", (wbp, e.get_editor_property("widget"))); n_weg += 1
        print("entfernt", n_weg)
    root.set_visibility(unreal.SlateVisibility.HIT_TEST_INVISIBLE)
    n_w = [0]

    def neu(cls, name, eltern, var=True):
        info = T.call_method("AddWidget", (wbp, cls, name, eltern, -1))
        if var: T.call_method("ToggleWidgetAsVariable", (wbp, info.widget, True))
        n_w[0] += 1
        return info.widget, info.slot

    def platz(slot, ax, ay, x, y, w, h, bx=None, by=None):
        a = unreal.Anchors(); a.minimum = unreal.Vector2D(ax, ay); a.maximum = unreal.Vector2D(ax if bx is None else bx, ay if by is None else by)
        slot.set_anchors(a); slot.set_alignment(unreal.Vector2D(0, 0))
        if bx is None and by is None:
            slot.set_position(unreal.Vector2D(x, y)); slot.set_size(unreal.Vector2D(w, h))
        else:
            m = unreal.Margin(); m.left = x; m.top = y; m.right = w; m.bottom = h; slot.set_offsets(m)

    def voll(slot):
        platz(slot, 0, 0, 0, 0, 0, 0, 1, 1)

    tex_cache = {}

    def tex(n):
        if n not in tex_cache: tex_cache[n] = eal.load_asset("%s/Sprites/T_%s" % (UI, n))
        return tex_cache[n]

    def bild(name, eltern, sprite=None, farbe=None, unsichtbar=False):
        im, sl = neu(unreal.Image, name, eltern)
        if sprite:
            t = tex(sprite)
            if t is None: print("Sprite fehlt", sprite)
            else:
                im.set_brush_from_texture(t, False)
                s = SP[sprite]
                try:
                    br = im.get_editor_property("brush"); br.set_editor_property("image_size", unreal.DeprecateSlateVector2D(s["w"], s["h"])); im.set_brush(br)
                except Exception:
                    pass
        if farbe is not None: im.set_color_and_opacity(farbe)
        im.set_visibility(unreal.SlateVisibility.COLLAPSED if unsichtbar else unreal.SlateVisibility.HIT_TEST_INVISIBLE)
        return im, sl

    def spr_rahmen(name, sprite, eltern, unsichtbar=False):
        s = SP[sprite]; im, sl = bild(name, eltern, sprite, unsichtbar=unsichtbar)
        platz(sl, 0, 0, s["x"], s["y"], s["w"], s["h"])
        return im, sl

    def spr_vp(name, sprite, eltern, unsichtbar=True, anker=None):
        s = SP[sprite]; ax, ay = anker or s["anchor"]
        im, sl = bild(name, eltern, sprite, unsichtbar=unsichtbar)
        platz(sl, ax, ay, s["x"] - ax * s["vw"], s["y"] - ay * s["vh"], s["w"], s["h"])
        return im, sl

    FONTS = {f: eal.load_asset("%s/Schriften/F_%s" % (UI, f)) for f in ("Rajdhani", "Teko", "Consolas")}

    def text(name, eltern, fam, face, px, ls_em, farbe, just=unreal.TextJustify.CENTER, schatten=None, inhalt=""):
        tb, sl = neu(unreal.TextBlock, name, eltern)
        tb.set_editor_property("text", unreal.Text(inhalt))
        f = tb.get_editor_property("font")
        f.set_editor_property("font_object", FONTS[fam]); f.set_editor_property("typeface_font_name", face)
        f.set_editor_property("size", px * 0.75); f.set_editor_property("letter_spacing", int(round(ls_em * 1000)))
        tb.set_editor_property("font", f)
        sc = unreal.SlateColor(); sc.set_editor_property("specified_color", farbe); tb.set_editor_property("color_and_opacity", sc)
        tb.set_editor_property("justification", just)
        if schatten:
            tb.set_editor_property("shadow_color_and_opacity", schatten[0]); tb.set_editor_property("shadow_offset", unreal.Vector2D(*schatten[1]))
        tb.set_visibility(unreal.SlateVisibility.COLLAPSED)
        return tb, sl

    # ======================= Startbildschirm =======================
    sb, sl = neu(unreal.ScaleBox, "StartUI", root); voll(sl)
    sb.set_editor_property("stretch", unreal.Stretch.SCALE_TO_FILL); sb.set_visibility(unreal.SlateVisibility.COLLAPSED)
    box, _ = neu(unreal.SizeBox, "StartBox", sb)
    box.set_width_override(1588); box.set_height_override(991)
    R, _ = neu(unreal.CanvasPanel, "StartRahmen", box)
    R.set_editor_property("clipping", unreal.WidgetClipping.CLIP_TO_BOUNDS)
    spr_rahmen("S_grade", "st_grade", R)
    spr_rahmen("S_panelbg", "st_panelbg", R)
    spr_rahmen("S_topbar", "st_topbar", R)
    for n in ("spind", "auftraege", "optionen"):
        spr_rahmen("S_nav_" + n, "st_nav_" + n, R); spr_rahmen("S_nav_%s_h" % n, "st_nav_%s_h" % n, R)
    spr_rahmen("S_play", "st_play", R); spr_rahmen("S_play_h", "st_play_h", R)
    spr_rahmen("S_gear", "st_gear", R); spr_rahmen("S_gear_h", "st_gear_h", R)
    for a in ("prev", "next"):
        spr_rahmen("S_" + a, "st_" + a, R); spr_rahmen("S_%s_h" % a, "st_%s_h" % a, R)
    for n in ("role", "name", "index", "stats", "bio"):
        spr_rahmen("S_" + n, "st_%s_0" % n, R)
    spr_rahmen("S_rule", "st_rule", R)
    for n in ("ready", "custom"):
        spr_rahmen("S_" + n, "st_" + n, R); spr_rahmen("S_%s_h" % n, "st_%s_h" % n, R)
    spr_rahmen("S_rosterline", "st_rosterline", R)
    karten = INFO["start"]["cards"]
    portraits = [eal.load_asset("/Game/Spiel/UI/RT_Portrait%d" % i) for i in range(len(karten))]
    for k in range(len(karten)):
        x, y, w, h = karten[k]
        im, sl = bild("S_kbg_%d" % k, R, farbe=lin(15, 25, 35, 0.7)); platz(sl, 0, 0, x, y, w, h)
        im, sl = bild("S_kpor_%d" % k, R)
        if portraits[k]: im.set_brush_resource_object(portraits[k])
        platz(sl, 0, 0, x + 1, y + 1, w - 2, h - 2)
        for st in ("n", "h", "a"):
            spr_rahmen("S_card_%d_%s" % (k, st), "st_card_%d_%s" % (k, st), R)
    spr_rahmen("S_hint", "st_hint", R)
    spr_rahmen("S_toast", "st_toast_0", R, unsichtbar=True)
    # Ladeanzeige (#loading): Text + Spur, laufender Balken in einer Clip-Fläche über der Spur
    if "st_lade" in SP:
        spr_rahmen("S_lade", "st_lade", R, unsichtbar=True)
        sx, sy, sw, sh = INFO["start"]["lade_spur"]
        cv, sl = neu(unreal.CanvasPanel, "S_lade_clip", R)
        cv.set_editor_property("clipping", unreal.WidgetClipping.CLIP_TO_BOUNDS); cv.set_visibility(unreal.SlateVisibility.COLLAPSED)
        platz(sl, 0, 0, sx, sy, sw, sh)
        sg = SP["st_lade_seg"]; im, isl = bild("S_lade_seg", cv, "st_lade_seg")
        platz(isl, 0, 0, sg["x"] - sx, sg["y"] - sy, sg["w"], sg["h"])

    # ======================= HUD (CSS-px) =======================
    def skala(name):
        sb, sl = neu(unreal.ScaleBox, name + "Skala", root); voll(sl)
        sb.set_editor_property("stretch", unreal.Stretch.USER_SPECIFIED); sb.set_editor_property("user_specified_scale", 1.0)
        sb.set_editor_property("horizontal_alignment", unreal.HorizontalAlignment.H_ALIGN_LEFT) if False else None
        try:
            ssl = sb.get_editor_property("slot")
        except Exception:
            pass
        bx, bsl = neu(unreal.SizeBox, name + "Box", sb)
        bx.set_width_override(1920); bx.set_height_override(1080)
        try:
            bsl.set_horizontal_alignment(unreal.HorizontalAlignment.H_ALIGN_LEFT); bsl.set_vertical_alignment(unreal.VerticalAlignment.V_ALIGN_TOP)
        except Exception as e:
            print("Ausrichtung", e)
        cv, _ = neu(unreal.CanvasPanel, name, bx)
        return sb, cv

    _, V = skala("Voll")
    _, H = skala("Hud")
    I = INFO["spiel"]
    # --- Spielstart (HANNOVER), ohne uiz: Varianten je Fenstergröße sind schon im Browser gezoomt ---
    im, sl = bild("SP_Grund", V, unsichtbar=True); voll(sl)
    im.set_brush_from_material(eal.load_asset(UI + "/Material/M_UI_StartGrund"))
    spr_vp("SP_Panel", "sp_panel", V); spr_vp("SP_Go", "sp_go", V)
    # --- große Karte (ohne uiz) ---
    im, sl = bild("KarteGrund", V, unsichtbar=True); voll(sl)
    s = SP["ka_kopfbg"]; im, sl = bild("KarteKopfBg", V, "ka_kopfbg", unsichtbar=True); platz(sl, 0, 0, 0, 0, 0, s["h"], 1, 0)
    spr_vp("KarteKopf", "ka_kopf", V); spr_vp("KarteFuss", "ka_fuss", V)
    for i in range(len(I["stationen"])):
        spr_vp("KU_%d" % i, "ka_u_gross", V, anker=(0, 0)); spr_vp("KS_%d" % i, "ka_st_%d" % i, V, anker=(0, 0))
    spr_vp("KartePfeil", "ka_pfeil_gross", V, anker=(0, 0))
    im, sl = bild("Karte100Balken", V, farbe=lin(200, 225, 255, 0.7), unsichtbar=True); platz(sl, 1, 1, -140, -30, 100, 2)
    spr_vp("Karte100", "ka_100m", V, anker=(1, 1))

    # --- Kompass ---
    for lab in ("N", "NO", "O", "SO", "S", "SW", "W", "NW"):
        spr_vp("K_" + lab, "hud_k_" + lab, H)
    for i in range(16):
        spr_vp("K_t%d" % i, "hud_k_tick", H)
    spr_vp("K_needle", "hud_k_needle", H)
    # --- Ort ---
    spr_vp("H_Ort", "hud_ort_0", H)
    ps = I["place_style"]
    tb, sl = text("H_OrtText", H, "Rajdhani", "SemiBold", 22, 0.14, lin(242, 245, 247), schatten=(unreal.LinearColor(0, 0, 0, 0.45), (0, 1)))
    platz(sl, 0.5, 0, -400, 76, 800, 30)
    # --- Meter ---
    for n, sp_ in (("M_Bal", "hud_bal"), ("M_Mark", "hud_mark_n"), ("M_KQ", "hud_kQ_n"), ("M_KE", "hud_kE_n"), ("M_StamTrack", "hud_stam_track"),
                   ("M_StamFill", "hud_stam_n"), ("M_StamLbl", "hud_stam_lbl"), ("M_Mode", "hud_mode_0")):
        spr_vp(n, sp_, H)
    tb, sl = text("M_ModeText", H, "Rajdhani", "Medium", 13, 0.25, lin(159, 224, 255), schatten=(unreal.LinearColor(0, 0, 0, 0.45), (0, 1)))
    platz(sl, 0.5, 1, -300, -52, 600, 20)
    # --- Hilfe, Toast, Prompt, Grappler, Zuschreibung ---
    spr_vp("H_Hilfe", "hud_hint", H)
    spr_vp("H_Toast", "hud_toast_0", H)
    tb, sl = text("H_ToastText", H, "Rajdhani", "Bold", 26, 0.25, lin(242, 245, 247), schatten=(unreal.LinearColor(0, 0, 0, 0.45), (0, 1)))
    platz(sl, 0.5, 0.32, -900, 0, 1800, 36)
    spr_vp("H_Prompt", "hud_prompt_0", H)
    tb, sl = text("H_PromptText", H, "Consolas", "Bold", 12, 0.2, lin(191, 232, 255), schatten=(lin(63, 176, 255, 0.8), (0, 0)))
    platz(sl, 0.5, 0.58, -500, 9, 1000, 16)
    # Tacho Bolt-Roller
    for n, sp_ in (("T_Kmh", "hud_tacho_kmh"), ("T_Max", "hud_tacho_max"), ("T_Spur", "hud_tacho_spur"), ("T_Fuell", "hud_tacho_fuell")): spr_vp(n, sp_, H)
    zb = I["tacho"]["ziffern"]
    tb, sl = text("T_Ziff", H, "Teko", "Medium", float(I["tacho"]["px"]), 0.0, lin(242, 245, 247), just=unreal.TextJustify.RIGHT, schatten=(unreal.LinearColor(0, 0, 0, 0.45), (0, 1)))
    platz(sl, 0.5, 1, zb[0] - 960, zb[1] - 1080 - 10, zb[2], zb[3] + 30)
    spr_vp("G_Ring", "hud_grap_ring", H); spr_vp("G_Ziel", "hud_grap_tgt", H, anker=(0, 0))
    gl = I["grap_lab"]
    tb, sl = text("G_Lab", H, "Consolas", "Bold", 11, 0.16, lin(223, 244, 255), just=unreal.TextJustify.LEFT, schatten=(unreal.LinearColor(0, 0, 0, 1), (1, 1)))
    platz(sl, 0.5, 0.5, 18, 22, 400, 16)
    spr_vp("H_Attrib", "hud_attrib", H)
    im, sl = bild("H_Blitz", H, unsichtbar=True); voll(sl)
    im.set_brush_from_material(eal.load_asset(UI + "/Material/M_UI_Blitz"))
    # --- Minikarte ---
    spr_vp("Mini_Rahmen", "hud_mini", H)
    mb = I["mini"]
    im, sl = bild("Mini_Karte", H, unsichtbar=True); platz(sl, 1, 0, mb[0] - 1920, mb[1], mb[2], mb[3])
    for i in range(len(I["stationen"])):
        spr_vp("MU_%d" % i, "ka_u_mini", H, anker=(1, 0))
    spr_vp("Mini_Pfeil", "ka_pfeil_mini", H, anker=(1, 0))
    spr_vp("Mini_N", "hud_mini_n", H); spr_vp("Mini_Hint", "hud_mini_hint", H)
    # --- Pause ---
    im, sl = bild("P_Grund", H, farbe=lin(4, 6, 8, 0.72), unsichtbar=True); voll(sl)
    spr_vp("P_Panel", "pz_panel", H)
    for b in ("resume", "opt-mesh", "opt-reset", "to-start"):
        n = b.replace("-", "_")
        spr_vp("P_" + n, "pz_" + b, H); spr_vp("P_%s_h" % n, "pz_%s_h" % b, H)
    smin, smax, sth = SP["pz_rng_min"], SP["pz_rng_max"], SP["pz_thumb"]
    for i, o in enumerate(I["optionen"]):
        bx, by = o["box"][0], o["box"][1]
        dx, dy = smax["x"] - smax["el"][0], smax["y"] - smax["el"][1]
        for seite, s in (("L", smax), ("R", smin)):
            cv, sl = neu(unreal.CanvasPanel, "P_%s_%d" % (seite, i), H)
            cv.set_editor_property("clipping", unreal.WidgetClipping.CLIP_TO_BOUNDS); cv.set_visibility(unreal.SlateVisibility.COLLAPSED)
            platz(sl, 0.5, 0.5, bx + dx - 960, by + dy - 540, s["w"], s["h"])
            im, isl = bild("P_%sb_%d" % (seite, i), cv, "pz_rng_max" if seite == "L" else "pz_rng_min")
            platz(isl, 0, 0, 0, 0, s["w"], s["h"])
        im, sl = bild("P_T_%d" % i, H, "pz_thumb", unsichtbar=True)
        platz(sl, 0.5, 0.5, bx - 960, by + (sth["y"] - sth["el"][1]) - 540, sth["w"], sth["h"])
        st = o["stil"]
        tb, sl = text("P_O_%d" % i, H, "Rajdhani", "Medium", float(st["size"].replace("px", "")), 0.0, lin(242, 245, 247), just=unreal.TextJustify.RIGHT)
        ob = o["out"]; platz(sl, 0.5, 0.5, ob[0] - 960 - 40, ob[1] - 540, ob[2] + 40, ob[3])
    son, soff = SP["pz_chk_on"], SP["pz_chk_off"]
    for i, c in enumerate(I["checks"]):
        im, sl = bild("P_C_%d" % i, H, "pz_chk_on", unsichtbar=True)
        b = c["box"]; platz(sl, 0.5, 0.5, b[0] + (son["x"] - son["el"][0]) - 960, b[1] + (son["y"] - son["el"][1]) - 540, son["w"], son["h"])
    # ======================= Blende =======================
    im, sl = bild("Blende", root, farbe=unreal.LinearColor(0, 0, 0, 0), unsichtbar=True); voll(sl)
    print("Widgets", n_w[0])
    print("Kompilieren", T.call_method("CompileWidgetBlueprint", (wbp,)))
    print("gespeichert", eal.save_loaded_asset(wbp))


_ui_bauen()
