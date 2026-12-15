# Wrapper: bahn_level nur einmal je Editorprozess ausfuehren (ExecCmds startete es doppelt, 10.12.)
import builtins
if not getattr(builtins, "_bahn_level_lief", False):
    builtins._bahn_level_lief = True
    _p = r"C:\Users\luca\Documents\Sensing Space\Claude Code\output\hannover\unreal\GS_Test\Scripts\bahn_level" + ".py"
    exec(compile(open(_p, encoding="utf-8").read(), _p, "exec"), {"__name__": "__main__", "__file__": _p})
