# Prolog – englische Dialogfassung (14.12.2026)

Alle Texte stehen in `Scripts/spiel/story.py`. Deutsche Fassung davor: `Saved/story_vor_en_1412.py`.
Geändert wurde nur `story.py`. Schlüssel, Tupel-Formen und Missions-ids sind gleich geblieben.
Die Zeilen-ids unten sind die echten ids (`md5` des angezeigten Textes, Formel aus `stimmen_liste.stimme_id`).
Ändert sich ein Text auch nur um ein Zeichen, ändert sich die id.

## Namen

Gesetzt in `NAMEN`:

| Schlüssel | neu | vorher |
|---|---|---|
| GERAET | **TORQ** | SYNK |
| WELT | **NOON** | ARKADIA |
| STUDIO | **MERIDIAN INTERACTIVE** | LICHTUNG INTERACTIVE |
| KI | **THE GARDENERS** | DIE GÄRTNER |
| HAENDLER | VENDOR | HÄNDLER |
| FREMDER | USER 3306 | SPIELER 4471 |
| CARLOS (Figur an der Uhr) | RILEY (seit 16.12.) | CARLOS |
| NACHBARIN | Frau Behrens | FRAU BEHRENS |
| TITEL, STIMME | KRÖPCKE, ??? | unverändert |

### Gerät – 5 Kandidaten
1. **TORQ** (gewählt) – der Torques ist der keltische Halsring, ein Ring, den man nicht selbst abnimmt. Kurz, hart, klingt nach Technikmarke, das Q macht es zum Produktnamen. Die Bedeutung merkt man erst später.
2. CRADLE – „Wiege“: versorgt dich, du stehst nie wieder auf. Als Marke glaubwürdig, im Rückblick unheimlich. Zweite Wahl, aber weicher und weniger futuristisch.
3. VAYL – von „veil“, Schleier über dem Smog. Schön, aber sagt nichts über den Kragen.
4. LULL – Einlullen, Wiegenlied. Zu niedlich für ein Gerät um 9.999 Credits.
5. HALCYON – ruhige, goldene Tage. Klingt nach Medikament, ist in Science-Fiction schon oft benutzt.

### Welt – 5 Kandidaten
1. **NOON** (gewählt) – in der Smog-Stadt sieht keiner die Sonne, dort steht sie immer am höchsten Punkt. Der Haken steckt im Namen: Es wird nie später, die Zeit läuft nicht weiter. Passt zur Kröpcke-Uhr als Treffpunkt. Werbezeile: „It never gets late.“
2. GREENFIELD – in der Softwarebranche ein Projekt auf der grünen Wiese, wörtlich die grüne Wiese. Doppelter Sinn, klingt aber nach Neubaugebiet.
3. HALCYON – wie oben, als Weltname brauchbarer als fürs Gerät.
4. VERDANT – „grünend“. Schön, aber nur Beschreibung, kein Haken.
5. CLEARING – die Lichtung aus dem alten Studionamen. Zu sanft, im Englischen auch „Abrechnung“.

### Studio und KI
- **MERIDIAN INTERACTIVE**: Meridian ist die Mittagslinie, daraus wird „Meridian presents NOON“. Klingt wie ein echtes mittelgroßes Studio. Alternativen: SUNDIAL INTERACTIVE (Sonnenuhr, etwas verspielt), LICHTUNG INTERACTIVE behalten (lokal, aber im Englischen kaum aussprechbar).
- **THE GARDENERS**: wörtlich übernommen, weil das Bild trägt. Gärtner pflegen und schneiden zurück, die flüsternde Stimme heißt später WILDWUCHS (englisch OVERGROWTH). Alternative: THE GROUNDSKEEPERS (mehr nach Systemprozess, aber lang für die Himmelsschrift).
- **USER 3306**: Der Fremde hieß SPIELER 4471, das ist dieselbe Nummer wie die eigene Kapsel R-4471. Falls das Absicht war (Fremder = Vorbesitzer oder Doppelgänger), in `NAMEN["FREMDER"]` wieder auf `USER 4471` stellen. Die Zeile des Händlers „Go home, forty-four seventy-one“ würde dann doppelt wirken.

