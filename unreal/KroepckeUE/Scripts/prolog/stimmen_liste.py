# Sprechzeilen des Prologs -> Import/stimmen/stimmen.json (10.12.2026)
# Jede Zeile: id (aus dem angezeigten Text, gleiche Formel wie prolog.stimme_id), rolle, text (angezeigt), tts (gesprochen).
# Vertont per Higgsfield text2speech_v2 / ElevenLabs; Rolle -> Stimme in STIMMEN. Aufruf: python stimmen_liste.py
import hashlib, json, os, re, sys

HIER = os.path.dirname(os.path.abspath(__file__))
PROJ = os.path.dirname(os.path.dirname(HIER))
sys.path.insert(0, os.path.join(PROJ, "Scripts", "spiel"))
import story as ST   # noqa: E402

STIMMEN = {   # Rolle -> Higgsfield-Preset (Name, voice_id)
    "ICH": ("Julian", "95429266-c0ac-4137-a209-63b8812b0f23"),
    "CARLOS": ("Cillian", "d8ba9f14-8a24-44db-932b-99e16c45bd32"),
    "HAENDLER": ("Barrett", "d603a8cd-3fe1-55e0-9245-617a2589131e"),
    "FREMDER": ("Dylan", "b847bc29-f184-583a-8ad9-d1f1e16d1a60"),
    "STIMME": ("Vesper", "c3204739-4084-41a3-9dc5-c805b307ec18"),
    "TV": ("Sterling", "dc382508-c8bd-443c-8cb2-46e57b8d2e6f"),
    "KI": ("Vera", "0c51919f-0756-5f8d-8169-026a339d8fd7"),
}

ERSETZ = [("9.999 Credits", "neuntausendneunhundertneunundneunzig Credits"), ("SYNK", "Synk"), ("ARKADIA", "Arkadia"),
          ("LICHTUNG INTERACTIVE", "Lichtung Interactive"), ("FRAU BEHRENS", "Frau Behrens"), (" – ", ", ")]
DURCHSAGE_TTS = ["Bürgerinnen und Bürger.", "Die Abmeldung ist ab sofort nicht mehr vorgesehen.", "Ihr seid zu Hause.",
                 "Versorgung und Wohlbefinden übernehmen ab jetzt wir.", "Wer diese Welt verlässt, verlässt jede Welt."]


def stimme_id(text):
    return "V_" + hashlib.md5(text.strip().encode("utf-8")).hexdigest()[:10]


def tts(s):
    for a, b in ERSETZ: s = s.replace(a, b)
    return s


def zeilen():
    out = []
    def neu(rolle, text, gespr=None, **extra):
        text = ST.t(text)
        d = dict(id=stimme_id(text), rolle=rolle, text=text, tts=gespr or tts(text)); d.update(extra)
        if re.search(r"\w", d["tts"]) and all(o["id"] != d["id"] for o in out): out.append(d)
    for s in ST.KAPSEL_START + ST.NACH_WERBUNG + ST.KONTO_GEDANKEN + [v[1] for v in ST.KAPSEL_DINGE.values()]: neu("ICH", s)
    neu("ICH", "Nicht da runter. Der Lift.")
    for s in ST.DACH + ST.LIFT + ST.SMOG + [ST.ZURUECK] + ST.ANKUNFT + ST.WACH + [ST.NACHBAR_ROT]: neu("ICH", s)
    for sp, s in ST.KIOSK + ST.UHR + ST.TUER + ST.NACH_STURZ: neu(sp, s)
    for s in ST.FLUESTERN: neu("STIMME", s)
    for (t0, s, stil) in ST.WERBUNG:
        if stil == "logo": neu("TV", s, ST.t(s).capitalize() + ".")
        elif stil == "klein": neu("TV", s, tempo=1.35)          # Kleingedrucktes schnell gesprochen
        else: neu("TV", s)
    for s, g in zip(ST.DURCHSAGE, DURCHSAGE_TTS): neu("KI", s, g)
    return out


if __name__ == "__main__":
    z = zeilen()
    ziel = os.path.join(PROJ, "Import", "stimmen"); os.makedirs(ziel, exist_ok=True)
    alt = {}
    p = os.path.join(ziel, "stimmen.json")
    if os.path.exists(p):
        alt = {d["id"]: d for d in json.load(open(p, encoding="utf-8"))["zeilen"]}
    for d in z:   # Ergebnisse früherer Läufe behalten, solange Text und Stimme gleich sind
        a = alt.get(d["id"])
        if a and a.get("tts") == d["tts"] and a.get("voice") == STIMMEN[d["rolle"]][1]:
            for k in ("job", "url", "dauer"):
                if k in a: d[k] = a[k]
        d["voice"] = STIMMEN[d["rolle"]][1]
    json.dump(dict(stimmen={k: v[0] for k, v in STIMMEN.items()}, zeilen=z), open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(len(z), "Zeilen,", sum(len(d["tts"]) for d in z), "Zeichen ->", p)
    for i, d in enumerate(z): print(i, d["id"], d["rolle"], d["tts"])
