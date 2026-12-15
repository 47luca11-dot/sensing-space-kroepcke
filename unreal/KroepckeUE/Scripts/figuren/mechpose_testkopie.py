"""NUR TEST: Kopien /Game/Figuren/_Test/BP_FigurSpielerMech (+MechPose) und BP_FigurenSpielmodusMech (Pawn = Kopie),
solange der gemeinsame Editor BP_FigurSpieler sperrt. Spiel starten mit ?game=/Game/Figuren/_Test/BP_FigurenSpielmodusMech.BP_FigurenSpielmodusMech_C
Wieder löschen, sobald mechpose_komponente.py im Original gelaufen ist."""
import unreal
EAL = unreal.EditorAssetLibrary
for alt, neu in (("/Game/Figuren/_Basis/BP_FigurSpieler", "/Game/Figuren/_Test/BP_FigurSpielerMech"),
                 ("/Game/Figuren/_Basis/BP_FigurenSpielmodus", "/Game/Figuren/_Test/BP_FigurenSpielmodusMech")):
    if not EAL.does_asset_exist(neu): EAL.duplicate_asset(alt, neu)
bp = unreal.load_asset("/Game/Figuren/_Test/BP_FigurSpielerMech")
sds = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem); BFL = unreal.SubobjectDataBlueprintFunctionLibrary
namen = {str(BFL.get_variable_name(BFL.get_data(h))): h for h in sds.k2_gather_subobject_data_for_blueprint(bp)}
if "MechPose" not in namen:
    h, f = sds.add_new_subobject(unreal.AddNewSubobjectParams(parent_handle=namen["CapsuleComponent"], new_class=unreal.PoseableMeshComponent, blueprint_context=bp))
    sds.rename_subobject(h, unreal.Text("MechPose"))
    BFL.get_object(BFL.get_data(h)).set_editor_property("visible", False)
unreal.BlueprintEditorLibrary.compile_blueprint(bp)
gm = unreal.load_asset("/Game/Figuren/_Test/BP_FigurenSpielmodusMech")
cdo = unreal.get_default_object(gm.generated_class())
cdo.set_editor_property("default_pawn_class", bp.generated_class())
unreal.BlueprintEditorLibrary.compile_blueprint(gm)
unreal.log("MECHTEST pawn=%s save=%s %s" % (unreal.get_default_object(gm.generated_class()).get_editor_property("default_pawn_class"),
           EAL.save_loaded_asset(bp, False), EAL.save_loaded_asset(gm, False)))
