# Prolog (Story-Vertical-Slice, Stand 09.12.2026)

Aufwachen in der Kapsel → Werbung im Fernseher (Luke verriegelt) → Kontostand am Bildschirm → Mission 1 „Raubkopie“ → Dach → Lift → Smog-Stadt → Kiosk (Gerät) → Login/Boot → virtuelle Stadt → Uhr (Carlos)
→ „Die Tür“ (Abmelden, O halten) → Aufwachen in der Kapsel → Ende/freies Spiel.

## Namen sind Platzhalter
Gerät, Welt, KI, Studio usw. stehen **nur** in `Scripts/spiel/story.py` → `NAMEN`. Texte nutzen `{GERAET}`, `{WELT}`, `{KI}` …,
Code verwendet neutrale Begriffe (Gerät, virtuell, real). Umbenennen = eine Zeile in `NAMEN`.

## Dateien
| Datei | Inhalt |
|---|---|
| `Scripts/spiel/story.py` | alle Texte, Dialoge, Ziele, Platzhalter-Namen |
| `Scripts/spiel/welten.py` | Weltzustände `real` (Smog), `virtuell` (klar, satt), `normal`; `wechsel()` über Datensturm |
| `Scripts/spiel/prolog.py` | Ablauf (Phasen-Automat), Kolonie auf dem Kröpcke-Center-Dach, Kapsel-Ich-Sicht, TV, Dialoge |
| `Scripts/prolog/ue_prolog_assets.py` | baut M/RT_Prolog_TV, WBP_Prolog, Kapsel-Import (`/Game/Prolog`) |
| `Scripts/prolog/ue_prolog_pool.py` | baut `L_PrologPool` + `BP_PrologWirt` (s. u.) |
| `Scripts/kapsel/` + `Import/kapsel/` | Kapsel-Modell aus Blender (FBX, `kapsel.json` mit Punkten) |
| `unreal/Prolog_Bau/` | Mini-Projekt zum Asset-Bau, wenn der Haupteditor belegt ist: `bau.ps1 [tv|ui|kapsel|pool]` |

Nach dem Bau in Prolog_Bau: `Prolog_Bau/Content/Prolog/…` nach `KroepckeUE/Content/Prolog/…` kopieren.

## Warum ein Pool-Level
Im `-game`-Python gibt es kein Actor-Spawnen (`GameplayStatics` hat keine Spawn-Funktion, `add_component_by_class`
fehlt) und kein `CreateWidget`. Darum:
- `L_PrologPool` enthält versteckte, bewegliche Actors mit Tags `PrologSM` (100 Würfel-StaticMeshActors),
  `PrologLicht` (10), `PrologFigur` (12 SkeletalMeshActors), `PrologCap` (SceneCapture2D) und `PrologWirt`.
- `BP_PrologWirt` erzeugt beim BeginPlay `WBP_Prolog` und hängt es in den Viewport (unsichtbar, bis Texte gesetzt werden).
- `prolog.py` lädt das Level per `LevelStreamingDynamic.load_level_instance` (Phase `laden`), nimmt Actors aus dem Pool,
  legt sie beim Aufräumen zurück und entlädt das Level am Ende. Die Kröpcke-Karte bleibt unverändert.
- Kameras: die Startbildschirm-Kamera (Tag `StartKamera`) wird geliehen und am Ende zurückgesetzt.

## Einschalten / Testen
- Der Prolog läuft **nur**, wenn `KroepckeUE/Saved/prolog_an.flag` existiert (steht eine PID drin: nur für diesen Prozess),
  nie mit `K.TEST["ohne_prolog"]` oder `ohne_menue`. Andere Sitzungen testen im selben Projekt.
- Eigenes Testspiel: `UnrealEditor.exe KroepckeUE.uproject /Game/Maps/Kroepcke -game -windowed -log LOG=SpielProlog.log`,
  Befehle per `Scripts/ue_run_pid.py <pid> <datei>`.
- Einzelne Phase: `K.modul("prolog").beginnen(K.S, "kiosk")` (Phasen: kapsel, werbung, dach, lift, smog, kiosk, virtuell, uhr, tuer, abmelden, ende).
- Tasten: E = benutzen/weiter, O halten = Abmelden, Backspace = Szene überspringen.

## Orte (cm, Ursprung Kröpcke-Uhr, +X Ost, −Y Nord)
- Kolonie: Kröpcke-Center-Dach z 2218, Mitte (−1100, 4950), yaw −90, Lift außen (−480, 4600).
- Kiosk: Actor mit „kiosk“ im Namen, sonst (−4500, 1200). Lichtung (virtuell): (2600, 1500). Uhr: (0, 0).

