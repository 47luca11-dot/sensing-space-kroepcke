# Nur M_BahnGS neu bauen (MIs bleiben gültig), speichern, Editor beenden. BAHN_DD wie beim Level.
import unreal, os, sys, time, traceback, importlib
R = r"C:\Users\luca\Documents\Sensing Space\Claude Code\output\hannover\unreal\GS_Test"
sys.path.insert(0, R + r"\Scripts"); LOG = open(R + r"\Saved\bahn_mat_log.txt", "w", encoding="utf-8")
def log(*a): LOG.write(" ".join(str(x) for x in a) + "\n"); LOG.flush()
try:
    import bahn_mat as BM; importlib.reload(BM)
    eal = unreal.EditorAssetLibrary; DD = os.environ.get("BAHN_DD", "/Game/BahnW")
    tp = eal.load_asset(DD + "/T_Bahn_P"); tq = eal.load_asset(DD + "/T_Bahn_Q"); tl = eal.load_asset("/Game/Figuren/_Splat/GS2/T_GS2_LUT")
    log("tex", tp, tq, tl)
    t = time.time(); m = BM.bau(DD + "/M_BahnGS", tp, tq, tl)
    log("Material %.1f s" % (time.time() - t), unreal.MaterialEditingLibrary.get_statistics(m).get_editor_property("num_vertex_shader_instructions"))
    log("gespeichert", eal.save_asset(DD + "/M_BahnGS", only_if_is_dirty=False))
except Exception: log("FEHLER", traceback.format_exc())
log("ENDE"); LOG.close(); unreal.SystemLibrary.quit_editor()
