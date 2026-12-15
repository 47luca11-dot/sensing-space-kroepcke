# bahn_mini_start.py (10.12.): startet bahn_mini.py genau einmal pro Editor (der Bau lief sonst zweimal ineinander, der zweite Lauf zerstoerte das Material)
import builtins, runpy
if not getattr(builtins, "_bahn_mini_lief", False):
    builtins._bahn_mini_lief = True
    runpy.run_path(r"C:/Users/luca/Documents/Sensing Space/Claude Code/output/hannover/unreal/GS_Test/Scripts/bahn_mini.py", run_name="__main__")
