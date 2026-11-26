# AR-Headset (`ar_brille.glb`), aktiv im Spiel seit 26.11.2026

Das Spiel nutzt dieses Headset (`js/scanbrille.js`, `attach()`). Es ist ein **eigenes Modell**: im Live-Blender aus Python-Geometrie gebaut (Superellipsen-Sweeps), ohne fremde Vorlage. Es gibt deshalb keine Lizenzpflicht. Die Form ist an AR-Headsets im HoloLens-Stil angelehnt, ohne Logo oder Markenzeichen.

**Teile:**

- `Band_Ring`: Kopfring, vorn auf der Stirn, hinten tiefer
- `Band_Polster_vorn` und `Band_Polster_hinten`
- `Band_Akku` und `Band_Rad`: Akku- bzw. Elektronikfach mit Stellrad am Hinterkopf
- `Band_Gelenk_L` und `Band_Gelenk_R`
- `Visier_Gehaeuse`: schwarz glänzendes Stirnmodul mit 5 Sensoren (`Sensor_*`)
- `Visier_Glas`: gebogenes, getöntes Visier, transparent (BLEND), mit Nasenausschnitt
- `Visier_Innenlinse`: Display-Linse mit violettem Schimmer

**Maße und Koordinaten:**

- Ursprung und Achsen sind dieselben wie bei der VR-Brille unten: Augenebene zwischen den Augen, +Z Blick, +Y oben.
- Der Ring liegt innen zwischen z = +0,028 (Stirn) und −0,185 (Hinterkopf) und ist innen 0,16 m breit.
- Das Visier liegt bei z = +0,050 (oben) bis +0,038 (unten).

**Anpassung an die Figuren:** Alle `Band_*`-Teile werden pro Figur geweitet (`SITZ` und `stretchBand()` in `scanbrille.js`). Gemessen wurde das im Live-Blender gegen die Kopf-Hülle der Figuren.

**Datei:** 466 KB, unkomprimiert, ca. 10 000 Flächen, keine Texturen.

**Bauplan:** `ar_brille_bau.py`, ein Python-Skript für den Live-Blender mit der Funktion `build()`, die alle Teile neu erzeugt. Die Materialien mit dem Präfix `AR_*` müssen vorher angelegt sein.

---

# VR-Brille (`vr_brille.glb`, nicht mehr im Spiel, als Reserve)

## Quelle und Lizenz

- Modell: **"VR Headset"** von **J-Toastie**
- Quelle: Poly Pizza, https://poly.pizza/m/raCB2tOkk3 (hochgeladen am 12.11.2022)
- Lizenz laut Modellseite: **"CC-BY 3.0"** (Creative Commons Attribution 3.0, https://creativecommons.org/licenses/by/3.0/)
- Pflicht-Namensnennung, z. B. im Abspann: *"VR Headset" by J-Toastie (https://poly.pizza/m/raCB2tOkk3), licensed under CC BY 3.0, modified.*

Änderungen gegenüber dem Original (CC-BY verlangt einen Hinweis darauf):

- Logo-Aufkleber auf der Front entfernt
- Doppelte Vertices verschmolzen, kleine Löcher gefüllt, die nicht-mannigfaltige Kante getrennt
- Spalt an der Vorderkante des Gesichtspolsters zur Gehäusewand geschlossen
- Auf reale Größe skaliert, das Visier in der Tiefe etwas schlanker gemacht
- Original-Kopfband ersetzt durch ein neues, sauberes Band (Ring um den Hinterkopf plus Oberband über den Scheitel, ca. 3 cm breit, 4 mm dick, mattes Dunkelgrau), passend für einen Kopf von 0,16 m × 0,20 m. Die seitlichen Gelenkarme des Originals sind erhalten.
- Neue PBR-Materialien

## Koordinaten (glTF, Y oben)

- **Ursprung**: Augenebene, mittig zwischen den Augen. Das ist die hintere Polsterkante des Visiers an der Stirnmitte, auf Höhe der Linsenmitte.
- **+Z**: Blickrichtung des Trägers (die Visierfront liegt bei z = +0,073 m)
- **+Y**: oben
- **+X**: links aus Sicht des Trägers
- Bounding-Box: x −0,101…+0,101, y −0,048…+0,128, z −0,210…+0,073 (m)
- Visier: 0,19 m breit (Polster), etwa 0,107 m tief, etwa 0,093 m hoch. Das Band reicht bis 0,21 m hinter die Augenebene; das Oberband liegt 0,128 m über der Augenhöhe.

## Inhalt

| Mesh | Dreiecke | Materialien |
| --- | --- | --- |
| `VR_Brille_Visier` | 1 128 | `VR_Gehaeuse` (Weiß, Rauheit 0,32, leicht glänzend), `VR_Polster` (fast Schwarz, 0,95), `VR_Kunststoff` (Dunkelgrau, 0,55), `VR_Linse` (dunkles Glas, 0,06) |
| `VR_Brille_Band` | 5 432 | `VR_Band` (Dunkelgrau, Rauheit 0,85) |

Insgesamt hat das Modell 6 560 Dreiecke. Es gibt keine Texturen, nur Materialfaktoren (Grundfarbe, Rauheit, Metall = 0).

## Komprimierung

Die Datei ist mit `gltf-transform meshopt` komprimiert und nutzt `EXT_meshopt_compression` und `KHR_mesh_quantization`. Der GLTFLoader braucht deshalb den **MeshoptDecoder** (`loader.setMeshoptDecoder(MeshoptDecoder)`); das macht `js/scanbrille.js` bereits. Durch die Quantisierung tragen die Mesh-Knoten eine eigene Skalierung und Verschiebung. Man sollte also immer die ganze `gltf.scene` einhängen.

## Bekannte Schwächen

- Das Original ist ein Low-Poly-Modell. Das Gehäuse bleibt facettiert (mit Glättung nach Winkel) und ist nicht fotorealistisch rund.
- Unter der Nasenaussparung gibt es einen kleinen Rest-Schlitz (offene Kante). Er ist nur von unten und schräg hinten minimal zu sehen. Die Polster-Vorderkante liegt bündig in der Gehäusewand und ist dort technisch offen, aber verdeckt. `VR_Polster` und `VR_Kunststoff` sind deshalb doppelseitig.
- Das Band schneidet am Ende leicht in die Gelenkarme und das Oberband am Hinterkopf in den Ring. Das sind sich überlappende, geschlossene Teile ohne Löcher.

Vorschau: `vorschau_vorn.png` und `vorschau_seite.png`. Die Bilder sind schnelle EEVEE-Renderings aus Blender.