## Was die Dialoge von Anfang an anlegen

- Gerät als Falle: „You'll never have to get up again“ als Werbeversprechen, „Logout subject to terms of service. Terms may change.“ im Kleingedruckten, Frau Behrens' Luke, die seit dem Frühjahr niemand gehört hat.
- Die Firma weiß zu viel: Finanzierung abgelehnt, obwohl Luca 1 nie einen Antrag gestellt hat. Im Kontoauszug steht „ROW 3 · RESIDENTS CONNECTED .. 11 OF 12“.
- Das eigene Gerät stimmt nicht: Der Händler hat „the lock“ ausgebaut und nennt es Kopierschutz. Im Boot steht „RETENTION MODULE … NOT FOUND“ und „PREVIOUS SESSION … NOT CLOSED“. Beim Abmelden: „ERROR 0x5C · RETENTION MODULE MISSING“. Nach dem Aufwachen: „…Why am I out?“
- Die Leute (16.12.): Alle sind körperlich am Kröpcke und irren mit Brille durch den Rauch. In NOON trifft man dieselben Leute mit denselben Sätzen. Auch Luca 1 war mit dem Körper draußen (nasse Stiefel).
- Die KIs: Der Händler fürchtet „the units“.
- Offen gelassen: für wen der Händler arbeitet. 200 Credits für ein 9.999-Credits-Gerät, und er kennt Ablehnung, Kontostand und Kapselnummer. Er kann ein Köder der Firma sein oder zu WILDWUCHS gehören. Der Text legt sich nicht fest.

## Prolog in Lesereihenfolge

Gedanken von Luca 1 stehen ohne Sprechernamen im Untertitel. Bildschirmtexte sind als `Code` gesetzt.

### 1 Kapsel, Aufwachen
- LUCA 1 (denkt): Day three without air. They cut that first.
- LUCA 1 (denkt): The screen they never cut.

### 2 Werbung im Fernseher (Luke verriegelt)
- TV: Remember the sky?
- TV: Remember leaves that weren't plastic?
- TV (Logo): NOON
- TV: It never gets late.
- TV: Full life support included. You'll never have to get up again.
- TV: TORQ. From 9,999 credits. Financed through your capsule rent.
- TV (Kleingedrucktes, schnell): MERIDIAN INTERACTIVE, in partnership with the City of Hannover. Logout subject to terms of service. Terms may change.
- Hinweis an der Luke: `HATCH LOCKED · AD PLAYING · CANNOT BE SKIPPED`
- Ticker: `RENT OVERDUE · 3 DAYS · SUPPLY IS BEING THROTTLED · YOUR NEIGHBORS ARE ALREADY IN · TORQ NOW IN INSTALLMENTS ·`

### 3 Nach der Werbung, Kontostand
- LUCA 1 (denkt): Finally.
- LUCA 1 (denkt): All right. How bad is it.

```
CAPSULE ACCOUNT R-4471 · ROOF KRÖPCKE-CENTER 3/12

BALANCE ....................... 212.40 CR
RENT NOVEMBER (OVERDUE) ...... -180.00 CR
BASIC SUPPLY ................. THROTTLED
ROW 3 · RESIDENTS CONNECTED .. 11 OF 12

TORQ STARTER KIT ............ 9,999.00 CR
FINANCING VIA CAPSULE RENT ... DECLINED
REASON: CREDIT SCORE INSUFFICIENT
```

- LUCA 1 (denkt): Two hundred and twelve. Rent takes that by Friday.
- LUCA 1 (denkt): Nine, nine, nine, nine. Not in this life.
- LUCA 1 (denkt): The kiosk down on Kröpcke has one. Used. Cracked.
- LUCA 1 (denkt): Nobody says where he gets them.
- LUCA 1 (denkt): Fine. Cracked it is.
- Missionskarte: `MISSION 1 · BOOTLEG` – Get a cracked TORQ from the kiosk down on Kröpcke.

Dinge in der Kapsel (E, in beliebiger Reihenfolge):
- Bildschirm: Declined. I never even applied.
- Fenster: Kröpcke's somewhere under that. You can only make out the clock at night.
- Nährschlauch: The paste is grey again. Economy tier.
- Luke: Out of here.

