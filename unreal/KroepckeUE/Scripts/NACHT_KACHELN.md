# Kachel-Sitzung Nacht 3.12. – Plan (bei Kontextverlust hier weiterlesen)
1. Editor starten (Sperre `_lock.sh nimm editor kacheln 40`), Karte gesichert: Saved/Karten_Backup/Kroepcke_vor_nacht_0312.umap
2. EIN Speichertest mit Zeitmessung (_speichertest.py).
3. Architektur: jede Ringkachel = eigene Karte /Game/Maps/Ring/R_<kachel> (NICHT im Kern-Level registriert, sonst laedt der Editor sie mit).
   Bauen mit GEOEFFNETER Kachelkarte (Kern nicht geladen -> wenig RAM). Laufzeit: spiel/ring.py laedt per LevelStreamingDynamic.load_level_instance
   nach Distanz, entlaedt fern; ausserhalb LoD2-Fernmodell je Kachel (einfaches Mesh).
   Auch die 4 Diagonalkacheln aus dem Kern-Level in Kachelkarten auslagern. Kern = kroepcke + 4 direkte Nachbarn.
4. NavCollision aus (has_navigation_data False), Kollision nur w/b + Fassaden, Daecher ohne; RT aus fuer Ringkacheln.
5. Memreport-Irrtum: 'UAV Buffers 10,8 GB' sind 9,7 GB RESERVIERT, nicht belegt; real ~7,3 GB GPU.
## Stand 04:03
- Fertige Kachelkarten: R_k_172_172, R_k_m172_172. k_172_-172 halb (Material neu), k_-172_-172 offen. Danach _kern_lauf.sh (Kern ausduennen, Arkade, Fern), dann _kachel.sh fuer Ring 2+3.
- _kachel.sh k_... baut Kacheln (Materialslots nur noch EINMAL je Mesh gesetzt: _SETM/_SM in kachel_bau.py). _neustart.sh /Game/Maps/Ring/R_k_172_172 = kleiner Editor (8 GB).
- Laufzeit-Nachladen: spiel/ring.py (noch nicht in installieren() eingetragen, ungetestet). Fern: fern_zellen.py (Subagent) -> fern_setzen.py.
- 87 % Wochenlimit (ab 85 % nichts Neues). Nur EIN headless Blender, Sperre headless. Reihenfolge Editor: Play/UI 25 min (ab 04:02), Tauben 15, dann Kacheln.
- Hartes Beenden 04:00 einmalig nach Ausnahme 03:49 benutzt, die Ausnahme ist damit verbraucht.
## Auftrag 04:05 (Koordinator, Nutzerworte): „ja aber du solslt auch mehrere kacheln schaffen, damit ue endlich mal so weit ist wie der browser“; Limit 87 % Woche, ab 85 % nur abschliessen
Reihenfolge: 1 Speicher/Teil-Level, 2 die 15 vorbereiteten Kacheln bis +-516 m, 3 Flaeche bis Browser-Grenze (x -900..800, z -900..900) als LEICHTE Fassung
(Browser-Gebaeude + Boden, einfache Materialien, Nanite, Nachladen), 4 innen nach aussen aufwerten. Nach jeder Runde Zahl fertiger Kacheln melden.
- Roller: h_ue_setzen.py laeuft in _kern_lauf.sh vor dem Speichern; Zeile "Roller gesetzt" an local_e25a6096 melden, Fenster Roller ca. 05:15 (25 min). "Tauben dran" an local_f7d03511 sobald Kernkarte offen. Ordner Roller nicht loeschen.

## Stand 04:25 (3.12.)
- LEICHTE FASSUNG zuerst (Koordinator): 89 Gebäudezellen + 105 Bodenzellen in Import/fern, `_fern.sh` läuft seit 04:19 (~12 Zellen je 2 min), danach `ue fern_mat.py` (Texturen je FERNB_*-Material).
- Grenzen der leichten Fassung: Boden endet bei ~860 m Radius (Browserdaten), kein Boden unter Gebäuden, keine Möbel/Bäume/Schilder, Street-View-Korrekturen nicht enthalten.
- Prüfbilder ohne Kern: `pruefkarte.py` (ZEIGEN, KAMS davor setzen), Karte nie speichern. Danach Diagonalen, dann `_kern_lauf.sh`.

