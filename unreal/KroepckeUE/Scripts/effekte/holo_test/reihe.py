import unreal, time, json, sys, spiel.kern as K, spiel.holo as H, spiel.splats as SP, spiel.scan as SC
S = K.S; W = S["welt"]; dm = sys.modules.get("spiel.drohnen")
cmd = lambda c: unreal.SystemLibrary.execute_console_command(W, c)
def brille(an):
    if (SC.SC.get("brille_ziel", 0) > .5) != an: K.TEST["einmal"].add("N")
def holo(an):
    if bool(SP.SP.get("holo")) != an: K.TEST["einmal"].add("ö")
def lidar(an): SC.SC["punkte"].set_actor_hidden_in_game(not an)
def kaps(an):
    for a in H.HO.get("pkt") or []:
        if a.actor_has_tag("HoloKapseln"): a.set_actor_hidden_in_game(not an)
def dro(an):
    if dm: dm.D["an"] = an
    K.TEST["unsichtbar"] = True
def budget(n): cmd("r.LidarPointBudget %d" % n)
def scan(): K.TEST["einmal"].add("F")
FOLGE = [("normal", lambda: (holo(False), brille(False), dro(False))),
 ("brille_1M", lambda: (brille(True), budget(1000000))), ("brille_6M", lambda: budget(6000000)), ("brille_300k", lambda: budget(300000)),
 ("brille_ohne_lidar", lambda: lidar(False)), ("brille_ohne_lidar_kapseln", lambda: kaps(False)), ("brille_kapseln_drohnen", lambda: (kaps(True), dro(True))),
 ("brille_1M_drohnen", lambda: (lidar(True), budget(1000000))), ("normal2", lambda: (brille(False), dro(False))), ("holo", lambda: holo(True)), ("holo_scan", scan), ("normal3", lambda: holo(False))]
_w = {}
def cv(n, aus):
    L = unreal.SystemLibrary
    if aus: _w[n] = L.get_console_variable_int_value(n)
    cmd("%s %d" % (n, 0 if aus else _w[n]))
for n_ in ("r.Lumen.DiffuseIndirect.Allow", "r.Lumen.Reflections.Allow", "r.VolumetricFog", "r.ShadowQuality"):
    FOLGE += [("cv0 " + n_, lambda n=n_: cv(n, True)), ("cv1 " + n_, lambda n=n_: cv(n, False))]
if globals().get("NUR"): FOLGE = [f for f in FOLGE if f[0] in NUR]
M = K._reihe = dict(mu=0.0, i=-1, t=0.0, n=0, s=0.0, mx=0.0, aus={}, fertig=False)
def _f(dt):
    if M["fertig"]: return
    name = FOLGE[M["i"]][0] if M["i"] >= 0 else ""; lang = 1.0 if name.startswith("cv") else 4.0
    if 0 < M["t"] < 1.5: M["mu"] = max(M["mu"], dt)
    M["t"] += dt; vor = 1.2 if M["i"] >= 0 and FOLGE[M["i"]][0] == "holo_scan" else 1.0 if lang < 2 else 4.0
    if M["i"] >= 0 and M["t"] > vor: M["n"] += 1; M["s"] += dt; M["mx"] = max(M["mx"], dt)
    if M["i"] < 0 or M["t"] > vor + lang:
        if M["i"] >= 0: M["aus"][FOLGE[M["i"]][0]] = [round(1000 * M["s"] / max(M["n"], 1), 1), round(1000 * M["mx"], 1), round(1000 * M["mu"], 1)]
        M["i"] += 1; M.update(mu=0.0, t=0.0, n=0, s=0.0, mx=0.0)
        if M["i"] >= len(FOLGE):
            M["fertig"] = True; unreal.unregister_slate_post_tick_callback(M["h"]); json.dump(M["aus"], open(K.PROJ + "/Saved/_reihe.json", "w")); return
        FOLGE[M["i"]][1]()
M["h"] = unreal.register_slate_post_tick_callback(_f); print("reihe", len(FOLGE))