## Startszene (09.12. abends, Lucas Vorgabe)
`springe("kapsel")` mit Unterschritten `PR["k_schritt"]`: `aufwachen` (Gedanken) → `werbung` (Capture-Kamera fährt `werbe_pose(t)`,
Sprüche als Untertitel „TV“, Kleingedrucktes in `Klein`; E an der Luke = „verriegelt“) → `nach_werbung` → `konto` (E am Bildschirm)
→ `konto_zeigen` (Textfeld `Boot`, Gedanken) → `frei` (Missionskarte, Luke geht). Die alte Vollbild-Werbung bleibt als Phase
`werbung` erhalten, startet aber nicht mehr.

## Ausrüstung erst im Spielverlauf (Luca 10.12.)
`prolog.beginnen` setzt `S["gesperrt"] = {brille, grappler, duesen, federn}`; `kern.hat` und `ausruestung.verfuegbar` liefern dafür
False. Ohne Brille kein Scan (F, `scan.py`), keine Code-Ansicht (Ö, `splats.py`) und damit kein Patchen. Der Händler am Kiosk gibt
die Brille (`_kiosk_fertig` nimmt sie aus der Sperre). `ende()` hebt die Sperre auf, danach gelten die Fundstücke.

## Maßstab-Falle (09.12.)
`Import/kapsel/*.fbx` und die Fundstücke `SM_Aus_*` wurden mit `global_scale 100` exportiert und kamen in UE 100-fach zu groß an.
Laufzeit-Ausgleich: `prolog.masstab()` und `ausruestung.start` (beide erkennen einen korrigierten Import selbst). Neuimport der alten
Kapsel mit `import_uniform_scale 0.01`: `bau.ps1 -Nur kapsel`. Neue Exporte mit `global_scale 1.0`.

## Kapsel 2 (hochrealistisches Inneres, in Arbeit)
`Scripts/kapsel/bau_kapsel_innen2.py` → `Import/kapsel2/` (FBX, `tex/<Slot>_BaseColor|_Normal|_ORM.png`, `kapsel2.json`).
Import: `bau.ps1 -Nur kapsel2` (M_Prolog_PBR + MIs je Slot, Nanite) → `/Game/Prolog/Kapsel2`.
10.12.: Kapsel vergrößert auf innen 3,0 x 1,5 x 1,45 m mit Nasszone (Kassettentoilette, Waschbecken, Kanister) am Fußende,
5 Stellen mit Kabeln aus der Wand, Nährschlauch-Texturfehler behoben (Smart-UV-Mini-Inseln -> durchgehende Sweep-UV).
Alle Punkte in `kapsel2.json` neu (Ursprung weiter Mitte unten des Innenraums), neu `punkte.toilette` (sitz_mitte, blick,
auge_sitzend) und `interaktion.toilette`. Außen/Kolonie: `Import/kapsel/kapsel.json` → `kolonie` (Feld 3.4 x 1.8, Ebene 1.8)
und `leiter` (1.8 hoch, Sprossen 0.15 + 0.30·k, Holmabstand 0.45); Luken-Scharnier außen (1.622, 0, 1.07). Details in
`Scripts/kapsel/STAND.md`. Sicherung des Stands davor: `Saved/sicherung/2026-12-10_kapsel_gross/`.

## Sicherung
Stand vor Patch/Startszene: `KroepckeUE/Saved/sicherung/2026-12-09_2345_vor_patch/` (Scripts/spiel, Scripts/prolog, Content/Prolog).

## Offen
- Sprechtexte über Higgsfield (TTS) → `Import/stimmen/<id>.wav`, `prolog.stimme()` spielt sie, Untertitel nach Länge.
- Smog-Werte im Spiel abstimmen, Kapsel-Modell einsetzen (`bau.ps1 kapsel`).

## Eigener Körper in der Kapsel (10.12.2026, Lucas Wunsch)
In der Ich-Sicht liegt der eigene Körper halb aufgerichtet auf der Matratze, die Füße zeigen zur Luke. Er besteht aus Punkten
(GS2-Splats der Spielfigur), nicht aus dem Mesh.
- Pose: `Scripts/figuren/bl_liegen.py` (Blender, bv9_c.blend) sucht die Neigung so, dass das Auge 0,60 m über dem tiefsten
  Körperpunkt liegt, und exportiert den Clip `A_Luca1_Liegen` und die Maße in `A_Luca1_Liegen.json`. Import:
  `ue_92_liegen.py`. Daraus erzeugt `ue_93_liegen_pose.py` die Knochen im Komponentenraum in `A_Luca1_Liegen_pose.json`
  (Bild 0 und Atem-Mitte). Beide Kommandoläufe laufen mit `UnrealEditor-Cmd.exe … -run=pythonscript`.
- Spiel: `prolog.koerper(an)` wird von `kapsel_kamera` aufgerufen. Die versteckte Spielfigur liegt auf der Matratze.
  `MechPose` bekommt die Pose mit 4 s Atmen. `S["pose_quelle"]` pausiert den Mixer wie beim Roller.
  `S["splat_weg"]` klappt die Kopf-Punkte am Hals zusammen (`splats.zeichnen`), `splats._licht` nimmt in der Kapsel Lampenlicht.
  Beim Verlassen kommt die Figur zurück an den alten Parkplatz über der Kapsel.
