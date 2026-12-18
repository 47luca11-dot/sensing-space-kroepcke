# ElevenLabs-Aufnahmen (mehrere Zeilen je Datei) in Einzelzeilen schneiden (16.12.2026)
# Jede Datei wird an den Pausen zerlegt, jedes Stück mit Whisper gehört und der Reihe nach den Zeilen aus stimmen_liste.zeilen()
# zugeordnet. Von mehreren Versionen gewinnt die, die Whisper am besten versteht. Ergebnis: <ziel>/<id>.wav (mono 44100),
# danach wie immer stimmen_wav.py --quelle elevenlabs --rolle <ROLLE>.
# Aufruf: HF_HOME=<tools/tts/hf> HF_HUB_OFFLINE=1 <chatterbox-venv>/python -B stimmen_schneiden.py --quelle <ordner> --ziel <ordner> [--schreiben]
import argparse, glob, json, os, re, subprocess, sys, wave
import numpy as np

HIER = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HIER)
import stimmen_liste as L   # noqa: E402

SR = 44100
# So wurde gesprochen, wenn es vom Untertitel abweicht (Anfang des Untertitels -> gesprochener Text)
GESPROCHEN = {
    "They say you've got a TORQ": "They say you've got a Torque.",
    "TORQ. From": "Torque. From nine thousand nine hundred ninety-nine credits. Financed through your capsule rent.",
    "MERIDIAN INTERACTIVE": "Meridian Interactive, in partnership with the City of Hanover. Logout subject to terms of service. Terms may change.",
}
# Aufgenommen, aber nicht mehr im Drehbuch: werden erkannt und weggeworfen
ALT = {"ICH": ["Nobody down here anymore. Just the maintenance units.", "They keep sweeping. Nobody told them to stop."],
       "HAENDLER": ["Still on your feet. Don't see that much anymore."]}
ZAHL = {"two hundred and twelve": "212", "two hundred": "200", "one fifty": "150", "nine nine nine nine": "9999", "forty four seventy one": "4471",
        "nine thousand nine hundred ninety nine": "9999", "nine thousand nine hundred and ninety nine": "9999", "ten thousand": "10000", "fifteen": "15", "twelve": "12"}


def norm(s):
    s = re.sub(r"\[.*?\]", " ", s.lower()).replace("’", "'").replace("ö", "o").replace("'", "").replace("$", "")
    s = re.sub(r"(?<=\d),(?=\d)", "", s); s = re.sub(r"[^a-z0-9]+", " ", s).strip()
    for a, b in sorted(ZAHL.items(), key=lambda x: -len(x[0])): s = re.sub(r"\b%s\b" % a, b, s)
    return s.replace(" ", "")


def abstand(a, b):
    v = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        w = [i]
        for j, y in enumerate(b, 1): w.append(min(v[j] + 1, w[-1] + 1, v[j - 1] + (x != y)))
        v = w
    return v[-1]


def laden(p):
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", p, "-ac", "1", "-ar", str(SR), "-f", "s16le", "-"], capture_output=True, check=True)
    return np.frombuffer(r.stdout, np.int16).astype(np.float32) / 32768


def pausen(x, db, lang):
    n = int(SR * .01); m = len(x) // n
    e = np.sqrt((x[:m * n].reshape(m, n) ** 2).mean(1) + 1e-12); e = 20 * np.log10(e / np.percentile(e, 95))
    still = e < db; out = []; i = 0
    while i < m:
        if still[i]:
            j = i
            while j < m and still[j]: j += 1
            if (j - i) * .01 >= lang and i > 0 and j < m: out.append((i + j) / 2 * n)
            i = j
        else: i += 1
    return [0] + [int(p) for p in out] + [len(x)]


def hoeren(pipe, x):
    import scipy.signal as sg
    y = sg.resample_poly(x, 160, 441).astype(np.float32); y = y / (np.abs(y).max() + 1e-6) * .8
    y = np.concatenate([np.zeros(8000, np.float32), y, np.zeros(8000, np.float32)])
    return pipe({"raw": y, "sampling_rate": 16000})["text"].strip()


