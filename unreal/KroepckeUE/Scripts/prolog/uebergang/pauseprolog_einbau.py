# pauseprolog_einbau.py: (17.12.2026, Luca) Knopf PROLOG STARTEN im Esc-/Pausemenü + Prolog wartet bis 2 min auf seinen Level.
# Sicherung vorher: Saved/sicherung/2026-12-17_vor_pauseprolog. Bricht ab, wenn eine Stelle nicht genau passt.
import os
B = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "spiel")
def patch(datei, paare):
    p = os.path.join(B, datei); s = open(p, encoding="utf-8").read()
    for a, b in paare:
        assert s.count(a) == 1, (datei, a[:60], s.count(a)); s = s.replace(a, b)
    open(p + ".neu", "w", encoding="utf-8").write(s); os.replace(p + ".neu", p); print("gepatcht", datei)

HUD_ALT_KOPF = '''# ---------------- Pause ----------------
def pause_tick(S, dt, an):'''
HUD_NEU_KOPF = '''# ---------------- Pause ----------------
# 17.12. (Luca): PROLOG STARTEN im Pausemenü. Die Zeile ZUM STARTBILDSCHIRM wird zwei halbe Knöpfe wie PUNKTWOLKEN-ANSICHT / ZURÜCKSETZEN
# (Bilder Scripts/play/ui_pauseprolog.py, zur Laufzeit geladen, Widgets zur Laufzeit angelegt). Geht das schief, bleibt das alte Menü.
PZ_X = {"start": 771, "prolog": 964}
def _pz_extra():
    if "pz_x" in H: return H["pz_x"]
    ok = False
    try:
        T = K.V["ui_tex"]
        for n in ("pz_x_start", "pz_x_start_h", "pz_x_prolog", "pz_x_prolog_h"):
            T[n] = unreal.RenderingLibrary.import_file_as_texture2d(K.S["welt"], os.path.join(PROJ, "Import", "ui", "sprites", n + ".png"))
            if T[n] is None: raise RuntimeError("Bild fehlt " + n)
            x = PZ_X["prolog" if "prolog" in n else "start"]
            SP[n] = {"x": float(x), "y": 940.0, "w": 185.0, "h": 48.0, "anchor": [0.5, 0.5], "vw": 1920, "vh": 1080, "el": [x, 940, 185, 48]}
        wurzel = w("P_to_start").get_parent(); z = slot("P_to_start").get_z_order()
        for n in ("P_prolog", "P_prolog_h"):
            im = unreal.new_object(unreal.Image, outer=H["w"])
            sl = wurzel.add_child_to_canvas(im); sl.set_z_order(z)
            im.set_visibility(VIS.COLLAPSED); im.set_render_opacity(0.0)
            H["wc"][n] = im; H["sl"][n] = sl
        ok = True; K.log("Pausemenü: Knopf PROLOG STARTEN bereit")
    except Exception as e:
        K.log("Pausemenü-Prologknopf", e)
    H["pz_x"] = ok; return ok


def pause_tick(S, dt, an):'''
HUD_ALT_LOOP = '''    for b in ("resume", "opt-mesh", "opt-reset", "to-start"):
        n = b.replace("-", "_")
        hv = an and im_sprite(mc, "pz_" + b, dy=pdy)
        sprite("P_" + n, "pz_" + b, dy=pdy); sprite("P_%s_h" % n, "pz_%s_h" % b, dy=pdy)'''
HUD_NEU_LOOP = '''    x_ = _pz_extra() if (an or "pz_x" in H) else False
    knoepfe = [("resume", "pz_resume"), ("opt-mesh", "pz_opt-mesh"), ("opt-reset", "pz_opt-reset"), ("to-start", "pz_x_start" if x_ else "pz_to-start")]
    if x_: knoepfe.append(("prolog", "pz_x_prolog"))
    for b, key in knoepfe:
        n = b.replace("-", "_")
        hv = an and im_sprite(mc, key, dy=pdy)
        sprite("P_" + n, key, dy=pdy); sprite("P_%s_h" % n, key + "_h", dy=pdy)'''
HUD_ALT_KLICK = '''            elif b == "to-start":
                H["pause"] = False; H["zum_start"] = True'''
HUD_NEU_KLICK = '''            elif b == "to-start":
                H["pause"] = False; H["zum_start"] = True
            elif b == "prolog":                          # prolog.tick startet ihn von vorn (wie der Knopf PROLOG im Startbildschirm)
                H["pause"] = False; S["prolog_wunsch"] = "an"; K.log("Pausemenü -> Prolog")'''
patch("hud.py", [(HUD_ALT_KOPF, HUD_NEU_KOPF), (HUD_ALT_LOOP, HUD_NEU_LOOP), (HUD_ALT_KLICK, HUD_NEU_KLICK)])
patch("prolog.py", [('        elif t > 20.0: K.log("prolog: Pool-Level lädt nicht, Abbruch"); ende(S)',
                     '        elif t > 120.0: K.log("prolog: Pool-Level lädt nicht, Abbruch"); ende(S)      # 17.12.: 20 s reichten nicht, wenn Werbung/Glas noch laden')])
patch("start.py", [('and ST["prolog_warte"] < 25.0:', 'and ST["prolog_warte"] < 125.0:')])
