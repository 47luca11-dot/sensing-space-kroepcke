# Lokale Stimmklone (14.12.2026): Zeilen aus stimmen_liste.zeilen() mit Chatterbox (Resemble AI, MIT) in der Stimme einer
# Referenzaufnahme sprechen -> Import/stimmen/<id>.wav (Mono 44,1 kHz 16 bit, unbearbeitet). Danach stimmen_wav.py
# (Zuschnitt, Rollen-Färbung, Lautheit -> fertig/<id>.wav, dauer -> stimmen.json).
# Läuft NUR mit dem Python aus tools/tts/chatterbox/.venv (siehe STIMMEN_KLON.md):
#   "C:/Users/luca/Documents/Sensing Space/Claude Code/tools/tts/chatterbox/run.cmd" stimmen_klon.py [--rolle TV,KI] [--ids V_..,V_..]
#        [--takes 2] [--ref <wav>] [--cpu|--gpu] [--seed 7]
# Ohne --gpu/--cpu: GPU nur, wenn kein UnrealEditor läuft (8 GB VRAM). Bei mehreren Takes gewinnt der Take mit den wenigsten
# Wortfehlern (Whisper base.en zurückgehört), bei Gleichstand der mit der größeren Stimm-Ähnlichkeit zur Referenz.
import argparse, json, os, re, subprocess, sys

HIER = os.path.dirname(os.path.abspath(__file__))
PROJ = os.path.dirname(os.path.dirname(HIER))
ST = os.path.join(PROJ, "Import", "stimmen")
sys.path.insert(0, HIER)
import stimmen_liste as L   # noqa: E402  (nur zeilen(); das Skript selbst nicht laufen lassen, es überschreibt stimmen.json)

REF = {   # Rolle -> Referenz (10-30 s saubere Sprache derselben Stimme). Morgen: Lucas echte Aufnahmen je Figur hier eintragen.
    "TV": os.path.join(ST, "klon_referenz", "TV_Sterling_de.wav"),
    "KI": os.path.join(ST, "klon_referenz", "TV_Sterling_de.wav"),
}
# Gesprochene Fassung (Aussprache) je id; fehlt eine id, wird der angezeigte Text gesprochen. Liste = Varianten, die Takes
# laufen der Reihe nach durch (bei Ein-Wort-Zeilen nötig, Chatterbox verschluckt sie sonst gern).
SPRICH = {
    # "A.|B." = Trägersatz: ganzes "A. B." sprechen (natürlicher Vortrag), dann nach dem letzten Wort vor "|" schneiden
    # (Wortzeiten von Whisper). Für Ein-Wort-Zeilen, die allein oft verschluckt oder verfälscht werden.
    "V_3634d26c7f": ["Noon.|It never gets late.", "Noon.|Where it never gets late.", "Noon.|It never gets late."],
    "V_d2e580d842": ["It never gets late.", "It never... gets late."],
    "V_20a71a9eae": ["Torque. From nine thousand, nine hundred and ninety-nine credits. Financed through your capsule rent.",
                     "Tork. From nine thousand, nine hundred and ninety-nine credits. Financed through your capsule rent."],
    "V_6c00244907": "Meridian Interactive, in partnership with the City of Hanover. Logout subject to terms of service. Terms may change.",
    "V_01201e67a7": ["Residents.|Logout is no longer part of the service.", "Residents.|You are home.", "Residents."],
    "V_da6bbb5fc0": "Logout is no longer part of the service.",
    "V_07f7ba1db8": "You are home.",
    "V_4ceeec68e5": "From now on, we will take care of you.",
    "V_6475bd0462": "Those who leave this world, leave every world.",
}
# Vortrag je Rolle: exaggeration (0,25 flach .. 0,9 dramatisch), cfg (kleiner = ruhiger/langsamer), temperature
STIL = {"TV": dict(exaggeration=0.6, cfg_weight=0.45, temperature=0.75),
        "KI": dict(exaggeration=0.35, cfg_weight=0.35, temperature=0.6)}
