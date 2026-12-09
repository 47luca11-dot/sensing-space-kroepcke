// Biomechanische Spähdrohnen (2026-11-26): fliegende Gegner mit Scan-Lichtkegel, Sichtprüfung, Summen und Alarm.
// Modell: assets/drohne/drohne.glb (+ drohne_fern.glb als LOD), gebaut von pipeline/drohne/bau_drohne.py aus dem Meshy-FBX
// (sources/drohne/), Nase = -Z. Chrom-Material + bernsteinfarbenes Scannerauge entstehen hier.
//
// Ablauf je Drohne:  patrouille -> erfassen (Spieler im Kegel + freie Sicht, Scanner folgt ihm, Auge wird rot)
//                    -> alarm (Piepton, Ereignis 'drohnen-alarm' auf window mit Spielerposition = "funkt an die großen Roboter")
//                    -> suchen (letzte bekannte Position absuchen) -> zurück auf die Route.
// Einhängen in main.js:  new Drohnen({...}).load(), .update(dt, player, camera) in tick().  ?keinedrohnen schaltet sie ab.
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/addons/libs/meshopt_decoder.module.js';

export const DR = {
  scale: 1.15,          // Modell ist 1,9 m lang -> ~2,2 m
  hoehe: 4.2,           // Flughöhe über dem Boden (m)
  tempo: 2.3,           // Patrouillen-Tempo (m/s)
  halt: 2.6,            // Verweilen an jedem Wegpunkt (s), dabei Scanner-Schwenk
  kegel: 17,            // halber Öffnungswinkel des Lichtkegels (Grad)
  reichweite: 17,       // max. Länge des Kegels (m)
  neigung: 52,          // Scanner-Neigung unter die Horizontale beim Patrouillieren (Grad)
  schwenk: 34,          // Scanner-Schwenk links/rechts (Grad)
  erfassen: 0.75,       // so lange muss der Spieler im Kegel bleiben bis zum Alarm (s)
  verlieren: 0.6,       // so lange darf er beim Erfassen verschwinden, bevor abgebrochen wird (s)
  suchen: 4.5,          // Suchdauer an der letzten Position (s)
  funk: 3,              // Alarm erneut funken, solange er sichtbar bleibt (s)
  gestoert: 5.5,        // so lange ist eine Drohne nach einem Stampfer blind (s)
  aus: 12,              // so lange liegt eine abgestürzte Drohne am Boden, bevor sie neu startet (s)
  trefferR: 0.95,       // Radius, in dem der Grappler-Haken eine Drohne trifft (m)
  lod: 28,              // ab dieser Entfernung grobes Modell (m)
  sicht: 150,           // darüber gar nicht zeichnen (m)
  chromEnv: 0.7,        // Stärke der Spiegelung (Chrom)
  kegelHell: 2.6,       // Helligkeit Lichtkegel (additiv; bei Tag muss er sichtbar bleiben)
  fleckHell: 2.0,       // Helligkeit Lichtfleck am Boden
};

// Routen im Spiel-Frame (m, Ursprung Kröpcke-Uhr, +X Ost, -Z Nord): wenige Drohnen an Kreuzungen, Durchgängen und offenen Flächen.
// schleife: true = Rundkurs, sonst hin und zurück. Wegpunkte [x, z].
// Geprüft im Spiel (2026-11-26): alle Strecken unter freiem Himmel, 4,2 m über dem Boden ohne Hindernis darüber und
// ohne Baumkronen (nah.treeT; nur Bäume < 3,7 m werden überflogen). Bäume sind keine Kollision -> neue Routen dagegen prüfen.
export const ROUTEN = [
  { name: 'Kröpcke',          schleife: true,  wp: [[-30, -20], [2, -22], [15, -6], [-25, -4]] },
  { name: 'Georgstraße',      schleife: false, wp: [[-42, -18], [-62, -22], [-80, -24]] },
  { name: 'Bahnhofstraße',    schleife: false, wp: [[12, -50], [30, -85], [50, -112]] },
  { name: 'Opernplatz',       schleife: true,  wp: [[46, 66], [78, 68], [80, 82], [46, 84]] },
  { name: 'Durchgang Süd',    schleife: false, wp: [[-50, 60], [-58, 95], [-67, 126]] },
  // 2026-12-03: neun weitere Runden. Wegpunkte im Spiel gesucht: freier Himmel darüber, Strecke in 2,2 / 4,2 / 5,5 m Höhe ohne Hindernis.
  { name: 'Kröpcke Südwest',  schleife: false, wp: [[-38.5, 49.9], [-59.4, 83.7], [-75, 124.8]] },
  { name: 'Kröpcke Südost',   schleife: false, wp: [[23.8, 65.3], [35.2, 87.6], [68.1, 78.1]] },
  { name: 'Georgstraße West', schleife: false, wp: [[-91.6, -36.7], [-111.8, -50.8], [-145.7, -44.3]] },
  { name: 'Opernplatz Nord',  schleife: false, wp: [[94.1, 61], [63.3, 52.1], [45.7, 75.1]] },
  { name: 'Markthalle',       schleife: false, wp: [[-282.1, 394.7], [-245.2, 373], [-221.1, 348.1]] },
  { name: 'Weg zum Kiosk',    schleife: false, wp: [[-328.1, 430.7], [-358.2, 397.7], [-388.9, 385.2]] },
  { name: 'Holzmarkt Ost',    schleife: false, wp: [[-368.8, 352], [-351.7, 376.4]] },
  { name: 'Holzmarkt Süd',    schleife: false, wp: [[-406.7, 381.7], [-443.1, 365.9], [-445.7, 391.5]] },
  { name: 'Holzmarkt Nord',   schleife: false, wp: [[-426.3, 341.9], [-423.2, 309.1], [-428, 278.5]] },
];

