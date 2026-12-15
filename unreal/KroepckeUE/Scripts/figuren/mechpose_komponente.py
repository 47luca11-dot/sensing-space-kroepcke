"""Fügt BP_FigurSpieler eine unsichtbare PoseableMeshComponent "MechPose" hinzu (an der Kapsel).
spiel/mech_anim.py setzt darauf Mos Mech-Pose und lässt CharacterMesh0 ihr folgen (Leader-Pose).
Grund: im -game kann Python keine Komponenten registrieren. Aufruf als Kommandolauf:
UnrealEditor-Cmd.exe KroepckeUE.uproject -run=pythonscript -script=<diese Datei> -unattended -nullrhi"""
import unreal
PFAD = "/Game/Figuren/_Basis/BP_FigurSpieler"
bp = unreal.load_asset(PFAD)
sds = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem)
hs = sds.k2_gather_subobject_data_for_blueprint(bp)
BFL = unreal.SubobjectDataBlueprintFunctionLibrary
def daten(h): return BFL.get_data(h)
namen = {}
for h in hs:
    d = daten(h); namen[str(BFL.get_variable_name(d))] = h
unreal.log("MECHPOSE Komponenten: %s" % sorted(namen))
if "MechPose" in namen:
    unreal.log("MECHPOSE schon vorhanden")
else:
    eltern = namen.get("CapsuleComponent")                    # an der Kapsel: am Mesh entstünde ein Tick-Zyklus (Leader-Pose)
    p = unreal.AddNewSubobjectParams(parent_handle=eltern, new_class=unreal.PoseableMeshComponent, blueprint_context=bp)
    h, fehler = sds.add_new_subobject(p)
    unreal.log("MECHPOSE add: %s" % fehler)
    sds.rename_subobject(h, unreal.Text("MechPose"))
    obj = BFL.get_object(daten(h))
    obj.set_editor_property("visible", False)
    obj.set_editor_property("collision_enabled", unreal.CollisionEnabled.NO_COLLISION) if hasattr(obj, "collision_enabled") else None
    unreal.BlueprintEditorLibrary.compile_blueprint(bp)
    ok = unreal.EditorAssetLibrary.save_loaded_asset(bp, False)
    unreal.log("MECHPOSE gespeichert: %s" % ok)
hs = sds.k2_gather_subobject_data_for_blueprint(bp)
unreal.log("MECHPOSE danach: %s" % sorted(str(BFL.get_variable_name(daten(h))) for h in hs))
