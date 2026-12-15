# Haupteditor: Bolt-Roller aus Import/Roller/setzen.json in die Karte, dazu Fahrgestell, Griffhaende, Fahrer (versteckt). Wiederholbar.
# Entfernt die alten Platzhalter-E-Roller (Label MOE_R_escooter_*). Nur Kernkarte, nur wo Boden gefunden wird und nichts im Weg steht. Speichert die Karte NICHT.
def _roller_setzen():
    import unreal, json, math, time
    t0 = time.time(); V = unreal.Vector; la = unreal.load_asset; eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem); SL = unreal.SystemLibrary; TQ = unreal.TraceTypeQuery.TRACE_TYPE_QUERY1; ND = unreal.DrawDebugTrace.NONE
    W = r"C:\Users\luca\Documents\Sensing Space\Claude Code\output\hannover\unreal\KroepckeUE\Import\Roller\setzen.json"; D = [m for m in json.load(open(W)) if m.get("kern")]; w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    alle = eas.get_all_level_actors(); weg = [a for a in alle if str(a.get_folder_path()) == "Roller" or a.get_actor_label().startswith(("MOE_R_escooter", "MOE_escooter"))]
    n_alt = sum("escooter" in a.get_actor_label() for a in weg); tot = set(weg); alle = [a for a in alle if a not in tot]
    for a in weg: eas.destroy_actor(a)
    ign = [a for a in alle if str(a.get_folder_path()) == "Baeume" or str(a.get_folder_path()).startswith(("Spiel_Laufzeit", "Tauben")) or a.get_actor_label().startswith("MOE_")]
    def boden(x, z):
        """oberste begehbare Flaeche ueber dem Fuellboden (Pflaster) -> (Hoehe cm, Normale z)"""
        ig = list(ign); last = None
        for _ in range(14):
            h = SL.line_trace_single(w, V(x * 100, z * 100, 6000), V(x * 100, z * 100, -3000), TQ, True, ig, ND, True)
            if not h: return last[:2] if last and last[2] == "Landscape" else None
            t = h.to_tuple(); a = t[9]; zz = t[4].z
            if a is None: return None
            if str(a.get_folder_path()) == "Fuellboden": return (last[0], last[1]) if last and last[0] - zz < 60 else (zz + 1.5, t[7].z)
            last = (zz, t[7].z, a.get_class().get_name()); ig.append(a)
        return None
    def platz(x, z, h, yaw):
        c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw)); P = lambda u, v, q: V(x * 100 + c * u - s * v, z * 100 + s * u + c * v, h + q)
        L = [(P(-75, 0, 45), P(75, 0, 45)), (P(30, -32, 112), P(30, 32, 112)), (P(-60, -22, 30), P(60, 22, 30)), (P(-60, 22, 30), P(60, -22, 30)), (P(0, 0, 170), P(0, 0, 25)), (P(70, 0, 110), P(-40, 0, 110))]
        for a, b in L:
            for p, q in ((a, b), (b, a)):
                r = SL.line_trace_single(w, p, q, TQ, True, [], ND, True)
                if r and r.to_tuple()[0]: return r.to_tuple()[9].get_actor_label() if r.to_tuple()[9] else "?"
        return None
    def setze(m, ort, rot, tags, label, versteckt=False):
        a = eas.spawn_actor_from_object(m, ort, rot); a.set_actor_label(label); a.set_folder_path("Roller"); a.tags = tags
        if isinstance(a, unreal.StaticMeshActor): a.static_mesh_component.set_mobility(unreal.ComponentMobility.MOVABLE)
        if versteckt: a.set_actor_hidden_in_game(True); a.set_actor_enable_collision(False)
        return a
    M = {k: la("/Game/Roller/SM_Roller_Park_" + k) for k in "AB"}; n = kb = kp = 0; gr = {}; belegt = {}
    for i, m in enumerate(D):
        c, s = math.cos(math.radians(m["yaw"])), math.sin(math.radians(m["yaw"])); x, z = m["x"], m["z"]
        bv, bh, bm = boden(x + c * .45, z + s * .45), boden(x - c * .45, z - s * .45), boden(x, z)
        if not (bv and bh and bm) or min(bv[1], bh[1]) < .9 or abs(bv[0] - bh[0]) > 12: kb += 1; continue
        h = (bv[0] + bh[0]) / 2; g = platz(x, z, h, m["yaw"])
        if g: kp += 1; belegt[g] = belegt.get(g, 0) + 1; continue
        pitch = math.degrees(math.atan2(bv[0] - bh[0], 90))
        setze(M[m["var"]], V(x * 100, z * 100, h), unreal.Rotator(roll=0, pitch=pitch, yaw=m["yaw"]), ["SpielRoller"] + (["Lenker_24"] if m["var"] == "B" else []), "Roller_%s_%03d" % (m["grp"], i)); n += 1; gr[m["grp"]] = gr.get(m["grp"], 0) + 1
    for t in ("Rahmen", "Lenker", "Gabel", "Rad_v", "Rad_h", "Staender", "Bremse_L", "Bremse_R", "Gas"): setze(la("/Game/Roller/SM_Roller_" + t), V(0, 0, -2500), unreal.Rotator(), ["RollerTeil_" + t], "RollerTeil_" + t, True)
    for t in ("zu_L", "zu_R", "brems_L", "brems_R"): setze(la("/Game/Roller/SM_Griffhand_" + t), V(0, 0, -2500), unreal.Rotator(), ["RollerTeil_Hand_" + t], "RollerTeil_Hand_" + t, True)
    setze(la("/Game/Roller/BP_RollerFahrer"), V(0, 0, -2500), unreal.Rotator(), ["RollerFahrer"], "RollerFahrer", True)
    print("Roller gesetzt", n, "ohne Boden", kb, "kein Platz", kp, dict(sorted(belegt.items(), key=lambda q: -q[1])[:12]), "alte Platzhalter weg", n_alt, "Gruppen", gr, "%.0f s" % (time.time() - t0))
_roller_setzen()
