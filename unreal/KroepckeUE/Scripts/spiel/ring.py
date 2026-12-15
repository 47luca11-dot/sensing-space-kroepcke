# Ringkacheln zur Laufzeit: jede Detailkachel ist eine eigene Karte /Game/Maps/Ring/R_<k> (kachel_bau.py) und wird nach Entfernung der Figur
# nachgeladen bzw. entladen. Die leichte Stadtfassung (/Game/Maps/Ring/Fernstadt, fern_bau.py) ist immer da; eine Zelle (Tag "Fern_<k>")
# wird mit Kollision ausgeblendet, solange ihre Detailkachel sichtbar ist.
import unreal, os, re, time
K = None
R = {}
IM_KERN = {"k_172_-344"}             # diese Detailkachel liegt noch in der Kernkarte: leichte Haeuser dort immer aus
LADEN, ENTLADEN, MAXK = 55.0, 100.0, 2      # m Abstand Figur <-> Kachelquadrat; hoechstens MAXK Detailkacheln (3.12.: 110 m lud drei, Grafikspeicher 8 GB voll, Absturz)


DETAIL = False      # 3.12. 08:12: nachladende Detailkacheln AUS (Laden haengt > 100 s, an drei Stellen ~14 fps, Opernkachel mit falschen Materialien); True = wieder an


def _karte(S, pfad):
    r = unreal.LevelStreamingDynamic.load_level_instance(S["welt"], pfad, unreal.Vector(0, 0, 0), unreal.Rotator(0, 0, 0))
    return r[0] if isinstance(r, tuple) else r


def start(S):
    R.clear(); d = os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_content_dir()), "Maps", "Ring"); k = {}
    for f in (os.listdir(d) if DETAIL and os.path.isdir(d) else []):
        m = re.match(r"R_k_(m?\d+)_(m?\d+)\.umap$", f)
        if m: x, z = (int(v.replace("m", "-")) for v in m.groups()); k["k_%d_%d" % (x, z)] = dict(x=x, z=z, pfad="/Game/Maps/Ring/" + f[:-5], ls=None, sicht=False)
    fs = _karte(S, "/Game/Maps/Ring/Fernstadt") if os.path.exists(os.path.join(d, "Fernstadt.umap")) else None
    R.update(k=k, fern={}, fs=fs, t=0.0); K.log("Ring", len(k), "Kachelkarten, Fernstadt", bool(fs))


def abstand(e, x, y):
    return (max(0.0, abs(x - e["x"]) - 86) ** 2 + max(0.0, abs(y - e["z"]) - 86) ** 2) ** 0.5


def fern_sammeln(S):
    for a in unreal.GameplayStatics.get_all_actors_with_tag(S["welt"], "FernStadt"):
        for t in a.tags:
            if str(t).startswith("Fern_k_"): R["fern"].setdefault(str(t)[5:], []).append(a)
    if R["fern"]: K.log("Fernstadt da,", len(R["fern"]), "Zellen")
    for n, e in R["k"].items(): fern_zeigen(n, not e["sicht"])
    for n in IM_KERN - set(R["k"]):
        for a in R["fern"].get(n, []):
            c = a.get_component_by_class(unreal.StaticMeshComponent); m = c.static_mesh if c else None
            if m and m.get_name().startswith("fern_k"): a.set_actor_hidden_in_game(True); a.set_actor_enable_collision(False)


def fern_zeigen(n, an):
    for a in R["fern"].get(n, []):
        if unreal.SystemLibrary.is_valid(a): a.set_actor_hidden_in_game(not an); a.set_actor_enable_collision(an)


def tick(S, dt):
    jetzt = time.time()
    if not R or jetzt - R["t"] < 0.4: return
    R["t"] = jetzt; p = S["pawn"].get_actor_location(); x, y = p.x / 100, p.y / 100
    if R["fs"] and not R["fern"] and R["fs"].is_level_visible(): fern_sammeln(S)
    laeuft = False; da_n = [(abstand(e, x, y), n) for n, e in R["k"].items() if e["ls"] is not None]
    for n, e in R["k"].items():
        if e["ls"] is None: continue
        da = e["ls"].is_level_visible()
        if da != e["sicht"]: e["sicht"] = da; fern_zeigen(n, not da)
        if not da: laeuft = True
        if da and abstand(e, x, y) > ENTLADEN:
            fern_zeigen(n, True); e["ls"].set_is_requesting_unload_and_removal(True); e["ls"] = None; e["sicht"] = False; K.log("Ring entladen", n)
    if laeuft: return                    # immer nur eine Kachel gleichzeitig laden
    soll = sorted((abstand(e, x, y), n) for n, e in R["k"].items() if e["ls"] is None)
    if soll and soll[0][0] < LADEN and len(da_n) >= MAXK:      # voll: erst die fernste weg, wenn die neue deutlich naeher ist
        fern = max(da_n)
        if fern[0] > soll[0][0] + 25:
            e = R["k"][fern[1]]; fern_zeigen(fern[1], True); e["ls"].set_is_requesting_unload_and_removal(True); e["ls"] = None; e["sicht"] = False; K.log("Ring entladen (voll)", fern[1])
        return
    if soll and soll[0][0] < LADEN:
        e = R["k"][soll[0][1]]; ls = _karte(S, e["pfad"])
        if ls: e["ls"] = ls; K.log("Ring laden", soll[0][1])
        else: e["x"] = 10 ** 9; K.log("Ring FEHLT", soll[0][1])


def menue_tick(S, dt): tick(S, dt)