// Folgen der Alarmstufe (js/alarm.js setzt drohnen.stufe 0..3): Tempo, Sichtweite, Erfassungszeit, Suchdauer
export const STUFE = [
  { tempo: 1.0, weit: 1.0,  erfassen: 1.0,  suchen: 1.0 },   // ruhig
  { tempo: 1.3, weit: 1.15, erfassen: 0.8,  suchen: 1.6 },   // aufmerksam
  { tempo: 1.7, weit: 1.35, erfassen: 0.6,  suchen: 2.6 },   // gesucht
  { tempo: 2.1, weit: 1.6,  erfassen: 0.45, suchen: 4.0 },   // Räumung
];
const HORCH_R = 95;     // so weit hören Drohnen Lärm (m)

const AMBER = new THREE.Color(1.0, 0.52, 0.08), ROT = new THREE.Color(1.0, 0.08, 0.04);
const _v = new THREE.Vector3(), _w = new THREE.Vector3(), _q = new THREE.Quaternion(), _up = new THREE.Vector3(0, 1, 0);
const _down = new THREE.Vector3(0, -1, 0), _m = new THREE.Matrix4(), _c = new THREE.Color();

// Additiv ohne Alpha zu verändern (Atmo-Hauptbild nutzt Alpha)
function additiv(mat) {
  Object.assign(mat, { transparent: true, depthWrite: false, blending: THREE.CustomBlending,
    blendSrc: THREE.SrcAlphaFactor, blendDst: THREE.OneFactor, blendSrcAlpha: THREE.ZeroFactor, blendDstAlpha: THREE.OneFactor });
  return mat;
}

// Chrom braucht etwas zum Spiegeln: kleine Studio-/Himmels-Umgebung (heller Himmel, Horizontband, dunkler Boden, Lichtfelder)
function chromUmgebung(renderer) {
  const s = new THREE.Scene();
  const g = new THREE.SphereGeometry(50, 48, 24), col = [], p = g.attributes.position;
  for (let i = 0; i < p.count; i++) {
    const y = p.getY(i) / 50;
    // Chrom lebt vom Kontrast: heller Horizont, mittlerer Himmel, dunkle Fassaden-/Bodenzone
    const c = y > 0 ? new THREE.Color().lerpColors(new THREE.Color(0.85, 0.84, 0.82), new THREE.Color(0.30, 0.40, 0.58), Math.pow(y, 0.5))
                    : new THREE.Color().lerpColors(new THREE.Color(0.20, 0.19, 0.18), new THREE.Color(0.025, 0.025, 0.03), Math.pow(-y, 0.4));
    if (y > 0 && y < 0.18) c.multiplyScalar(0.35 + 3.6 * y);   // dunkles Band knapp über dem Horizont (Häuserkante)
    if (Math.abs(y) < 0.03) c.multiplyScalar(1.6);
    col.push(c.r, c.g, c.b);
  }
  g.setAttribute('color', new THREE.Float32BufferAttribute(col, 3));
  s.add(new THREE.Mesh(g, new THREE.MeshBasicMaterial({ vertexColors: true, side: THREE.BackSide })));
  const hell = new THREE.MeshBasicMaterial({ color: new THREE.Color(3, 3, 3) });
  for (const [x, y, z, w, h] of [[-30, 30, 10, 14, 6], [25, 18, -28, 10, 22], [0, 40, 0, 30, 30], [35, 6, 20, 3, 18]]) {
    const q = new THREE.Mesh(new THREE.PlaneGeometry(w, h), hell); q.position.set(x, y, z); q.lookAt(0, 0, 0); s.add(q);
  }
  const pm = new THREE.PMREMGenerator(renderer), env = pm.fromScene(s, 0.02).texture; pm.dispose();
  return env;
}

// Lichtkegel: offener Kegel, Spitze im Ursprung, Achse -Y, Länge 1 (wird skaliert). Rand weich, zur Spitze heller, Scanlinien laufen.
function kegelMaterial() {
  return additiv(new THREE.ShaderMaterial({
    side: THREE.DoubleSide, fog: false,
    uniforms: { uCol: { value: AMBER.clone() }, uK: { value: 1 }, uT: { value: 0 }, uLen: { value: 10 } },
    vertexShader: /* glsl */`
      varying float vH, vD; varying vec3 vN, vV;
      void main() {
        vH = -position.y;                                   // 0 an der Spitze, 1 am Ende
        vec4 mv = modelViewMatrix * vec4(position, 1.0);
        vN = normalize(normalMatrix * normal); vV = normalize(-mv.xyz); vD = length(mv.xyz);
        gl_Position = projectionMatrix * mv;
      }`,
    fragmentShader: /* glsl */`
      uniform vec3 uCol; uniform float uK, uT, uLen; varying float vH, vD; varying vec3 vN, vV;
      void main() {
        float rim = abs(dot(normalize(vN), normalize(vV)));          // Mitte des Kegels (Blick quer) dichter als die Ränder
        float a = pow(rim, 2.0) * (1.0 - smoothstep(0.55, 1.0, vH)) * (0.35 + 0.65 * (1.0 - vH));
        float lines = 0.75 + 0.25 * sin(vH * uLen * 6.0 - uT * 9.0);
        a *= lines * smoothstep(0.0, 0.04, vH);
        a *= smoothstep(1.2, 6.0, vD);                                 // steht die Kamera im Kegel: kein Farbschleier vor der Linse
        gl_FragColor = vec4(uCol * uK, a * 0.5);
      }`,
  }));
}
// Lichtfleck auf dem Boden (Ellipse, weich, mit Scan-Ring)
function fleckMaterial() {
  return additiv(new THREE.ShaderMaterial({
    fog: false, polygonOffset: true, polygonOffsetFactor: -4, polygonOffsetUnits: -4,
    uniforms: { uCol: { value: AMBER.clone() }, uK: { value: 1 }, uT: { value: 0 } },
    vertexShader: 'varying vec2 vUv; void main(){ vUv = uv * 2.0 - 1.0; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }',
    fragmentShader: /* glsl */`
      uniform vec3 uCol; uniform float uK, uT; varying vec2 vUv;
      void main() {
        float r = length(vUv);
        float a = (1.0 - smoothstep(0.55, 1.0, r)) * 0.55;
        a += exp(-pow((r - fract(uT * 0.7)) / 0.05, 2.0)) * 0.35 * (1.0 - r);   // nach außen laufender Scan-Ring
        a += exp(-pow((r - 0.93) / 0.035, 2.0)) * 0.3;                         // Randlinie
        gl_FragColor = vec4(uCol * uK, a);
      }`,
  }));
}

