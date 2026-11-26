# headless: figur_finger_bv12 -> haende_proportion -> Blend speichern
import sys, os, bpy
argv = sys.argv[sys.argv.index("--") + 1:]
ID, OUT, Q = argv[0], argv[1], argv[2]; EXTRA = argv[3:]
SC = r"C:\Users\luca\Documents\Sensing Space\Claude Code\output\hannover\.claude\skills\figur-einbauen\scripts"
os.makedirs(OUT, exist_ok=True)
def run(name, args):
    sys.argv = ["blender", "--"] + args
    try: exec(compile(open(os.path.join(SC, name), encoding="utf-8").read(), name, "exec"), {"__name__": "__main__", "__file__": os.path.join(SC, name)})
    except SystemExit: pass
run("figur_finger_bv12.py", ["--id", ID, "--quelle", Q, "--out", OUT, "--voxel", "0.004", "--schliessen", "2"] + EXTRA)
run("haende_proportion.py", ["--id", ID, "--out", OUT])
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, ID + ".blend"))
print("BAU_FERTIG", ID, flush=True)
