# Mini-Projekt: Testgelaende (Ebene, 10-cm-Bordstein, Rampe, Wand, Poller) mit Fahrgestell, Fahrer und zwei geparkten Rollern
import unreal
les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem); eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem); la = unreal.load_asset
import time; LV = "/Game/L_T%d" % time.time(); print("neu", les.new_level(LV)); V = unreal.Vector; RO = unreal.Rotator
MG = la("/Game/Roller/M_TestGrau")
if not MG:
    MG = unreal.AssetToolsHelpers.get_asset_tools().create_asset("M_TestGrau", "/Game/Test", unreal.Material, unreal.MaterialFactoryNew()) if not la("/Game/Test/M_TestGrau") else la("/Game/Test/M_TestGrau"); ML_ = unreal.MaterialEditingLibrary; ML_.delete_all_material_expressions(MG); kk = ML_.create_material_expression(MG, unreal.MaterialExpressionConstant3Vector, -200, 0); kk.set_editor_property("constant", unreal.LinearColor(.12, .12, .125, 1)); ML_.connect_material_property(kk, "", unreal.MaterialProperty.MP_BASE_COLOR); ML_.recompile_material(MG)
def box(x, y, z, sx, sy, sz, pitch=0, yaw=0, n="Box"):
    a = eas.spawn_actor_from_object(la("/Engine/BasicShapes/Cube"), V(x, y, z), RO(roll=0, pitch=pitch, yaw=yaw)); a.static_mesh_component.set_material(0, MG); a.set_actor_scale3d(V(sx, sy, sz)); a.set_actor_label(n); return a
box(0, 0, -50, 400, 400, 1, n="Asphalt"); box(6000, 1500, 5, 20, 20, .1, n="Bordstein"); box(9000, 0, 40, 10, 10, 1, pitch=8, n="Rampe"); box(12000, 0, 150, .3, 40, 3, n="Wand"); box(3000, 260, 50, .2, .2, 1, n="Poller")
mt = la("/Engine/EngineMaterials/DefaultMaterial")
sl = eas.spawn_actor_from_class(unreal.DirectionalLight, V(0, 0, 500), RO(roll=0, pitch=-38, yaw=190)); sl.light_component.set_mobility(unreal.ComponentMobility.MOVABLE); sl.light_component.set_intensity(5)
eas.spawn_actor_from_class(unreal.SkyAtmosphere, V(0, 0, 0)); k = eas.spawn_actor_from_class(unreal.SkyLight, V(0, 0, 300)); k.light_component.set_mobility(unreal.ComponentMobility.MOVABLE); k.light_component.set_editor_property("real_time_capture", True)
pp = eas.spawn_actor_from_class(unreal.PostProcessVolume, V(0, 0, 0)); pp.set_editor_property("unbound", True); s = pp.get_editor_property("settings"); s.set_editor_property("override_auto_exposure_method", True); s.set_editor_property("auto_exposure_method", unreal.AutoExposureMethod.AEM_MANUAL); s.set_editor_property("override_auto_exposure_bias", True); s.set_editor_property("auto_exposure_bias", 12.2); pp.set_editor_property("settings", s)
eas.spawn_actor_from_class(unreal.PlayerStart, V(-150, 140, 100), RO())
w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world(); gm = unreal.load_class(None, "/Game/Figuren/_Basis/BP_FigurenSpielmodus.BP_FigurenSpielmodus_C"); w.get_world_settings().set_editor_property("default_game_mode", gm); print("GM", gm)
def setze(m, x, y, yaw, tags, versteckt=False, z=0):
    a = eas.spawn_actor_from_object(la("/Game/Roller/" + m), V(x, y, z), RO(roll=0, pitch=0, yaw=yaw)); a.static_mesh_component.set_mobility(unreal.ComponentMobility.MOVABLE); a.tags = tags
    if versteckt: a.set_actor_hidden_in_game(True); a.set_actor_enable_collision(False)
    a.set_folder_path("Roller"); return a
setze("SM_Roller_Park_A", 0, 0, 0, ["SpielRoller"]); setze("SM_Roller_Park_B", -300, -160, 12, ["SpielRoller", "Lenker_24"])
for t in ("Rahmen", "Lenker", "Gabel", "Rad_v", "Rad_h", "Staender", "Bremse_L", "Bremse_R", "Gas"): setze("SM_Roller_" + t, 0, 0, 0, ["RollerTeil_" + t], True, -900)
for t in ("zu_L", "zu_R", "brems_L", "brems_R"): setze("SM_Griffhand_" + t, 0, 0, 0, ["RollerTeil_Hand_" + t], True, -900)
a = eas.spawn_actor_from_object(la("/Game/Roller/BP_RollerFahrer"), V(0, 0, -900)); a.tags = ["RollerFahrer"]; a.set_folder_path("Roller"); b = eas.spawn_actor_from_class(unreal.SceneCapture2D, V(0, 0, 200)); b.tags = ["SpielAufnahme"]; les.save_current_level(); print("Level ok")
