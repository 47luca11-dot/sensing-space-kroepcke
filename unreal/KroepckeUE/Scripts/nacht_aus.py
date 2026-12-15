NACHT = False
# Nacht-Licht fuer Vergleichsbilder: NACHT=True -> Sonne/Himmel aus (Werte in Saved/_nacht_backup.json), False -> zurueck.
def _nacht(an):
    import unreal, json, os
    ell = unreal.EditorLevelLibrary
    B = os.path.join(unreal.Paths.project_saved_dir(), "_nacht_backup.json")
    acts = ell.get_all_level_actors()
    sonne = [a for a in acts if isinstance(a, unreal.DirectionalLight)]; himmel = [a for a in acts if isinstance(a, unreal.SkyLight)]
    if an:
        if os.path.exists(B): print("schon Nacht"); return
        d = {"sonne": [(a.get_actor_label(), a.light_component.intensity) for a in sonne],
             "himmel": [(a.get_actor_label(), a.light_component.intensity) for a in himmel]}
        json.dump(d, open(B, "w"))
        for a in sonne: a.light_component.set_intensity(0.0)
        for a in himmel: a.light_component.set_intensity(0.02)
        print("Nacht an")
    else:
        if not os.path.exists(B): print("keine Sicherung"); return
        d = json.load(open(B)); lab = {a.get_actor_label(): a for a in acts}
        for k in ("sonne", "himmel"):
            for l, v in d[k]:
                if l in lab: lab[l].light_component.set_intensity(v)
        os.remove(B); print("Tag wieder an")
    unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
_nacht(NACHT)
