# Sprungfedern – Stand 09.12.2026: fertig

Aufruf (im Ordner `Scripts\ausruestung`):
`"C:\Program Files\Blender Foundation\Blender 5.3\blender.exe" -b ref\luca1_rest.blend --python federn\bau_federn.py -- federn\federn.blend --render federn\vorschau_`

- `federn.blend`: Collection `AUS_Federn` mit 16 Objekten (8 je Seite) plus Ref_Luca1. Jedes Objekt hat `knochen` und `passform` (huelle/gurt/starr).
- `federn_pruefung.txt`: Dreiecke, kleinster Körperabstand und Überschneidungen je Teil.
- `vorschau_vorn/seitlich/hinten34/nah.png` sind geprüft.
- 43 680 Dreiecke. Kein Teil steckt im Körper und keines überschneidet ein anderes. Kleinster Abstand 3,4 mm. Tiefster Punkt −21,4 mm.

Offen:
- Bewegungstest in Unreal (Gehen/Rennen) steht aus.
- Bei starker Plantarflexion kann die Fersenkappe mit Federaufnahme an Achilles bzw. Hosensaum stoßen.
