# Arm/Rumpf-Trennung für Figuren, deren Ärmel am Rumpf anliegen (bv12 Carlos: Mantelärmel liegen am Mantel).
# Die geschlossene Hülle verschmilzt Ärmel und Mantel -> Heat-Gewichte verschmieren Armgewicht über Rücken, Brust und Mantelflanken;
# beim Armschwung spannen diese Punkte eine "Schwimmhaut" zwischen Arm und Rumpf (Arme wirken angewachsen).
# Regel: Armgewicht nur im Ärmel selbst –
#   * höchstens 10-13 cm von der Armachse (Ärmel ~6-8 cm Radius),
#   * höchstens 6-8,5 cm medial der Armachse auf gleicher Höhe (Mantelflanke/Rücken liegt weiter innen),
#   * wo der Scan eine Lücke zwischen Ärmel und Flanke zeigt, nur lateral dieser Lücke,
#   * Schulterkappe (über dem Schultergelenk - 10 cm): nur nahe am Gelenk (7-11 cm) und nicht weiter als 7-11 cm nach innen.
# Entferntes Armgewicht geht anteilig an die übrigen Gewichte des Punkts (sonst Brust/Becken).
import numpy as np

ARM_TEILE = ("upper_arm", "forearm", "hand", "palm", "thumb", "f_index", "f_middle", "f_ring", "f_pinky")


def smooth(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0, 1); return t * t * (3 - 2 * t)


def ist_arm(name, seite=None):
    return name.split(".")[0] in ARM_TEILE and name.endswith((".L", ".R") if seite is None else "." + seite)


