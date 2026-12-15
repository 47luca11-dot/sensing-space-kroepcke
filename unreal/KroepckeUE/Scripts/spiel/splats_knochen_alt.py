# ALTER Stand (bis 2.12.): Knochen-Splat-Sätze (starre StaticMeshActors je Knochen). Zum Zurückschalten nach splats.py kopieren.
import unreal
K = None
SP = {}
STANDARD = True          # Splats an, wenn für die Figur vorhanden


def start(S):
    SP.clear(); SP.update(an=STANDARD, figur=None, saetze={})
    for a in unreal.GameplayStatics.get_all_actors_with_tag(S["welt"], "SpielSplat"):
        fig = bone = None
        for t in a.tags:
            t = str(t)
            if t.startswith("SplatFig_"): fig = t[9:]
            elif t.startswith("SplatBone_"): bone = t[10:]
        a.set_actor_enable_collision(False); a.static_mesh_component.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
        if fig and bone: SP["saetze"].setdefault(fig, []).append((a, bone))
    K.log("Splats", {k: len(v) for k, v in SP["saetze"].items()})


def _material(S, fig, an):
    la = unreal.load_asset
    m = S["mesh"]
    mi_s = la("/Game/Figuren/_Splat/MI_%s_Splat" % fig); mi_n = la("/Game/Figuren/%s/MI_%s" % (fig, fig))
    if not mi_s or not mi_n: return
    for i, mt in enumerate(m.get_materials()):
        if mt and mt.get_name() in ("MI_" + fig, "MI_%s_Splat" % fig): m.set_material(i, mi_s if an else mi_n)


def anwenden(S):
    fig = S["figur"]; menue = bool(S.get("menue"))
    if SP.get("figur") not in (None, fig):          # Figurwechsel: Material-Overrides der alten Figur lösen
        for i in range(S["mesh"].get_num_materials()): S["mesh"].set_material(i, None)
    for f, liste in SP["saetze"].items():
        zeigen = SP["an"] and f == fig and not menue
        for a, bone in liste:
            if zeigen and SP.get("haengt", {}).get(a.get_name()) != S["mesh"].get_path_name():
                a.attach_to_component(S["mesh"], bone, unreal.AttachmentRule.SNAP_TO_TARGET, unreal.AttachmentRule.SNAP_TO_TARGET,
                                      unreal.AttachmentRule.SNAP_TO_TARGET, False)
                SP.setdefault("haengt", {})[a.get_name()] = S["mesh"].get_path_name()
            a.set_actor_hidden_in_game(not zeigen)
    if fig in SP["saetze"]: _material(S, fig, SP["an"] and not menue)
    SP["figur"] = fig; SP["menue"] = menue


def tick(S, dt):
    if K.gedrueckt("V"):
        SP["an"] = not SP["an"]
        K.toast("FIGUR: " + ("SCAN-SPLATS" if SP["an"] else "MESH") + ("" if S["figur"] in SP["saetze"] else " (für diese Figur nur Mesh)"), 2.0)
        anwenden(S)
    elif SP.get("figur") != S["figur"] or SP.get("menue") != bool(S.get("menue")):
        anwenden(S)
