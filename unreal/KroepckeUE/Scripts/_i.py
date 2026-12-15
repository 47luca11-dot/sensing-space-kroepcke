import unreal, collections
c=collections.Counter(); near=[]
for a in unreal.EditorLevelLibrary.get_all_level_actors():
    c[str(a.get_folder_path())]+=1
    l=a.get_actor_location()
    if abs(l.x)<3000 and abs(l.y)<3000 and isinstance(a,unreal.StaticMeshActor): near.append(a.get_actor_label())
print(c.most_common(30)); print(len(near), near[:60])
