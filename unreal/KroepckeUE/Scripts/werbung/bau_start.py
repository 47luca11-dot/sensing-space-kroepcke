# Wird von bau.sh im Editor ausgeführt (-ExecCmds "py …"): wartet, bis die Gebäude Kollision haben, baut dann die Medienfassaden,
# schreibt Saved/werbung_bau.log, beendet den Editor.
# Warum warten: ExecCmds laufen im ersten Editor-Bild. Dann laden die Kachel-Meshes noch, alle Fassadenstrahlen gehen ins Leere
# (16.12.: "zu wenige Treffer (0)" bei allen 7 Screens). Probe: je flachem Screen ein Strahl auf die Wand aus werbung_platz.json.
import unreal, traceback, io, contextlib, os, json, time
P = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
S = os.path.join(P, "Scripts", "werbung", "ue_werbung_bau.py"); LOG = os.path.join(P, "Saved", "werbung_bau.log")
with open(os.path.join(P, "Import", "werbung", "werbung_platz.json"), encoding="utf-8") as fh: PL = json.load(fh)
Z = dict(t0=time.time(), naechst=0.0, gut=None, buf=io.StringIO(), h=None)
WARTEN, RUHE = 420.0, 15.0        # s höchstens warten, s weiterwarten nach der ersten guten Probe


def probe():
    w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world(); out = {}
    for k, p in PL.items():
        if p["typ"] != "flat": continue
        (x, y), (nx, ny, _) = p["wand"], p["n"]; z = p["mitte"][2]
        h = unreal.SystemLibrary.line_trace_single(w, unreal.Vector(x + nx * 1500, y + ny * 1500, z), unreal.Vector(x - nx * 1500, y - ny * 1500, z),
                                                   unreal.TraceTypeQuery.ECC_VISIBILITY, True, [], unreal.DrawDebugTrace.NONE, True)
        t = h.to_tuple() if h else None
        out[k] = "%s, %.0f cm vor der Browserwand" % (t[9].get_actor_label() if t[9] else "?", (t[4].x - x) * nx + (t[4].y - y) * ny) if t and t[0] else None
    return out


def ende():
    unreal.unregister_slate_post_tick_callback(Z["h"])
    with open(LOG, "w", encoding="utf-8") as fh: fh.write(Z["buf"].getvalue())
    unreal.SystemLibrary.quit_editor()


def tick(dt):
    t = time.time() - Z["t0"]
    if t < Z["naechst"]: return
    Z["naechst"] = t + 5.0; b = Z["buf"]
    try:
        r = probe(); n = sum(v is not None for v in r.values())
        b.write("Probe %3.0f s: %d/%d Wände getroffen %s\n" % (t, n, len(r), r))
        if n >= len(r) - 1 and Z["gut"] is None: Z["gut"] = t
        if t > WARTEN and Z["gut"] is None:
            b.write("ABGEBROCHEN: Wände haben nach %.0f s keine Kollision, nichts neu gebaut\n" % t); return ende()
        if Z["gut"] is None or t - Z["gut"] < RUHE: return
        Z["naechst"] = 1e9                                   # nur einmal bauen, auch wenn beim Kartenladen weitere Ticks kommen
        with contextlib.redirect_stdout(b), contextlib.redirect_stderr(b):
            exec(compile(open(S, encoding="utf-8").read(), S, "exec"), {"__name__": "__main__", "__file__": S})
    except Exception:
        b.write(traceback.format_exc())
    ende()


Z["h"] = unreal.register_slate_post_tick_callback(tick)
