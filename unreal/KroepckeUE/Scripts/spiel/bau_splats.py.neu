# Editor-Skript: GS2-Splat-Actors (SM_GSQuads + M_GS2_<Name>) in die Karte, Ordner Spiel_Laufzeit/Splats. FIGUREN = [Name, ...]. Speichert die Karte NICHT (macht die Kachel-Sitzung).
import unreal
eal = unreal.EditorAssetLibrary; eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem); D = "/Game/Figuren/_Splat/GS2/"; n = 0
WEG = globals().get("WEG", ["Andis"])                     # alte Splat-Actors (GS1 und früher) nur dieser Figuren entfernen; Assets bleiben
ERW = globals().get("ERW", 4); LOE = []            # Regel 3.12.: erst auflisten, bei mehr als ERW Treffern abbrechen statt löschen
for a in list(eas.get_all_level_actors()):
    if str(a.get_folder_path()) not in ("Splat_Test", "Spiel_Laufzeit/Splats"): continue
    L = a.get_actor_label(); T = [str(t) for t in a.tags]
    if (globals().get("NEU_SETZEN") and "SpielSplat2" in T) or any("SplatFig_" + w in T or w.lower() in L.lower() for w in WEG): LOE.append(a)
print("zu löschen", len(LOE), [a.get_actor_label() for a in LOE][:30])
if len(LOE) > ERW: raise RuntimeError("ABBRUCH: %d Actors statt höchstens %d" % (len(LOE), ERW))
for a in LOE: eas.destroy_actor(a)
DA = [a.get_actor_label() for a in eas.get_all_level_actors()]
for NAME in FIGUREN:
    if "GS2_" + NAME in DA: print("steht schon", NAME); continue
    if not eal.does_asset_exist(D + "M_GS2_" + NAME): print("fehlt", NAME); continue
    a = eas.spawn_actor_from_class(unreal.StaticMeshActor, unreal.Vector(0, 0, -20000), unreal.Rotator(0, 0, 0)); a.set_actor_label("GS2_" + NAME); a.set_folder_path("Spiel_Laufzeit/Splats"); a.tags = ["SpielSplat2", "SplatFig_" + NAME]
    c = a.static_mesh_component; c.set_mobility(unreal.ComponentMobility.MOVABLE); c.set_static_mesh(eal.load_asset(D + "SM_GSQuads")); c.set_material(0, eal.load_asset(D + "M_GS2_" + NAME)); c.set_cast_shadow(False); c.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
    for k, v in (("affect_dynamic_indirect_lighting", False), ("affect_distance_field_lighting", False), ("visible_in_ray_tracing", False)):
        try: c.set_editor_property(k, v)
        except Exception as e: print(k, e)
    a.set_actor_enable_collision(False); a.set_actor_hidden_in_game(True); n += 1
print("GS2-Splats gesetzt", n)
