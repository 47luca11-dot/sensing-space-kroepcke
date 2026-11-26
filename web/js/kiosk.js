// Gottfrieds Feinkiosk innen: echte Gaussian Splats (Spark-SplatMesh, Layer 1, tiefengeprüft wie Carlos) + Erkennung
// "Spieler ist drinnen" (Grundriss-Polygon) für die Ego-Perspektive.
// Daten: assets/city/scans/gottfried_innen.ply (3DGS, Spielkoordinaten Y oben -> kein flipY) und gottfried_innen.json
// (Grundriss x/z, Boden, Box zum Ausblenden der feinen Kiosk-Punkte), beide aus pipeline/scans/kiosk_innen/innen_splats.py.
// Die Splats werden erst geladen, wenn der Spieler in die Nähe kommt (~120 MB); danach blendet die Box die alten
// feinen Punkte (Flag 8) in der Punktwolke aus (pc.u bzw. pc.au: uHideMin/uHideMax), damit sie die Splats nicht verdecken.
import * as THREE from 'three';
import { SplatMesh } from '@sparkjsdev/spark';

const LOAD_DIST = 90, EXIT_PAD = 0.25, TINT = 0.75;

// Modellteile, die drinnen über dem Scan liegen: Klinker = Ziegel-Untersicht der Decke, Innenwand/Raumtiefe/Möbel = grauer Block, Glas = Türblatt
const KIOSK_MODELL_INNEN = ['Gottfried_GF_Innenwand_Kiosk', 'Gottfried_GF_Nischendecke', 'Gottfried_GF_Raumtiefe_Dunkel', 'Gottfried_GF_Klinker', 'Gottfried_GF_Deckenrand', 'Gottfried_GF_Moebel_Schwarz', 'Gottfried_GF_Glas', 'Gottfried_GF_Tuerrahmen'];
const DECKE_H = 3.3, DECKE_FARBE = 0x2e2924;   // Deckenhöhe über Boden (innen_grundriss.py), dunkle Putzdecke statt Durchblick ins Obergeschoss
export class Kiosk {
  constructor({ scene, pc = null, base = 'assets/city/' }) {
    this.scene = scene; this.pc = pc; this.base = base + 'scans/';
    this.info = null; this.poly = null; this.mesh = null; this.inside = false; this._loading = false;
    this.center = new THREE.Vector2();
  }
  async load() {
    const r = await fetch(this.base + 'gottfried_innen.json', { cache: 'no-store' });
    if (!r.ok) throw new Error('gottfried_innen.json fehlt');
    this.info = await r.json();
    this.poly = this.info.polygon;
    for (const [x, z] of this.poly) this.center.x += x / this.poly.length, this.center.y += z / this.poly.length;
    this._boden();
    return this;
  }
  // Deckende Bodenplatte im Grundriss knapp unter dem Scan-Parkett: Textur = Draufsicht der Boden-Splats (Lücken aufgefüllt,
  // pipeline/scans/kiosk_innen/neu_lidar/bereinigen.py). Verdeckt den Stadtboden (Pflaster), der sonst durch die lückigen
  // Boden-Splats scheint; die echten Splats liegen 1–2 cm darüber und zeichnen das Parkett.
  _boden() {
    const b = this.info.bodenTex; if (!b || this._bodenMesh) return;
    const c = this.poly.map(([x, z]) => new THREE.Vector2(x, z));
    const tri = THREE.ShapeUtils.triangulateShape(c, []), pos = [], uv = [];
    for (const t of tri) for (const i of t) {
      pos.push(c[i].x, b.y, c[i].y);
      uv.push((c[i].x - b.x0) / (b.x1 - b.x0), 1 - (c[i].y - b.z0) / (b.z1 - b.z0));
    }
    const g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); g.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2));
    g.computeVertexNormals();
    const tex = new THREE.TextureLoader().load(this.base + b.url); tex.colorSpace = THREE.SRGBColorSpace; tex.anisotropy = 8;
    const mat = new THREE.MeshBasicMaterial({ map: tex, color: new THREE.Color(TINT, TINT, TINT).multiplyScalar(b.hell || 1), side: THREE.DoubleSide,
      polygonOffset: true, polygonOffsetFactor: -1, polygonOffsetUnits: -4 });
    const m = new THREE.Mesh(g, mat); m.name = 'Kiosk_Boden_innen'; m.renderOrder = -1;
    this.scene.add(m); this._bodenMesh = m;
  }
  _loadSplats() {
    if (this._loading || this.mesh) return; this._loading = true;
    const m = new SplatMesh({ url: this.base + (this.info.ply || 'gottfried_innen.ply') });
    m.initialized.then(() => {
      m.maxSh = 1; m.name = 'Gottfried_Innen_Splats';
      m.position.fromArray(this.info.ursprung || [0, 0, 0]);   // PLY relativ dazu (Spark: Mitten als float16)
      m.recolor = new THREE.Color(TINT, TINT, TINT);            // Scan-Fotofarben sind hell; Spiel-Nachbearbeitung (Glühen) hellt weiter auf
      m.layers.set(1);                          // Splat-Durchgang (nach Stadt + Figur, mit Tiefentest)
      this.scene.add(m); this.mesh = m;
      this.setHide(true);
    }).catch((e) => { console.warn('Kiosk-Splats konnten nicht geladen werden', e); this._loading = false; });
  }
  // feine Punkte im Kiosk aus-/einblenden (Punktwolke und Atmosphäre-Modus, je nachdem welche Uniforms es gibt)
  setHide(on) {
    const pc = this.pc; if (!pc || !this.info) return;
    const lo = on ? this.info.hideMin : [1e9, 1e9, 1e9], hi = on ? this.info.hideMax : [-1e9, -1e9, -1e9];
    for (const u of [pc.u, pc.au]) {
      if (u && u.uHideMin && u.uHideMax) { u.uHideMin.value.fromArray(lo); u.uHideMax.value.fromArray(hi); }
    }
  }
  contains(x, z, pad = 0) {
    const p = this.poly; if (!p) return false;
    let c = false;
    for (let i = 0, j = p.length - 1; i < p.length; j = i++) {
      const [xi, zi] = p[i], [xj, zj] = p[j];
      if ((zi > z) !== (zj > z) && x < (xj - xi) * (z - zi) / (zj - zi) + xi) c = !c;
    }
    if (c || pad <= 0) return c;
    // Hysterese beim Verlassen: noch "drinnen", solange der Abstand zum Rand < pad
    for (let i = 0, j = p.length - 1; i < p.length; j = i++) {
      const ax = p[j][0], az = p[j][1], bx = p[i][0], bz = p[i][1];
      const dx = bx - ax, dz = bz - az, t = Math.max(0, Math.min(1, ((x - ax) * dx + (z - az) * dz) / (dx * dx + dz * dz || 1)));
      if (Math.hypot(x - ax - t * dx, z - az - t * dz) < pad) return true;
    }
    return false;
  }
  update(player) {
    if (!this.poly || !player) return this.inside;
    const p = player.pos;
    if (!this.mesh && Math.hypot(p.x - this.center.x, p.z - this.center.y) < LOAD_DIST) this._loadSplats();
    const y = p.y - this.info.boden;
    const inside = y > -0.6 && y < 3.0 && this.contains(p.x, p.z, this.inside ? EXIT_PAD : 0);
    if (inside !== this.inside) this._modellInnen(!inside);
    this.inside = inside;
    return this.inside;
  }
  // Drinnen nur der Scan: die modellierte Innenhülle des Gebäudes (Klinker-Decke, Innenwände, dunkle Raumtiefe, Nischendecke)
  // liegt sonst über den Splats (Ziegeldecke, grauer Block). Von außen bleibt sie sichtbar (Blick durch Fenster/Tür).
  _modellInnen(sichtbar) {
    this._innen = []; this.scene.traverse((o) => { if (o.isMesh && KIOSK_MODELL_INNEN.includes(o.name)) this._innen.push(o); });   // jedes Mal neu (Stadt-Streaming)
    for (const o of this._innen) { o.userData.aus = !sichtbar; o.visible = sichtbar; }   // world.updateStreaming beachtet userData.aus
    // Ohne Klinker-Untersicht sähe man durch die lückige Scan-Decke ins Modell darüber -> schlichte dunkle Decke nur von innen
    if (!this._decke && this.poly) {
      const y = this.info.boden + DECKE_H, c = this.poly.map(([x, z]) => new THREE.Vector2(x, z));
      const tri = THREE.ShapeUtils.triangulateShape(c, []), pos = [];
      for (const t of tri) for (const i of t) pos.push(c[i].x, y, c[i].y);
      const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); g.computeVertexNormals();
      this._decke = new THREE.Mesh(g, new THREE.MeshBasicMaterial({ color: DECKE_FARBE, side: THREE.DoubleSide }));
      this._decke.name = 'Kiosk_Decke_innen'; this.scene.add(this._decke);
    }
    if (this._decke) this._decke.visible = !sichtbar;
  }
}