export class Drohnen {
  constructor({ scene, world, hud, sfx, renderer, base = 'assets/drohne/' }) {
    Object.assign(this, { scene, world, hud, sfx, renderer, base });
    this.list = []; this.alarme = []; this.T = 0; this.aktiv = true; this.stufe = 0;
    this.spot = new THREE.SpotLight(0xffa040, 0, 26, THREE.MathUtils.degToRad(DR.kegel + 3), 0.45, 1.2);   // eins für alle: folgt der nächsten Drohne
    this.spot.castShadow = false; this.scene.add(this.spot, this.spot.target);
    this.funkRinge = [];
  }

  async load() {
    const l = new GLTFLoader(); l.setMeshoptDecoder(MeshoptDecoder);
    const [nah, fern] = await Promise.all([l.loadAsync(this.base + 'drohne.glb'), l.loadAsync(this.base + 'drohne_fern.glb').catch(() => null)]);
    const env = chromUmgebung(this.renderer);
    this.chrom = new THREE.MeshStandardMaterial({ color: 0xd4d8de, metalness: 1, roughness: 0.16, envMap: env, envMapIntensity: DR.chromEnv });
    const prep = (g) => { if (!g) return null; let m = null; g.scene.traverse((o) => { if (o.isMesh && !m) m = o; }); m.material = this.chrom; return m.geometry; };
    this.geoNah = prep(nah); this.geoFern = prep(fern) || this.geoNah;
    this.geoNah.computeBoundingBox();
    const bb = this.geoNah.boundingBox;
    // Scannerauge: unter der Nase, etwas hinter der Spitze
    this.auge = new THREE.Vector3(0, bb.min.y * 0.55, bb.min.z * 0.62).multiplyScalar(DR.scale);
    for (let i = 0; i < ROUTEN.length; i++) this.list.push(this._neu(ROUTEN[i], i));
    return this;
  }

