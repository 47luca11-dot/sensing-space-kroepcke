FIGUREN=[('Luca1','bv9'),('Carlos','bv12'),('Luca2','bv10'),('Andis','andis'),('Mo','bv11')]
# Editor-Skript: Knochen-Splat-Sätze für das Spiel als versteckte Actors in die Karte (Ordner Spiel_Laufzeit/Splats).
# Laufzeit (spiel/splats.py) hängt sie an die Spielfigur. FIGUREN = [(Name, FID), ...]
import unreal, json
eal = unreal.EditorAssetLibrary; ell = unreal.EditorLevelLibrary
for a in ell.get_all_level_actors():
    if str(a.get_folder_path()) in ("Splat_Test", "Spiel_Laufzeit/Splats"): a.destroy_actor()
n = 0
for NAME, FID in FIGUREN:
    with open(r"C:\Users\luca\Documents\Sensing Space\Claude Code\output\hannover\unreal\KroepckeUE\Import\Splat\%s_knochen\liste.json" % FID) as f: liste = json.load(f)
    for bone, _ in liste:
        sm = eal.load_asset("/Game/Figuren/_Splat/%sK/SMS_%s_%s/StaticMeshes/SMS_%s_%s" % (NAME, FID, bone, FID, bone))
        a = ell.spawn_actor_from_object(sm, unreal.Vector(0, 0, -20000), unreal.Rotator(0, 0, 0))
        a.set_actor_label("Splat_%s_%s" % (NAME, bone)); a.set_folder_path("Spiel_Laufzeit/Splats")
        a.tags = ["SpielSplat", "SplatFig_" + NAME, "SplatBone_" + bone]
        c = a.static_mesh_component
        c.set_editor_property("cast_shadow", False); c.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
        c.set_mobility(unreal.ComponentMobility.MOVABLE)
        a.set_actor_enable_collision(False); a.set_actor_hidden_in_game(True); n += 1
for a in ell.get_all_level_actors():
    if str(a.get_folder_path()) == "Figuren_Vorschau": a.destroy_actor()
unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
print("Spiel-Splats gesetzt", n)
