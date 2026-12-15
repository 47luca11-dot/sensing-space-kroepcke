# Mini-Projekt: fuehrt Saved/cmd/*.py nacheinander aus (je Datei einmal), Ausgabe nach Saved/cmd/<name>.log. Keine Remote-Ausfuehrung.
import unreal, os, glob, traceback, io, time
C = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_saved_dir()) + "cmd/"; os.makedirs(C, exist_ok=True)
G = {"__name__": "horcher"}
def _tick(dt):
    for f in sorted(glob.glob(C + "*.py")):
        n = f[:-3]; q = n + ".lauf"
        try: os.replace(f, q)
        except OSError: continue
        out = []
        def p(*a, **k): s = " ".join(str(x) for x in a); out.append(s); unreal.log("[cmd] " + s)
        G["print"] = p; t = time.time()
        try: exec(compile(open(q, encoding="utf-8").read(), q, "exec"), G); out.append("OK %.1f s" % (time.time() - t))
        except Exception: out.append("FEHLER " + traceback.format_exc())
        open(n + ".tmp", "w", encoding="utf-8").write("\n".join(out)); os.replace(n + ".tmp", n + ".log")
H = unreal.register_slate_post_tick_callback(_tick); unreal.log("[horcher] bereit"); open(C + "bereit.txt", "w").write("1")