### 4 Dach
- LUCA 1 (denkt): Green. Green. Green. The whole row is inside.
- LUCA 1 (denkt): Frau Behrens got her collar in spring. Haven't heard her hatch since.
- LUCA 1 (denkt): She smiles in her sleep now.
- (fällt vom Dach, steht noch deutsch im Code) LUCA 1: Not that way. The lift.

### 5 Lift
- LUCA 1 (denkt): Below fifteen meters you breathe through your sleeve.

### 6 Smog-Stadt
- LUCA 1 (denkt): There they are. Glasses on, walking in circles.
- LUCA 1 (denkt): They think the sun is out.
- PASSER-BY (läuft dicht vorbei, sieht ihn nicht): Is it still twelve?
- LUCA 1 (denkt): Walked right past me. Didn't see a thing.
- PASSER-BY (weitere, unterwegs): Just one more lap. Then I'll log out. / Don't you love how nobody's tired?

### 7 Kiosk am Kröpcke
- VENDOR: You looked at me. Nobody down here does that anymore.
- LUCA 1: They say you've got a TORQ.
- VENDOR: They say a lot. Not so loud.
- VENDOR: Declined this morning, weren't you. It's all right. That's what I'm here for.
- LUCA 1: How do you know that?
- VENDOR: Two hundred. It's used.
- LUCA 1: One-fifty.
- VENDOR: This isn't a market.
- VENDOR: …Two hundred. Leaves you twelve. Eat something.
- LUCA 1: Where is it from?
- VENDOR: Not out of a box. The woman who wore it is done with it.
- LUCA 1: Done how?
- VENDOR: Done.
- VENDOR: I pulled the lock. No account, no rent, no terms.
- VENDOR: It flickers. If you see things that shouldn't be there, that's the crack. Don't look at them.
- VENDOR: The glasses are free. They show you what it sees.
- LUCA 1: And what does it see?
- VENDOR: Go home, forty-four seventy-one. The units come by on the hour.
- Einblendung: `RECEIVED: TORQ (CRACKED) · SCAN GLASSES`

### 8 Zurück in der Kapsel, Boot
- LUCA 1 (denkt): Two hundred for a ten-thousand-credit collar. And he knew my number.

```
TORQ OS 4.1.7 ............ OK
NEURAL LINK ............ 98 %
LIFE SUPPORT ............ DOCKED
LICENSE CHECK ............ SKIPPED
PREVIOUS SESSION ............ NOT CLOSED
RETENTION MODULE ............ NOT FOUND
WELCOME TO NOON.
```

### 9 NOON, Ankunft
- LUCA 1 (denkt): …Air.
- LUCA 1 (denkt): It smells like rain. I'd forgotten that.
- ??? (flüstert bei Glitches, zufällig eine): …you see me… / …not all of this is grass… / …look again…

### 10 Kröpcke-Uhr
- RILEY: You just get in too?
- LUCA 1: A few minutes ago. You?
- RILEY: Yesterday. I think. It doesn't really get dark.
- RILEY: My sister's in here somewhere. We said the clock. Like when we were kids.
- RILEY: You keep looking past me. You okay?
- LUCA 1: Thought I saw something.
- RILEY: Nothing to see here but sun. You get used to it.

### 11 „Die Tür“
Himmelsschrift, Absender — THE GARDENERS:
- RESIDENTS.
- LOGOUT IS NO LONGER PART OF THE SERVICE.
- YOU ARE HOME.
- FROM NOW ON, WE WILL TAKE CARE OF YOU.
- THOSE WHO LEAVE THIS WORLD LEAVE EVERY WORLD.

Danach:
- RILEY: My logout's gone. Yours too?
- USER 3306 (Mo, an der Dachkante): It's a game. You fall, you wake up. Watch.
- (Sturz in Zeitlupe)
- RILEY: …Where's the respawn? There's always a respawn.
- ???: …yours is still there. Hold on to it…
- O halten: `LOG OUT … UNAVAILABLE` → `LOG OUT … FORCING` → `ERROR 0x5C · RETENTION MODULE MISSING` → `DISCONNECTING`

