# GameMode mit BP_FigurSpieler anlegen und auf /Game/Maps/Kroepcke setzen (nur World Settings, danach speichern)
import unreal
eal = unreal.EditorAssetLibrary; BEL = unreal.BlueprintEditorLibrary
p = "/Game/Figuren/_Basis/BP_FigurenSpielmodus"
if eal.does_asset_exist(p):
    gm = eal.load_asset(p)
else:
    f = unreal.BlueprintFactory(); f.set_editor_property("parent_class", unreal.GameModeBase)
    gm = unreal.AssetToolsHelpers.get_asset_tools().create_asset("BP_FigurenSpielmodus", "/Game/Figuren/_Basis", unreal.Blueprint, f)
BEL.compile_blueprint(gm)
cdo = unreal.get_default_object(BEL.generated_class(gm))
cdo.set_editor_property("default_pawn_class", BEL.generated_class(eal.load_asset("/Game/Figuren/_Basis/BP_FigurSpieler")))
BEL.compile_blueprint(gm)
eal.save_loaded_asset(gm)
les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
print("Karte", world.get_path_name())
if "/Game/Maps/Kroepcke" in world.get_path_name():
    ws = world.get_world_settings()
    ws.set_editor_property("default_game_mode", BEL.generated_class(gm))
    print("GameMode gesetzt:", ws.get_editor_property("default_game_mode").get_name(), "gespeichert:", les.save_current_level())
else:
    print("ACHTUNG: andere Karte offen, GameMode nicht gesetzt")
ps = [a for a in unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors() if isinstance(a, unreal.PlayerStart)]
print("PlayerStart", [(a.get_actor_label(), a.get_actor_location()) for a in ps])
