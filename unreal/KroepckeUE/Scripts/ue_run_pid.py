import sys, time, json, os
sys.path.insert(0, r"C:\Program Files\Epic Games\UE_5.8\Engine\Plugins\Experimental\PythonScriptPlugin\Content\Python")
import remote_execution as rx
PID, DATEI = int(sys.argv[1]), sys.argv[2]
code = open(DATEI, encoding="utf-8").read()
wrap = "import os as _os\nif _os.getpid() != %d:\n    print('FALSCHER_PROZESS', _os.getpid())\nelse:\n    exec(compile(%r, %r, 'exec'), {'__name__': '__main__'})\n" % (PID, code, os.path.basename(DATEI))
r = rx.RemoteExecution(); r.start()
for _ in range(240):
    if r.remote_nodes: break
    time.sleep(0.25)
time.sleep(3)
ok = False
for runde in range(4):
    for n in list(r.remote_nodes):
        if n.get("project_name") != "KroepckeUE": continue
        try:
            r.open_command_connection(n["node_id"])
            if '.py' in wrap:   # 15.12.: Unreal haelt Code mit .py im Text sonst fuer einen Dateinamen
                import base64; wrap = 'import base64; exec(compile(base64.b64decode("%s").decode("utf-8"), "ue_run", "exec"), globals())' % base64.b64encode(wrap.encode('utf-8')).decode()
            res = r.run_command(wrap, unattended=True, exec_mode=rx.MODE_EXEC_FILE)
        except Exception as e:
            print("knoten", n["node_id"][:6], "antwortet nicht:", e)
            try: r.close_command_connection()
            except Exception: pass
            continue
        out = "\n".join(o.get("output", "").rstrip() for o in res.get("output", []))
        try: r.close_command_connection()
        except Exception: pass
        if "FALSCHER_PROZESS" in out: continue
        print(out); print("OK" if res.get("success") else "FEHLER: " + str(res.get("result"))); ok = True; break
    if ok: break
    time.sleep(20)
if not ok: print("Editor-Prozess %d nicht erreicht, Knoten: %d" % (PID, len(r.remote_nodes)))
r.stop()