- Nur Luca 1 hat bisher eine Pose. Andere Figuren: `bl_liegen.py` + `ue_92` + `ue_93` mit ihrem bvN laufen lassen.
- FALLE: Pool-SkeletalMeshActors (PrologFigur) mit `play_animation` zeigten im -game oft die Ruhepose. Der erste Clip
  im Bild des Einblendens kam beim Rendern nicht an, und später blieb die Abspielposition bei 0 stehen. Darum keine Pool-Figur für den Körper.
  Nachprüfung 10.12. (Template-Level, -game, `figur_npc` + Pool): Für die NPCs gilt diese FALLE nicht. Mech hockt (Crouch), Carlos
  atmet (Idle), eine Vergleichsfigur ohne Clip steht in der A-Pose. Das gilt auch für recycelte Actoren mit getauschtem Mesh
  (`zurueck` → `figur_npc`). Darum gibt es keinen Fix in `figur_npc`. Wichtig beim Messen: Mit `ALWAYS_TICK_POSE` läuft die
  Abspielposition weiter, aber die Knochen (`get_socket_location`) frieren ein, solange die Figur nicht gerendert wird
  (`was_recently_rendered` False). Messwerte außerhalb des Bildes sagen also nichts über die gerenderte Pose.
  Testfalle: `unreal.Rotator(a, b, c)` ist (roll, pitch, yaw). Ohne Schlüsselwörter liegen die Figuren flach.

## Ausstieg ohne Schnitt, benutzbare Leiter (10.12.2026, Lucas Wunsch)
- Ausstieg: E an der Luke → `_luke_auf` → `_aussteigen_vorbereiten` legt eine Kamerafahrt fest (Auge → vor die Luke → durch die
  Luke → draußen aufrichten, Catmull-Rom, 1,5 s). Die Luke klappt in 0,7 s auf, die Maus darf leicht mitschauen. Danach steht
  die Figur dort, wo die Kamera aufgestanden ist, und schaut von der Kapsel weg. `PR["weich"]` lässt `kapsel_kamera(False)`
  0,9 s weich auf die Figurenkamera überblenden (`_setze_figur` schaltet dann nicht hart um). Kein Schnitt, keine Rückblick-Einstellung.
- Leiter: `_leiter_bauen` (aus `kolonie_bauen`) stellt eine durchgehende Leiter an die Stirnseite der Reihe (+u, hinter dem
  Steg-Ende), vom Dach bis über den obersten Steg. Man steht außen und schaut zur Kolonie. Sprossen aus `kapsel.json["leiter"]`.
  Bedienung: E unten oder am Steg-Ende = drauf, W/S = klettern, E auf Steg-Höhe = auf den Steg, oben W = auf den obersten Steg,
  unten S = absteigen, Leertaste = loslassen. `S["sonder"] = "leiter"` hält kern/parkour/grappler heraus, MOVE_NONE, Lage je Bild.
- Kletter-Animation: `mech_anim.leiter_pose` (alle Figuren, nur IK, kein Clip). Hände und Füße liegen auf den echten Sprossen,
  diagonal im Wechsel (rechte Hand + linker Fuß). Je Glied 40 % des Takts Umgreifen im Bogen. Ohne Eingabe gleitet die Höhe in
  eine Ruhestellung, in der alle vier aufliegen. Die Gewichtung blendet in 0,3 s ein und aus.
- Raster: `kolonie_bauen` liest `kapsel.json["kolonie"]` (Feld-Länge/-Breite, Ebenenhöhe), sonst `KOL["feld"]`.
- Sicherung vor diesen Änderungen: `Saved/sicherung/2026-12-10_ausstieg_leiter/` (prolog.py, mech_anim.py).

## Kolonie, Leitern, NPC-Brillen, Holo-Reaktion (14.12.2026, Kapsel-Agent)
- Ursache „Augenpunkt sieht Wand“: das Spiel lud alte Kapsel-Assets (9.12., 100-fach) und Kapsel2 vom 10.12. ohne Toilette. Neu gebaut
  (bau.ps1 -Nur kapsel / kapsel2, FBX global_scale 1.0, Import KAPSEL_SKALA 1.0) und nach Content/Prolog kopiert. Kapsel 2 hat die
  Kassettentoilette am Fußende (im Spiel gesehen: KapselShots/k3_01_auge_vorn.png).
- Nachbarn: `KOL["offen"]` = Felder mit offener Luke (Kapsel-2-Inneres mit Toilette + Licht, `_nachbar_offen`), alle anderen haben
  `SM_Kapsel_AussenZu_<A/B/C>` (Luke geschlossen, kein Hohlraum mehr). Steg 1,8 m (Feldbreite), Kollision Steg/Regal/Außen = komplex.
