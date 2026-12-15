import unreal
eal = unreal.EditorAssetLibrary; n = 0
for ap in eal.list_assets("/Game/Kroepcke", recursive=True, include_folder=False):
    if "/StaticMeshes/" not in ap or "/Baeume/" in ap: continue
    m = eal.load_asset(ap)
    if not isinstance(m, unreal.StaticMesh): continue
    bs = m.get_editor_property("body_setup")
    if bs is None: continue
    bs.set_editor_property("collision_trace_flag", unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
    m.set_editor_property("body_setup", bs)
    eal.save_loaded_asset(m); n += 1
for a in unreal.EditorLevelLibrary.get_all_level_actors():
    if isinstance(a, unreal.StaticMeshActor) and not str(a.get_folder_path()).startswith(("Spiel_Laufzeit", "Moebel_Ring")):
        c = a.static_mesh_component
        if str(a.get_folder_path()) == "Baeume":
            c.set_collision_profile_name("NoCollision")
        else:
            c.set_collision_profile_name("BlockAll")
unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
print("Kollision gesetzt:", n)
