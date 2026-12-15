# Schnittstelle spiel/sound.py (Nacht 3.12., Sitzung ue-sound)
sound.py beobachtet nur den Zustand `S` je Frame; niemand muss sound.py importieren. Fehlende Felder sind ok.

## Roller
- Liest die Felder aus `spiel/roller.py`: `S["roller"]` (`aktiv`, `tempo_ms`, `last`, `bremse`, `untergrund`, `stoss`) und liest + leert `S["roller_ereignis"]` (staender_hoch, staender_runter, tritt, motor_an, auf, ab, bordstein, anprall).
- Klingel: Taste B während der Fahrt, macht sound.py. Motor, Reifen je Boden, Nässe, Klappern, Bremse, Ständer ebenso.
- Versteht zusätzlich `v`/`kmh`/`gas`/`ort` und Zähler `klingel`/`staender`/`stoss` (falls jemand sie setzt).

## Tauben
- sound.py fasst `spiel/tauben.py` nicht an. Neue Dateien unter denselben Namen in Import/Tauben/sound, alte Fassung in Import/Tauben/sound_alt_0312.
- Beim Spielstart umhüllt sound.py zur Laufzeit `tauben.ton()`: Gesamt-/Effekte-Regler und Nachtruhe wirken so auch auf Tauben.

## UI
- `lautstaerke(S, gesamt, umgebung, effekte)` ist vorhanden (hud.py ruft sie auf), `REGEN = True` (sound.py übernimmt den Regen und liest S["regen"]).
- UI-Klicks: `S["ui_ton"]` = Liste, an die hud/start Namen anhängen: "hover", "klick", "zurueck", "auf", "zu", "start", "toast", "regler". sound.py spielt und leert sie.

## Nachtruhe
- `Saved/Sound/stumm.txt` = "<Ablauf in Unix-Sekunden> <Pegelfaktor>"; abgelaufen oder gelöscht = normale Lautstärke.
