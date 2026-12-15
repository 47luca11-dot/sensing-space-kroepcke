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
