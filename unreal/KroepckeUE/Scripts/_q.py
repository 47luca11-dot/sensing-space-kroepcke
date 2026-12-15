def _q():
    import unreal
    from collections import Counter
    C=Counter()
    for a in unreal.EditorLevelLibrary.get_all_level_actors():
        f=str(a.get_folder_path())
        if f.startswith("Kachel") or f in ("Fuellboden","Unterlage","Umland","Fernmodell") : C[f]+=1
        if f=="Fuellboden": print(a.get_actor_label())
        if "mland" in a.get_actor_label() or "FernM" in a.get_actor_label(): C["LABEL "+a.get_actor_label()[:24]]+=1
    print(dict(C))
_q()
