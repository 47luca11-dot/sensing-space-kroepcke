import unreal, json
T=[]
for a in unreal.EditorLevelLibrary.get_all_level_actors():
    if str(a.get_folder_path())=="Baeume":
        l=a.get_actor_location(); T.append([round(l.x/100,2), round(l.z/100,2), round(l.y/100,2)])
json.dump(T, open(r"C:\Users\luca\Documents\Sensing Space\Claude Code\output\hannover\unreal\KroepckeUE\Import\moebel\baeume_ue.json","w"))
print(len(T))
