import unreal
S = r"C:\Users\luca\Documents\Sensing Space\Claude Code\unreal\KroepckeUE\Scripts\figuren"
eal = unreal.EditorAssetLibrary
# Knoten-IDs suchen
exec(open(S + r"\ue_bp_tools.py", encoding="utf-8").read())
p = "/Game/Figuren/_Basis/BP_Figur"
bpc = eal.load_asset(p) if eal.does_asset_exist(p) else BlueprintTools.create("/Game/Figuren/_Basis", "BP_Figur", unreal.Character)
eg = unreal.BlueprintEditorLibrary.find_event_graph(bpc)
for k in ["Tick", "GetPlayerController", "IsInputKeyDown", "WasInputKeyJustPressed", "GetInputMouseDelta", "AddControllerYawInput", "AddControllerPitchInput",
          "GetControlRotation", "GetForwardVector", "GetRightVector", "AddMovementInput", "Jump", "MaxWalkSpeed", "GetVelocity", "VectorLength", "SetBlendSpacePosition",
          "GetSingleNodeInstance", "SetSkeletalMeshAsset", "SetAnimation", "Play", "MakeVector", "MakeRotator", "BreakRotator", "Select", "GetCharacterMovement", "GetMesh", "BeginPlay", "IsFalling"]:
    try:
        r = BlueprintTools.find_node_types(eg, k)
        print("ID", k, "->", [x for x in r][:6])
    except Exception as e:
        print("ID", k, "FEHLER", str(e)[:200])
print("DSLDOC", BlueprintTools.get_graph_dsl_docs()[:50])