- Leitern: `PR["leitern"]` = Stirnleiter + je eine Leiter außen am Steg für `KOL["leitern"]` (Feld 0 und 4, `SM_Kapsel_StegTor` mit
  Geländerlücke). `_leiter_tick` nimmt den nächsten Einstiegspunkt. Im Spiel getestet: E am Steg -> sonder=leiter, IK auf den Sprossen
  (k3_12_leiter_steg0_seite.png). OFFEN: S auf Steg-Höhe steigt sofort wieder auf den Steg aus statt abzusteigen.
- Blick zurück (Bullauge): Kinn/Mund-Punkte hängen an spine_004 -> bei |kam_dy| > 100 wird spine_004 mit zusammengeklappt.
- NPC-AR-Brillen: `figur_npc` hängt je NPC eine Pool-Figur mit `SK_Aus_Brille_<Figur>` an (Leader-Pose, Mech bekommt die von Mo,
  `BRILLE_MECH`). Regel `npc_brillen_sichtbar`: in der virtuellen Welt nur im Holo-Modus (SP["ho"] > 0.25) oder während
  S["holo_flacker"], sonst (echte Welt) sichtbar. Für andere Module: `npc_brillen(S, True/False/None)`. Pool jetzt 24 Figuren
  (ue_prolog_pool.py, behält ein vorhandenes BP_PrologWirt). Getestet: Händler (Mech) mit Brille im Smog sichtbar, in „virtuell“ aus.
- Holo-Flackern: `_holo_reaktion` (jedes Bild) – nach dem Ende eines Flackerns reagiert der nächste NPC < 4 m einmal je Prolog
  (ST.HOLO_REAKTION), sonst ein Gedanke (ST.HOLO_GEDANKEN, höchstens alle 30 s), nie während eines Dialogs. An der Uhr erzwingt
  `holo_flacker_zwingen` (scan.holo_flackern) nach dem Gespräch ein Flackern; „tuer“ erst nach Carlos' Reaktion (oder 8 s).
  Getestet: Händler-Reaktion ausgelöst (Log „Holo-Reaktion HAENDLER 1.6 m“). Uhr-Szene mit Carlos NICHT im Spiel getestet.
- Haken: `_kiosk_fertig` ruft `scan.enthuellen(S)`, Mos Sturz `scan.verschleiss_plus(S, 0.05)`, Kontostand über `hud.glas_konto`
  (Liquid Glass; `_konto_zu` in `_mission1`, `springe`, `_aufraeumen`). Werbung wartet schon auf das Ende der TV-Stimme (`spricht("tv")`).
- Sicherungen: `Saved/*_vor_kapsel_1412.*`, Content in `Saved/sicherung/2026-12-14_vor_kapsel/`.

## Dächer, Passanten, Kiosk, Rauch (15.12.2026)
- **Dach-Kapseln** (Platzhalter = heutige Kapsel): `Scripts/dachkapseln/`. Kapsel tauschen: Tabelle `TEILE` in `ue_dachkapseln.py`, dann `bash bau.sh nurlevel`
  (Verteilung neu: `bau.sh`). Level `/Game/Prolog/L_DachKapseln`, Laufzeit `spiel/dachkapseln.py`, aus: `Saved/dachkapseln_aus.flag`.
  Jedes Lämpchen hat einen Lichthof (`M_Lichthof`, zur Kamera gedreht, Parameter Nahgroesse/Ferngroesse). Prolog-Ende: `welle(S)` kippt die Ringe 0–13 auf Rot,
  der Rauch reißt dabei auf (`SM["auf"]`), rote Lichter brennen durch (Smog-Parameter `Rot`).
- **Passanten** (Platzhalter Manny): `Scripts/passanten/`. Figuren tauschen: `MESHES`/`BLEND` in `ue_menge.py`, dann `bash bau.sh`. Laufzeit `spiel/passanten.py`, aus: `Saved/passanten_aus.flag`.
  Bewegung = unsere Luca-1-Clips, übertragen mit `ue_gang.py` (IK-Retargeter, legt `P_*` in /Game/Prolog/Menge an; vorher SK_Luca1 samt Skeleton, BS_Luca1_Fortbewegung und die Clips Walk/Run/Idle_Breathing nach Prolog_Bau/Content/Figuren/Luca1 kopieren). Die Engine-Clips MM_* schleichen geduckt, nicht verwenden.
- **Kiosk**: Händlerszene im echten City-Kiosk (Europa-Haus). TORQ liegt ab „I pulled the lock…“ in seiner Kiste auf der Theke, die Kamera schaut kurz hin (`_kiosk_blick`).
  Belichtung geht im Laden hoch (`smog._auge`), auch im normalen Spiel bei Tag (dort noch nicht angesehen).
