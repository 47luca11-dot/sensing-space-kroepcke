# Wie ue_run.py, wartet aber bis zu N Minuten, bis der Editor frei ist. Aufruf: python ue_warte_run.py <datei.py> [minuten]
import sys, time
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, r"C:\Program Files\Epic Games\UE_5.8\Engine\Plugins\Experimental\PythonScriptPlugin\Content\Python")
import remote_execution as rx
code = open(sys.argv[1], encoding="utf-8").read()
lim = time.time() + 60 * float(sys.argv[2] if len(sys.argv) > 2 else 30)
r = rx.RemoteExecution(); r.start()
knoten = lambda: [n for n in r.remote_nodes if n.get("project_name", "KroepckeUE") == "KroepckeUE"]   # nie ein Mini-Projekt treffen
while time.time() < lim and not knoten():
    time.sleep(0.5)
if not knoten():
    print("kein Editor gefunden"); r.stop(); sys.exit(1)
r.open_command_connection(knoten()[0]["node_id"])
res = r.run_command(code, unattended=True, exec_mode=rx.MODE_EXEC_FILE)
for o in res.get("output", []): print(o.get("output", "").rstrip())
print("OK" if res.get("success") else "FEHLER: " + str(res.get("result")))
r.stop()
