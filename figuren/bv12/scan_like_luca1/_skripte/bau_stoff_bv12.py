# headless: stoff_bv12.py (Mantel-/Schal-Knochen) -> gang_bv12.py (mit Stoff-Simulation) -> Blend speichern
import sys, os, bpy
argv = sys.argv[sys.argv.index("--") + 1:]
ID, OUT = argv[0], argv[1]; EXTRA = argv[2:]
SC = r"C:\Users\luca\Documents\Sensing Space\Claude Code\output\hannover\.claude\skills\figur-einbauen\scripts"
def run(name, args):
    sys.argv = ["blender", "--"] + args
    try: exec(compile(open(os.path.join(SC, name), encoding="utf-8").read(), name, "exec"), {"__name__": "__main__", "__file__": os.path.join(SC, name)})
    except SystemExit as e:
        if e.code not in (None, 0): raise
if "--ohne_stoff" not in EXTRA: run("stoff_bv12.py", ["--id", ID, "--out", OUT])
run("gang_bv12.py", ["--id", ID, "--out", OUT] + [x for x in EXTRA if x != "--ohne_stoff"])
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, ID + ".blend"))
print("STOFF_FERTIG", ID, flush=True)
