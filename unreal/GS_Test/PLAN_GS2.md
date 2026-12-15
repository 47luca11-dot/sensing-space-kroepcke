# GS2 – echte Gauß-Splats in UE 5.8 ohne C++ (03.12., Splat-Sitzung)
Alter Ansatz (SKG_*, Splats auf deckende Hülle geschoben, 1 feste Sortierung) = Mesh-/Alien-Look. VERWORFEN.
## Idee
- Ein generisches Static Mesh SM_GSQuads (N Slots, je 4 Ecken; UV0 = Ecke, UV1 = Slot-Index x/y, volle Präzision), Nanite aus, Bounds fest.
- Daten je Figur als Texturen (RGBA32F/16F, kein Mip/Streaming, per Load im Vertex-Shader): Position, Kovarianz (6), Farbe+Alpha, 4 Knochen-Ids + Gewichte.
- Reihenfolge je Blickrichtung vorberechnet (64+ Richtungen im Körper-Lokalraum, hinten->vorne), als Order-Textur; Vertex: splat = order[dir, slot].
- Knochenmatrizen (61 × 3 float4, Komponentenraum × inverse Bindpose) jede Frame per Python in eine MaterialParameterCollection, im Custom-Node dynamisch indiziert (MaterialCollection0.Vectors[i]).
- Kovarianz mit Skinning-Matrix drehen, EWA-Projektion wie _gs_mat.py, Gauß exp(-0.5 r²), translucent unlit × EyeAdaptationInverse, Farben wie Browser (sRGB), kein Anschieben an die Hülle, ALLE Splats inkl. Hände wie im Browser.
- Hülle unsichtbar (nur Schatten/Kollision).
## Maßstab
Scan-Render (Browser bzw. eigener Numpy-Gauß-Renderer aus der PLY) mit gleicher Kamera neben dem UE-Bild. Gesicht nah muss menschlich aussehen.
## Regeln
NACHT_0312.md: Sperre _lock.sh, kein recompile im Kröpcke-Level, Material hier in GS_Test bauen, .uasset kopieren. Andis nur ausblenden (UI mit Play/UI abstimmen).