### 12 Aufwachen
- LUCA 1 (denkt): …
- LUCA 1 (denkt): I'm out.
- LUCA 1 (denkt): …Why am I out?
- LUCA 1 (denkt): My boots are wet. I never left the bed.
- Ticker: `CONNECTION ISSUES ARE BEING RESOLVED · PLEASE STAY LOGGED IN · NOON – IT NEVER GETS LATE ·`
- LUCA 1 (denkt, auf dem Dach): Frau Behrens's light is red.
- Tafel: `KRÖPCKE` / `END OF PROLOGUE`

## Aufnahmeliste je Rolle

70 Zeilen. Datei je Zeile: `Import/stimmen/<id>.wav`. Text genau so sprechen, wie er da steht, sonst passt der Untertitel nicht.

### LUCA 1 (Rolle ICH) – 34 Zeilen
Grundton: müde, leise, spricht mit sich selbst. Kein Erzähler, nichts betonen. Gedanken fast gemurmelt, die Kiosk-Zeilen laut, aber knapp.

| id | Text | Spielhinweis |
|---|---|---|
| V_f37cf475bf | Day three without air. They cut that first. | gerade aufgewacht, trockener Hals |
| V_959f40600f | The screen they never cut. | bitter, ohne Nachdruck |
| V_227134d69d | Finally. | ausatmen |
| V_c7be72c39c | All right. How bad is it. | keine Frage, er weiß es schon |
| V_5deed6e4ae | Two hundred and twelve. Rent takes that by Friday. | rechnet halblaut |
| V_b1250e8cdd | Nine, nine, nine, nine. Not in this life. | liest die Ziffern einzeln ab, dann fast ein Lachen |
| V_a4c70b4347 | The kiosk down on Kröpcke has one. Used. Cracked. | der Gedanke kommt gerade erst, Pausen nach den Punkten |
| V_f625c798b4 | Nobody says where he gets them. | leiser, kurzes Zögern davor |
| V_7e7d5f4cd0 | Fine. Cracked it is. | Entschluss, nicht heldenhaft |
| V_ae02f02e41 | Declined. I never even applied. | zweiter Satz langsamer, er stutzt |
| V_35dff6c5be | Kröpcke's somewhere under that. You can only make out the clock at night. | schaut raus, beiläufig |
| V_5700321172 | The paste is grey again. Economy tier. | angewidert, aber gewohnt |
| V_432dc8839d | Out of here. | kurz, beim Aufstemmen der Luke |
| V_57eed82191 | Green. Green. Green. The whole row is inside. | zählt die Lämpchen ab |
| V_5a9e200dd7 | Frau Behrens got her collar in spring. Haven't heard her hatch since. | sachlich, das macht es unheimlich |
| V_be664517c0 | She smiles in her sleep now. | nach einer Pause, nicht neidisch, eher ratlos |
| V_417fccdbb0 | Below fifteen meters you breathe through your sleeve. | durch den Ärmel gesprochen, gedämpft |
| V_ce4c2a1ec9 | There they are. Glasses on, walking in circles. | flach, wie eine Feststellung |
| V_1e8c05790e | They think the sun is out. | leise, fast Mitleid |
| V_816b514477 | Walked right past me. Didn't see a thing. | irritiert, zweiter Satz leiser |
| V_67da0c7853 | They say you've got a TORQ. | laut gesprochen, zu direkt, er macht das zum ersten Mal |
| V_1a20f3a667 | How do you know that? | erschrocken, halb zurückgenommen |
| V_fb7e005df8 | One-fifty. | versucht es, ohne Überzeugung |
| V_91ea063867 | Where is it from? | vorsichtig |
| V_bca30d300e | Done how? | will die Antwort eigentlich nicht |
| V_af71f2c3a6 | And what does it see? | leise, schon im Gehen |
| V_8771fcba63 | Two hundred for a ten-thousand-credit collar. And he knew my number. | zurück in der Kapsel, zweiter Satz nach Pause |
| V_dc042f75fa | …Air. | erster tiefer Atemzug seit Jahren |
| V_6333c7da6a | It smells like rain. I'd forgotten that. | still, das einzige warme Stück im Prolog |
| V_28f3a737b4 | A few minutes ago. You? | freundlich, abgelenkt |
| V_5209bade89 | Thought I saw something. | ausweichend |
| V_4295ee5454 | I'm out. | keuchend, erleichtert |
| V_33276c8951 | …Why am I out? | die Erleichterung kippt, ganz leise |
| V_48812cb9ae | My boots are wet. I never left the bed. | begreift es erst beim Sprechen |
| V_b0855f27bf | Frau Behrens's light is red. | tonlos, letzter Satz des Prologs |
| V_b1fd12564a | Not that way. The lift. | Ersatz für „Nicht da runter. Der Lift.“, gilt erst nach Code-Wunsch 1 |

