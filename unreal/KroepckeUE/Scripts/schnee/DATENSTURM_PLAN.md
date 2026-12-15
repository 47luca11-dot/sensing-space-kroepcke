# Datensturm (Punktwolken-Sturm): Zwischenstand vom 09.12.2026, vor dem Neustart

Auftrag von Luca:
- Der Schneesturm war ein Platzhalter. Er wird durch einen Punktwolken-Sturm ersetzt, der weiterhin auf Taste Ä liegt.
- Im Sturm lösen sich Splats auf und werden vom Wind verweht.
- Der Sturm soll Leistung sparen: Bei eingeschränkter Sicht wird nur ein kleiner Radius gerendert.
- Dazu kommen digitale Effekte: Bugs, Datamosh der laufenden Figur und Rauschen.

Stand: Ich habe nur gelesen, noch keine Datei geändert. Das Spiel von Luca (PID 2724) habe ich beendet, um RAM freizumachen. Den Test-Spielstart (SpielSchnee.log) hat die Speicher-Sitzung geschlossen.

## Plan
1. Laufzeitmodul `Scripts/spiel/datensturm.py`.
   - In `kern.installieren` ersetzt es "schnee". `schnee.py` bleibt als Datei liegen.
   - Böen und Windton übernimmt es aus `schnee.py`, ebenso `S["sturm"]`, die Tauben-Pause und den Baumwind.
   - Leistung:
     - Bei allen StaticMeshComponents `set_cull_distance(R + Bounds-Radius)` setzen, mit R ≈ 45–60 m; die Originale merken.
     - PPV `lumen_scene_view_distance` und `max_trace_distance` herunterdrehen.
     - Schattendistanz der Sonne kürzen.
     - Vorher und nachher mit ProfileGPU messen (`schnee/_profil.py`).
2. GS_Test `Scripts/datensturm_bau.py` baut nach `/Game/Spiel/Datensturm`:
   - **MPC_Datensturm**
   - **M_PP_Datensturm** (BEFORE_DOF):
     - Welt-Splats in einem 3D-Zellraster von ca. 12 cm aus der Szenentiefe.
     - Ab R0 ≈ 10 m Lücken, Zellen fallen weg (Hash < f). Die Front wird mit Rauschen moduliert.
     - Abgelöste Zellen fliegen in 5 Lagen mit Wind-Versatz (Gather, 2-Schritt-Fixpunkt).
     - Hinter R1 dunkler Leerraum mit Datenpunkten.
   - **M_PP_Stoerung** (AFTER_TONEMAPPING):
     - Rauschen, Blockfehler, RGB-Versatz und Zeilenriss.
     - Datamosh-Makroblöcke der Figur (Maske aus Custom Depth), entgegen der Bildbewegung verschmiert, wie in M_PP_Datamosh.
3. Figur: neue Materialien `M_GS2S_<Name>`, damit die Dateien von M_GS2/MPC_GS2 unverändert bleiben (der Editor könnte sie sperren).
   - Gebaut aus `gs2_mat.py` mit zusätzlichem Sturm-Code im WPO.
   - Ein Teil der Splats löst sich und weht mit dem Wind weg; zusätzlich Glitch-Bänder.
   - Zweites MPC (MPC_Datensturm) als Custom-Input "ST". Die Eingänge in der Reihenfolge MPC vor ST anlegen, damit die Knochen MaterialCollection0 bleiben.
   - Zur Laufzeit das Material des Splat-Actors tauschen.
4. Optional:
   - LiDAR-Actor "SpielPunkte" als ferne Punktwolke mit eigenem Material (Vertexfarben). Ob WPO geht, prüfen.
   - Ein Störgeräusch-WAV.
5. Testen:
   - Spielstart: `UnrealEditor.exe KroepckeUE.uproject /Game/Maps/Kroepcke -game -windowed -ResX=1600 -ResY=1000 -nosplash LOG=SpielSchnee.log`
   - Steuerung über `schnee/t.sh`.
   - 1–3 Bilder im Hochformat schicken.
