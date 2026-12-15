# Sprachaufnahmen aufbereiten (10.12.2026): Import/stimmen/urls.txt (Index in stimmen.json -> Higgsfield-mp3) herunterladen,
# fehlende Zeilen der Rolle KI und Kleingedrucktes per Windows-Stimme Hedda (System.Speech) erzeugen,
# dann mit ffmpeg: Stille an den Rändern weg, Mono 44,1 kHz, Lautheit angleichen, Rollen-Färbung -> Import/stimmen/fertig/<id>.wav
# Dauer je Zeile zurück nach stimmen.json. Aufruf: python stimmen_bauen.py [--neu]
import json, os, subprocess, sys, urllib.request

HIER = os.path.dirname(os.path.abspath(__file__))
PROJ = os.path.dirname(os.path.dirname(HIER))
ST = os.path.join(PROJ, "Import", "stimmen")
ROH, FERTIG = os.path.join(ST, "roh"), os.path.join(ST, "fertig")
NEU = "--neu" in sys.argv

FAERBUNG = {   # ffmpeg-Filter je Rolle (nach dem Zuschneiden)
    "TV": "highpass=f=180,lowpass=f=7500,acompressor=threshold=-20dB:ratio=3",
    "KI": "highpass=f=250,lowpass=f=6000,aecho=0.8:0.6:55|110:0.35|0.2,acompressor=threshold=-18dB:ratio=4",
    "STIMME": "highpass=f=300,aecho=0.7:0.7:90|180:0.4|0.25",
}
HEDDA = {"KI": -1, "TV": 4}   # Sprechtempo der Windows-Stimme je Rolle


def ffmpeg(*a):
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", *a], check=True)


def dauer(p):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", p], capture_output=True, text=True)
    return float(r.stdout.strip())


def hedda(text, ziel, tempo):
    ps = ("Add-Type -AssemblyName System.Speech; $s = New-Object System.Speech.Synthesis.SpeechSynthesizer; "
          "$s.SelectVoice('Microsoft Hedda Desktop'); $s.Rate = %d; $s.SetOutputToWaveFile($env:ZIEL); $s.Speak($env:TEXT); $s.Dispose()" % tempo)
    env = dict(os.environ, ZIEL=ziel, TEXT=text)
    subprocess.run(["powershell", "-NoProfile", "-Command", ps], check=True, env=env)


def main():
    os.makedirs(ROH, exist_ok=True); os.makedirs(FERTIG, exist_ok=True)
    p = os.path.join(ST, "stimmen.json"); J = json.load(open(p, encoding="utf-8")); Z = J["zeilen"]
    urls = {}
    for zeile in open(os.path.join(ST, "urls.txt"), encoding="utf-8"):
        if zeile.strip():
            i, u = zeile.split(); urls[int(i)] = u
    for i, d in enumerate(Z):
        if d.get("quelle") in ("aufnahme", "chatterbox-klon"): continue   # 14.12.: kommt aus stimmen_wav.py
        roh = None
        if i in urls and not (d["rolle"] == "KI"):          # KI einheitlich mit Hedda (Guthaben reichte nicht für alle)
            roh = os.path.join(ROH, d["id"] + ".mp3")
            if NEU or not os.path.exists(roh): urllib.request.urlretrieve(urls[i], roh)
            d["quelle"] = "higgsfield-elevenlabs"; d["url"] = urls[i]
        elif d["rolle"] in HEDDA:
            roh = os.path.join(ROH, d["id"] + "_hedda.wav")
            if NEU or not os.path.exists(roh): hedda(d["tts"], roh, HEDDA[d["rolle"]])
            d["quelle"] = "windows-hedda"; d.pop("url", None)
        if roh is None:
            print("FEHLT", i, d["id"], d["rolle"], d["text"]); d.pop("dauer", None); continue
        ziel = os.path.join(FERTIG, d["id"] + ".wav")
        f = ["silenceremove=start_periods=1:start_threshold=-45dB:start_silence=0.05",
             "areverse", "silenceremove=start_periods=1:start_threshold=-45dB:start_silence=0.12", "areverse"]
        if d.get("tempo") and d.get("quelle") != "windows-hedda": f.append("atempo=%.2f" % d["tempo"])
        if d["rolle"] in FAERBUNG: f.append(FAERBUNG[d["rolle"]])
        f.append("loudnorm=I=-17:TP=-1.5:LRA=9")
        ffmpeg("-i", roh, "-af", ",".join(f), "-ac", "1", "-ar", "44100", "-sample_fmt", "s16", ziel)
        d["dauer"] = round(dauer(ziel), 2)
        print("%2d %-8s %5.2fs %s" % (i, d["rolle"], d["dauer"], d["text"]))
    json.dump(J, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(sum(1 for d in Z if "dauer" in d), "von", len(Z), "fertig")


if __name__ == "__main__":
    main()