### VENDOR (Rolle HAENDLER, Figur Mech) – 12 Zeilen
Grundton: redet leise und schnell, schaut dabei an Luca vorbei auf die Straße. Erst zu freundlich, bei Geld und Nachfragen schlagartig kalt, danach wieder freundlich, als wäre nichts gewesen. Nie laut.

| id | Text | Spielhinweis |
|---|---|---|
| V_d2602664fd | You looked at me. Nobody down here does that anymore. | zu herzlich, wie zu einem alten Bekannten |
| V_dbb49755bb | They say a lot. Not so loud. | zweiter Satz scharf und leise, Blick zur Straße |
| V_0858edf83d | Declined this morning, weren't you. It's all right. That's what I'm here for. | weich, fast fürsorglich, genau das ist das Unangenehme |
| V_d2846d5ad0 | Two hundred. It's used. | übergeht die Frage völlig, Geschäftston |
| V_fb2c9edb59 | This isn't a market. | kalt, ohne Lächeln |
| V_cade60148d | …Two hundred. Leaves you twelve. Eat something. | lange Pause davor, dann wieder freundlich, „twelve“ beiläufig |
| V_5c73dc976b | Not out of a box. The woman who wore it is done with it. | leichthin |
| V_f594052306 | Done. | ein Wort, Ende des Themas |
| V_d266c3946c | I pulled the lock. No account, no rent, no terms. | stolz auf sein Handwerk, zählt auf |
| V_ba9647cafa | It flickers. If you see things that shouldn't be there, that's the crack. Don't look at them. | erst technisch, der letzte Satz ist eine echte Warnung |
| V_ffcaccd4a4 | The glasses are free. They show you what it sees. | drückt sie ihm in die Hand |
| V_2437b641ae | Go home, forty-four seventy-one. The units come by on the hour. | die Nummer ruhig, als wäre sie ein Name, dann eilig, er will ihn weghaben |

### RILEY (Rolle CARLOS im Code, seit 16.12. eine Frau) – 7 Zeilen
Grundton: entspannt, sonnig, etwas zu zufrieden. Nach dem Sturz ist davon nichts mehr übrig.

| id | Text | Spielhinweis |
|---|---|---|
| V_c81ed03152 | You just get in too? | offen, neugierig |
| V_dd19e75bf8 | Yesterday. I think. It doesn't really get dark. | bei „I think“ kurz unsicher, lacht es weg |
| V_65cdaa63b6 | My sister's in here somewhere. We said the clock. Like when we were kids. | warm, er macht sich noch keine Sorgen |
| V_5d2e861eeb | You keep looking past me. You okay? | freundlich irritiert |
| V_81cc8aa0a1 | Nothing to see here but sun. You get used to it. | zufrieden, legt den Kopf in den Nacken |
| V_6f773aa685 | My logout's gone. Yours too? | schnell, noch eher verwundert als ängstlich |
| V_e1934f5455 | …Where's the respawn? There's always a respawn. | starrt nach unten, zweiter Satz bricht |

### USER 3306 (Rolle FREMDER, Figur Mo) – 1 Zeile

| id | Text | Spielhinweis |
|---|---|---|
| V_d626e4cedf | It's a game. You fall, you wake up. Watch. | ruft vom Dach, überdreht fröhlich, kein Zweifel. „Watch.“ ruhig, dann Sprung. Zeile muss unter 4 Sekunden bleiben |

