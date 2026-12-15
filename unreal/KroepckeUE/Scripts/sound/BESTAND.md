# Klang-Bestand Kröpcke-Spiel (Stand 3.12.2026, nachts)

Vorher = vor dieser Sitzung. "synthetisch" = im Code errechnet, keine Aufnahme.

## Browserfassung (`web/js`) — unverändert
| Klang | Datei | Auslöser | Art |
|---|---|---|---|
| Wind/Fahrtrauschen | `fx.js` (setWind) | Tempo der Figur | synthetisch, gefiltertes Rauschen |
| Schritt | `fx.js` (step) | Schrittweite | synthetisch, ein kurzer Rausch-Klick für alle Böden |
| Landung, Scan | `fx.js` (thud, scan) | Aufprall, Scan-Taste | synthetisch |
| Drohne: Summen, Zielton, Alarm | `drohnen.js` | Drohne in Sicht | synthetisch; Drohnen gibt es in Unreal nicht |

## Unreal vorher
| Klang | Asset | Auslöser | Art |
|---|---|---|---|
| Regen | `/Game/Spiel/Sound/S_Regen` (12 s, 1 Schleife) | `hud.py` bei Regen | synthetisch |
| Tauben: Gurren 1–8, Abflug 1–3, Landung (Flattern ungenutzt) | `/Game/Tauben/Sound` | `tauben.py` `ton()` | synthetisch, 44,1 kHz |
| **alles andere** | – | – | **fehlte**: Schritte, Atem, Kleidung, Stadt, Verkehr, Bahn, Cafés, Brunnen, Wind, Grappler, Rutschen, Landung, Scan, Menü, Roller |

## Unreal jetzt (`/Game/Spiel/Klang/S_*`, 375 Dateien + 13 Tauben, 48 kHz / 16 Bit)
| Gruppe | Inhalt | Ausgelöst in `spiel/sound.py` |
|---|---|---|
| Schritte | 9 Böden (Pflaster, Platten, Asphalt, Beton, Fliesen, Holz, Gras, Kies, Metallgitter) × Gehen 8 / Rennen 8 / Schleichen 6, dazu Nässe-Schicht | Fußknochen der Figur; Boden aus Material unter dem Fuß, sonst Klangkarte |
| Körper | Atem in Stufen, Kleidung, Landung leicht/schwer, Rutschen je Boden | Anstrengung, Fallhöhe, Rutschzustand |
| Stadt | Menschen dicht/locker, Café, ferner Verkehr, Grundton Tag/Nacht, Autos (trocken/nass), Stadtbahn, U-Bahn unter dem Platz, Rollkoffer, Fahrrad, ferne Glocke | Ort (`Import/sound/klangkarte.json` aus OpenStreetMap) + Uhrzeit |
| Wetter | Regen auf Pflaster, Pfütze, Blättern, Dach, Rinne; Wind Stadt/Blätter/Kopf; Brunnen | Regenregler, Dach über dem Kopf, Tempo |
| Grappler | Schuss, Einschlag, Spule, Winde, Seil, Lösen | Grappler-Zustand |
| Roller | Nabenmotor, Reifen je Boden, Klappern, Bremse, Ständer, Klingel, Stoß | `S["roller"]`, siehe `SCHNITTSTELLE.md` |
| Bedienung | Menü, Scan, Brille, Pause | `S["ui_ton"]`, Zustandswechsel |

Hall: 5 Hallräume (`RE_*`), gewählt nach Strahlenproben gegen die umliegenden Fassaden und die Decke.

## Eigene Aufnahmen: Luca und Mo (8.12.2026)
| Klang | Asset | Auslöser | Art |
|---|---|---|---|
| Luca: Schritte Gehen 1–8, Sprint 1–8, Sprint-Atem 1–10 | `S_luca_schritt_gehen_*`, `S_luca_schritt_rennen_*`, `S_luca_atem_sprint_*` | `sound.py`, Figuren Luca1/Luca2 (`EIGEN`) | echt: WhatsApp-Audio 4.12. (`echt/quelle/luca_aufnahme_2026-12-04.m4a`) |
| Mo: Schritte Gehen 1–8, Sprint 1–8, Sprint-Atem 1–4 | `S_mo_schritt_*`, `S_mo_atem_sprint_*` | `sound.py`, Figur Mo | echt: WhatsApp-Sprachnachricht 4.12. (`echt/quelle/mo_aufnahme_2026-12-04.ogg`); kein Sprint aufgenommen, Sprint = gekürzter Gehschritt |
| Helle Bodenschicht je Boden (Pflaster, Platten, Asphalt, Beton, Fliesen) × Gehen/Rennen × 4 | `S_hell_<boden>_<gang>_*` | leise (−8 dB) unter den Aufnahme-Schritten auf harten Böden | Spiel-Schritte über 1,2 kHz (Sohle, Grus), aus `roh/schritt_*` |

- Regeln in `spiel/sound.py`: Schleichen = Gehschritt leiser; Gras/Kies behalten den Bodenklang; Metall/Holz bekommen ihn −7 dB dazu; ruhiger Atem bleibt synthetisch, Atem schnell/keuchen kommt aus der Aufnahme.
- Schneiden: `python figur_aufnahme.py <figur> <quelle.wav> echt` (Abschnitte je Figur in `PROFIL`), helle Schicht: `python figur_aufnahme.py --hell roh`, dann `python z_pegel.py luca_ mo_ hell_`.
- Aufhellung der Schritte (Handy am Körper + WhatsApp klingen dumpf): Rauschabzug sanft mit 512er-Fenster, EQ −9 dB unter 200 Hz, +8 dB um 3,2 kHz, +4 dB über 6 kHz, Rauschfahne nach dem Schritt ausgeblendet.
- Import headless: `UnrealEditor-Cmd.exe KroepckeUE.uproject -run=pythonscript -script=Scripts/sound/ue_import_eigen.py -unattended -nullrhi`.
- Neue Figur mit Aufnahme: Profil in `figur_aufnahme.py`, Kürzel in `EIGEN`/`EIGEN_VAR` (`sound.py`), Präfix in `ue_import_eigen.py`.
