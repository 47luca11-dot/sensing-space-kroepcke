# Akt 1 „Draußen“: Fortsetzung nach dem Prolog (Entwurf 10.12.2026)

Ziel: Nach dem Prolog bekommt man schnell die Ausrüstung. Die **Brille** kommt etwa 5 Minuten nach dem Prolog, der **Grappler** nach etwa 15 bis 20 Minuten.
Platzhalter: **MECH**, gespielt von der Figur „Mech“ (Mos Mech). Er gibt einem die Brille und später den Grappler.
Der Name steht später nur in `story.py` unter `NAMEN["MECH"]`, wie alle anderen Namen.

## Wer ist MECH?

- **Herkunft:** Er gehört zu den wenigen, die nie einen SYNK hatten. Er lebt unten im Smog, wo sonst keiner mehr hinkommt.
- **Anzug:** Er trägt ein selbstgebautes Atem-Exoskelett aus ausgeschlachteten Wartungsdingern, daher der Name.
- **Der Crack:** Die gecrackten SYNKs am Kiosk stammen von ihm. Er hat das Modul „SCHLOSS“ herausgenommen, das im Boot-Text fehlt („FEHLER 0x5C · SCHLOSS FEHLT“). Nur deshalb konnte man sich im Prolog abmelden, als der Knopf für alle anderen verschwunden war.
- **Was er will:** Seit der Durchsage hat sich niemand mehr abgemeldet, nur der Spieler. Mech sieht darin den Beweis, dass sein Crack wirkt. Er will Leute aus ARKADIA herausholen und braucht dafür jemanden, der rein- und wieder rauskommt.
- **Art:** Er ist knapp, praktisch und misstrauisch. Er spricht durch einen Filter, ein Funkkratzen auf der Stimme.

## Die Bahn gehört in die Geschichte

Die U-Bahn fährt **nur in der echten Welt** (so ist es seit heute im Spiel gebaut). In der Story sind es die automatischen Versorgungszüge: Sie bringen Nährbrei-Kartuschen zu den Kapseltürmen und fahren leer und fahrerlos. In ARKADIA gibt es keine Bahn, dort sind die Tunnel zugewachsen und die Abgänge gesperrt („IN ARKADIA FÄHRT KEINE BAHN“).

## Mission 2 · Rotes Lämpchen (direkt nach dem Prolog)

1. **Dach:** Frau Behrens’ Luke ist zu. Das Display zeigt „NUTZERIN IN SITZUNG · VITALWERTE KRITISCH · ABMELDUNG NICHT VORGESEHEN“.
2. **Lift:** Er ist gesperrt („AUSSER BETRIEB · MIETRÜCKSTAND“). Man steigt über die Notleiter in den Smog hinunter. Unten reicht die Sicht nur ein paar Meter.
3. **Kiosk:** Der Rollladen ist unten, darauf klebt ein Siegel der GÄRTNER: „GESCHLOSSEN · VERSORGUNG ÜBERNOMMEN“. Der Händler ist weg.
4. **Mech:** Ein Wartungsding kommt auf einen zu. Mech zieht einen in einen Hauseingang und spricht mit einem (Dialog siehe unten).
5. **Brille:** Mech gibt einem die **SCAN-BRILLE**, einen Lidar aus einem Wartungsding. Er erklärt: „Damit siehst du durch den Smog. Aber die Dinger hören jeden Scan.“
   - Tutorial: **F** scannt, und der Smog wird für 10 s zur Punktwolke. Die Karte füllt sich. **N** schaltet die Brille.
   - Die Drohnen reagieren auf Scans, Alarm und Fang funktionieren wie in Mos `drohnen.py`.
6. **Ziel:** Folge Mech zu seiner Werkstatt in einem leeren Laden in der Passerelle unter dem Kröpcke.

