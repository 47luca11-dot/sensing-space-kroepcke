# Stimmklon lokal (14.12.2026)

## Modell

**Chatterbox** (Resemble AI, `chatterbox-tts` 0.1.7, englisches Modell), **MIT-Lizenz**, auch kommerziell frei.
Klont eine Stimme aus einer kurzen Referenzaufnahme (wirksam sind die ersten ~10 s), kein Training nötig.
Gewählt, weil es unter Windows mit uv glatt läuft, sehr sauberes Englisch spricht, den Vortrag regeln lässt
(`exaggeration`, `cfg_weight`) und auch ohne GPU geht (CPU: ca. 40 s je Take; heute alles auf CPU, weil Unreal lief).
Verworfen: F5-TTS (CC-BY-NC-Gewichte), Fish/OpenAudio (Gewichte nicht-kommerziell), Higgs Audio (zu groß für 8 GB),
VibeVoice (von Microsoft zurückgezogen), Kokoro (kann nicht klonen).
Jede Ausgabe trägt ein unhörbares Perth-Wasserzeichen von Resemble (Lizenz erlaubt das, stört nicht).

- Installiert: `C:/Users/luca/Documents/Sensing Space/Claude Code/tools/tts/chatterbox/.venv` (Python 3.11, torch 2.8.0+cu128,
  läuft auf der RTX 5070 / sm_120). Modelle: `tools/tts/hf` (HF_HOME). Start immer über `tools/tts/chatterbox/run.cmd`
  (PowerShell/cmd) oder `run.sh` (Git Bash); beide setzen die Cache-Ordner und wechseln nach `Scripts/prolog`.
- Nachinstalliert: `setuptools<81` (sonst fehlt `pkg_resources`, das Wasserzeichen-Paket `perth` bricht ab).
- GPU nur ohne laufenden UnrealEditor (8 GB VRAM). `stimmen_klon.py` prüft das selbst; `--cpu` / `--gpu` erzwingt.

## Ablauf

1. `stimmen_klon.py` – Zeilen aus `stimmen_liste.zeilen()` (gleiche ids wie im Spiel) in der Stimme der Referenz sprechen
   → `Import/stimmen/<id>.wav` (Mono 44,1 kHz 16 bit, unbearbeitet). Prüft jeden Take: Whisper small.en hört zurück
   (Wortfehler), Stimm-Ähnlichkeit zur Referenz, Spitzenpegel. Bei mehreren Takes gewinnt der mit den wenigsten
   Wortfehlern, dann der ähnlichere. Protokoll: `Import/stimmen/klon_bericht.json`.
2. `stimmen_wav.py` (System-Python) – jede `Import/stimmen/<id>.wav` zuschneiden, Tempo (Feld `tempo`), Rollen-Färbung
   und Lautheit wie `stimmen_bauen.py` → `Import/stimmen/fertig/<id>.wav`, `dauer` → `stimmen.json`. Neue ids werden
   angehängt, deutsche Einträge bleiben. Sicherung vor dem ersten Lauf: `Saved/stimmen_vor_en_1412.json`.
3. Import in Unreal: `ue_stimmen_import.py` (alle Zeilen mit `fertig/<id>.wav` → `/Game/Prolog/Stimmen/<id>`).
   Headless und rücksichtsvoll: `bash stimmen_import_warten.sh [max_minuten]` wartet, bis kein UnrealEditor läuft, kein
   `Saved/_locks/*.lock` liegt und ≥ 12 GB Commit frei sind, schreibt `Saved/_locks/stimmen.lock`, startet
   `UnrealEditor-Cmd … -run=pythonscript -script=ue_stimmen_import.py -nullrhi`. Log: `Saved/stimmen_import.log`.

`stimmen_bauen.py` überspringt seit heute Zeilen mit `quelle` `chatterbox-klon` oder `aufnahme`, damit ein neuer Lauf
die Klone nicht durch die Windows-Stimme ersetzt. `stimmen_liste.py` weiterhin NICHT als Skript laufen lassen
(überschreibt `stimmen.json`).

## Eine Zeile neu erzeugen

```
"C:\Users\luca\Documents\Sensing Space\Claude Code\tools\tts\chatterbox\run.cmd" stimmen_klon.py --ids V_d2e580d842 --takes 3 --seed 11
cd "C:\Users\luca\Documents\Sensing Space\Claude Code\output\hannover\unreal\KroepckeUE\Scripts\prolog"
python stimmen_wav.py --quelle chatterbox-klon --ids V_d2e580d842
```

Danach Import (Editor ohne PIE, `Saved/_locks` beachten). Aussprache steht in `SPRICH` (z. B. „Torque“, Zahlen ausgeschrieben,
„Hanover“), Vortrag in `STIL` je Rolle: `exaggeration` 0,3 flach … 0,8 dramatisch, `cfg_weight` kleiner = ruhiger und
langsamer, anderer `--seed` = anderer Take. Ein-Wort-Zeilen verschluckt das Modell gern: dafür Trägersatz `"Noon.|It never
gets late."` – der ganze Satz wird gesprochen und nach dem Wort vor `|` geschnitten (Wortzeiten aus Whisper).
Whisper schreibt „Torque“ als „Talk“ und „Residents“ oft als „Residence“ (klingt gleich); `GLEICH` gleicht das aus.