- **Rauch**: `Scripts/smog/` (`smog.hlsl`, `bau.sh`), Werte in `welten.SMOG["smog"]`, Laufzeit `spiel/smog.py`, aus: `Saved/smog_aus.flag`.
- **Behoben**: `PR["aus"]` war zugleich Aus-Schalter und Ausstiegspfad: nach „OPEN HATCH“ blieb der Prolog stehen. Pfad heißt jetzt `PR["ausstieg"]`.
  Kameraarm klappte auf dem Dach ins Gesicht (`kolonie_zeigen` schaltete Kollision der Luken ein und der Phasenwechsel setzt die Kamera-Ausnahme zurück → `kamera_frei`).
  `unreal.CollisionResponse` gibt es nicht, richtig ist `CollisionResponseType`. `_f()` nimmt keine benannten Argumente → `lambda`.
- **Bildrate** (1920×1080, 80 %, `prolog/test/mess.sh <name>`): Straße 73, Kiosk 76, Dach 62, NOON 62, Kapsel 72 (vorher 55, TV läuft jetzt mit 25 Bildern/s). Rauch kostet rund 1,3 ms.
- Test: `prolog/test/t.sh` (start/phase/shot/stand/ende), `welle.sh` (Prolog-Ende ansehen). Bilder: `Saved/Prolog_1512/`.
- Offen: drei neue Zeilen ohne Aufnahme (DIALOGE_EN.md), Leiter S auf Steg-Höhe, alte Vitrinen/Platte aus Kachel b0 an der Kiosk-Tür.

## Kapselstadt (15.12.2026 abends, Lucas Auftrag „Wohnkapseln und Bestandsintegration“)
Gewachsene Schicht aus 33.362 Kapseln auf (30.019), an (3.343) und zwischen den Bestandsgebäuden, dazu 193 Brücken, 950 Stege, Rohre, Kanäle, Leitern, 2.400 Kabel.
**Rein additiv:** eigenes Level `/Game/Prolog/L_Kapselstadt`, eigener Ordner `/Game/Prolog/Kapselstadt`. Karte `Kroepcke`, Gebäude und `L_DachKapseln` unverändert
(Prüfsummen aller 34.337 Dateien: `Saved/sicherung/2026-12-15_vor_kapselstadt/bestand.json`).
- **Skripte `Scripts/kapselstadt/`**, Reihenfolge: `kit.py` (Blender, 35 Module aus `kit_teile.py`/`kit_basis.py` → FBX), `texturen.py`, `volumen.py` (tastet Bestand ab),
  `wachsen.py` (Verteilung, 4 min, → `instanzen.json` + `plan.jpg`), `bau.sh` (Import, Materialien, Level, 2 min; `bau.sh nurlevel` = nur Verteilung neu).
- **Kapsel tauschen:** FBX `Import/kapselstadt/fbx/SM_KS_K_<Name>.fbx` ersetzen (Ursprung Mitte unten, Tür +X, Slots `KS_*`), dann `bau.sh`.
- **Sichtprüfung ohne Spiel:** `vorschau.py` (Blender, mit Bestand), `foto.sh` (Unreal-Materialien, ohne Bestand, ab 12 GB Commit).
- **Frei gehalten** (in `wachsen.py`): GESPERRT (Kolonie, Aufzug, Absprungkante), RUHE (Uhr, Kiosktür), Straßen unter 5,4 m.
- **Schalter in `Saved/`:** `kapselstadt_alt.flag` = alte Dach-Kapseln, `kapselstadt_immer.flag` = auch im normalen Tagspiel sichtbar, `dachkapseln_aus.flag` = ganz aus.
- Laufzeit weiter `spiel/dachkapseln.py`, sichtbar nur in der echten Welt. Status-LEDs: `LEDS` = Anteil in % (`ue_kapselstadt.py`), 14 Ringe für die rote Welle.
- **Im Spiel geprüft 15.12. 20:30:** Dach 63–68, Straße 61–64, Kiosk 69, NOON 60, Kapsel 77 fps; mit/ohne Kapselstadt kein messbarer Unterschied. 200 von 200 Stichproben der
  Kollisionsblöcke greifen, kein Block unter 5,2 m, Abstand zu Aufzug 7,6 m und Absprungkante 5 m.
- **Helligkeit:** Die Sonne steht im Spiel bei 16.500, Leuchten brauchen deshalb Zehntausende (Fenster 60.000, LEDs 90.000, Lichthöfe 6.000 in `ue_kapselstadt.py`). Werte unter 1.000 sieht man draußen nicht.
- **TV-Pause:** `tv_tick` rendert nicht mehr, sobald man draußen ist (`PR["modus"] == "frei"`): Dach 45–56 → 63 fps.
- Auf der Straße verdeckt der Rauch die Kapseln fast ganz, sichtbar werden nur nahe Umrisse und einzelne Lichter. Dichte: `Scripts/smog`, `spiel/smog.py`.

## Durchlauf, Aufzug, Werbestimme (15.12.2026 abends)

