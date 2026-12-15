import sys, importlib
P = r"C:\Users\luca\Documents\Sensing Space\Claude Code\output\hannover\unreal\KroepckeUE\Scripts"
if P not in sys.path: sys.path.insert(0, P)
import spiel.kern
importlib.reload(spiel.kern)
spiel.kern.installieren()
