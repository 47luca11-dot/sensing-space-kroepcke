# Schriften einseitig: Buchstaben-Rueckseiten entfernen, Tafeln mit Rueckwand, freistehende Schriften mit Traeger + Gestell
p = 'fassaden.py'; s = open(p, encoding='utf-8').read()
old = """    me.transform(ob.matrix_world)"""
new = """    me.transform(ob.matrix_world)
    # Rueckseiten der Buchstaben entfernen (sonst Spiegelschrift von hinten)
    bm_ = bmesh.new(); bm_.from_mesh(me); bm_.normal_update()
    hinten = [f for f in bm_.faces if f.normal.dot(n) < -0.5]
    bmesh.ops.delete(bm_, geom=hinten, context='FACES'); bm_.to_mesh(me); bm_.free()
    mat('Schild_Traeger', (0.18, 0.19, 0.20), rough=0.5, metal=0.6)"""
assert old in s; s = s.replace(old, new, 1)
old2 = """            M2.quad(P(u1, z0, d0), P(u1, z0, d1), P(u0, z0, d1), P(u0, z0, d0), tb['mat'])
            res.append(M2)"""
new2 = """            M2.quad(P(u1, z0, d0), P(u1, z0, d1), P(u0, z0, d1), P(u0, z0, d0), tb['mat'])
            M2.quad(P(u1, z0, d0), P(u0, z0, d0), P(u0, z1, d0), P(u1, z1, d0), 'Schild_Traeger')     # Rueckwand
            res.append(M2)
    freistehend = sg.get('y_dach') is not None or sg.get('abstand', 0.02) < -0.05 or sg.get('freistehend')
    if freistehend:
        # Traegerplatte hinter den Buchstaben (bzw. hinter der Tafel) + Gestell bis Dachflaeche
        xs = [v.co for v in me.vertices]
        if xs:
            o = Vector((x, -z, 0))
            us = [(v - o).dot(t) for v in xs]; zs = [v.z for v in xs]
            pad = 0.08 if not sg.get('tafel') else sg['tafel'].get('rand', 0.15) + 0.03
            u0, u1 = min(us) - pad, max(us) + pad; z0, z1 = min(zs) - pad, max(zs) + pad
            if sg.get('tafel'):
                if 'breite' in sg['tafel']: c = (u0 + u1) / 2; u0, u1 = c - sg['tafel']['breite'] / 2 - 0.03, c + sg['tafel']['breite'] / 2 + 0.03
            d_hint = sg.get('abstand', 0.02) - (sg['tafel'].get('dicke', 0.08) if sg.get('tafel') else 0.0) - 0.005
            M3 = Mesh()
            P = lambda u, zz, d: o + t * u + n * d + Vector((0, 0, zz))
            fbox(M3, Frame(o, o + t, n), u0, u1, z0, z1, d_hint - 0.04, d_hint, 'Schild_Traeger')
            # Gestell: Pfosten alle ~1,5 m nach unten bis Dachhoehe, Schraegstrebe nach hinten
            fuss = sg.get('_fuss', z0 - 0.6)
            k_ = max(2, int((u1 - u0) / 1.5) + 1)
            for i in range(k_):
                uu = u0 + 0.05 + i * (u1 - u0 - 0.1) / (k_ - 1)
                fbox(M3, Frame(o, o + t, n), uu - 0.04, uu + 0.04, fuss, z1, d_hint - 0.12, d_hint - 0.04, 'Schild_Traeger')
                for j_ in range(5):
                    a_ = j_ / 5.0; b_ = (j_ + 1) / 5.0
                    fbox(M3, Frame(o, o + t, n), uu - 0.025, uu + 0.025, fuss + a_ * (z1 - fuss) * 0.7, fuss + b_ * (z1 - fuss) * 0.7 + 0.04,
                         d_hint - 0.12 - (1 - b_) * 1.0, d_hint - 0.12 - (1 - a_) * 1.0 + 0.04, 'Schild_Traeger')
            res.append(M3)"""
assert old2 in s; s = s.replace(old2, new2, 1)
# Fusspunkt fuer Dachschriften = Wandoberkante
old3 = """        if sg.get('y_dach') is not None: yy = sgm['zt'] + sg['y_dach']"""
new3 = """        if sg.get('y_dach') is not None: yy = sgm['zt'] + sg['y_dach']; sg = dict(sg); sg['_fuss'] = sgm['zt']"""
assert old3 in s; s = s.replace(old3, new3, 1)
open(p, 'w', encoding='utf-8').write(s); print('ok')