## Stand 06:20 (3.12.) – Abstürze geklärt, neuer sicherer Weg
- Regel: Mesh ändern -> Unreal baut im Hintergrund neu; sofort gespeichert = Müll-Grenzen = Absturz/90 GB. Darum Kernmeshes NICHT mehr ändern. `mesh_neu.py` (einlesen) und 30 s später `_mn2.py` (sichern, nur wenn gut).
- Kernmeshes 33: alle gut außer k_0_-172_nah_d0 (im GLB leer). Korrekturen 483: alle gut.
- Material Kern: `_kern_mat.sh` (kleiner Editor) schreibt `Import/kern_material_<K>.json`; in der Kernkarte dann `kern_material_setzen.py` (Komponenten-Overrides).
- `_kern_lauf.sh` NICHT mehr benutzen (alter Weg). `kaputt.py` nie in der Kernkarte (liest halbfertige Meshes neu ein).

## Stand 06:42 (3.12.) – Kernkarte ausgedünnt, Nachladen aktiv
- Kroepcke.umap 06:39 gespeichert: PBR-Materialien als Komponenten-Overrides (1052 Slots), 4 Diagonalen raus, Umland tiefer, 60 Roller (5 ohne Boden, 3 kein Platz). Backups Saved/Karten_Backup/Kroepcke_0630_mat|0633_duenn|0641_roller.umap.
- `spiel/ring.py` in kern.installieren() aktiv (Sicherung Saved/kern_vor_ring_0635.py). PIE ok: Fernstadt 100 Zellen, k_172_172 und k_0_344 blenden ein (k_0_344 brauchte > 70 s). Privat in PIE 28 GB, Kern offen 22 GB.
- OFFEN: Füllboden schaut durch Asphalt (Ringkarten: Füllboden 8 cm tiefer), Bildrate ~4 fps bei k_0_344 (Ursache offen), k_172_-344 noch im Kern, Naht/Rand/Nebel, Fassadenmaterial Fernstadt, gestrichelte Linien, Browser-Vergleich, R_k_344_m172 prüfen, Detailkacheln k_-172_-344 k_-344_-172 k_344_172 k_-344_172 k_172_344 k_-172_344 k_172_-344 k_-516_-172 k_-516_0 k_0_-516 k_0_516 k_516_0, Kiosk-Arkade (import-Schritt im Kern), Kiosk-Bilder.

## Stand 06:50
- Figuren hat die Kernkarte um 06:40:26 versehentlich selbst gespeichert (altes bau_splats.py). Geprüft per Namensvergleich: weg sind 142 alte Splat-Teile + 1 Vorschau-Actor, sonst nichts. Karte bleibt; Sicherung Saved/Backup_gs_0312/Kroepcke_vor_splats_0640.umap.
- R_k_344_m172 (54 KB): Kette laut _kachel2.log komplett (11 Teile, 229 Materialslots, 4 Bäume, 0 Möbel), alle Asset-Dateien da. Im Bild noch NICHT geprüft.
- Bildrate: _mess.sh <name> "<cvar wert;...>" [sek] misst Frame/Game/Render/GPU über csvprofile, Ergebnis in Saved/_fps_mess.txt. Noch nichts gemessen.
- Vorher-Bilder Kröpcke vom 28.11.: n1_Kamera_kroepcke_n, p1_SV_platz_222; Nachher mit denselben Kameras im eigenen Fenster.
- Fenster laut Koordinator 06:44: Figuren bis ~06:55, ich 20 min Bildrate, Roller 07:15, Tauben/Regen/Sound 07:40, ab 07:55 ich. 09:00 letzter Import, 09:30 gespeichert.

## Stand 07:08
- Bildrate: Ursache voller Grafikspeicher, Messreihe in Saved/_fps_mess.txt, Modul spiel/leistung.py (Sicherung Saved/kern_vor_leistung_0657.py). Echter Spielstart mit 80 % noch nicht nachgemessen, Zurücknehmen am Ende noch nicht geprüft.
- 06:59 Grafikabsturz (Log Saved/Logs/_gpuabsturz_0659.log), Editor PID 7460 wird nach der 10-min-Regel beendet (_hart7460b.sh), dann kleine Karte R_k_344_m172.
- Danach: Play/UI M_PP_Kulisse (≤5 min) → _vorwaermen.sh (alle Ringkarten, Füllboden -4 cm) → Kernkarte → _gs2_setz2.py → Figurentest LUCA 2/MO/CARLOS → sichern + speichern → Roller → Testblock → ich.
- Bleibt das Nachladen unsicher: Detailkacheln im Spiel aus, nur Kern + Fernstadt (Koordinator 07:08).
- Kröpcke-Uhr: im Bild ue_mess1.png zackige helle Fläche im Pflaster am Sockel (vermutlich Füllboden der Kernkachel), noch nicht geprüft.