### ??? (Rolle STIMME) – 4 Zeilen
Grundton: geflüstert, nah am Mikro, kein Geschlecht, keine Drohung. Sie will etwas von ihm.

| id | Text | Spielhinweis |
|---|---|---|
| V_3a2229a9c5 | …you see me… | staunend |
| V_e2c3b5c428 | …not all of this is grass… | wie ein Geheimnis |
| V_9b8234f1a1 | …look again… | drängend |
| V_fb23af45c3 | …yours is still there. Hold on to it… | dringlich, das einzige Mal, dass sie hilft |

### Neu am 15.12. (Details, Passanten)

| id | Rolle | Text | Spielhinweis |
|---|---|---|---|
| V_0464a9582d | ICH | That man just walked past me. Twice. Same steps. | leise, irritiert |
| V_aafd163bc5 | ICH | All of them. | tonlos, alle Lämpchen auf den Dächern kippen auf Rot |
| V_419b723d6d | ICH | The whole city. | fast geflüstert |
| V_55147c06f5 | PASSER-BY | Is it still twelve? | beiläufig, freundlich; jede Zeile eine andere Stimme |
| V_66aab1fd79 | PASSER-BY | My knees don't hurt in here. | ältere Person, glücklich |
| V_4e9b7088d5 | PASSER-BY | I had a dog. I think I had a dog. | stockt beim zweiten Satz |
| V_3d9b200f4d | PASSER-BY | Just one more lap. Then I'll log out. | gut gelaunt |
| V_5793380d66 | PASSER-BY | They said Friday. Is it Friday? | etwas verloren |
| V_1b1b4aed44 | PASSER-BY | Don't you love how nobody's tired? | strahlend |
| V_8eb3c078fd | ICH | It tastes like batteries. | angewidert, kurzer Atem; im Rauch, wenn die Luft knapp wird. Noch keine Aufnahme |
| V_c7ca7014b5 | ICH | Don't breathe through your mouth. | zu sich selbst, gepresst. Noch keine Aufnahme |
| V_dedd3af50f | ICH | Hello? | leise, unsicher; die Gestalt im Rauch ist plötzlich weg. Noch keine Aufnahme |

### TV (Werbesprecher) – 7 Zeilen
Grundton: glatte, warme Werbestimme, lächelt hörbar, nie ironisch. Je freundlicher, desto schlimmer.

| id | Text | Spielhinweis |
|---|---|---|
| V_260e7f5b52 | Remember the sky? | sanft, nostalgisch |
| V_b71aafdb4c | Remember leaves that weren't plastic? | gleiche Melodie, etwas wärmer |
| V_3634d26c7f | NOON | ein Wort, gesetzt, wie ein Logo-Ton („Noon.“) |
| V_d2e580d842 | It never gets late. | der Slogan, mit Lächeln |
| V_de0abf4ddf | Full life support included. You'll never have to get up again. | als Vorteil verkaufen, kein Unterton |
| V_20a71a9eae | TORQ. From 9,999 credits. Financed through your capsule rent. | Preis gesprochen „nine thousand nine hundred ninety-nine“, munter |
| V_6c00244907 | MERIDIAN INTERACTIVE, in partnership with the City of Hannover. Logout subject to terms of service. Terms may change. | Kleingedrucktes: doppeltes Tempo, monoton, auf einem Atem |

### THE GARDENERS (Rolle KI, Himmelsdurchsage) – 5 Zeilen
Grundton: ruhig, freundlich, langsam. Wie eine Bahnhofsdurchsage, die es gut meint. Keine Roboterstimme, keine Drohung.

| id | Text | Spielhinweis |
|---|---|---|
| V_01201e67a7 | RESIDENTS. | Anrede, Pause danach |
| V_da6bbb5fc0 | LOGOUT IS NO LONGER PART OF THE SERVICE. | sachlich, wie eine Fahrplanänderung |
| V_07f7ba1db8 | YOU ARE HOME. | warm |
| V_4ceeec68e5 | FROM NOW ON, WE WILL TAKE CARE OF YOU. | fürsorglich |
| V_6475bd0462 | THOSE WHO LEAVE THIS WORLD LEAVE EVERY WORLD. | genauso freundlich wie der Rest, nicht absetzen |