- **Autopilot** `test/autopilot.py`: spielt den Prolog nur mit Tasten und Blickrichtung durch (`t.sh start`, `t.sh taste Enter`, `t.sh datei autopilot.py`),
  Protokoll `Saved/autopilot.log`, Stopp `t.sh py "K._ap['aus']=True"`. Erste Zeile des Skripts muss Code ohne Dateinamen sein, sonst hält Unreal den Text für einen Pfad.
  Lauf 15.12.: 352 s vom Aufwachen bis Prolog-Ende, kein Hänger, kein Fehler.
- **Figur nach Kiosk-Sprung**: `springe()` schaltet die Punktfigur bei jedem Phasenwechsel außer Kiosk wieder ein; geprüft Kiosk -> Dach, Kiosk -> Wach.
- **Aufzug**: `DACH["lift"]` -480 -> -180 (fuhr durch das P&C-Vordach, das hier bis x -380 reicht), Steg `PR["lift_steg"]` von `lift_kante` zur Plattform.
  Schacht per Kasten-Trace frei. Pose: die Fahrt läuft in MOVE_FLYING, mech_anim spielte deshalb die Fallpose; `S["plattform"]` = stehen, gesetzt in Phase lift.
- **Stufe vor der Brüstung** (`PR["lift_stufe"]`): Brüstung 47 cm, größte Schritthöhe 45; ohne Stufe kam man nur mit Sprung auf den Steg.
- **Dachkamera** `_dach_kamera()`: kürzt den Kameraarm über `S["arm_max"]` (kern.kamera, gilt je Bild), damit die Kamera nicht in der Kapselreihe steht (Bild war schwarz).
- **Bildrate**: An der Uhr/im Lauf 20-40 fps bei 86-90 Grad GPU (Leistungsgrenze); das Dach fiel im selben heißen Zustand von 66 auf 41 fps. Messungen nur kühl vergleichen.

## 16.12.: Riley statt Carlos an der Uhr

Luca: Die Figur an der Kröpcke-Uhr ist jetzt eine Frau, RILEY (`NAMEN["CARLOS"]` in `story.py`). Der Schlüssel `CARLOS` und `PR["carlos_a"]` bleiben.
Körper: Scan A (Natalia), von Luca bestätigt. **Seit 17.12. eingeschaltet (`RILEY_FIGUR_AN = True`), gezeichnet von `passanten_splat` (statist); der Rest dieses Absatzes ist der Stand davor.** `RILEY_FIGUR = "Natalia"` in `prolog.py` nimmt `/Game/Figuren/Natalia/SK_Natalia` + `Clips/A_Natalia_Idle_Breathing`, aber erst mit `RILEY_FIGUR_AN = True`. SK_Natalia ist nur eine unsichtbare Kopie von SK_Mo; sichtbar ist der Splat (`_Splat/GS2/M_GS2_Natalia`, `GS2_Natalia.json`). Das Anhängen an den NPC macht `splats.npc_ziele` / `NPC_SPLAT` (Sitzung „Blender Splat-Scans für NPCs“, noch nicht im Spiel getestet; sie stellt den Schalter nach ihrem Test um); bis dahin steht dort der Carlos-Körper. Stimme: 9 Zeilen aus `prolog_stimmen/Riley.mp3` (ElevenLabs v4), geschnitten nach `Import/stimmen/`, per Whisper geprüft, Quelle `elevenlabs-riley`. OFFEN: Unreal-Import der Stimmen (`stimmen_import_warten.sh`, Log `Saved/stimmen_import.log`), Figur importieren, im Spiel testen. Sicherungen: `Saved/*_vor_riley_1612.py`.

## Leute im Rauch, TORQ am Bett, Ärmel, Seilwinde, Zielpunkt (16.12.2026, nachts)

Lucas Regel: Alle Menschen sind körperlich in der echten, hässlichen Welt. Sie tragen die Brille und sehen NOON.
- **Leute im Rauch:** fünf Splat-Passanten irren mit Brille zwischen Aufzug und Kiosk umher (`spiel/passanten.py`, `_rauch_*`, Phasen `RAUCH_PHASEN`). Bereiche: `Scripts/passanten/smog_orte.py` → `Import/passanten/smog_orte.json` (aus dem Gehraster, Weg 87,5 m). Es sind dieselben Körper wie später in NOON, sie sagen dort auch dieselben Sätze.
- **Text:** `SMOG`, `SMOG_NAH`, `SMOG_MURMELN`, erste Händlerzeile und letzte `WACH`-Zeile neu.
- **TORQ am Bett:** In der Phase `login` liegt er auf seiner Kiste am Boden neben der Matratze (`BETT`, `_geraet_bett`), E nimmt ihn (`_geraet_nehmen`). Der Schlauch ist dafür nicht mehr nötig.
- **Ärmel:** `smog.py` setzt `S["aermel"]` (Lift unter 15 m, Rauch, nicht im Kiosk), `mech_anim.aermel_pose` hält den linken Unterarm vor den Mund. Maße in `AERMEL`. Grappler, Sprung und Leiter haben Vorrang.
- **Seilwinde:** `Scripts/prolog/winde` (Modell, `bau.sh` wartet auf freies Unreal), im Spiel `_winde_bauen` / `_lift_stellen`. In der virtuellen Welt gehen ihre Pool-Actors zurück.
- **Zielpunkt:** `mission.prolog_frei` zeigt Punkt, Pfeil und Meter auch in der HUD-Phase „prolog“. Vorher erschien er dort nie.
- Sicherungen: `Saved/sicherung/2026-12-16_winde_zielpunkt`, `2026-12-16_reale_leute`, `2026-12-16_werbestimme`.