## Stand 07:19
- Kernkarte 07:16:54 gespeichert mit GS2_Luca1, 60 Roller geprüft. Sicherungen Kroepcke_vor_0717_gs2.umap / Kroepcke_0718_gs2.umap.
- Figurentest (Menü + Spiel, alle vier) ok, 0 Fehler; Kröpcke 46 fps mit CARLOS als Mesh (Messung 14; Zifferntaste 1 im Spiel = Carlos, 2 = Luca1). LUCA 1 als Splat mit Modul im frischen Editor NICHT gemessen, vorher 36 fps (Messung 11). Zeile 13 (Oper) war ungültig, leistung.py nimmt Werte zurück (Log).
- Ringkarten: _vorwaermen.sh gelaufen (9 Karten, Füllboden -4 cm, gespeichert; Sicherung Karten_Backup/Ring_0711). Auffällig nur k_-172_-172_nah_d0 (in der Quelle leer).
- Editor frisch 07:13, PID 9592, 21 GB. Roller bis ~07:43, Testblock bis ~08:00, dann ich:
  1. Nachladen Oper (172,150) und k_0_344 / k_344_0 mit 55 m / max 2 Kacheln, Bildrate + Grafikspeicher; unsicher = Detailkacheln aus (ring.py: Liste k leeren, Fernstadt lassen).
  2. Füllboden Kernkarte (alle fünf bei +4,5; Uhrsockel (-2,0) ragt bis 14 cm) tiefer, im Bild prüfen, dann speichern.
  3. ./_pruef.sh k_0_-344 k_344_-172, Bahnhof, Kröpcke Nachher (Kamera_kroepcke_n, SV_platz_222).
  4. Kern ohne "ring" messen: play/cmd.sh '[{"ohne":"ring"},{"pie":"an"}]' (danach {"mit":1}).
- Vorschaubild LUCA 1 im Menü unscharf (Figuren 07:20), Vermutung PoolSize 2000: mit 3500 gegenprüfen. ue_gs_ohne_rt.png zeigt CARLOS: neu aufnehmen mit Taste Two und Füßen im Bild.
- Dunkle Mesh-Figuren: dieselbe Figur am selben Ort mit/ohne HWRT vergleichen.

## Stand 08:13 — nachladende Detailkacheln im Spiel AUS
- Schalter `DETAIL = False` in spiel/ring.py (Sicherung Saved/ring_vor_0812.py). Kern + Fernstadt bleiben. Wieder an: True setzen, installieren().
- Ein Play-Start, LUCA 1 Splat, frischer Editor (_fps_mess.txt 20-23): Kröpcke 21,1 fps (zurück am Ende 31,6), Oper mit k_172_172 43,1, k_344_0 48,1 (Figur stand auf einem Dach), Grafikspeicher höchstens 7553 MB, Entladen geht, kein Absturz.
- Rundfahrt über die sieben anderen (nur Statuswert, keine saubere Messung): k_-172_-172 14,2, k_0_-344 13,9, k_344_-172 13,8, k_172_-172 22,5, k_0_344 19,9, k_-172_172 32,8, k_-344_0 45,1. ABER: geladen wurden dabei nur k_-172_172 (> 25 s) und k_-172_-172 (nach > 100 s noch nicht sichtbar, blockiert die Warteschlange). Die fünf anderen sind NICHT getestet. Warum das Laden hängt, ist nicht untersucht.
- Opernkachel k_172_172: hinterer Teil der Oper dunkelbraun, Säulen olivgrün, Fenster gegenüber grün. War schon 06:38 so (ue_ring2.png). Verdacht: falsche Materialzuordnung eines Teils, nicht untersucht.
- Nicht gemacht: Füllboden Kernkarte (Uhrsockel), Bilder k_0_-344 / k_344_-172 / Bahnhof, Kröpcke vorher/nachher, Kern ohne ring, Kiosk-Arkade, zwölf fehlende Detailkacheln.

