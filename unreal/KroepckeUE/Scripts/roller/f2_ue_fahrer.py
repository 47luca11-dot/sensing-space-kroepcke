# Mini-Projekt: BP_RollerFahrer = Actor mit PoseableMeshComponent (Python kann in PIE keine Komponenten anlegen)
import unreal
p = "/Game/Roller/BP_RollerFahrer"; eal = unreal.EditorAssetLibrary
if eal.does_asset_exist(p): eal.delete_asset(p)
f = unreal.BlueprintFactory(); f.set_editor_property("parent_class", unreal.Actor); bp = unreal.AssetToolsHelpers.get_asset_tools().create_asset("BP_RollerFahrer", "/Game/Roller", unreal.Blueprint, f)
s = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem); h = s.k2_gather_subobject_data_for_blueprint(bp)[0]
q = unreal.AddNewSubobjectParams(); q.set_editor_property("parent_handle", h); q.set_editor_property("new_class", unreal.PoseableMeshComponent); q.set_editor_property("blueprint_context", bp)
nh, grund = s.add_new_subobject(q); print("Grund", grund); unreal.BlueprintEditorLibrary.compile_blueprint(bp); eal.save_loaded_asset(bp); print(bp.get_path_name())