### Stand 17.12.2026, 03:30 (Demo-Nacht)
- **Knopf PROLOG** im Startbildschirm (`start.py`: `STORY`, `story_bilder`, `bereit(True)`, Taste P; Bilder: `Scripts/play/ui_prologknopf.py`). `prolog.tick` liest `S["prolog_wunsch"]`. BEREIT/SPIELEN = freies Spiel. `prolog_an.flag` zählt nur noch mit der eigenen Prozessnummer (Tests).
- **Geprüft im Spiel:** fünf komplette Durchläufe über den Knopf PROLOG ohne Abbruch, einer davon im Vollbild wie `Kroepcke spielen.bat`. Auch Menü → PROLOG noch einmal (beginnt von vorn) und mitten im Prolog → Menü → BEREIT (freie Stadt).
- **Bildrate Vollbild (2560x1600, 60 %):** je Abschnitt 48 bis 71 fps im Schnitt; am niedrigsten in der Luke (48) und nach dem Kiosk (50).
- **Ruckler, behoben:** `r.CustomDepth 3` baut die Szene jedes Mal neu (0,3-0,7 s). Nur noch über `kern.tiefe3(welt)`, einmal je Sitzung. `holo.pkt_bereit` sammelt die Holo-Punkte schon im Schwarzbild. `dachkapseln.py` schaltet im Abmelde-Flackern nicht mehr um.
- **Ruckler, offen:** etwa einmal pro Minute ein Standbild von 0,47 s, auch im Leerlauf. Der Zeichen-Thread wartet in InitViews (View Visibility), die Grafikkarte steht dabei auf 0 %. Nicht Python, nicht Speicherbereinigung. `r.NumBufferedOcclusionQueries 2` half nicht (wieder entfernt).
- **Seilwinde:** unsichtbarer Kollisionswürfel am Sockel (`_winde_bauen`), im Spiel noch nicht angestoßen. Er muss beim Wiedereinblenden von `PR["kolonie"]` versteckt bleiben, sonst steht er nach NOON als grauer Klotz da.
- **Demo-Sicherungen:** `Saved/DEMO_SICHERUNG_2026-12-17/` (LIESMICH.txt, `kopie.sh <name>`).
- **Testwerkzeuge** in `Scripts/prolog/test/`: `neustart.sh` (frisch starten, PROLOG klicken, Autopilot), `verfolgen.sh` (bis Ende warten, zusammenfassen), `warten_start.sh <nr> <NAME>` (Reihenfolge-Datei), `klick_prolog.py` (BEREIT: `K._ap_knopf = "play"`), `fenster.py` (Bilder nur vom Spielfenster). `t.sh start` läuft jetzt im Vollbild.

## Neues Voiceover, alle Rollen (16.12.2026 nachts)

- Alle 95 Zeilen haben eine ElevenLabs-Stimme (Eleven v4): Luca 1 = PJ, Verkäufer = Northern Terry, Riley = Riley, Werbung = Nikki (Zeile 1-5) und Titan (Preis, Kleingedrucktes), The Gardeners = Samantha, User 3306 = Anatoly, Flüstern = Kaylin, Passanten = Lauren B, Buster, Veda Sky.
- Ganze Aufnahmen (je 2 Versionen): `sensing-space-kroepcke/prolog_stimmen/aufnahmen/`, dort sagt `schnitt.json`, welche Datei je Zeile benutzt wird.
- Neue oder geänderte Zeile: auf der ElevenLabs-Website mit derselben Stimme erzeugen, mp3 in einen leeren Ordner, dann `stimmen_schneiden.py --quelle .. --ziel .. --schreiben` (Aufruf im Kopf des Skripts; schneidet an Pausen, prüft jede Zeile mit Whisper), wavs nach `Import/stimmen/`, `stimmen_wav.py --quelle elevenlabs --ids ..`, `stimmen_import_warten.sh`.
- Die id hängt am Untertitel: Wer einen Satz in `story.py` ändert, macht ihn stumm, bis er neu aufgenommen ist.
- Alte Werbung/Durchsage: `Saved/stimmen_alt_1612/`, alte Liste `Saved/stimmen_vor_allen_rollen_1612.json`.
- Offen: im laufenden Spiel anhören (Lautstärken, Dauer der Werbung jetzt rund 27 s).

