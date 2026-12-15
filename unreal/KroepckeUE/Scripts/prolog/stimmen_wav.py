# Fertige Sprach-wavs übernehmen (14.12.2026): Import/stimmen/<id>.wav (echte Aufnahme oder Stimmklon aus stimmen_klon.py)
# -> Stille an den Rändern weg, Tempo (Feld tempo), Rollen-Färbung, Lautheit wie stimmen_bauen.py -> Import/stimmen/fertig/<id>.wav,
# dauer aus der fertigen wav -> stimmen.json. Fehlende Zeilen (neue ids aus stimmen_liste.zeilen()) werden angehängt,
# alle übrigen Einträge (deutsche Fassung) bleiben unverändert. Vor dem ersten Schreiben: Sicherung Saved/stimmen_vor_en_1412.json.
# Aufruf (System-Python, ffmpeg im PATH): python stimmen_wav.py [--quelle aufnahme|chatterbox-klon] [--rolle TV,KI] [--ids ..] [--roh]
#   --roh: ohne Rollen-Färbung (nur Zuschnitt + Lautheit)
import argparse, json, os, shutil, sys, wave

HIER = os.path.dirname(os.path.abspath(__file__))
PROJ = os.path.dirname(os.path.dirname(HIER))
ST = os.path.join(PROJ, "Import", "stimmen"); FERTIG = os.path.join(ST, "fertig")
sys.path.insert(0, HIER)
import stimmen_liste as L   # noqa: E402  (nur zeilen())
from stimmen_bauen import FAERBUNG, ffmpeg   # noqa: E402

SICHERUNG = os.path.join(PROJ, "Saved", "stimmen_vor_en_1412.json")


def wav_dauer(p):
    with wave.open(p) as w: return w.getnframes() / float(w.getframerate())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--quelle", default="aufnahme"); ap.add_argument("--rolle", default=""); ap.add_argument("--ids", default="")
    ap.add_argument("--roh", action="store_true")
    a = ap.parse_args()
    p = os.path.join(ST, "stimmen.json")
    if not os.path.exists(SICHERUNG): shutil.copy2(p, SICHERUNG); print("Sicherung:", SICHERUNG)
    J = json.load(open(p, encoding="utf-8")); Z = J["zeilen"]; nach_id = {d["id"]: d for d in Z}
    rollen = set(filter(None, a.rolle.split(","))); ids = set(filter(None, a.ids.split(",")))
    os.makedirs(FERTIG, exist_ok=True); n = 0
    for z in L.zeilen():
        if (ids and z["id"] not in ids) or (rollen and z["rolle"] not in rollen): continue
        src = os.path.join(ST, z["id"] + ".wav")
        if not os.path.exists(src): continue
        d = nach_id.get(z["id"])
        if d is None:
            d = dict(z); d["tts"] = d["text"]; Z.append(d); nach_id[z["id"]] = d
        d["quelle"] = a.quelle; d.pop("url", None); d.pop("job", None)
        f = ["silenceremove=start_periods=1:start_threshold=-45dB:start_silence=0.05",
             "areverse", "silenceremove=start_periods=1:start_threshold=-45dB:start_silence=0.12", "areverse"]
        if d.get("tempo"): f.append("atempo=%.2f" % d["tempo"])
        if not a.roh and d["rolle"] in FAERBUNG: f.append(FAERBUNG[d["rolle"]])
        f.append("loudnorm=I=-17:TP=-1.5:LRA=9")
        ziel = os.path.join(FERTIG, z["id"] + ".wav")
        ffmpeg("-i", src, "-af", ",".join(f), "-ac", "1", "-ar", "44100", "-sample_fmt", "s16", ziel)
        d["dauer"] = round(wav_dauer(ziel), 2); n += 1
        print("%-8s %5.2fs %s %s" % (d["rolle"], d["dauer"], z["id"], d["text"]))
    json.dump(J, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(n, "wavs übernommen,", sum(1 for d in Z if d.get("dauer")), "von", len(Z), "Zeilen mit dauer ->", p)


if __name__ == "__main__":
    main()