  _neu(route, i) {
    const g = new THREE.Group(); g.name = 'Drohne_' + route.name;
    const lod = new THREE.LOD();
    const mn = new THREE.Mesh(this.geoNah, this.chrom), mf = new THREE.Mesh(this.geoFern, this.chrom);
    lod.addLevel(mn, 0); lod.addLevel(mf, DR.lod); lod.scale.setScalar(DR.scale);
    const body = new THREE.Group(); body.add(lod); g.add(body);
    // Auge: glühende Linse + Glanzpunkt
    const augeMat = new THREE.MeshBasicMaterial({ color: AMBER.clone().multiplyScalar(5), toneMapped: true });
    const linse = new THREE.Mesh(new THREE.SphereGeometry(0.075, 20, 12), augeMat); linse.position.copy(this.auge); body.add(linse);
    const glowMat = additiv(new THREE.SpriteMaterial({ color: AMBER.clone().multiplyScalar(2.2), map: glowTex(), fog: false }));
    const glow = new THREE.Sprite(glowMat); glow.scale.setScalar(0.42); glow.position.copy(this.auge); body.add(glow);
    // Kegel + Fleck hängen nicht am Körper (eigene Ausrichtung)
    const kegelGeo = new THREE.ConeGeometry(1, 1, 40, 1, true); kegelGeo.translate(0, -0.5, 0);
    // ConeGeometry: Spitze oben (+0.5) -> nach translate liegt die Spitze im Ursprung, Öffnung bei y = -1
    const kegel = new THREE.Mesh(kegelGeo, kegelMaterial()); kegel.frustumCulled = false; kegel.renderOrder = 5;
    const fleck = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), fleckMaterial()); fleck.renderOrder = 4; fleck.frustumCulled = false;
    this.scene.add(g, kegel, fleck);
    const wp = route.wp.map(([x, z]) => new THREE.Vector3(x, this._boden(x, z), z));
    const d = {
      i, route, g, body, lod, kegel, fleck, linse, glow, augeMat, glowMat, wp,
      ziel: 1, richtung: 1, haltT: DR.halt * 0.5 * (i % 2), pos: wp[0].clone(), vel: new THREE.Vector3(),
      yaw: Math.atan2(-(wp[1].x - wp[0].x), -(wp[1].z - wp[0].z)), bank: 0, phase: i * 1.7,
      aim: new THREE.Vector3(0, -1, 0), state: 'patrouille', k: 0, lostT: 0, funkT: 0, letzte: new THREE.Vector3(), suchT: 0,
      rot: 0, hum: null, kegelLen: 8, sieht: false,
    };
    d.basis = Math.min(...wp.map((w) => w.y));
    d.pos.y += DR.hoehe;
    return d;
  }

  // Straßenboden: von knapp über dem Gelände abwärts (nicht von oben, sonst landen Wegpunkte auf Dächern/Vordächern)
  _boden(x, z, yFrom = null) {
    const hf = this.world.heightAt(x, z) ?? 0;
    const h = this.world.groundAt(x, z, yFrom ?? hf + 8, 20);
    return h && h.y < hf + 3 ? Math.max(h.y, hf) : hf;      // nicht in U-Bahn-Abgänge absinken
  }

  get st() { return STUFE[this.stufe] || STUFE[0]; }
  get weite() { return DR.reichweite * this.st.weit; }

  // ---------------- Pro Bild ----------------
  update(dt, player, camera) {
    if (!this.aktiv || !this.list.length) return;
    this.T += dt; this.schonT = Math.max(0, (this.schonT || 0) - dt);
    this._audioInit();
    const brust = _w.set(player.pos.x, player.pos.y + 1.2, player.pos.z);
    let naechste = null, nd = Infinity;
    for (const d of this.list) {
      this._flug(dt, d, brust);
      this._scanner(dt, d, player);
      this._zeichnen(dt, d, camera);
      this._ton(d, camera);
      const e = d.pos.distanceTo(brust); if (e < nd) { nd = e; naechste = d; }
    }
    // Spotlicht (beleuchtet die Figur) an die nächste Drohne
    if (naechste && nd < 30) {
      const d = naechste, eye = d.eyeW;
      this.spot.position.copy(eye); this.spot.target.position.copy(eye).addScaledVector(d.aim, 10); this.spot.target.updateMatrixWorld();
      this.spot.color.copy(d.kegel.material.uniforms.uCol.value);
      this.spot.intensity = 40 * (d.state === 'patrouille' ? 1 : 1.6) * (d.hell ?? 1);
    } else this.spot.intensity = 0;
    // Funkringe
    for (let i = this.funkRinge.length - 1; i >= 0; i--) {
      const r = this.funkRinge[i]; r.t += dt; const f = r.t / 1.4;
      r.m.scale.setScalar(0.6 + f * (r.r || 11)); r.m.material.opacity = (1 - f) * (1 - f) * 0.55;
      if (f >= 1) { this.scene.remove(r.m); r.m.geometry.dispose(); r.m.material.dispose(); this.funkRinge.splice(i, 1); }
    }
  }

  _flug(dt, d, brust) {
    const tgt = _v;
    // Absturz (heruntergerissen/weggetreten): fällt taumelnd, schlägt auf, liegt dunkel, startet nach DR.aus Sekunden neu
    if (d.state === 'absturz') {
      d.vy = (d.vy || 0) - 13.5 * dt; d.spin = (d.spin || 0) + dt * 8;
      d.pos.x += d.vel.x * dt; d.pos.z += d.vel.z * dt; d.pos.y += d.vy * dt;
      const gy = this._boden(d.pos.x, d.pos.z, d.pos.y + 1) + 0.38;
      if (d.pos.y <= gy) {
        d.pos.y = gy; d.state = 'aus'; d.ausT = DR.aus; d.vel.set(0, 0, 0); d.last = 0;
        if (this.sfx) this.sfx.thud(0.7);
        this.hud.toast('DROHNE AUSGESCHALTET', 1.4);
        this._ring(d.pos, new THREE.Color(1.4, 0.9, 0.4), 3.5);
      }
      d.g.position.copy(d.pos); d.body.rotation.set(d.spin * 0.7, 0, d.spin); d.g.rotation.set(0, d.yaw, 0);
      return;
    }
    if (d.state === 'aus') {
      d.ausT -= dt; d.g.position.copy(d.pos); d.body.rotation.set(0.35, 0, 1.15); d.g.rotation.set(0, d.yaw, 0);
      if (d.ausT <= 0) { d.state = 'patrouille'; d.ziel = this._naechsterWp(d); d.haltT = 0; d.spin = 0; d.vy = 0; d.bank = 0; }
      return;
    }
    if (d.state === 'gestoert' || d.state === 'gefesselt') {
      this._steuern(dt, d, d.pos, 0);
      if (d.state === 'gestoert') { d.stoerT -= dt; if (d.stoerT <= 0) { d.state = 'suchen'; d.suchT = 0; d.letzte.copy(d.stoerP || d.pos); } }
    } else if (d.state === 'patrouille') {
      const z = d.wp[d.ziel];
      tgt.set(z.x, z.y + DR.hoehe, z.z);
      const dist = Math.hypot(tgt.x - d.pos.x, tgt.z - d.pos.z);
      if (dist < 0.6) {
        d.haltT += dt;
        if (d.haltT > DR.halt) {
          d.haltT = 0;
          if (d.route.schleife) d.ziel = (d.ziel + 1) % d.wp.length;
          else { if (d.ziel + d.richtung < 0 || d.ziel + d.richtung >= d.wp.length) d.richtung *= -1; d.ziel += d.richtung; }
        }
        this._steuern(dt, d, tgt, 0.0);
      } else this._steuern(dt, d, tgt, DR.tempo * this.st.tempo);
    } else if (d.state === 'erfassen' || d.state === 'alarm') {
      // stehen bleiben, zum Spieler drehen; im Alarm langsam auf ~9 m herankommen (bleibt in der Höhe)
      const hd = Math.hypot(brust.x - d.pos.x, brust.z - d.pos.z);
      if (d.state === 'alarm' && hd > 9 && d.sieht) tgt.set(brust.x, d.pos.y, brust.z); else tgt.copy(d.pos);
      this._steuern(dt, d, tgt, d.state === 'alarm' ? 1.4 * this.st.tempo : 0, brust);
    } else if (d.state === 'suchen') {
      tgt.set(d.letzte.x, d.pos.y, d.letzte.z);
      const hd = Math.hypot(tgt.x - d.pos.x, tgt.z - d.pos.z);
      // Anflug: nach Lärm (d.horch) zügig, sonst gemächlich; die Suchzeit läuft erst am Ort (Anflug höchstens 45 s)
      this._steuern(dt, d, hd > 6 ? tgt : d.pos, hd > 6 ? (d.horch ? DR.tempo * 1.5 : 1.8) * this.st.tempo : 0);
      if (hd <= 6) d.suchT += dt; else d.anflugT = (d.anflugT || 0) + dt;
      if (d.suchT > DR.suchen * this.st.suchen || d.anflugT > 45) { d.state = 'patrouille'; d.suchT = 0; d.anflugT = 0; d.horch = false; d.ziel = this._naechsterWp(d); }
    }
    // Höhe über dem Boden halten (weich), Schweben
    // nie unter Straßenniveau der Route sinken (U-Bahn-Abgänge, Gruben), über Erhöhungen steigen
    // Last am Haken (Spieler hängt dran) drückt sie bis ~1,7 m tiefer, gestört sackt sie etwas ab
    d.last = (d.last || 0) + ((d.lastZiel || 0) - (d.last || 0)) * Math.min(1, dt * 2.2); d.lastZiel = 0;
    const gy = Math.max(this._boden(d.pos.x, d.pos.z, d.pos.y + 1), d.basis) + DR.hoehe - d.last * 1.7 - (d.state === 'gestoert' ? 0.8 : 0);
    d.pos.y += (gy - d.pos.y) * Math.min(1, dt * 1.5);
    const bob = Math.sin(this.T * 1.6 + d.phase) * 0.12 + Math.sin(this.T * 0.7 + d.phase * 2) * 0.06;
    d.g.position.set(d.pos.x, d.pos.y + bob, d.pos.z);
    // Neigung: vorwärts beim Beschleunigen, Querneigung in Kurven
    const fwd = -(Math.sin(d.yaw) * d.vel.x + Math.cos(d.yaw) * d.vel.z);
    const zit = d.state === 'gestoert' ? 0.16 : d.state === 'gefesselt' ? 0.07 + 0.1 * d.last : 0;      // Zittern/Taumeln
    d.body.rotation.set(-fwd * 0.05 + Math.sin(this.T * 1.1 + d.phase) * 0.02 + Math.sin(this.T * 19 + d.phase) * zit, 0, d.bank + Math.sin(this.T * 0.9 + d.phase) * 0.03 + Math.sin(this.T * 23 + d.phase * 3) * zit);
    d.g.rotation.set(0, d.yaw, 0);
  }

  _steuern(dt, d, tgt, tempo, blick = null) {
    const dx = tgt.x - d.pos.x, dz = tgt.z - d.pos.z, L = Math.hypot(dx, dz);
    const want = _q; // nur als Zwischenspeicher
    const vx = L > 0.05 ? dx / L * Math.min(tempo, L * 1.2) : 0, vz = L > 0.05 ? dz / L * Math.min(tempo, L * 1.2) : 0;
    const a = Math.min(1, dt * 1.6);
    d.vel.x += (vx - d.vel.x) * a; d.vel.z += (vz - d.vel.z) * a;
    d.pos.x += d.vel.x * dt; d.pos.z += d.vel.z * dt;
    // Blickrichtung: zum Ziel (Spieler) oder in Flugrichtung
    let yw = d.yaw;
    if (blick) yw = Math.atan2(-(blick.x - d.pos.x), -(blick.z - d.pos.z));
    else if (Math.hypot(d.vel.x, d.vel.z) > 0.3) yw = Math.atan2(-d.vel.x, -d.vel.z);
    let dy = yw - d.yaw; dy = Math.atan2(Math.sin(dy), Math.cos(dy));
    const rate = THREE.MathUtils.clamp(dy * 2.2, -1.4, 1.4);
    d.yaw += rate * dt;
    d.bank += (-rate * 0.28 - d.bank) * Math.min(1, dt * 3);
    void want;
  }

  _naechsterWp(d) { let b = 0, bd = Infinity; d.wp.forEach((w, i) => { const e = Math.hypot(w.x - d.pos.x, w.z - d.pos.z); if (e < bd) { bd = e; b = i; } }); return b; }

  // Sichtprüfung: liegt p im Kegel (Winkel + Reichweite) und ist die Linie Auge -> p frei?
  _imKegel(d, p) {
    _v.copy(p).sub(d.eyeW); const L = _v.length();
    if (L > this.weite * 1.05 || L < 0.3) return false;
    _v.divideScalar(L);
    if (_v.dot(d.aim) < Math.cos(THREE.MathUtils.degToRad(DR.kegel))) return false;
    const hit = this.world.raycast(d.eyeW, _v, L);
    return hit >= L - 0.35;
  }

  _scanner(dt, d, player) {
    d.g.updateMatrixWorld();
    d.eyeW = (d.eyeW || new THREE.Vector3()).copy(this.auge); d.body.localToWorld(d.eyeW);
    // Spieler sichtbar? (Kopf, Brust, Hüfte)
    const pp = player.pos, hoch = player.hocke ? 0.6 : 1;
    let sieht = false;
    for (const h of [1.55 * hoch, 1.1 * hoch, 0.5]) { if (this._imKegel(d, _w.set(pp.x, pp.y + h, pp.z))) { sieht = true; break; } }
    if (player.admin || this.schonT > 0) sieht = false;      // Schonfrist nach einer Räumung
    if (d.state === 'gestoert' || d.state === 'gefesselt' || d.state === 'absturz' || d.state === 'aus') {
      // blind: Scanner hängt nach unten und zuckt, keine Erfassung
      d.sieht = false;
      _w.set(Math.sin(this.T * 7 + d.phase) * 0.5, -1, Math.cos(this.T * 5.3 + d.phase) * 0.5).normalize();
      d.aim.lerp(_w, Math.min(1, dt * 4)).normalize();
      d.rot += ((d.state === 'gefesselt' ? 0.6 : 0) - d.rot) * Math.min(1, dt * 6);
      return;
    }
    d.sieht = sieht;
    const ziel = new THREE.Vector3();
    if (d.state === 'patrouille') {
      // Schwenk: beim Halten weit, im Flug enger, leicht voraus
      const sw = THREE.MathUtils.degToRad(DR.schwenk) * (d.haltT > 0 ? 1 : 0.55) * Math.sin(this.T * 1.25 + d.phase);
      const pitch = THREE.MathUtils.degToRad(DR.neigung + 6 * Math.sin(this.T * 0.8 + d.phase));
      const yw = d.yaw + sw;
      ziel.set(-Math.sin(yw) * Math.cos(pitch), -Math.sin(pitch), -Math.cos(yw) * Math.cos(pitch));
      if (sieht) { d.state = 'erfassen'; d.k = 0; d.lostT = 0; this._lockTon(d, true); }
    } else {
      if (sieht) { d.letzte.set(pp.x, pp.y + 1.1, pp.z); d.lostT = 0; } else d.lostT += dt;
      ziel.copy(d.letzte).sub(d.eyeW).normalize();
      if (d.state === 'erfassen') {
        d.k += sieht ? dt / (DR.erfassen * this.st.erfassen) : -dt / DR.erfassen * 0.5;
        if (d.lostT > DR.verlieren || d.k < -0.2) { d.state = 'suchen'; d.suchT = 0; this._lockTon(d, false); }
        else if (d.k >= 1) { d.state = 'alarm'; d.funkT = 0; this._lockTon(d, false); this._alarm(d, player); }
      } else if (d.state === 'alarm') {
        d.funkT += dt;
        if (sieht && d.funkT > DR.funk) { d.funkT = 0; this._funk(d, player, false); }
        if (d.lostT > 1.2 && !d.haelt) { d.state = 'suchen'; d.suchT = 0; this.hud.toast('DROHNE HAT DICH VERLOREN', 1.4); }
      } else if (d.state === 'suchen') {
        if (d.horch) {
          // nach Lärm: der Kegel kreist über dem Boden rund um die Lärmquelle (vorher starr schräg nach vorn -> wer darunter stand, blieb unentdeckt)
          // Spirale: die halbe Zeit genau auf die Lärmquelle (wer dort stehen bleibt, wird gefunden), sonst bis 2,6 m darum herum
          const w = this.T * 1.5 + d.phase, r = 2.6 * Math.max(0, Math.sin(this.T * 0.8 + d.phase));
          ziel.set(d.letzte.x + Math.cos(w) * r, d.letzte.y + 0.9, d.letzte.z + Math.sin(w) * r).sub(d.eyeW).normalize();
        } else {
          const sw = THREE.MathUtils.degToRad(40) * Math.sin(this.T * 1.6 + d.phase);
          const yw = d.yaw + sw, pitch = THREE.MathUtils.degToRad(40);
          ziel.set(-Math.sin(yw) * Math.cos(pitch), -Math.sin(pitch), -Math.cos(yw) * Math.cos(pitch));
        }
        if (sieht) { d.state = 'erfassen'; d.k = 0.5; this._lockTon(d, true); }
      }
    }
    // Scanner weich nachführen (beim Erfassen schnell)
    const k = d.state === 'patrouille' || d.state === 'suchen' ? 3.0 : 7.0;
    d.aim.lerp(ziel, Math.min(1, dt * k)).normalize();
    // Farbe: Bernstein -> Rot beim Erfassen/Alarm
    const rz = d.state === 'alarm' ? 1 : d.state === 'erfassen' ? Math.max(0, d.k) : 0;
    d.rot += (rz - d.rot) * Math.min(1, dt * 6);
  }

  _alarm(d, player) {
    this.hud.toast('ERFASST · ALARM – POSITION GEFUNKT', 2.2);
    this._funk(d, player, true);
  }
  _funk(d, player, erst) {
    const det = { drohne: d.route.name, pos: [+player.pos.x.toFixed(2), +player.pos.y.toFixed(2), +player.pos.z.toFixed(2)], t: +this.T.toFixed(2), erst };
    this.alarme.push(det);
    window.dispatchEvent(new CustomEvent('drohnen-alarm', { detail: det }));   // Schnittstelle für die großen Roboter
    console.info('[Drohne] Alarm', det);
    this._piep(d);
    // sichtbarer Funkimpuls (roter Ring um die Drohne)
    const m = new THREE.Mesh(new THREE.RingGeometry(0.96, 1, 96), new THREE.MeshBasicMaterial({ color: new THREE.Color(1.6, 0.15, 0.08), transparent: true, opacity: 0.8, depthWrite: false, side: THREE.DoubleSide, fog: false }));
    m.rotation.x = -Math.PI / 2; m.position.copy(d.g.position); this.scene.add(m); this.funkRinge.push({ m, t: 0 });
  }

  _zeichnen(dt, d, camera) {
    const dCam = camera.position.distanceTo(d.g.position);
    const sichtbar = dCam < DR.sicht;
    d.g.visible = sichtbar;
    _c.copy(AMBER).lerp(ROT, d.rot);
    // Helligkeit: gestört/gefesselt flackert, abgestürzt und ausgeschaltet dunkel
    const hell = d.state === 'aus' ? 0 : d.state === 'absturz' ? (Math.sin(this.T * 40 + d.phase) > 0.5 ? 0.6 : 0) : d.state === 'gestoert' ? (Math.sin(this.T * 31 + d.phase) > 0.3 ? 0.9 : 0.08) : d.state === 'gefesselt' ? 0.55 + 0.45 * Math.sin(this.T * 14 + d.phase) : 1;
    d.hell = hell;
    d.augeMat.color.copy(_c).multiplyScalar((5 + 3 * d.rot * (0.6 + 0.4 * Math.sin(this.T * 18))) * hell);
    d.glowMat.color.copy(_c).multiplyScalar(2.2 * hell);
    // Kegellänge: bis zum ersten Hindernis entlang der Achse
    const L = Math.min(this.weite, this.world.raycast(d.eyeW, d.aim, this.weite));
    d.kegelLen += (L - d.kegelLen) * Math.min(1, dt * 10);
    const r = Math.tan(THREE.MathUtils.degToRad(DR.kegel)) * d.kegelLen;
    d.kegel.visible = sichtbar && hell > 0.05 && d.state !== 'absturz';
    d.kegel.position.copy(d.eyeW);
    d.kegel.quaternion.setFromUnitVectors(_down, d.aim);
    d.kegel.scale.set(r, d.kegelLen, r);
    // steht die Kamera im Kegel (z. B. beim Fang: die Drohne zielt auf die Figur, die Kamera steht dahinter), sieht man die
    // Kegelwand von innen über das ganze Bild -> alles rot. Dann den Kegel fast ausblenden (der Strahl in fang.js zeigt die Drohne).
    _v.copy(camera.position).sub(d.eyeW);
    const camD = _v.length(), camCos = camD > 0.01 ? _v.dot(d.aim) / camD : 1;
    const innen = camD < d.kegelLen + 4 ? THREE.MathUtils.smoothstep(camCos, Math.cos(THREE.MathUtils.degToRad(DR.kegel + 10)), Math.cos(THREE.MathUtils.degToRad(DR.kegel))) : 0;
    d.innen = (d.innen || 0) + (innen - (d.innen || 0)) * Math.min(1, dt * 8);
    const u = d.kegel.material.uniforms; u.uCol.value.copy(_c); u.uT.value = this.T; u.uLen.value = d.kegelLen; u.uK.value = DR.kegelHell * (1 + d.rot * 0.15) * hell * (1 - 0.92 * d.innen);
    // Fleck auf der Trefferfläche (Boden): Ellipse in Blickrichtung gestreckt
    const hit = L < this.weite;
    d.fleck.visible = sichtbar && hit && d.kegel.visible;
    if (hit) {
      const p = _v.copy(d.eyeW).addScaledVector(d.aim, L);
      const gn = this.world.groundAt(p.x, p.z, p.y + 0.4, 1.5);
      const n = gn && Math.abs(gn.y - p.y) < 0.6 ? _w.set(gn.nx, gn.ny, gn.nz) : _w.copy(d.aim).negate();
      d.fleck.position.copy(p).addScaledVector(n, 0.03);
      const cosI = Math.max(0.25, -d.aim.dot(n));
      // Ausrichtung: Normale = n, lange Achse = Projektion von aim auf die Fläche
      const ax = _v.copy(d.aim).addScaledVector(n, -d.aim.dot(n)); if (ax.lengthSq() < 1e-4) ax.set(1, 0, 0); ax.normalize();
      const ay = new THREE.Vector3().crossVectors(n, ax);
      _m.makeBasis(ax, ay, n); d.fleck.quaternion.setFromRotationMatrix(_m);
      d.fleck.scale.set(r / cosI, r, 1);
      const fu = d.fleck.material.uniforms; fu.uCol.value.copy(_c); fu.uT.value = this.T + d.phase; fu.uK.value = DR.fleckHell * (1 + d.rot * 0.5);
    }
  }

  // ---------------- Ton (WebAudio, räumlich) ----------------
  _audioInit() {
    const s = this.sfx; if (!s || !s.ctx || s.ctx.state !== 'running' || this._audio) return;
    this._audio = true;
    for (const d of this.list) d.hum = this._summen(s.ctx, s.out);
  }
  _summen(ctx, out) {
    const pan = ctx.createPanner();
    Object.assign(pan, { panningModel: 'HRTF', distanceModel: 'inverse', refDistance: 2.5, rolloffFactor: 1.4, maxDistance: 80 });
    const g = ctx.createGain(); g.gain.value = 0;
    const lp = ctx.createBiquadFilter(); lp.type = 'lowpass'; lp.frequency.value = 520; lp.Q.value = 2.5;
    const o1 = ctx.createOscillator(); o1.type = 'sawtooth'; o1.frequency.value = 78;
    const o2 = ctx.createOscillator(); o2.type = 'square'; o2.frequency.value = 156.7;      // Schwebung gegen o1 -> mechanisches Flattern
    const o3 = ctx.createOscillator(); o3.type = 'sine'; o3.frequency.value = 311;
    const g2 = ctx.createGain(); g2.gain.value = 0.35; const g3 = ctx.createGain(); g3.gain.value = 0.25;
    const lfo = ctx.createOscillator(); lfo.frequency.value = 7.5; const lg = ctx.createGain(); lg.gain.value = 0.25;
    const trem = ctx.createGain(); trem.gain.value = 0.75; lfo.connect(lg).connect(trem.gain);
    o1.connect(lp); o2.connect(g2).connect(lp); o3.connect(g3).connect(lp);
    lp.connect(trem).connect(g).connect(pan).connect(out);
    for (const o of [o1, o2, o3, lfo]) o.start();
    return { pan, g, o1, o2, lp, ctx };
  }
  _ton(d, camera) {
    const h = d.hum; if (!h) return;
    const ctx = h.ctx, t = ctx.currentTime, p = d.g.position;
    if (h.pan.positionX) { h.pan.positionX.setTargetAtTime(p.x, t, 0.05); h.pan.positionY.setTargetAtTime(p.y, t, 0.05); h.pan.positionZ.setTargetAtTime(p.z, t, 0.05); }
    else h.pan.setPosition(p.x, p.y, p.z);
    const dist = camera.position.distanceTo(p);
    h.g.gain.setTargetAtTime(dist < 60 ? 0.11 : 0, t, 0.2);
    const sp = Math.hypot(d.vel.x, d.vel.z);
    h.o1.frequency.setTargetAtTime(78 + sp * 4 + d.rot * 10, t, 0.3);
    h.lp.frequency.setTargetAtTime(480 + sp * 60 + d.rot * 300, t, 0.3);
    if (d === this.list[0]) {        // Hörer einmal je Bild an die Kamera
      const L = ctx.listener, f = camera.getWorldDirection(_v);
      if (L.positionX) {
        L.positionX.setTargetAtTime(camera.position.x, t, 0.03); L.positionY.setTargetAtTime(camera.position.y, t, 0.03); L.positionZ.setTargetAtTime(camera.position.z, t, 0.03);
        L.forwardX.setTargetAtTime(f.x, t, 0.03); L.forwardY.setTargetAtTime(f.y, t, 0.03); L.forwardZ.setTargetAtTime(f.z, t, 0.03);
        L.upX.value = 0; L.upY.value = 1; L.upZ.value = 0;
      } else { L.setPosition(camera.position.x, camera.position.y, camera.position.z); L.setOrientation(f.x, f.y, f.z, 0, 1, 0); }
    }
  }
  _lockTon(d, an) {
    const h = d.hum; if (!h) return;
    const ctx = h.ctx, t = ctx.currentTime;
    if (an && !d.lock) {
      const o = ctx.createOscillator(), g = ctx.createGain(); o.type = 'sine';
      o.frequency.setValueAtTime(620, t); o.frequency.exponentialRampToValueAtTime(1250, t + DR.erfassen);
      g.gain.setValueAtTime(0, t); g.gain.linearRampToValueAtTime(0.22, t + 0.05);
      o.connect(g).connect(h.pan); o.start(t); d.lock = { o, g };
    } else if (!an && d.lock) { d.lock.g.gain.setTargetAtTime(0, t, 0.03); d.lock.o.stop(t + 0.2); d.lock = null; }
  }
  _piep(d) {
    const ctx = this.sfx && this.sfx.ctx; if (!ctx || ctx.state !== 'running') return;
    const t = ctx.currentTime, ziel = d.hum ? d.hum.pan : this.sfx.out;
    [[1320, 0], [1320, 0.13], [1760, 0.26]].forEach(([f, dt]) => {
      const o = ctx.createOscillator(), g = ctx.createGain(); o.type = 'square'; o.frequency.value = f;
      g.gain.setValueAtTime(0, t + dt); g.gain.linearRampToValueAtTime(0.28, t + dt + 0.01); g.gain.setValueAtTime(0.28, t + dt + 0.08); g.gain.linearRampToValueAtTime(0, t + dt + 0.1);
      o.connect(g).connect(ziel); o.start(t + dt); o.stop(t + dt + 0.12);
    });
    // zusätzlich ungerichtet, damit der Alarm auch aus der Ferne klar ist
    const o = ctx.createOscillator(), g = ctx.createGain(); o.type = 'triangle'; o.frequency.value = 990;
    g.gain.setValueAtTime(0.06, t); g.gain.exponentialRampToValueAtTime(0.001, t + 0.45); o.connect(g).connect(this.sfx.out); o.start(t); o.stop(t + 0.5);
  }

  // ---------------- Eingriffe des Spielers ----------------
  _ring(pos, farbe, radius) {
    const m = new THREE.Mesh(new THREE.RingGeometry(0.9, 1, 72), new THREE.MeshBasicMaterial({ color: farbe, transparent: true, opacity: 0.8, depthWrite: false, side: THREE.DoubleSide, fog: false }));
    m.rotation.x = -Math.PI / 2; m.position.copy(pos); this.scene.add(m); this.funkRinge.push({ m, t: 0, r: radius });
  }
  _stopp(d) { if (d.state === 'erfassen') this._lockTon(d, false); }
  // Lärm gehört (js/alarm.js): die n nächsten freien Drohnen im Umkreis fliegen zur Quelle und suchen dort. -> Anzahl
  horch(pos, n = 1) {
    const frei = this.list.filter((d) => (d.state === 'patrouille' || d.state === 'suchen') && Math.hypot(d.pos.x - pos.x, d.pos.z - pos.z) < HORCH_R);
    frei.sort((a, b) => a.pos.distanceToSquared(pos) - b.pos.distanceToSquared(pos));
    const los = frei.slice(0, n);
    for (const d of los) { d.state = 'suchen'; d.suchT = 0; d.anflugT = 0; d.horch = true; d.letzte.copy(pos); }
    return los.length;
  }
  // alles zurück auf die Runde (nach einer Räumung)
  beruhigen(schon = 12) { this.schonT = schon; for (const d of this.list) { if (d.state === 'erfassen' || d.state === 'alarm' || d.state === 'suchen') { this._stopp(d); d.state = 'patrouille'; d.k = 0; d.suchT = 0; d.anflugT = 0; d.horch = false; d.ziel = this._naechsterWp(d); } } }
  // Stampfer: alle Drohnen im Umkreis werden für DR.gestoert Sekunden blind (Scanner flackert, sacken ab, kein Alarm)
  stoss(pos, radius) {
    let n = 0;
    for (const d of this.list) {
      if (d.state === 'absturz' || d.state === 'aus' || d.state === 'gefesselt') continue;
      if (d.pos.distanceTo(pos) > radius) continue;
      this._stopp(d); d.state = 'gestoert'; d.stoerT = DR.gestoert; d.stoerP = (d.stoerP || new THREE.Vector3()).copy(pos); d.k = 0; n++;
    }
    return n;
  }
  // Grappler: Strahl gegen die Drohnen (Kugel DR.trefferR um den Körper) -> { d, dist, point } der nächsten oder null
  strahl(o, dir, far) {
    let best = null;
    for (const d of this.list) {
      if (d.state === 'aus' || d.state === 'absturz' || !this.aktiv) continue;
      const c = d.g.position, ox = c.x - o.x, oy = c.y - o.y, oz = c.z - o.z, t = ox * dir.x + oy * dir.y + oz * dir.z;
      if (t < 0.5 || t > far) continue;
      const q2 = ox * ox + oy * oy + oz * oz - t * t, r = DR.trefferR + t * 0.012;      // in der Ferne etwas großzügiger
      if (q2 > r * r) continue;
      const dist = t - Math.sqrt(Math.max(0, r * r - q2)) * 0.5;
      if (!best || dist < best.dist) best = { d, dist, point: c };
    }
    return best;
  }
  // Haken sitzt / löst sich; lastK 0..1 je Bild setzen, solange der Spieler dran hängt
  haken(d, an) { if (!d) return; if (an) { if (d.state === 'absturz' || d.state === 'aus') return; this._stopp(d); d.state = 'gefesselt'; d.k = 0; } else if (d.state === 'gefesselt') { d.state = 'suchen'; d.suchT = 0; d.letzte.copy(d.pos); } }
  last(d, k) { if (d) d.lastZiel = Math.max(d.lastZiel || 0, k); }
  // herunterreißen / wegtreten: Stoß (m/s) mitgeben, sie fällt und liegt DR.aus Sekunden
  absturz(d, vx = 0, vy = 0, vz = 0) {
    if (!d || d.state === 'absturz' || d.state === 'aus') return;
    this._stopp(d); d.state = 'absturz'; d.vel.set(vx, 0, vz); d.vy = vy; d.spin = 0;
  }

  setAktiv(on) { this.aktiv = on; for (const d of this.list) { d.g.visible = d.kegel.visible = d.fleck.visible = on; if (d.hum) d.hum.g.gain.value = 0; } this.spot.intensity = 0; }
  info() { return this.list.map((d) => ({ route: d.route.name, state: d.state, k: +d.k.toFixed(2), pos: d.pos.toArray().map((v) => +v.toFixed(1)), sieht: d.sieht })); }
}

let _glow = null;
function glowTex() {
  if (_glow) return _glow;
  const c = document.createElement('canvas'); c.width = c.height = 64; const x = c.getContext('2d');
  const g = x.createRadialGradient(32, 32, 0, 32, 32, 32); g.addColorStop(0, 'rgba(255,255,255,1)'); g.addColorStop(0.25, 'rgba(255,255,255,0.45)'); g.addColorStop(1, 'rgba(255,255,255,0)');
  x.fillStyle = g; x.fillRect(0, 0, 64, 64);
  return (_glow = new THREE.CanvasTexture(c));
}