## Satz-Regie und Ärmel vor dem Mund (17.12.2026, vor der Präsentation)
Auftrag Luca: Jeder Satz aus dem Drehbuch muss im Spiel fallen. Im vollständigen Autopilot-Lauf davor fehlten 21 von 95 Sätzen, weil sie an Zufall, Nähe oder Extra-Tasten hingen; zwei waren unerreichbar.
- **`Scripts/spiel/saetze.py`** (neu) verteilt diese Sätze. `prolog.py` ruft sie nur über `_sz(name, sonst, ...)` auf. Fehlt das Modul oder wirft es einen Fehler, gilt das alte Verhalten (Log: "prolog Sätze").
- Kapsel: Nährstoffleitung nach der Werbung, "Declined" beim Konto, "Out of here." beim Öffnen der Luke. Fenster-Satz auf der Aufzugfahrt. Was beim Einsteigen noch läuft, läuft in der nächsten Phase weiter (`WEITERTRAGEN`).
- Rauch: erster Satz aus dem Rauch früher, Batterien-Satz spätestens 24 m vor dem Kiosk, "Hello?" notfalls an der Ladentür.
- Kiosk danach: Gedanke zur Brille, erzwungenes Flackern, Reaktion des Verkäufers. NOON: feste Reihenfolge in `FOLGE`, bis zu 42 s. Uhr: Reste nach Rileys Gespräch, höchstens 26 s. Tür: der Fremde hat eine Zeile mehr.
- "Not that way. The lift." kommt nur, wenn man sich auf dem Dach verläuft, 45 s braucht oder abstürzt.
- Texte in `story.py` nie ändern, sonst wird die Zeile stumm. Neue Sätze in `saetze.py` einordnen.
- **Ärmel:** `mech_anim.AERMEL` rechnet jetzt im Koordinatensystem des Kopfes, der Unterarm folgt also jeder Kopfbewegung. Das durchscheinende Gesicht kam von `splats.py`: Splats werden in Ruhepose-Reihenfolge gezeichnet und erst ab 20 cm hinter der Hülle verdeckt, der Ärmel ist nur 10 cm dick. Bei gehobenem Arm und Blick von vorn gelten 6 cm (`TOL_AERMEL`).
- Sicherung des Stands davor: `Saved/sicherung/2026-12-17_aermel_dialoge/`.

## Nach dem Prolog: freie Smog-Welt, NOON nur über die Kapsel (17.12.2026, 04:00-06:00)
Lucas Auftrag: Prologende = freies Spiel in der realistischen Smog-Welt; zurück nach NOON nur über die Kapsel und den TORQ; Rausgehen aus der Kapsel ohne Cutscene, flüssig von 1st in 3rd Person.
- Alles Neue steht in `spiel/nachher.py` (Quelle `prolog/uebergang/nachher.py`). Zustand `PR["offen"]`: stadt | rein | kapsel | boot | noon | raus. prolog.py ruft es nur über kurze Haken auf, die `uebergang/einbau.py` setzt (läuft auch auf Stand mit NPC-Patch). Fehlt nachher.py oder wirft es, endet der Prolog wie früher.
- Zurücknehmen: `bash prolog/uebergang/einbau.sh zurueck` (holt prolog.py/passanten.py aus `Saved/sicherung/2026-12-17_vor_uebergang`, Stand mit NPC-Scans).
- Luke: `hinaus()` fährt die Kamera durch die Luke, `gleiten_*` von Kopf zu Schulter (Figur wird ab 88 cm sichtbar). Aufzug unten/oben per E, an der Luke „E · ENTER CAPSULE“, in der Kapsel E am TORQ, in NOON O 2 s halten = abmelden.
- Menü aus diesem Zustand: BEREIT = bleibt Smog-Welt (`NA.weiter`), PROLOG = von vorn. Nach frischem Start führt BEREIT weiter in die normale Stadt (Lucas Entscheidung offen).
- Fix Uhr-Szene (`uebergang/fix_uhr.py`, auch in Stand B): ein Flüstersatz ersetzte Rileys Gespräch, `uhr_fertig` kam nie, Prolog hing in NOON. Jetzt flüstert der Glitch nie in ein laufendes Gespräch, und nach 1,5 s ohne Gespräch geht die Szene weiter. Prüfen: `test/stoer_uhr.py`.
- Tests: `test/nach_test.py` (ohne K._nt_teil: Aufzug/Kapsel/TORQ/NOON; "bahn": Bahn Kröpcke->Hbf, Brille, Scan, Geländer; "fahren": Roller, Grappler). Ergebnis in Saved/nachtest.log.
- Endtest 05:42-05:57 bestanden, Stand `Saved/DEMO_SICHERUNG_2026-12-17/D_0557_endtest`.
- Offen: Grappler-Zielen steil nach oben zeigt die TORQ-Brille allein im Bild; Bahnwagen ~32 fps; Rückweg Kiosk -> Kapsel im Prolog bleibt Schwarzblende; Satz „My boots are wet“ war meine Idee (streichbar).