class ArmRumpf:
    """bw(name, end) -> Weltpunkt des Knochens (Blender, Z oben); cx = Körpermitte x; k = Höhe/1,8;
    SP/SO/isscan = Splat-Positionen, Deckkraft, Maske echter Scan-Splats (für die Lückensuche)."""

    def __init__(self, bw, cx, k, SP, SO, isscan):
        self.bw, self.cx, self.k, self.SP, self.SO, self.isscan = bw, cx, k, SP, SO, isscan
        self.grenze = {}

    def pfad(self, s_):
        bw = self.bw
        return [bw("upper_arm." + s_), bw("forearm." + s_), bw("hand." + s_), bw("f_middle.03." + s_, "tail")]

    def achse_lat(self, s_, sg, z):
        """Seitlicher Abstand der Armachse von der Körpermitte auf Höhe z (über/unter dem Arm: Endpunkt)."""
        pts = np.array(self.pfad(s_)); o = np.argsort(pts[:, 2])
        return sg * (np.interp(z, pts[o, 2], pts[o, 0]) - self.cx)

    def arm_grenze(self, s_, sg):
        """Je Höhe (1 cm) die Lücke zwischen Mantelflanke und Ärmel im Scan (Abstand von der Körpermitte); ohne Lücke: Achse - 11 cm."""
        if s_ in self.grenze: return self.grenze[s_]
        SP, SO, k, cx = self.SP, self.SO, self.k, self.cx
        pts = self.pfad(s_); z_hi = float(pts[0][2]) - 0.10 * k; z_lo = float(min(p_[2] for p_ in pts))
        zs = np.arange(z_lo, z_hi, 0.01); bs = []
        for zz in zs:
            axl = float(self.achse_lat(s_, sg, zz))
            q = SP[(np.abs(SP[:, 2] - zz) < 0.006) & (SO > 0.3) & self.isscan & (sg * (SP[:, 0] - cx) > 0.03)]
            xs = np.sort(sg * (q[:, 0] - cx)); g = np.diff(xs); mid = (xs[:-1] + xs[1:]) / 2
            ok = (g > 0.012) & (mid > axl - 0.26 * k) & (mid < axl - 0.04 * k)
            bs.append(float(mid[ok][np.argmax(g[ok])]) if ok.any() else np.nan)
        bs = np.array(bs); fb = self.achse_lat(s_, sg, zs) - 0.11 * k
        good = ~np.isnan(bs)
        if good.sum() >= 3:
            bi = np.interp(zs, zs[good], bs[good])
            bi = np.array([np.median(bi[max(0, i - 3):i + 4]) for i in range(len(bi))])      # glätten
        else: bi = fb
        self.grenze[s_] = (zs, bi, z_hi, good.mean() if len(good) else 0.0, good.astype(float)); return self.grenze[s_]

    def erlaubt(self, P):
        """Je Seite Faktor 0..1: wie viel Armgewicht der Punkt behalten darf."""
        k, cx = self.k, self.cx; out = {}
        for s_, sg in (("L", 1), ("R", -1)):
            pts = self.pfad(s_); best_d = np.full(len(P), 9.0)
            for a0, a1 in zip(pts[:-1], pts[1:]):
                ab = a1 - a0; t_ = np.clip(((P - a0) @ ab) / max(float(ab @ ab), 1e-9), 0, 1)
                best_d = np.minimum(best_d, np.linalg.norm(P - (a0 + t_[:, None] * ab), axis=1))
            zs, bi, z_hi, _, good = self.arm_grenze(s_, sg)
            lat = sg * (P[:, 0] - cx); med = self.achse_lat(s_, sg, P[:, 2]) - lat      # > 0: zur Körpermitte hin
            luecke = smooth(np.interp(P[:, 2], zs, bi) - 0.01, np.interp(P[:, 2], zs, bi) + 0.01, lat)
            # echte Lücke im Scan auf dieser Höhe (±2 cm): sie allein trennt (weite Ärmel); sonst liegt der Ärmel an -> Abstand zur Achse
            hat_luecke = np.interp(P[:, 2], zs, np.array([good[max(0, i - 2):i + 3].min() for i in range(len(good))]) if len(good) else zs * 0)
            nah = 1 - smooth(0.06 * k, 0.085 * k, med)
            aermel = (1 - smooth(0.11 * k, 0.14 * k, best_d)) * luecke * (hat_luecke + (1 - hat_luecke) * nah)
            kappe = (1 - smooth(0.07 * k, 0.11 * k, best_d)) * (1 - smooth(0.07 * k, 0.11 * k, med))
            unter = smooth(z_hi + 0.03, z_hi - 0.03, P[:, 2])                           # ab 10 cm unter dem Schultergelenk: Ärmel-Regel
            out[s_] = np.clip(unter * aermel + (1 - unter) * np.maximum(aermel, kappe), 0, 1)
            self.hart[s_] = (unter, aermel > 0.5)                                       # Zone mit harter Zuordnung, Ärmelpunkte
        return out

    def _abgeben(self, Wm, P, namen, idx_of, faktor):
        """Armgewicht je Seite mit faktor[s] (0..1) skalieren, Rest auf die übrigen Gewichte des Punkts (sonst Brust/Becken)."""
        weg_ges = np.zeros(len(P))
        for s_ in "LR":
            cols = [i for i, n in enumerate(namen) if ist_arm(n, s_)]
            f_ = faktor[s_][:, None]; alt = Wm[:, cols].copy(); Wm[:, cols] = alt * f_; weg_ges += (alt * (1 - f_)).sum(1)
        armc = [i for i, n in enumerate(namen) if ist_arm(n)]
        rest = Wm.copy(); rest[:, armc] = 0; rs = rest.sum(1)
        ok = rs > 0.05
        Wm[ok] += rest[ok] / rs[ok, None] * weg_ges[ok, None]
        ziel = np.where(P[:, 2] > 1.25 * self.k, idx_of["spine.003"], idx_of["spine.002"])
        Wm[~ok, ziel[~ok]] += weg_ges[~ok]
        return weg_ges

    def trennen(self, Wm, P, namen, idx_of):
        """Wm: (n, J) Gewichte (wird geändert). Unterhalb der Schulterkappe hart: Ärmelpunkte nur am Arm, alles andere ohne Armgewicht
        (gemischte Punkte zwischen Ärmel und Mantelflanke spannen sonst beim Armschwung eine Schwimmhaut). An der Schulter weich.
        Rückgabe: Anzahl Punkte, deren Armgewicht sich um > 2 % geändert hat."""
        self.hart = {}
        erl = self.erlaubt(P); W0 = Wm.copy()
        weich = Wm.copy(); self._abgeben(weich, P, namen, idx_of, erl)
        hart = Wm.copy(); self._abgeben(hart, P, namen, idx_of, {s_: self.hart[s_][1].astype(float) for s_ in "LR"})
        for s_ in "LR":
            cols = [i for i, n in enumerate(namen) if ist_arm(n, s_)]
            arm = self.hart[s_][1] & (W0[:, cols].sum(1) > 0.02)                      # Ärmelpunkt mit Armgewicht -> ganz an den Arm
            a_ = W0[np.ix_(arm, cols)]; hart[arm] = 0; hart[np.ix_(arm, cols)] = a_ / a_.sum(1, keepdims=True)
        zone = np.maximum(self.hart["L"][0], self.hart["R"][0])[:, None]
        Wm[:] = zone * hart + (1 - zone) * weich
        armc = [i for i, n in enumerate(namen) if ist_arm(n)]
        return int((np.abs(Wm[:, armc].sum(1) - W0[:, armc].sum(1)) > 0.02).sum())


