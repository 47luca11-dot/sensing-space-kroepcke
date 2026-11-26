# Quellen / Lizenzen der Wahrzeichen-Modelle

## ernst_august.glb – Ernst-August-Denkmal (Ernst-August-Platz, vor dem Hauptbahnhof)
- Eigenes Modell, kein fremdes 3D-Modell/Scan verwendet (es gibt keinen frei lizenzierten Scan des Denkmals; die
  Asset-Bibliotheken des Blender-MCP waren abgeschaltet).
  - Reiterfigur: prozedural als Signed-Distance-Field modelliert (`pipeline/landmarks/ernst_august/build_statue_sdf.py`),
    Proportionen/Pose nach Fotos von Wikimedia Commons (nur als Referenz, nicht im Modell enthalten):
    "Reiterdenkmal (Hannover) 01.jpg", "Ernst-August-Denkmal vor dem Hauptbahnhof Hannover.jpg",
    "Ernst-August-Denkmal Hannover.jpg", "Postament (Hannover-Ernst-August-Denkmal, 2024).jpg",
    "Hannover Denkmalsockel Inschrift Suedseite.JPG" (Category:Ernst-August-Denkmal (Hannover)).
  - Sockel + Inschrift "DEM / LANDESVATER / SEIN / TREUES VOLK": `pipeline/landmarks/ernst_august/build_ernst_august.py` (Blender).
  - Granit-Textur abgeleitet aus Poly Haven "Granite Tile 03" (Charlotte Baglioni, CC0). Farbe 2026-11-23 auf rötlich-braunen Granit umgestellt
    (Farbwerte aus dem Referenzfoto des Nutzers gemessen).
  - Photogrammetrie-Versuch 2026-11-23 (Spirula Studio, 30 CC-Fotos von Flickr über Openverse, Liste lokal in
    data/photogrammetrie/ernst_august/quellen.json): Der Scan war für die Figur zu grob und ist NICHT im GLB enthalten;
    nur der Farbton der Bronze-Patina wurde leicht an den Scan angeglichen. Keine Fotopixel/Scan-Geometrie im Modell.
- Lage: OpenStreetMap Way 502079257 (© OpenStreetMap-Mitwirkende, ODbL).
- Original-Denkmal: Albert Wolff nach Entwurf von Christian Daniel Rauch, Guss Bernstorff & Eichwede, enthüllt 1861 (gemeinfrei).
