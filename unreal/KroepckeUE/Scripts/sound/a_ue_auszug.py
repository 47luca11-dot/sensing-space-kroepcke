# Holt die eingebetteten WAV-Originale aus SoundWave-.uassets der UE-Installation (Engine-Plugin NetworkPredictionExtras)
import glob, os, struct
E5 = r"C:\Program Files\Epic Games\UE_5.8\Engine"
NAMEN = ["Footstep_Metal_Catwalk_Land01", "Footstep_Metal_Catwalk_Land03", "Footstep_Metal_Catwalk_Land05", "Footstep_Rock_Land01",
         "Smash_CarImpactBridge", "Smash_MetalTowerFall_Spark", "Steam_Loop01", "Steam_Loop02", "Steam_Loop03", "steam_burst04",
         "Tank_Loop1", "Tank_Loop2", "Tank_Loop3", "SFX_Flame_01", "SFX_Missle_Loop_01", "VendingMachine_Fail", "Brumak_RocketInAir02"]
Z = os.path.join(os.path.dirname(os.path.abspath(__file__)), "quelle_ue"); os.makedirs(Z, exist_ok=True)
for f in glob.glob(E5 + r"\Plugins\Runtime\NetworkPredictionExtras\Content\Audio\**\*.uasset", recursive=True):
    n = os.path.basename(f)[:-7]
    if n not in NAMEN: continue
    b = open(f, "rb").read(); i = b.find(b"RIFF"); l = struct.unpack("<I", b[i + 4:i + 8])[0] + 8
    open(os.path.join(Z, n + ".wav"), "wb").write(b[i:i + l])