def mesh_trennen(game, ist_arm_gruppe):
    """Füll-Mesh (Blender-Objekt) an der Arm/Rumpf-Grenze aufschneiden: alle Flächen, deren Ecken teils am Arm, teils am Rumpf hängen,
    entfernen und die Öffnungen JE SEITE getrennt mit einem Fächer zum Mittelpunkt schließen (nie quer über die Grenze – sonst spannt
    die Füllung beim Armschwung eine Fläche). Rückgabe: dict mit Zahlen."""
    import bmesh
    from mathutils import Vector
    armg = {g.index for g in game.vertex_groups if ist_arm_gruppe(g.name)}
    bm = bmesh.new(); bm.from_mesh(game.data); dl = bm.verts.layers.deform.active
    def aw(v): return sum(w for gi, w in v[dl].items() if gi in armg) if dl else 0.0
    W = {v: aw(v) for v in bm.verts}
    bruecke = [f for f in bm.faces if max(W[v] for v in f.verts) - min(W[v] for v in f.verts) > 0.5]
    bmesh.ops.delete(bm, geom=bruecke, context='FACES_ONLY')
    for v in [v for v in bm.verts if not v.link_faces]: bm.verts.remove(v)
    deckel = 0
    for seite_arm in (True, False):
        rand = [e for e in bm.edges if e.is_boundary and all((W[v] >= 0.5) == seite_arm for v in e.verts)]
        # zusammenhängende Randketten dieser Seite
        offen = set(rand)
        while offen:
            e0 = offen.pop(); kette = {e0}; stapel = [e0]
            while stapel:
                e = stapel.pop()
                for v in e.verts:
                    for e2 in v.link_edges:
                        if e2 in offen: offen.discard(e2); kette.add(e2); stapel.append(e2)
            vs = {v for e in kette for v in e.verts}
            if len(vs) < 3: continue
            mitte = sum((v.co for v in vs), Vector()) / len(vs)
            vm = bm.verts.new(mitte); W[vm] = 1.0 if seite_arm else 0.0
            if dl:                                                # Gewichte des Mittelpunkts = Mittel der Kette (gleiche Seite)
                acc = {}
                for v in vs:
                    for gi, w in v[dl].items(): acc[gi] = acc.get(gi, 0.0) + w / len(vs)
                for gi, w in acc.items(): vm[dl][gi] = w
            for e in kette:
                try: bm.faces.new((e.verts[0], e.verts[1], vm)); deckel += 1
                except ValueError: pass
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(game.data); game.data.update()
    W2 = {}; bm2 = bmesh.new(); bm2.from_mesh(game.data); dl2 = bm2.verts.layers.deform.active
    rest = sum(1 for f in bm2.faces if (lambda ws: max(ws) - min(ws))([sum(w for gi, w in v[dl2].items() if gi in armg) for v in f.verts]) > 0.5)
    offen_k = sum(1 for e in bm2.edges if e.is_boundary); bm2.free(); bm.free()
    gefaerbt = farben_flicken(game)                                          # Deckel-Mittelpunkte haben sonst Weiß
    return dict(bruecke_entfernt=len(bruecke), deckel_dreiecke=deckel, rest_gemischt=rest, offene_kanten=offen_k, deckel_gefaerbt=gefaerbt)


def farben_flicken(game, nur_idx=None, z_min=0.25):
    """Punktfarben neuer Füll-Mesh-Ecken (Blender setzt Weiß) aus den Nachbarn übernehmen – sonst leuchten die Deckel weiß durch die
    dunklen Splats. nur_idx: diese Ecken; sonst alle fast weißen Ecken über z_min (Schuhe unten bleiben weiß). Rückgabe: Anzahl."""
    import numpy as np
    me = game.data; ca = me.color_attributes.active_color or (me.color_attributes[0] if len(me.color_attributes) else None)
    if ca is None or ca.domain != 'POINT': return 0
    n = len(me.vertices); c = np.zeros(n * 4); ca.data.foreach_get("color", c); c = c.reshape(-1, 4)
    co = np.zeros(n * 3); me.vertices.foreach_get("co", co); z = (np.array(game.matrix_world)[:3, :3] @ co.reshape(-1, 3).T).T[:, 2] + game.matrix_world.translation.z
    ziel = np.zeros(n, bool)
    if nur_idx is not None: ziel[list(nur_idx)] = True
    else: ziel = (c[:, :3].min(1) > 0.95) & (z > z_min)
    ev = np.zeros(len(me.edges) * 2, np.int64); me.edges.foreach_get("vertices", ev); ev = ev.reshape(-1, 2)
    gut = ~ziel; anz = int(ziel.sum())
    for _ in range(50):                                            # von außen nach innen auffüllen
        if not ziel.any(): break
        s = np.zeros((n, 4)); k = np.zeros(n)
        for a_, b_ in ((0, 1), (1, 0)):
            m = gut[ev[:, a_]] & ziel[ev[:, b_]]
            np.add.at(s, ev[m, b_], c[ev[m, a_]]); np.add.at(k, ev[m, b_], 1)
        neu = ziel & (k > 0)
        c[neu] = s[neu] / k[neu, None]; gut |= neu; ziel &= ~neu
    ca.data.foreach_set("color", c.ravel()); me.update()
    return anz
