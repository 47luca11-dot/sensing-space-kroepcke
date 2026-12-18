# prologpause_einbau.py: (17.12.2026, Luca) Esc/Tab öffnet das Pausemenü auch im Prolog (dort PROLOG STARTEN = von vorn).
# Der Prolog zählt in Echtzeit, darum hält prolog.tick bei offenem Menü an und pausiert die Stimmen. Sicherung: Saved/sicherung/2026-12-17_vor_prologpause.
import os
B = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "spiel")
def patch(datei, paare):
    p = os.path.join(B, datei); s = open(p, encoding="utf-8").read()
    for a, b in paare:
        assert s.count(a) == 1, (datei, a[:60], s.count(a)); s = s.replace(a, b)
    open(p + ".neu", "w", encoding="utf-8").write(s); os.replace(p + ".neu", p); print("gepatcht", datei)
patch("hud.py", [('    if taste and H["phase"] == "spiel" and not H.get("karte"):',
                  '    if taste and H["phase"] in ("spiel", "prolog") and not H.get("karte"):      # 17.12.: auch im Prolog (PROLOG STARTEN)')])
patch("prolog.py", [('''def tick(S, dt):
    if S.get("menue"): return
''', '''def _pause_stimmen(an):
    """17.12.: Pausemenü im Prolog: laufende Sprachaufnahmen anhalten / weiterlaufen lassen"""
    if PR.get("st_pausiert", False) == an: return
    PR["st_pausiert"] = an
    for c in list(PR.get("st_kanal", {}).values()):
        try: c.set_paused(an)
        except Exception: pass


def tick(S, dt):
    if S.get("menue"): return
    hm_ = K.modul("hud")
    if hm_ and hm_.H.get("pause"): _pause_stimmen(True); return     # Pausemenü offen: Prolog steht (er zählt sonst in Echtzeit weiter)
    _pause_stimmen(False)
''')])
# Nachtrag 15:50 (von Hand eingebaut): in _pause_stimmen zusätzlich PR["ui"].set_render_opacity(0 bei Pause, sonst 1), damit Untertitel/Hinweise nicht über dem Menü stehen.