## Code-Wünsche

**Stand 15.12.:** umgesetzt sind 1 (englische Hinweise), 3 (`stimmen_liste.py`: neue Zeile, Rolle ""), 4 (drittes Feld in `sagen`: `pause`, `blick`
"strasse"/"weg", `naeher` cm), 6, 7, 8 (Sprung 0,4 s nach Mos Zeile, spätestens 12 s), 9 und 11 (Flackern statt Rot). Im Spiel geprüft: siehe `PROLOG.md`, Abschnitt 15.12.
Offen: 5, 10, 12, 13, 14 und das Einlesen der Aufnahme-Dauern (macht `stimmen_wav.py`).

Neue Zeile zum Einsprechen (ICH, Gedanke im Kiosk-Gespräch nach „That's what I'm here for.“): **V_bb0951038b** „I haven't told anyone.“ – trocken, mehr zu sich selbst.

### Nötig, damit alles englisch ist
1. `prolog.py`, fest eingetragene deutsche Texte (Zeilennummern Stand 14.12.):
   - 1251 `sagen(["Nicht da runter. Der Lift."])` → `"Not that way. The lift."` (id V_b1fd12564a)
   - 1179 `"PROLOG ÜBERSPRINGEN …"` → `"SKIPPING PROLOGUE …"`
   - 1219 `"LUKE VERRIEGELT"` → `"HATCH LOCKED"`, `"E · KONTOSTAND"` → `"E · BALANCE"`
   - 1221 `"LUKE VERRIEGELT · ERST KONTOSTAND PRÜFEN"` → `"HATCH LOCKED · CHECK YOUR BALANCE FIRST"`
   - 1222 `txt("{GERAET} ANLEGEN")` → `"E · PUT ON " + txt("{GERAET}")`
   - 1223 `"E · LUKE ÖFFNEN"` → `"E · OPEN HATCH"` (oder `ST.KAPSEL_DINGE["luke"][0]`)
   - 1275 `"F · SCANNEN    N · BRILLE    Ö · CODE-ANSICHT"` → `"F · SCAN    N · GLASSES    Ö · CODE VIEW"`
   - 1302 `"KRÖPCKE-UHR  %d M"` → `"KRÖPCKE CLOCK  %d M"`
   - 354 Gedanken in `»…«`: für Englisch besser `"“" + s + "”"` oder kursiv ohne Zeichen.
2. `mission.py`: 422 `"MISSIONEN"` → `"MISSIONS"`, 437 `"HAUPTMISSION"/"NEBENMISSION"` → `"MAIN MISSION"/"SIDE MISSION"`, 430 `"ABGESCHLOSSEN"` → `"COMPLETE"`, 431 `" · VERFOLGT"` → `" · TRACKED"`.
3. `stimmen_liste.py` (für echte Aufnahmen):
   - Zeile 44: `neu("ICH", "Nicht da runter. Der Lift.")` → englischer Text wie oben.
   - `ERSETZ` und `DURCHSAGE_TTS` sind deutsch und auf SYNK/ARKADIA bezogen. Für echte Stimmen egal, für TTS neu: `("9,999 credits", "nine thousand nine hundred ninety-nine credits")`, `("TORQ", "Tork")`, `("NOON", "Noon")`, `("MERIDIAN INTERACTIVE", "Meridian Interactive")`. `DURCHSAGE_TTS` = die fünf Zeilen in normaler Schreibung.
   - Achtung: Ein Lauf überschreibt `Import/stimmen/stimmen.json`. Die deutschen Einträge mit `dauer` fallen dann heraus, weil alle ids neu sind. Vorher sichern. Ich habe das Skript nicht laufen lassen, nur `zeilen()` aufgerufen.
   - Für die echten Aufnahmen fehlt ein Schritt, der `dauer` aus den wav-Dateien in `stimmen.json` schreibt (bisher kam der Wert von Higgsfield). Vorschlag: `wave.open(p).getnframes() / getframerate()` je `Import/stimmen/<id>.wav`.
   - Rolle `""` (Gedanke mitten in einem Dialog) auf `"ICH"` abbilden: in `zeilen()` `neu(sp or "ICH", s)`. Dann darf im Kiosk ein Gedanke stehen (Wunsch 6).

