# Führt eine Python-Datei im laufenden Unreal-Editor aus (Remote Execution). Aufruf: python ue_run.py <datei.py>
import sys, time, json
sys.path.insert(0, r"C:\Program Files\Epic Games\UE_5.8\Engine\Plugins\Experimental\PythonScriptPlugin\Content\Python")
import remote_execution as rx
code = open(sys.argv[1], encoding="utf-8").read()
r = rx.RemoteExecution(); r.start()
def _knoten():   # nur der Haupteditor, nicht GS_Test o. ae.
    return [n for n in r.remote_nodes if n.get("project_name", "KroepckeUE") == "KroepckeUE"]
for _ in range(480):
    if _knoten(): break
    time.sleep(0.25)
if not _knoten():
    print("kein Editor gefunden"); r.stop(); sys.exit(1)
for _v in range(20):
    try:
        r.open_command_connection(_knoten()[0]["node_id"]); break
    except RuntimeError:
        time.sleep(15)
        if not _knoten(): time.sleep(15)
if '.py' in code:   # 15.12.: Unreal haelt Code mit .py im Text sonst fuer einen Dateinamen
    import base64; code = 'import base64; exec(compile(base64.b64decode("%s").decode("utf-8"), "ue_run", "exec"), globals())' % base64.b64encode(code.encode('utf-8')).decode()
res = r.run_command(code, unattended=True, exec_mode=rx.MODE_EXEC_FILE)
for o in res.get("output", []): print(o.get("output", "").rstrip())
print("OK" if res.get("success") else "FEHLER: " + str(res.get("result")))
r.stop()
