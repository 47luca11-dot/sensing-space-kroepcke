# Nacht 3.12. – gemeinsame Regeln (alle Sitzungen)

## Nutzer, wörtlich (3.12. ~02:55)
> mach weiter, stell keine fragen, versuch bis 9 uhr so viele kacheln wie möglich in ue zu übertragen, und tausch die meshes durch splats aus, das was du vorhin gezeigt hast waren immer noch meshes die die charaktere wie aliens aussehen lassen / änder das / außerdem füg bolt roller hinzu; man soll auf rollern mit max 20 kmh durch die stadt fahren können - die animation soll so realistisch wie möglich aussehen und dud sollst den bolt scooter anhand von google fotos modellieren und animieren / außerdem ändere mal den hintergrund und pass ihn an den stand aus dem browser an / andis kannst du rausnehmen, da du es offensichtlich nicht hinkriegst, ihn vernünftig zu modellieren/animieren / ich scann ihn wohl einfach nochmal neu / keine fragen stellen, weitermachen, du darfst selbst programme schließen und neu starten, keine unterbrechungen, kein limit, benutz mehrere agenten um effektiver zu arbeiten / benutz blender mcp / mach alles so realistisch wie möglich / fang auch an die sounds durch hyperrealistische zu ersetzen / gute nacht, bis um 10 uhr

## Zuständig
- Kacheln (ue-kacheln-ring): Editor-Start/-Neustart, Speicher, Karte speichern, Ring-Kacheln, Arkade, Bäume
- Figuren (ue-figuren-splats): echte Splats statt Mesh, Andis raus
- Play/UI (ue-play-ui): Startbildschirm-Hintergrund wie Browser, Regen
- Tauben (ue-tauben): PIE-Check, Video, Ring-Tauben
- Roller (ue-bolt-roller): Bolt-Modell, Fahrphysik, Animation
- Sound (ue-sound): realistische Sounds

## Editor (32 GB RAM, 8 GB VRAM, nur EIN großer Editor)
- Vor JEDEM Zugriff: `bash Scripts/_lock.sh nimm editor <name> 15`, danach `frei`. PIE/Aufnahmen laufen unter derselben Sperre. Alles, was geht, vorher offline vorbereiten.
- Nur die Kachel-Sitzung startet den Editor neu und speichert die Karte (andere melden ihr, was zu speichern ist; eigene Assets einzeln speichern ist ok).
- Beenden: Der Nutzer hat Schließen und Neustarten für diese Nacht selbst erlaubt. Erst sauber (speichern, quit_editor); hart nur, wenn das Log > 10 min steht und Remote nicht antwortet. Sperrinhaber vorher informieren. Rhino, Photoshop und andere fremde Programme bleiben offen, sie sind dafür nicht nötig.
- KEIN recompile_material im vollen Kröpcke-Level. Neue/geänderte Materialien in einem leeren Level (neue leere Karte) oder im Mini-Projekt `../GS_Test` kompilieren und speichern, dann erst verwenden.
- Privat > 26 GB: nichts Neues laden, erst entladen.

## Live-Blender (MCP)
- Nur eine Sitzung gleichzeitig: `_lock.sh nimm blender <name> 30`. Vorrang Roller, dann Figuren. Headless-Blender daneben ist ok, wenn > 5 GB RAM frei sind.

## Sonst
- Fortschritt ehrlich melden, Bilder selbst ansehen, bevor „fertig“ gesagt wird. Referenzfotos nur lokal. Quellen und Lizenzen von Fremdmaterial notieren. Kein Commit, kein Push, nichts veröffentlichen.
- 09:00 letzter Import, bis 09:30 Karte gespeichert, Stand in die Memory-Notiz. Nichts Halbfertiges in der Karte lassen; Play muss am Ende starten.

## Nachtrag Nutzer (3.12. ~03:00), wörtlich
> speicher kannnst du auch aufräumen, lösch doppelte oder veraltete 3d modelle und photoshop dateien, wenn eine datei fast den gleichen namen oder eine ergänzung wie final hat, kann die ohne diese ergänzung gelöscht werden / schlag das aber nur vor wenn du speicherplatz probleme kriegst

Heißt: Keine Sitzung löscht Dateien des Nutzers. Erst wenn C: unter 30 GB fällt, dem Koordinator melden; der erstellt eine Vorschlagsliste (Pfad, Größe, welche Fassung bleibt). Eigene Zwischendateien dieser Nacht darf jede Sitzung selbst entfernen.

## Nachtrag 2 Nutzer (3.12. ~03:00), wörtlich
> ja aber du solslt auch mehrere kacheln schaffen, damit ue endlich mal so weit ist wie der browser

Gemessen: Browser = 212 Gebäude-Kacheln (100 m, x -900…800, z -900…900) und 280 Boden-Kacheln. Unreal = 10 Kacheln à 172 m im Content, 25 exportiert (±516 m). Ziel der Nacht ist die gleiche Ausdehnung wie im Browser.

## Nachtrag 3 Nutzer (3.12.), wörtlich – ERSETZT „kein limit“
> prozentuales limit sind 87 prozent vom gesamtvolumen

Grenze: 87 % „Weekly · all models“. Ab 85 % beginnt keine Sitzung mehr etwas Neues: fertig machen, speichern, Stand notieren, ruhen. Subagenten sparsam und eng briefen. Vor größeren Schritten get_usage prüfen.

## Speicher-Regel ab 03:25
Freier Commit war um 03:21 nur noch 2,6 GB (Editor 26 GB, 3 Blender, 2. Editor). Vor jedem Blender-/Python-Großjob prüfen (letzte Zeile Saved/_nacht_monitor.log): Commitfrei < 10 GB = warten. Höchstens EIN Headless-Blender zusätzlich zum Live-Blender, vorher `_lock.sh nimm headless <name> 30`. Mini-Projekt-Editor nur kurz und nicht während großer Importe.

## Ausnahme 03:49 (Koordinator, im Rahmen der Nutzererlaubnis „du darfst selbst programme schließen und neu starten“)
- ue-kacheln-ring darf den Haupteditor PID 42888 (KroepckeUE.uproject, gestartet 03:37) EINMAL hart beenden, obwohl das Log läuft: Materialschritt blockiert ca. 35 min, Sperre liegt bei kacheln.
- Nur diese PID, Befehlszeile direkt davor prüfen. RollerBau- und GS_Test-Editoren, Blender und Rhino bleiben unberührt. Sonst gilt die Regel oben weiter.