## Stand 08:16 (Übergabe an Play/UI)
- Endzustand: DETAIL aus, frischer Editor mit Kernkarte, Karte unverändert 07:16:54 (2156 Actors), Sperre frei. Kröpcke LUCA 1 35,6 fps (Messung 30), außen 54-60 (Status), 0 Fehler, Vram ~7,6 GB.
- Fernstadt sichtbar fast ohne Bodentextur, Spalt zwischen Bodenzellen an der Oper (172,150): nächster Schritt wäre ein Bodenmaterial mit Textur, nicht das Nachladen.

## Stand 08:41 — Fernstadt-Texturen gebaut, gemessen, ZURÜCKGELEGT (alter Stand aktiv)
- Aktiv: Fernstadt.umap (05:28) und 81 Materialien, byte-gleich mit Karten_Backup/Fern_0828. Kernkarte unverändert.
- Texturierter Stand: Karten_Backup/Fern_0834_textur (Fernstadt.umap mit 44 Unterboden-Teilen, Mat, M_FernPBR). Einsetzen: `bash _fern_zurueck.sh ../Saved/Karten_Backup/Fern_0834_textur <neue Ablage>` (beendet den Editor sauber, danach _neustart.sh).
- M_FernPBR ist eine Kopie von M_KroepckePBR mit Nanite-Kennung: Fernstadt-Meshes sind Nanite, die Kern-Meshes bis auf Bäume nicht. M_KroepckePBR selbst nicht auf die Fernstadt legen (3670 Instanzen neu kompilieren). Skripte: fern_stein.py, fern_unterboden.py.
- Messung, je ein Play-Start im frischen Editor, LUCA 1 Splat, 2027x1164, texturiert / alt (_fps_mess.txt 40-45 / 50-55): Kröpcke Anfang 29,2 / 27,8, Oper 50,3 / 59,9, k_344_-172 59,9 / 59,9, k_0_-344 54,1 / 59,9, Kröpcke am Ende 32,5 / 42,4. Grafikspeicher höchstens 7562 / 7556 MiB. 59,9 ist wohl eine Obergrenze (nicht geprüft).
- Entscheidung nach Regel der Koordination (höchstens 3 fps Unterschied am gleichen Punkt): Ende verfehlt sie um fast 10, also bleibt der alte Stand. Kröpcke am Anfang streut im selben Stand zwischen 27,8 und 35,6, je nur ein Lauf. Was die Bildrate kostet (Material mit mehr Texturzugriffen oder Unterboden), ist nicht getrennt gemessen. Nächster Versuch: Material ohne Unterboden messen.
- Grober Schotter bei k_344_-172 ist im ALTEN Stand genauso (FERNB_Schotter, schon vorher texturiert), nicht durch die neuen Texturen.
- Spalt an der Oper: liegt innerhalb der Zelle k_172_172, im alten Stand weiter offen (Himmel sichtbar). Der Unterboden deckt ihn ab, die Kante bleibt dunkle Linie.
- Bilder: Saved/UI_Vergleich/fern_oper_vgl.png, fern_ost_vgl.png.

## 16.12. Verschobene Materialplaetze (Laternen/Uhr mit Pflaster)
- Beim GLB-Import fielen leere Teilstuecke weg, Sektion i zeigte trotzdem auf Platz i: alles hinter der ersten Luecke traegt ein fremdes Material. Pruefen: Sektion i muss auf den i-ten NICHT leeren Platz zeigen.
- Behoben: kroepcke w0, w2, w3, k_0_172 d0. Noch verschoben (nicht angefasst): kroepcke w1, w4; k_-172_0 d0, w0, w1, w2; k_0_-172 w0, w1; k_0_172 w1; k_172_0 w0, w1.
- `bash Scripts/korrekturen/laternen_uhr/sektionen_fix.sh Kachel_kroepcke/w4/kroepcke_nah_w4 ...` (Commandlet ohne Karte, 3 GB). NIE im Editor mit geladener Karte umsetzen: 92 GB RAM.
- Nach Neuimport eines Meshes oder erneutem materialien_baeume.py: sektionen_fix.sh <mesh> und `sektionen_fix.sh lack` wieder laufen lassen.