def zuordnen(stuecke, zeilen):
    """Stücke der Reihe nach auf Zeilen verteilen, jede Zeile bekommt mindestens ein Stück. -> (Kosten, [(von, bis)])"""
    S, Z = len(stuecke), len(zeilen); INF = 1e9
    if S < Z: return INF, None
    D = [[INF] * (S + 1) for _ in range(Z + 1)]; V = [[0] * (S + 1) for _ in range(Z + 1)]; D[0][0] = 0
    for z in range(1, Z + 1):
        for s in range(z, S + 1):
            for k in range(max(z - 1, s - 9), s):
                if D[z - 1][k] >= INF: continue
                c = D[z - 1][k] + abstand("".join(stuecke[k:s]), zeilen[z - 1])
                if c < D[z][s]: D[z][s] = c; V[z][s] = k
    if D[Z][S] >= INF: return INF, None
    g = []; s = S
    for z in range(Z, 0, -1): g.append((V[z][s], s)); s = V[z][s]
    return D[Z][S], g[::-1]


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--quelle", required=True); ap.add_argument("--ziel", required=True); ap.add_argument("--schreiben", action="store_true")
    a = ap.parse_args()
    import torch
    from transformers import pipeline
    pipe = pipeline("automatic-speech-recognition", "openai/whisper-small.en", device=0 if torch.cuda.is_available() else -1, chunk_length_s=30)
    alle = []
    for z in L.zeilen():
        g = next((v for k, v in GESPROCHEN.items() if z["text"].startswith(k)), z["text"]); alle.append((z["id"], z["rolle"], g))
    for r, t in ALT.items(): alle += [(None, r, s) for s in t]
    best = {}
    for p in sorted(glob.glob(os.path.join(glob.escape(a.quelle), "**", "*.mp3"), recursive=True)):
        x = laden(p); ganz = hoeren(pipe, x); gn = norm(ganz)
        # welche Zeilen stecken in dieser Datei? Reihenfolge aus dem gehörten Text
        fund = []
        for id_, rolle, t in alle:
            n = norm(t); lo = 10 ** 9; wo = 0
            for schritt in range(0, max(1, len(gn) - len(n) + 1)):
                f = gn[schritt:schritt + len(n)]
                if f == n: lo, wo = 0, schritt; break
            else:
                if len(n) > 7:
                    for schritt in range(0, max(1, len(gn) - len(n) + 1), 2):
                        d = abstand(gn[schritt:schritt + len(n)], n)
                        if d < lo: lo, wo = d, schritt
            if lo <= len(n) * .28: fund.append([wo, id_, rolle, t, n])
        if not fund: print("?? nichts erkannt:", os.path.basename(p), ganz[:80]); continue
        rolle = max({f[2] for f in fund}, key=lambda r: sum(len(f[4]) for f in fund if f[2] == r))
        lang = sum(len(f[4]) for f in fund if f[2] == rolle)
        fest = [f for f in fund if f[2] == rolle]
        if rolle in ("ICH", "HAENDLER", "CARLOS") and lang > 250:      # große Aufnahme = ganze Rolle in Drehbuch-Reihenfolge
            alt_txt = open(os.path.join(a.quelle, rolle + ".txt"), encoding="utf-8").read() if os.path.exists(os.path.join(a.quelle, rolle + ".txt")) else ""
            if alt_txt:
                nach = {norm(t): i for i, r, t in alle if r == rolle}
                fest = [[k, nach.get(norm(s)), rolle, s, norm(s)] for k, s in enumerate(x.strip() for x in alt_txt.split("\n") if x.strip())]
        else:
            fest.sort(key=lambda f: f[0])
        Zn = [f[4] for f in fest]; erg = None
        for db, d in ((-35, .18), (-30, .12), (-40, .25), (-25, .10)):
            P = pausen(x, db, d); P = [P[0]] + [q for i, q in enumerate(P[1:], 1) if q - P[i - 1] > SR * .12 or i == len(P) - 1]
            st = [norm(hoeren(pipe, x[P[i]:P[i + 1]])) for i in range(len(P) - 1)]
            c, g = zuordnen(st, Zn)
            if g and (erg is None or c < erg[0]): erg = (c, g, P, db)
            if c <= len("".join(Zn)) * .04: break
        print("\n== %s\n   Rolle %s, %d Zeilen, %.1f s" % (os.path.basename(p), rolle, len(fest), len(x) / SR))
        if erg is None: print("   !! nicht zuzuordnen:", ganz); continue
        c, g, P, db = erg
        for (von, bis), f in zip(g, fest):
            y = x[P[von]:P[bis]]; h = hoeren(pipe, y); fehl = abstand(norm(h), f[4]) / max(1, len(f[4]))
            print("   %-14s %5.2fs Fehler %.2f | %s | %s" % (f[1] or "(gestrichen)", len(y) / SR, fehl, f[3], h if fehl > 0 else "="))
            if f[1] and (f[1] not in best or fehl < best[f[1]][0] - .02): best[f[1]] = (fehl, y, os.path.basename(p), f[2], f[3], h)
    print("\n==== Ergebnis"); rol = {}
    for id_, r, t in alle:
        if id_: rol.setdefault(r, [0, 0]); rol[r][1] += 1; rol[r][0] += id_ in best
    print(rol)
    for id_, r, t in alle:
        if id_ and id_ not in best and r != "CARLOS": print("FEHLT", r, id_, t)
    for id_, b in best.items():
        if b[0] > .12: print("UNSICHER %.2f" % b[0], b[3], id_, b[4], "| gehört:", b[5])
    if a.schreiben:
        os.makedirs(a.ziel, exist_ok=True)
        for id_, b in best.items():
            with wave.open(os.path.join(a.ziel, id_ + ".wav"), "wb") as w:
                w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((np.clip(b[1], -1, 1) * 32767).astype(np.int16).tobytes())
        json.dump({k: dict(fehler=round(b[0], 3), datei=b[2], rolle=b[3], text=b[4]) for k, b in best.items()}, open(os.path.join(a.ziel, "schnitt.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        print(len(best), "wavs ->", a.ziel)


if __name__ == "__main__":
    main()
