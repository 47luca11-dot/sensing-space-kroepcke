# Wrapper: bahn_mini nur einmal je Editorprozess ausfuehren (ExecCmds startete es doppelt, 10.12.)
import builtins
if not getattr(builtins, "_bahn_mini_lief", False):
    builtins._bahn_mini_lief = True
    _p = r"C:\Users\luca\Documents\Sensing Space\Claude Code\output\hannover\unreal\GS_Test\Scripts\bahn_mini" + ".py"
    exec(compile(open(_p, encoding="utf-8").read(), _p, "exec"), {"__name__": "__main__", "__file__": _p})
