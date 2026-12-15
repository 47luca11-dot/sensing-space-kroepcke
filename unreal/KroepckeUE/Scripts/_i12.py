import unreal, collections
c=collections.Counter(); ex=[]
for a in unreal.EditorLevelLibrary.get_all_level_actors():
    for comp in a.get_components_by_class(unreal.PrimitiveComponent):
        try:
            vis=comp.get_editor_property("visible"); hig=comp.get_editor_property("hidden_in_game"); hs=comp.get_editor_property("cast_hidden_shadow"); cs=comp.get_editor_property("cast_shadow")
        except Exception: continue
        if (not vis or hig or a.is_hidden_ed()) and cs:
            c[str(a.get_folder_path())]+=1; ex.append((a.get_actor_label(), vis, hig, hs))
        if hs: c['cast_hidden_shadow:'+str(a.get_folder_path())]+=1
print(c.most_common(20)); print(ex[:15])
