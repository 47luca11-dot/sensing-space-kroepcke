# Datei im KROEPCKE-Editor ausfuehren (nie im Mini-Projekt). python lauf.py <datei.py> [vorspann-python]
import sys, time
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, r"C:\Program Files\Epic Games\UE_5.8\Engine\Plugins\Experimental\PythonScriptPlugin\Content\Python")
import remote_execution as rx
code = (sys.argv[2] + "\n" if len(sys.argv) > 2 else "") + open(sys.argv[1], encoding="utf-8").read()
r = rx.RemoteExecution(); r.start(); t = time.time(); k = None
while time.time() - t < 60 and k is None:
    k = next((n for n in r.remote_nodes if "kroepcke" in str(n.get("project_name", "")).lower()), None); time.sleep(.3)
if k is None: print("kein Kroepcke-Editor:", [n.get("project_name") for n in r.remote_nodes]); r.stop(); sys.exit(1)
try:
    r.open_command_connection(k["node_id"]); e = r.run_command(code, unattended=True, exec_mode=rx.MODE_EXEC_FILE)
    print("\n".join(o.get("output", "").rstrip() for o in e.get("output", []))); print("OK" if e.get("success") else "FEHLER: " + str(e.get("result")))
    sys.exit(0 if e.get("success") else 2)
except Exception as x: print("FEHLER Verbindung", x); sys.exit(3)
finally: r.stop()
