# Werbestimme ohne Stottern (16.12.2026, Luca: "stottert an paar stellen oder macht komische pausen"): je Zeile viele Takes des eingebauten
# englischen Chatterbox-Sprechers, jeder wird gemessen (Wortfehler, Lücken mitten im Satz, zu lange Pausen, Nachlauf); nur der sauberste
# bekommt die Stimmfarbe der Referenz (ChatterboxVC). Danach werden Pausen auf PAUSE_MAX gekürzt -> Import/stimmen/<id>.wav.
# Aufruf: tools/tts/chatterbox/run.sh stimmen_sauber.py [--ids V_..] [--takes 6] [--gpu]    danach stimmen_wav.py --quelle chatterbox-klon --ids ..
import argparse, json, os, subprocess, sys
HIER = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HIER)
import stimmen_klon as SK, stimmen_liste as L
import numpy as np
PAUSE_MAX = 0.20; LEISE = -38.0
TEXT = {   # gesprochene Fassung: Kommas statt Punkte, damit keine Einzelwort-Sätze entstehen (dort setzte die Stimme ab)
    "V_260e7f5b52": "Remember the sky?",
    "V_b71aafdb4c": "Remember leaves that weren't plastic?",
    "V_3634d26c7f": "Noon.|It never gets late.",
    "V_d2e580d842": "It never gets late.",
    "V_de0abf4ddf": "Full life support included. You'll never have to get up again.",
    "V_20a71a9eae": "Torque, from nine thousand nine hundred and ninety-nine credits. Financed through your capsule rent.",
    "V_6c00244907": "Meridian Interactive, in partnership with the City of Hanover. Logout subject to terms of service. Terms may change.",
}


def luecken(x, sr):
    """Stille-Abschnitte im Inneren (Start s, Dauer s), ab 70 ms"""
    h = int(sr * .01); n = len(x) // h; e = 20 * np.log10(np.sqrt((x[:n * h].reshape(n, h) ** 2).mean(1)) + 1e-6); q = e < LEISE + min(0, e.max() + 12)
    aus, s = [], None
    for k in range(n):
        if q[k] and s is None: s = k
        if not q[k] and s is not None:
            if k - s >= 7 and s > 0: aus.append((s * .01, (k - s) * .01))
            s = None
    return aus


def kuerzen(x, sr):
    """Pausen über PAUSE_MAX in der Mitte herausschneiden, 10 ms überblendet"""
    f = int(.01 * sr); r = np.linspace(0, 1, f)
    for s, d in reversed(luecken(x, sr)):
        if d <= PAUSE_MAX: continue
        a = int((s + PAUSE_MAX / 2) * sr); b = int((s + d - PAUSE_MAX / 2) * sr)
        x = np.concatenate([x[:a], x[a:a + f] * (1 - r) + x[b - f:b] * r, x[b:]])
    return x


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--ids", default=""); ap.add_argument("--takes", type=int, default=6); ap.add_argument("--gpu", action="store_true")
    ap.add_argument("--seed", type=int, default=300); ap.add_argument("--probe", default=""); a = ap.parse_args()
    import torch, torchaudio as ta, librosa
    from chatterbox.tts import ChatterboxTTS
    from chatterbox.vc import ChatterboxVC
    from transformers import pipeline
    dev = "cuda" if a.gpu else "cpu"
    if dev == "cpu": torch.set_num_threads(6)
    m = ChatterboxTTS.from_pretrained(device=dev); vc = ChatterboxVC(m.s3gen, dev); grund = m.conds
    asr = pipeline("automatic-speech-recognition", model=SK.ASR, device=0 if a.gpu else -1)
    probe = a.probe or os.path.join(os.environ["TEMP"], "stimmen_sauber"); os.makedirs(probe, exist_ok=True)
    ids = [i for i in a.ids.split(",") if i] or list(TEXT); Z = {d["id"]: d for d in L.zeilen()}; bericht = {}
    for i in ids:
        voll = TEXT[i]; text = voll.split("|")[0]; erlaubt = sum(text.count(c) for c in ",.?") - 1; takes = []
        for k in range(a.takes):
            torch.manual_seed(a.seed + 37 * k); m.conds = grund
            w = m.generate(voll.replace("|", " "), exaggeration=.5, cfg_weight=.5, temperature=.6).squeeze(0).cpu().numpy()
            if "|" in voll:
                ch = asr(librosa.resample(w, orig_sr=m.sr, target_sr=16000), return_timestamps="word")["chunks"]; n = len(text.split())
                if len(ch) <= n: continue
                g = [(s, d) for s, d in luecken(w, m.sr) if s > .15]
                cut = g[0][0] + min(g[0][1] / 2, .12) if g else (ch[n - 1]["timestamp"][1] + ch[n]["timestamp"][0]) / 2
                w = w[:int(cut * m.sr)]
            w = librosa.effects.trim(w, top_db=42)[0]; w16 = librosa.resample(w, orig_sr=m.sr, target_sr=16000)
            hyp = asr(w16.copy())["text"].strip(); e = min(SK.wer(text, hyp), SK.wer(Z[i]["text"], hyp))
            g = sorted((d for _, d in luecken(w, m.sr)), reverse=True); falsch = g[max(0, erlaubt):]          # mehr Lücken als Satzzeichen = Stocken
            tempo = len(w) / m.sr / max(1, len(text)); takes.append([e * 3 + sum(falsch) * 4 + sum(max(0, d - .35) for d in g[:max(0, erlaubt)]), tempo, k, w, hyp, [round(d, 2) for d in g]])
            print(i, "t%d" % k, "WER %.2f" % e, "%.2fs" % (len(w) / m.sr), "Luecken", takes[-1][5], "zu viel", [round(d, 2) for d in falsch], "|", hyp, flush=True)
        if not takes: print(i, "KEIN TAKE"); continue
        med = float(np.median([t[1] for t in takes])); best = min(takes, key=lambda t: t[0] + abs(t[1] / med - 1))
        q = os.path.join(probe, i + "_q.wav"); ta.save(q, torch.tensor(kuerzen(best[3], m.sr)).float()[None], m.sr)
        x = vc.generate(q, target_voice_path=SK.REF["TV"]).squeeze(0).cpu().numpy(); x = kuerzen(librosa.effects.trim(x, top_db=42)[0], m.sr)
        hyp = asr(librosa.resample(x, orig_sr=m.sr, target_sr=16000))["text"].strip(); p = os.path.join(probe, i + ".wav"); ta.save(p, torch.tensor(x).float()[None], m.sr)
        subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", p, "-ac", "1", "-ar", "44100", "-sample_fmt", "s16", os.path.join(SK.ST, i + ".wav")], check=True)
        bericht[i] = dict(take=best[2], dauer=round(len(x) / m.sr, 2), luecken=[(round(s, 2), round(d, 2)) for s, d in luecken(x, m.sr)], whisper=hyp, wer=round(min(SK.wer(text, hyp), SK.wer(Z[i]["text"], hyp)), 2))
        print("->", i, bericht[i], flush=True)
    json.dump(bericht, open(os.path.join(SK.ST, "sauber_bericht.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1); print("FERTIG", len(bericht))


if __name__ == "__main__": main()
