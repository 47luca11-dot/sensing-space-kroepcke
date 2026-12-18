# Kapselstadt auf, an und zwischen den Bestandsgebäuden (15.12.2026). Zusatz-Level /Game/Prolog/L_Kapselstadt, die Karte Kroepcke bleibt unverändert
# wird im Prolog nachgeladen und ist nur in der echten Welt sichtbar (welten.WE["zustand"] == "real"). Abschalten: Saved/dachkapseln_aus.flag
import unreal, os
K = None
LEVEL = "/Game/Prolog/L_Kapselstadt"                    # seit 15.12. abends: Stapel, Fassaden, Brücken (Scripts/kapselstadt). Zurück zum alten Stand: Saved/kapselstadt_alt.flag
LEVEL_ALT = "/Game/Prolog/L_DachKapseln"
DK = {}


def start(S):
    DK.clear(); DK["aus"] = os.path.exists(os.path.join(K.PROJ, "Saved", "dachkapseln_aus.flag"))
    DK["immer"] = os.path.exists(os.path.join(K.PROJ, "Saved", "kapselstadt_immer.flag"))      # auch im normalen Spiel bei Tag zeigen


def zeigen(an):
    for a in DK.get("teile", []): a.set_actor_hidden_in_game(not an)
    for a in DK.get("block", []): a.set_actor_enable_collision(an)
    DK["an"] = an; K.log("Dachkapseln", "an" if an else "aus")


def welle(S):
    """Prolog-Ende: die grünen Lämpchen kippen ringförmig um die eigene Kolonie auf Rot"""
    DK["w_t"] = 0.0; DK["w_k"] = 0


def _led(k, farbe):
    for grp, mi in (("gruppen", "MI_LED_"), ("hof", "MI_Lichthof_")):
        m = unreal.load_asset(("/Game/Prolog/Dach/" if DK.get("alt") else "/Game/Prolog/Kapselstadt/") + mi + farbe)
        for a in DK.get(grp, {}).get(k, []):
            for c in a.get_components_by_class(unreal.InstancedStaticMeshComponent): c.set_material(0, m)


def tick(S, dt):
    if DK.get("w_t") is not None and DK.get("gruppen"):
        DK["w_t"] += dt
        while DK["w_k"] < 14 and DK["w_t"] > 0.45 + DK["w_k"] * 0.32: _led(DK["w_k"], "rot"); DK["w_k"] += 1
        if DK["w_k"] >= 14: DK["w_t"] = None
    if DK.get("aus") or DK.get("fehler"): return
    pr = K.modul("prolog"); we = K.modul("welten")
    if not pr or not we: return
    if not DK.get("ls"):
        if not pr.PR.get("pool_ls") and not DK["immer"]: return                   # erst mit dem Prolog laden
        try:
            alt = os.path.exists(os.path.join(K.PROJ, "Saved", "kapselstadt_alt.flag")) or not os.path.exists(os.path.join(K.PROJ, "Content", "Prolog", "L_Kapselstadt.umap"))
            DK["alt"] = alt
            r = unreal.LevelStreamingDynamic.load_level_instance(S["welt"], LEVEL_ALT if alt else LEVEL, unreal.Vector(0, 0, 0), unreal.Rotator(0, 0, 0))
            DK["ls"] = r[0] if isinstance(r, tuple) else r
            if not DK["ls"]: DK["fehler"] = True
            K.log("Dachkapseln laden", DK["ls"])
        except Exception as e: DK["fehler"] = True; K.log("Dachkapseln", e)
        return
    if "teile" not in DK:
        if not DK["ls"].is_level_visible(): return
        f = lambda t: list(unreal.GameplayStatics.get_all_actors_with_tag(S["welt"], t))
        DK["teile"], DK["block"] = f("DachTeil"), f("DachBlock"); DK["gruppen"] = {k: f("DachLED_%02d" % k) for k in range(14)}; DK["hof"] = {k: f("DachHOF_%02d" % k) for k in range(14)}; K.log("Dachkapseln bereit", len(DK["teile"]), len(DK["block"])); zeigen(False)
    if DK.get("w_k") and pr.PR.get("phase") == "kapsel":           # Prolog von vorn: wieder grün
        DK["w_k"] = 0; DK["w_t"] = None
        for k in range(14): _led(k, "gruen")
    an = (we.WE.get("zustand") == "real" or DK["immer"] and we.WE.get("zustand") in (None, "normal")) and pr.PR.get("phase") not in ("virtuell", "uhr", "tuer", "abmelden")      # kurze Aussetzer in NOON: Umschalten von 200.000 Teilen ruckt
    if an != DK["an"]: zeigen(an)


def sitzung_ende():
    ls = DK.get("ls"); DK.clear()
    if ls:
        try: ls.set_is_requesting_unload_and_removal(True)
        except Exception: pass
