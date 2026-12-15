# läuft im Mini-Projekt Prolog_Bau (-ExecCmds "py prolog_bau.py"): baut Prolog-Assets, schreibt Log, beendet den Editor.
# Welches Skript: Saved/prolog_skript.txt (Standard ue_prolog_assets.py; bau.ps1 pool -> ue_prolog_pool.py)
import unreal, traceback, io, contextlib, os
P = r"C:\Users\luca\Documents\Sensing Space\Claude Code\output\hannover\unreal\KroepckeUE\Scripts\prolog"
R = r"C:\Users\luca\Documents\Sensing Space\Claude Code\output\hannover\unreal\Prolog_Bau"
W = os.path.join(R, "Saved", "prolog_skript.txt")
N = "ue_prolog_assets.py"
if os.path.exists(W):
    N = open(W).read().strip() or N; os.remove(W)
S = os.path.join(P, N)
LOG = os.path.join(R, "Saved", "prolog_bau_log.txt")
buf = io.StringIO()
try:
    with contextlib.redirect_stdout(buf):
        exec(compile(open(S, encoding="utf-8").read(), S, "exec"), {"__name__": "__main__", "__file__": S})
except Exception:
    buf.write(traceback.format_exc())
os.makedirs(os.path.dirname(LOG), exist_ok=True)
open(LOG, "w", encoding="utf-8").write(N + "\n" + buf.getvalue())
unreal.SystemLibrary.quit_editor()
