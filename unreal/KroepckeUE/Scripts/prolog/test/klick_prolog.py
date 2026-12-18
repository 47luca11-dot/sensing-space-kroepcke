# t.sh datei klick_prolog.py: klickt im Startbildschirm echt auf PROLOG (Maus über dem Knopf, drücken, loslassen); BEREIT statt PROLOG: K._ap_knopf = "play"
import unreal, spiel.kern as K
st = K.modul("start"); s, ox, oy, _ = st.rahmen(); x, y, w, h = (1040, 583.88, 144, 54) if getattr(K, "_ap_knopf", "") == "play" else st.STORY_EL["prolog"]
if not hasattr(st, "_maus_echt"): st._maus_echt = st.maus
st.maus = lambda S: ((x + w / 2) * s + ox, (y + h / 2) * s + oy); t = [0]
def _kl(dt):
    t[0] += 1
    if t[0] == 5: K.TEST["tasten"].add("LeftMouseButton")
    if t[0] == 12: K.TEST["tasten"].discard("LeftMouseButton")
    if t[0] == 30: st.maus = st._maus_echt; unreal.unregister_slate_post_tick_callback(h_)
h_ = unreal.register_slate_post_tick_callback(_kl); print("Klick auf", getattr(K, "_ap_knopf", "prolog"))
