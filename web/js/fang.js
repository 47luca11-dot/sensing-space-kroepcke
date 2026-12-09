// Fang (2026-12-03): Bild dazu, dass eine Drohne den Spieler festhält (Logik in alarm.js: faenger / fangT).
// Roter Käfig um die Figur: Bodenring, der sich in 3 s zuzieht, Lichtsäule mit laufenden Bändern, Strahl vom Auge der Drohne.
// Alles additiv und ohne Tiefe zu schreiben (draußen in der Punktwolken-Ansicht wird es nach den Punkten gezeichnet).
import * as THREE from 'three';

const ROT = new THREE.Color(1.0, 0.1, 0.05);
const additiv = (o) => Object.assign(o, { transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, fog: false, side: THREE.DoubleSide });

export class Fang {
  constructor(scene) {
    this.scene = scene; this.T = 0; this.an = 0;
    const g = new THREE.Group(); g.name = 'Fang'; g.visible = false;
    // Bodenringe
    this.ring = new THREE.Mesh(new THREE.RingGeometry(0.94, 1, 72), additiv(new THREE.MeshBasicMaterial({ color: ROT })));
    this.rand = new THREE.Mesh(new THREE.RingGeometry(0.985, 1, 72), additiv(new THREE.MeshBasicMaterial({ color: ROT, opacity: 0.6 })));
    this.ring.rotation.x = this.rand.rotation.x = -Math.PI / 2; this.ring.position.y = this.rand.position.y = 0.05;
    // Lichtsäule mit nach unten laufenden Bändern
    this.saeule = new THREE.Mesh(new THREE.CylinderGeometry(1, 1, 1, 48, 1, true), additiv(new THREE.ShaderMaterial({
      uniforms: { uT: { value: 0 }, uK: { value: 0 }, uCol: { value: ROT.clone() } },
      vertexShader: 'varying vec2 vUv; void main(){ vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }',
      fragmentShader: /* glsl */`
        uniform float uT, uK; uniform vec3 uCol; varying vec2 vUv;
        void main() {
          float band = smoothstep(0.55, 1.0, sin((vUv.y * 9.0 + uT * 2.6) * 6.2832) * 0.5 + 0.5);
          float streben = smoothstep(0.92, 1.0, abs(sin(vUv.x * 6.2832 * 8.0)));
          float a = (0.012 + 0.07 * band + 0.13 * streben) * (1.0 - vUv.y * 0.8) * uK;
          gl_FragColor = vec4(uCol, a);
        }`,
    })));
    this.saeule.geometry.translate(0, 0.5, 0);
    // Strahl von der Drohne
    this.strahl = new THREE.Mesh(new THREE.CylinderGeometry(0.03, 0.09, 1, 8, 1, true), additiv(new THREE.MeshBasicMaterial({ color: ROT, opacity: 0.8 })));
    this.strahl.geometry.translate(0, 0.5, 0); this.strahl.geometry.rotateX(Math.PI / 2);     // Länge entlang +Z -> lookAt
    this.strahl.frustumCulled = false; this.strahl.visible = false;
    g.add(this.ring, this.rand, this.saeule);
    scene.add(g, this.strahl);
    this.g = g;
  }

  // k = 0..1 Fortschritt bis zur Räumung, drohne = die festhaltende Drohne (oder null = aus)
  update(dt, player, drohne, k) {
    this.T += dt;
    this.an += ((drohne ? 1 : 0) - this.an) * Math.min(1, dt * (drohne ? 12 : 5));
    const sichtbar = this.an > 0.02;
    this.g.visible = sichtbar; this.strahl.visible = sichtbar && !!drohne;
    if (!sichtbar) return;
    this.g.position.set(player.pos.x, player.pos.y, player.pos.z);
    const r = 2.1 - 1.35 * k, puls = 0.75 + 0.25 * Math.sin(this.T * (8 + 14 * k));
    this.ring.scale.setScalar(r); this.rand.scale.setScalar(2.2);
    this.ring.material.opacity = this.an * puls; this.rand.material.opacity = this.an * 0.5;
    this.saeule.scale.set(r, 2.6, r);
    this.saeule.material.uniforms.uT.value = this.T; this.saeule.material.uniforms.uK.value = this.an * (0.6 + 0.4 * k);
    if (drohne && drohne.eyeW) {
      const a = drohne.eyeW, bx = player.pos.x, by = player.pos.y + 1.2, bz = player.pos.z;
      this.strahl.position.copy(a); this.strahl.lookAt(bx, by, bz);
      this.strahl.scale.set(1 + 0.4 * puls, 1 + 0.4 * puls, Math.hypot(bx - a.x, by - a.y, bz - a.z));
      this.strahl.material.opacity = this.an * (0.3 + 0.25 * puls);
    }
  }
}
