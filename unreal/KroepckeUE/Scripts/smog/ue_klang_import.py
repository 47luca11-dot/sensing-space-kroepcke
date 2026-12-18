# Commandlet: Scripts/sound/fertig/smog_*.wav -> /Game/Spiel/Klang/S_smog_*
import unreal, os, glob
H = r"C:\Users\luca\Documents\Sensing Space\Claude Code\output\hannover\unreal\KroepckeUE\Scripts\sound\fertig"; at = unreal.AssetToolsHelpers.get_asset_tools(); eal = unreal.EditorAssetLibrary; n = 0; F = glob.glob(os.path.join(H, "smog_*.wav"))
for f in F:
    t = unreal.AssetImportTask(); t.filename = f; t.destination_path = "/Game/Spiel/Klang"; t.destination_name = "S_" + os.path.basename(f)[:-4]; t.automated = True; t.save = False; t.replace_existing = True; at.import_asset_tasks([t])
    s = unreal.load_asset("/Game/Spiel/Klang/" + t.destination_name); s.set_editor_property("looping", "brummen" in f); n += bool(eal.save_loaded_asset(s, False))
open(os.path.join(H, "..", "..", "..", "Saved", "smog_klang.txt"), "w").write("%d von %d" % (n, len(F)))