## Stand 14.12.

- Referenz: `Import/stimmen/klon_referenz/TV_Sterling_de.wav` = die 6 deutschen Sterling-Zeilen (ElevenLabs, roh) aneinander,
  19,4 s. Die Stimme spricht damit Englisch (sprachübergreifender Klon).
- Erzeugt: 7 TV-Zeilen (Werbung + Kleingedrucktes) und die 5 Himmelsdurchsagen (Rolle KI, dieselbe Stimme, ruhiger
  Vortrag, die KI-Färbung mit Echo kommt aus `stimmen_wav.py`). Die deutschen KI-Zeilen waren Windows-Hedda.
- Hörprobe: `Import/stimmen/Hoerprobe_TV_EN.mp3` (zuerst eine deutsche Original-Zeile zum Vergleich, dann TV, dann KI).
- Messung: alle 12 fertigen Zeilen von Whisper wortgetreu zurückgehört (einzige Abweichung „You never“ statt „You'll
  never“), −17 LUFS, Spitze ≤ −1,5 dBFS. Stimm-Ähnlichkeit zur Referenz 0,81–0,95 (längere Zeilen ≥ 0,89); zum Vergleich
  deutsche Sterling-Zeilen 0,77–0,95, andere Higgsfield-Stimmen (Julian, Barrett, Cillian …) 0,57–0,78.
- Werbung: TORQ-Zeile 6,7 s + Kleingedrucktes 6,6 s (Tempo 1,35) ab 21,5 s → Ton endet bei ~35 s, `WERBUNG_DAUER` ist
  27 s (der Code wartet, bis der TV-Ton fertig ist; deutsch endete bei ~32 s).
- Platz: `tools/tts` = 11,5 GB (venv mit torch cu128 7,6 GB, Modelle 3,9 GB: Chatterbox 3,0, Whisper small.en 0,9).
  Ganz entfernen = Ordner `tools/tts` löschen.

## Morgen (15.12.): Lucas echte Aufnahmen

**A – Aufnahmen direkt verwenden** (Normalfall): jede Datei als `Import/stimmen/<id>.wav` ablegen (ids in `DIALOGE_EN.md`,
Spalte id; Mono oder Stereo, beliebige Abtastrate). Dann

```
python stimmen_wav.py --quelle aufnahme            # alle vorhandenen <id>.wav
python stimmen_wav.py --quelle aufnahme --rolle ICH,CARLOS
```

und importieren. Dateinamen anders? Kurz umbenennen oder per Liste zuordnen; der angezeigte Text muss genau stimmen.

**B – Figur klonen** (fehlende Zeilen, spätere Textänderungen, oder Luca spricht eine Figur nur kurz ein):
1. Pro Figur 10–30 s saubere Sprache zu einer Referenz zusammenfügen: ruhiger Raum, kein Hall, keine Musik, ganze Sätze,
   im Vortrag der Figur. Beispiel:
   `ffmpeg -i a.wav -i b.wav -i c.wav -filter_complex "[0][1][2]concat=n=3:v=0:a=1,loudnorm=I=-18:TP=-2" -ac 1 -ar 24000 Import/stimmen/klon_referenz/CARLOS.wav`
2. In `stimmen_klon.py` → `REF` eintragen: `"CARLOS": os.path.join(ST, "klon_referenz", "CARLOS.wav")`, Vortrag in `STIL`
   (`ICH`: leise/müde → exaggeration 0,3, cfg 0,4; `HAENDLER` 0,45/0,4; `CARLOS` 0,55/0,5; `STIMME` geflüstert klont schlecht,
   lieber echt aufnehmen).
3. `run.cmd stimmen_klon.py --rolle CARLOS --takes 2` → `python stimmen_wav.py --quelle chatterbox-klon --rolle CARLOS` → Import.

Vorsicht: Ein Klon überschreibt `Import/stimmen/<id>.wav`. Echte Aufnahmen vorher nicht in denselben Ordner legen oder die
Zeilen mit `--ids` ausschließen.

## Ohne deutschen Akzent (15.12.2026)

Der direkte Klon aus der deutschen Sterling-Referenz übernahm auch die deutsche Aussprache. Neu: `stimmen_klon.py --akzentfrei`: der eingebaute englische
Chatterbox-Sprecher liest, danach legt `ChatterboxVC` nur die Stimmfarbe der Referenz darüber. Alle 12 TV/KI-Zeilen so neu (3 Takes), Ähnlichkeit 0,77-0,92.
`--nur-probe` schreibt nur Takes. Alte Fassung: `Saved/sicherung/2026-12-15_stimmen_akzent/`. Hörprobe alt/neu: `Import/stimmen/Hoerprobe_TV_alt_neu_1512.mp3`.