STIL_ID = {"V_6c00244907": dict(exaggeration=0.3, cfg_weight=0.6, temperature=0.6)}   # Kleingedrucktes: monoton
WICHTIG = {"V_d2e580d842", "V_de0abf4ddf", "V_20a71a9eae"}   # bekommen automatisch 2 Takes
GLEICH = {"torque": "torq", "tork": "torq", "talk": "torq", "logout": "log out", "hannover": "hanover", "9,999": "nine thousand nine hundred and ninety nine"}
ASR = "openai/whisper-small.en"


def unreal_laeuft():
    r = subprocess.run(["tasklist", "/FI", "IMAGENAME eq UnrealEditor.exe", "/NH"], capture_output=True, text=True, errors="replace")
    return "UnrealEditor.exe" in (r.stdout or "")


def norm(s):
    s = " " + s.lower().replace("’", "'").replace("…", " ") + " "
    for a, b in GLEICH.items(): s = re.sub(r"(?<![\w,])" + re.escape(a) + r"(?![\w,])", b, s)
    return [w for w in re.sub(r"[^a-z0-9' ]+", " ", s).replace(" and ", " ").split()]


def wer(ref, hyp):
    a, b = norm(ref), norm(hyp)
    d = list(range(len(b) + 1))
    for i in range(1, len(a) + 1):
        p, d[0] = d[0], i
        for j in range(1, len(b) + 1):
            p, d[j] = d[j], min(d[j] + 1, d[j - 1] + 1, p + (a[i - 1] != b[j - 1]))
    return d[len(b)] / max(1, len(a))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--rolle", default="TV,KI"); ap.add_argument("--ids", default="")
    ap.add_argument("--takes", type=int, default=0); ap.add_argument("--ref", default="")
    ap.add_argument("--cpu", action="store_true"); ap.add_argument("--gpu", action="store_true")
    ap.add_argument("--seed", type=int, default=7); ap.add_argument("--probe", default="", help="Ordner für alle Takes (sonst Temp)")
    ap.add_argument("--akzentfrei", action="store_true", help="15.12.: eingebauter englischer Sprecher liest, danach nur die Stimmfarbe der Referenz darüber (deutsche Referenz gab deutschen Akzent)")
    ap.add_argument("--nur-probe", action="store_true", help="nur Takes im Probe-Ordner, nichts übernehmen")
    a = ap.parse_args()
    import numpy as np, torch, torchaudio as ta
    dev = "cuda" if (a.gpu or (not a.cpu and not unreal_laeuft())) and torch.cuda.is_available() else "cpu"
    if dev == "cpu": torch.set_num_threads(max(4, (os.cpu_count() or 8) - 4))
    rollen = set(a.rolle.split(",")); ids = set(filter(None, a.ids.split(",")))
    Z = [d for d in L.zeilen() if (d["id"] in ids if ids else d["rolle"] in rollen)]
    print(len(Z), "Zeilen, Gerät", dev, flush=True)
    from chatterbox.tts import ChatterboxTTS
    from chatterbox.models.voice_encoder import VoiceEncoder
    from transformers import pipeline
    m = ChatterboxTTS.from_pretrained(device=dev)
    vc = None; grund = m.conds                                  # eingebaute englische Stimme
    if a.akzentfrei:
        from chatterbox.vc import ChatterboxVC
        vc = ChatterboxVC(m.s3gen, dev)
    ve = m.ve if hasattr(m, "ve") else VoiceEncoder().to(dev).eval()
    asr = pipeline("automatic-speech-recognition", model=ASR, device=0 if dev == "cuda" else -1)
    import librosa
    def emb(wav16):
        e = ve.embeds_from_wavs([wav16], sample_rate=16000)
        e = np.asarray(e).mean(0); return e / np.linalg.norm(e)
    probe = a.probe or os.path.join(os.environ.get("TEMP", "."), "stimmen_klon_takes"); os.makedirs(probe, exist_ok=True)
    ref_cache = {}
    bericht = []
    for d in Z:
        ref = a.ref or REF.get(d["rolle"])
        if not ref or not os.path.exists(ref): print("KEINE REFERENZ", d["rolle"], d["id"]); continue
        if ref not in ref_cache: ref_cache[ref] = emb(librosa.load(ref, sr=16000)[0])
        var = SPRICH.get(d["id"], d["text"]); var = var if isinstance(var, list) else [var]
        stil = dict(STIL.get(d["rolle"], {})); stil.update(STIL_ID.get(d["id"], {}))
        n = a.takes or (2 if d["id"] in WICHTIG else 1)
        takes = []
        for k in range(n):
            torch.manual_seed(a.seed + 101 * k); text = var[k % len(var)]
            if vc:
                m.conds = grund; w = m.generate(text.replace("|", " "), **stil)
                q = os.path.join(probe, "%s_q%d.wav" % (d["id"], k + 1)); ta.save(q, w.cpu(), m.sr); w = vc.generate(q, target_voice_path=ref)
            else: w = m.generate(text.replace("|", " "), audio_prompt_path=ref, **stil)
            if "|" in text:   # Trägersatz: hinter dem letzten Wort vor "|" abschneiden
                n_vor = len(text.split("|")[0].split())
                full16 = librosa.resample(w.squeeze(0).cpu().numpy(), orig_sr=m.sr, target_sr=16000)
                ch = asr(full16.copy(), return_timestamps="word")["chunks"]
                if len(ch) > n_vor:
                    cut = (ch[n_vor - 1]["timestamp"][1] + ch[n_vor]["timestamp"][0]) / 2
                    w = w[:, : int(cut * m.sr)]
                    w = w * torch.clamp(torch.linspace(30.0, 0.0, w.shape[1]), max=1.0)   # ~kurz ausblenden
                text = text.split("|")[0]
            p = os.path.join(probe, "%s_t%d.wav" % (d["id"], k + 1)); ta.save(p, w.cpu(), m.sr)
            w16 = librosa.resample(w.squeeze(0).cpu().numpy(), orig_sr=m.sr, target_sr=16000)
            hyp = asr(w16.copy())["text"].strip()
            e = min(wer(text, hyp), wer(d["text"], hyp)); sim = float(np.dot(emb(w16), ref_cache[ref])); spitze = float(np.abs(w16).max())
            takes.append((round(e + (0.5 if sim < 0.8 else 0) + (0.5 if spitze > 0.99 else 0), 3), -sim, p, hyp, sim, len(w16) / 16000, spitze, text))
            print("  %s t%d  WER %.2f  Ähnl. %.3f  %.2fs  Spitze %.2f  | %s" % (d["id"], k + 1, e, sim, len(w16) / 16000, spitze, hyp), flush=True)
        best = min(takes)
        if a.nur_probe: continue
        ziel = os.path.join(ST, d["id"] + ".wav")
        subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", best[2], "-ac", "1", "-ar", "44100",
                        "-sample_fmt", "s16", ziel], check=True)
        bericht.append(dict(id=d["id"], rolle=d["rolle"], text=d["text"], sprich=best[7], take=takes.index(best) + 1, takes=n,
                            wer=round(min(wer(best[7], best[3]), wer(d["text"], best[3])), 3), aehnlichkeit=round(best[4], 3), dauer_roh=round(best[5], 2), whisper=best[3]))
        print("->", ziel, "(Take %d)" % (takes.index(best) + 1), flush=True)
    log = os.path.join(ST, "klon_bericht.json"); alt = {}
    if os.path.exists(log): alt = {b["id"]: b for b in json.load(open(log, encoding="utf-8"))}
    alt.update({b["id"]: b for b in bericht})
    json.dump(list(alt.values()), open(log, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("Bericht:", log)


if __name__ == "__main__":
    main()