Ausschnitt aus dem Dialog im Hauseingang:
- MECH: „Ruhig. Die hören dich, wenn du rennst.“
- MECH: „Du bist der vom Kröpcke-Dach. Dein Lämpchen ist heute Nacht weiß geworden. Abgemeldet.“
- ICH: „Der Knopf war weg. Ich hab ihn trotzdem gedrückt.“
- MECH: „Dann läuft mein Crack. Der Kiosk hat ihn von mir.“
- ICH: „Meine Nachbarin. Ihr Lämpchen ist rot.“
- MECH: „Dann hast du nicht viel Zeit. Komm mit.“

## Mission 3 · Der Schlüssel (erste Bahnfahrt)

1. **Auftrag:** Mech sagt: „Die Kapseln gehen von außen nur mit einem Wartungsschlüssel auf. Die tragen die Dinger. Im Depot unter dem Hauptbahnhof liegt ein kaputtes.“
2. **Fahrt:** Man fährt mit der Bahn vom Kröpcke zum Hauptbahnhof (Abgang, „Wohin willst du?“, Fahrt, Ankunft).
3. **Depot:** Hier schleicht man an Wartungsdingern vorbei und darf nur sparsam scannen, sonst gibt es Alarm.
4. **Beute:** Das kaputte Ding liefert den **WARTUNGSSCHLÜSSEL** und eine **SEILWINDE**.
5. **Zurück:** Man fährt mit der Bahn zum Kröpcke zurück.

## Mission 4 · Der Haken (Grappler)

1. **Werkstatt:** Mech baut aus der Seilwinde den **GRAPPLER**, als kurze Szene. Er sagt: „Ein Haken, ein Seil, ein Motor. Mehr ist das nicht. Nicht verlieren.“
2. **Fassade:** Der Lift ist weiter gesperrt. Man kommt nur mit dem Grappler an der Fassade des Kröpcke-Centers hinauf aufs Dach.
   - Tutorial: **G** oder rechte Maus zielt, Klick schießt den Haken, **R** holt den Haken ein bzw. lässt einen abseilen.
   - Auf halber Höhe hängt ein Wartungsding. Wird man gefangen, gilt Mos Regel „DROHNE MIT DEM GRAPPLER TREFFEN“.
3. **Behrens:** Man öffnet ihre Kapsel mit dem Schlüssel. Sie atmet und lächelt, reagiert aber nicht. Ihr Kragen zeigt „SITZUNG GESPERRT“.
4. **Funk:** Mech meldet sich: „Nicht rausziehen. Der Kragen hält sie fest, das bringt sie um. Wenn du sie holen willst, musst du rein. Und ihren Knopf finden.“
5. **Übergang:** Damit geht es in **Akt 2 „Quellcode“** (patch.py, schon gebaut). Zurück in ARKADIA zeigt die Brille dort den Code, und Patches lassen sich setzen. Der Faden um Carlos’ Schwester läuft dort weiter.

## Ausblick

- Die **Düsen** und **Federn** (aus ausruestung.py) baut Mech im Lauf von Akt 2 aus Teilen, die man in der echten Welt findet.
- **Mechs Geheimnis** für später: Die STIMME im Crack (WILDWUCHS) kennt ihn.

## Folgen für den gebauten Prolog

- **Brille am Kiosk:** Heute gibt der Händler am Kiosk die Brille mit (`KIOSK_ERHALTEN`, Phase `kiosk_aus` mit „F · SCANNEN N · BRILLE Ö · CODE-ANSICHT“). Neu gibt der Kiosk nur den SYNK, die Brille kommt von Mech.
- **Code-Ansicht:** Die Code-Ansicht (Ö) fällt damit im ersten ARKADIA-Besuch weg. Das passt zum Flüstern „…schau genauer hin…“: Beim ersten Mal kann man es noch nicht.
- **Stimmen:** Die geänderten Kiosk-Zeilen müssen neu vertont werden (Higgsfield-Guthaben ist aufgebraucht, sonst Hedda).
