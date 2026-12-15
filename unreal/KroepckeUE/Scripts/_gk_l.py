import unreal
for a in unreal.EditorLevelLibrary.get_all_level_actors():
    if str(a.get_folder_path()) in ("Splat_Test", "Figuren_Vorschau") or "GS_" in a.get_actor_label():
        c = a.get_component_by_class(unreal.SkinnedMeshComponent) or a.get_component_by_class(unreal.StaticMeshComponent)
        m = c.get_skinned_asset() if isinstance(c, unreal.SkinnedMeshComponent) else (c.static_mesh if c else None)
        print(a.get_actor_label(), str(a.get_folder_path()), a.get_attach_parent_actor().get_actor_label() if a.get_attach_parent_actor() else None, m.get_name() if m else None)
