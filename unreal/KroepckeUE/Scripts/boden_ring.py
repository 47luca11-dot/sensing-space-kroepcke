# Umlandboden als Ring um das Kachelgebiet statt einer durchgehenden Platte (die lag über der Passerelle).
import unreal
ell = unreal.EditorLevelLibrary; eal = unreal.EditorAssetLibrary
for a in ell.get_all_level_actors():
    if a.get_actor_label().startswith("Umland_Boden"): a.destroy_actor()
plane = eal.load_asset("/Engine/BasicShapes/Plane")        # 100 x 100 cm, Mitte im Ursprung
mi = eal.load_asset("/Game/Kroepcke/PBR/MI_Umland_Asphalt")
I, R = 25600.0, 2000000.0                                # Innenkante 256 m (Kacheln reichen bis 258 m), Außen 20 km
Z = -180.0
def stueck(name, x0, x1, y0, y1):
    a = ell.spawn_actor_from_object(plane, unreal.Vector((x0 + x1) / 2, (y0 + y1) / 2, Z))
    a.set_actor_scale3d(unreal.Vector((x1 - x0) / 100.0, (y1 - y0) / 100.0, 1))
    a.set_actor_label(name); a.set_folder_path("Umland")
    a.static_mesh_component.set_material(0, mi)
stueck("Umland_Boden_N", -R, R, -R, -I)
stueck("Umland_Boden_S", -R, R, I, R)
stueck("Umland_Boden_W", -R, -I, -I, I)
stueck("Umland_Boden_O", I, R, -I, I)
for cv in ["r.Streaming.PoolSize 3500", "r.Streaming.LimitPoolSizeToVRAM 0"]:
    unreal.SystemLibrary.execute_console_command(None, cv)
unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
print("Umland-Ring gesetzt")
