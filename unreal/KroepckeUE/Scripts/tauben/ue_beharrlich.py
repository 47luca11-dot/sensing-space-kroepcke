# Führt eine Datei im laufenden Editor aus und versucht es so lange erneut (alle 20 s), bis der Editor den Befehl annimmt.
# Aufruf: python ue_beharrlich.py <datei> [max_minuten] [marke]   – Erfolg = Ausgabe enthält <marke> (Standard: OK)
import sys, time
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, r"C:\Program Files\Epic Games\UE_5.8\Engine\Plugins\Experimental\PythonScriptPlugin\Content\Python")
import remote_execution as rx
code = open(sys.argv[1], encoding="utf-8").read()
ende = time.time() + 60 * float(sys.argv[2] if len(sys.argv) > 2 else 180)
versuch = 0
while time.time() < ende:
    versuch += 1
    r = rx.RemoteExecution()
    try:
        r.start()
        t0 = time.time()
        while time.time() - t0 < 30 and not r.remote_nodes: time.sleep(0.3)
        if not r.remote_nodes: raise RuntimeError("kein Knoten")
        r.open_command_connection(r.remote_nodes[0]["node_id"])
        res = r.run_command(code, unattended=True, exec_mode=rx.MODE_EXEC_FILE)
        ausg = chr(10).join(o.get("output", "").rstrip() for o in res.get("output", []))
        if "PIE_LAEUFT" in ausg:
            r.stop(); time.sleep(60); continue
        print(ausg)
        print("OK" if res.get("success") else "FEHLER: " + str(res.get("result")), "(Versuch %d)" % versuch)
        r.stop(); break
    except Exception as e:
        try: r.stop()
        except Exception: pass
        if versuch % 10 == 1: print("warte auf Editor …", type(e).__name__, str(e)[:80], flush=True)
        time.sleep(20)
else:
    print("ABBRUCH: Editor nicht frei")
