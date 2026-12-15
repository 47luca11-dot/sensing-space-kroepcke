# Wie ue_run.py, aber nur gegen das eigene Test-Spiel (Kommandozeile enthält LOG=SpielSchnee.log) – andere Sitzungen können parallel ein Kröpcke-Spiel offen haben.
import sys, time
sys.path.insert(0, r"C:\Program Files\Epic Games\UE_5.8\Engine\Plugins\Experimental\PythonScriptPlugin\Content\Python")
import remote_execution as rx
code = open(sys.argv[1], encoding="utf-8").read()
r = rx.RemoteExecution(); r.start()
ziel = None
for _ in range(120):
    for n in [n for n in r.remote_nodes if n.get("project_name") == "KroepckeUE"]:
        try:
            r.open_command_connection(n["node_id"])
            res = r.run_command("import unreal; print(unreal.SystemLibrary.get_command_line())", unattended=True, exec_mode=rx.MODE_EXEC_FILE)
            if "SpielSchnee" in " ".join(o.get("output", "") for o in res.get("output", [])): ziel = n; break
            r.close_command_connection()
        except Exception:
            try: r.close_command_connection()
            except Exception: pass
    if ziel: break
    time.sleep(0.5)
if not ziel: print("eigenes Spiel nicht gefunden"); r.stop(); sys.exit(1)
res = r.run_command(code, unattended=True, exec_mode=rx.MODE_EXEC_FILE)
for o in res.get("output", []): print(o.get("output", "").rstrip())
print("OK" if res.get("success") else "FEHLER: " + str(res.get("result")))
r.stop()
