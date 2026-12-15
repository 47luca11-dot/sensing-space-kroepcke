# Ausrüstung ins Level: 4 Trage-Actors (SkeletalMeshActor, an der Figur per Leader-Pose) + Fundstücke an Orten der Stadt.
# Läuft im Editor (nicht in PIE). Ordner Spiel_Laufzeit. Erneut ausführen ersetzt die alten Actors.
# Fundorte (Browser-Meter wie manifest.json labels, UE = ×100; Höhe per Strahl von oben -> Boden bzw. Dach):
import unreal
if unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).is_in_play_in_editor():
    raise SystemExit("PIE läuft – erst beenden")
eal = unreal.EditorAssetLibrary
ues = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem); eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
welt = ues.get_editor_world()
FUNDE = {
    "brille":   [(8.0, -6.0)],     # gleich am Kröpcke, nahe der Uhr: erstes Stück
    "grappler": [(30.0, 5.0)],     # vor dem Café-Kröpcke-Pavillon (Straßenniveau)
    "federn":   [(-55.0, -6.0)],   # Georgstraße, Straßenmitte (frei geprüft)
    "duesen":   [(-20.0, 70.0)],   # auf dem Dach des Kröpcke-Centers (nur mit Grappler erreichbar)
}
SCHWEBE = 95.0                     # cm über Grund

for a in eas.get_all_level_actors():
    if a.actor_has_tag("SpielAusruestung") or a.actor_has_tag("SpielFund"):
        eas.destroy_actor(a)


def boden(x, y):
    hit = unreal.SystemLibrary.line_trace_single(welt, unreal.Vector(x, y, 20000), unreal.Vector(x, y, -3000),
                                                 unreal.TraceTypeQuery.ECC_VISIBILITY, True, [], unreal.DrawDebugTrace.NONE, True)
    if hit is None: return None
    t = hit.to_tuple()
    return t[4].z if t[0] else None


sk0 = eal.load_asset("/Game/Ausruestung/Luca1/SK_Aus_Brille_Luca1")
for t in ("brille", "grappler", "duesen", "federn"):
    sk = eal.load_asset("/Game/Ausruestung/Luca1/SK_Aus_%s_Luca1" % t.capitalize()) or sk0
    a = eas.spawn_actor_from_class(unreal.SkeletalMeshActor, unreal.Vector(0, 0, -10000))
    a.set_actor_label("Aus_Trage_" + t); a.set_folder_path("Spiel_Laufzeit")
    a.tags = ["SpielAusruestung", "Aus_" + t]
    c = a.get_component_by_class(unreal.SkeletalMeshComponent)
    if sk: c.set_skeletal_mesh_asset(sk)
    c.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
    c.set_editor_property("cast_shadow", True)
    a.set_actor_hidden_in_game(True)
    sm = eal.load_asset("/Game/Ausruestung/Fund/SM_Aus_%s" % t.capitalize())
    for i, (bx, by) in enumerate(FUNDE[t]):
        x, y = bx * 100, by * 100
        z = boden(x, y)
        if z is None: print("kein Boden", t, bx, by); z = 0.0
        f = eas.spawn_actor_from_class(unreal.StaticMeshActor, unreal.Vector(x, y, z + SCHWEBE))
        f.set_actor_label("Aus_Fund_%s_%d" % (t, i)); f.set_folder_path("Spiel_Laufzeit")
        f.tags = ["SpielFund", "Fund_" + t]
        mc = f.static_mesh_component
        if sm: mc.set_static_mesh(sm)
        mc.set_mobility(unreal.ComponentMobility.MOVABLE)
        mc.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
        # Lichtschein unter dem Fundstück
        l = eas.spawn_actor_from_class(unreal.PointLight, unreal.Vector(x, y, z + 40))
        l.set_actor_label("Aus_Fund_%s_%d_Licht" % (t, i)); l.set_folder_path("Spiel_Laufzeit")
        l.tags = ["SpielFund", "FundLicht_" + t]
        lc = l.point_light_component
        lc.set_intensity(1800.0); lc.set_light_color(unreal.LinearColor(0.5, 0.85, 1.0, 1.0)); lc.set_attenuation_radius(260.0)
        lc.set_editor_property("intensity_units", unreal.LightUnits.CANDELAS); lc.set_intensity(60.0)
        lc.set_mobility(unreal.ComponentMobility.MOVABLE)
        print("Fund", t, (bx, by), "Boden z", round(z, 1))
unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()   # nur dieses Level, nicht fremde offene Änderungen
print("Level: Ausrüstung gesetzt")