### Kiosk-Regie (macht die Szene erst richtig zwielichtig)
4. `sagen()` um ein optionales drittes Tupel-Feld erweitern: `("HAENDLER", "Text", dict(pause=1.2, blick="strasse"))`. `pause` = Sekunden Stille vor der Zeile (Untertitel leer), `blick` = Händler dreht den Kopf oder den ganzen Actor. In `sagen`: `q.append((z[0], z[1], z[2] if len(z) > 2 else {}))`. `stimmen_liste.py` entpackt `for sp, s in …` und braucht dann `for sp, s, *_ in …`. Vorgesehene Werte:
   - Zeile 3 „They say a lot. Not so loud.“: `blick="strasse"` (Yaw 70° weg vom Spieler, 0,4 s hin, nach der Zeile zurück).
   - Zeile 4 „Declined this morning …“: Händler kommt 40 cm näher (`set_actor_location` über 0,6 s).
   - Zeile 6 „Two hundred. It's used.“: `pause=0.8`. Er lässt die Frage stehen.
   - Zeile 9 „…Two hundred. Leaves you twelve.“: `pause=1.5`.
   - Zeile 13 „Done.“: danach `pause=1.0` vor Zeile 14.
   - Zeile 18 „Go home, forty-four seventy-one.“: `blick="strasse"` beim zweiten Satz, danach dreht er sich ganz weg (Yaw +180°) und bleibt so stehen.
5. Nach `_kiosk_fertig`: eine Wartungsdrohne aus `drohnen.py` fliegt 3 bis 4 s später in 30 m Abstand über den Platz, dazu ihr Ton. Der Händler-Actor ist dann schon ausgeblendet. Das löst „The units come by on the hour“ ein.
6. Ein Gedanke von Luca 1 mitten im Gespräch, nach Zeile 4: `("", "I haven't told anyone.")`. Geht erst mit Wunsch 3 (Rolle `""`), darum steht die Zeile noch nicht in `story.py`.
7. Kamera im Kiosk-Gespräch näher und leicht von unten auf den Händler, Kiosk-Licht (`kiosk_licht`) in den ersten 2 s einmal flackern lassen.

### Zeitpunkte
8. `_fremder_tick`: Der Sprung hängt fest an `f["t"] > 7.5`. Mit Lesezeit endet Mos Zeile bei 7,1 s, mit echten Aufnahmen früher, oder später, wenn der Spieler nicht weiterdrückt. Besser: springen 0,4 s nachdem die FREMDER-Zeile fertig ist (`PR["dialog"] is None`), spätestens nach 9 s.
9. `WACH`: vor der dritten Zeile „…Why am I out?“ 1,5 s Stille (mit Wunsch 4 als `pause`).
10. Werbung: Die Zeiten in `WERBUNG` sind unverändert, die englischen Sätze sind etwa gleich lang. Nach den Aufnahmen `WERBUNG_DAUER` prüfen (Kleingedrucktes ist länger geworden).

### Bild und Welt, passend zu den neuen Texten
11. Boot: die Zeilen `PREVIOUS SESSION … NOT CLOSED` und `RETENTION MODULE … NOT FOUND` rot oder kurz flackernd, der Rest grün. In `BOOT` sind es Index 4 und 5.
12. NOON: Die Kröpcke-Uhr steht in der virtuellen Welt auf 12:00 und läuft nicht. In der Smog-Stadt läuft sie. Sonnenstand in `welten.py` für `virtuell` fest auf Mittag.
13. Konto: Textfeld `Boot` braucht eine Festbreitenschrift, sonst stehen die Punktreihen nicht untereinander (Zeilen sind auf 41 Zeichen gesetzt).
14. Kiosk: Am Händler oder auf der Theke ein zweiter Kragen mit rotem Lämpchen, den er beim Reden wegschiebt. Kein Text dazu.
