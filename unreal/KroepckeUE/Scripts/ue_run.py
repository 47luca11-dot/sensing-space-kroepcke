# Führt eine Python-Datei im laufenden Unreal-Editor aus (Remote Execution). Aufruf: python ue_run.py <datei.py>
import sys, time, json
sys.path.insert(0, r"C:\Program Files\Epic Games\UE_5.8\Engine\Plugins\Experimental\PythonScriptPlugin\Content\Python")
import remote_execution as rx
code = open(sys.argv[1], encoding="utf-8").read()
r = rx.RemoteExecution(); r.start()
for _ in range(480):
    if r.remote_nodes: break
    time.sleep(0.25)
if not r.remote_nodes:
    print("kein Editor gefunden"); r.stop(); sys.exit(1)
for _v in range(20):
    try:
        r.open_command_connection(r.remote_nodes[0]["node_id"]); break
    except RuntimeError:
        time.sleep(15)
        if not r.remote_nodes: time.sleep(15)
res = r.run_command(code, unattended=True, exec_mode=rx.MODE_EXEC_FILE)
for o in res.get("output", []): print(o.get("output", "").rstrip())
print("OK" if res.get("success") else "FEHLER: " + str(res.get("result")))
r.stop()
