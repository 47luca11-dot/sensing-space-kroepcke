#! python3
# Kiosk-Entwurf (Layer Kiosk*) aus dem Opernplatz-Modell je Unterlayer als GLB exportieren + Layer-/Materialliste
import Rhino, System, os, json, time, traceback
OUT = r"C:\Users\luca\Documents\Sensing Space\Claude Code\unreal\KroepckeUE\Scripts\korrekturen\kiosk_entwurf\export"
os.makedirs(OUT, exist_ok=True)
LOG = open(os.path.join(OUT, 'log.txt'), 'w', encoding='utf-8')
def log(*a):
    LOG.write(' '.join(str(x) for x in a) + '\n'); LOG.flush()
try:
    doc = Rhino.RhinoDoc.ActiveDoc
    mp = Rhino.Geometry.MeshingParameters.QualityRenderMesh
    mp.MinimumEdgeLength = 0.001; mp.MaximumEdgeLength = 0; mp.GridAngle = 0.25; mp.Tolerance = 0.003
    MT = Rhino.Geometry.MeshType.Render
    OKT = (Rhino.DocObjects.ObjectType.Brep, Rhino.DocObjects.ObjectType.Extrusion, Rhino.DocObjects.ObjectType.Mesh, Rhino.DocObjects.ObjectType.SubD, Rhino.DocObjects.ObjectType.InstanceReference, Rhino.DocObjects.ObjectType.Surface)
    groups = {}; info = {}
    for o in doc.Objects:
        if o.ObjectType not in OKT: continue
        L = doc.Layers[o.Attributes.LayerIndex]
        if not L.FullPath.startswith('Kiosk'): continue
        if not L.IsVisible or not o.Visible: continue
        if o.ObjectType in (Rhino.DocObjects.ObjectType.Brep, Rhino.DocObjects.ObjectType.Extrusion, Rhino.DocObjects.ObjectType.SubD, Rhino.DocObjects.ObjectType.Surface):
            try: o.CreateMeshes(MT, mp, True)
            except Exception as e: log('mesh fail', e)
        key = L.FullPath
        groups.setdefault(key, []).append(o.Id)
        m = o.GetMaterial(True)
        mi = info.setdefault(key, {'n': 0, 'mats': {}, 'layer_color': str(L.Color), 'typen': {}})
        mi['n'] += 1
        nm = (m.Name if m else '') or ''
        mi['mats'][nm] = [m.DiffuseColor.R, m.DiffuseColor.G, m.DiffuseColor.B, round(m.Transparency, 2)] if m else None
        t = str(o.ObjectType); mi['typen'][t] = mi['typen'].get(t, 0) + 1
    json.dump(info, open(os.path.join(OUT, 'layers.json'), 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
    for i, (g, ids) in enumerate(sorted(groups.items())):
        doc.Objects.UnselectAll()
        for x in ids: doc.Objects.Select(x, True, True, True)
        fn = os.path.join(OUT, 'L%03d.glb' % i)
        ok = Rhino.RhinoApp.RunScript('_-Export "%s" _Enter _Enter _Enter' % fn, False)
        info[g]['datei'] = 'L%03d.glb' % i
        log('export', i, g, len(ids), ok)
    json.dump(info, open(os.path.join(OUT, 'layers.json'), 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
    log('DONE')
except Exception:
    log(traceback.format_exc())
finally:
    LOG.close()
    try: Rhino.RhinoDoc.ActiveDoc.Modified = False
    except Exception: pass
    Rhino.RhinoApp.RunScript('_-Exit', False)
