// Filmkorn über dem fertigen Bild – in allen Darstellungen (Punktwolke, Atmosphäre, Mesh), als letzter Durchgang auf den Canvas.
// Multiplikativ über Mischfaktoren (src·dst + dst·src = 2·src·dst): Quelle 0,5 ± n/2 -> Ergebnis = Bild · (1 ± n),
// d. h. kein Auslesen des Canvas nötig. Korn: zwei Oktaven weiches Wertrauschen (~1,4 px), leicht farbig, 24 Bilder/s,
// am stärksten in den Mitteltönen (über die Multiplikation fällt es in Schwarz weg, in Lichtern begrenzt).
import * as THREE from 'three';
import { QUAD_VERT, VNOISE_GLSL } from './glsl.js';

const FRAG = /* glsl */`
varying vec2 vUv; uniform vec2 uRes; uniform float uSeed, uAmt, uSize;
${VNOISE_GLSL}
void main(){
  vec2 p = vUv * uRes / uSize + uSeed * vec2(17.13, 31.71);
  float g = vn(p) * 0.65 + vn(p * 2.03 + 7.7) * 0.35 - 0.5;            // weiches, grobes + feines Korn
  vec3 c = vec3(g) + (vec3(vn(p * 1.7 + 3.1), vn(p * 1.7 + 9.4), vn(p * 1.7 + 5.6)) - 0.5) * 0.25;   // leichte Farbkörnung
  gl_FragColor = vec4(0.5 + 0.5 * c * uAmt * 2.2, 1.0);
}`;

export class Grain {
  constructor(renderer) {
    this.r = renderer;
    this.mat = new THREE.ShaderMaterial({
      vertexShader: QUAD_VERT, fragmentShader: FRAG, depthTest: false, depthWrite: false, toneMapped: false, transparent: true,
      blending: THREE.CustomBlending, blendEquation: THREE.AddEquation,
      blendSrc: THREE.DstColorFactor, blendDst: THREE.SrcColorFactor,
      blendSrcAlpha: THREE.ZeroFactor, blendDstAlpha: THREE.OneFactor,
      uniforms: { uRes: { value: new THREE.Vector2(1, 1) }, uSeed: { value: 0 }, uAmt: { value: 0.07 }, uSize: { value: 1.4 } },
    });
    this.quad = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), this.mat); this.quad.frustumCulled = false;
    this.cam = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1);
    this._sz = new THREE.Vector2();
  }
  set amount(v) { this.mat.uniforms.uAmt.value = v; }
  get amount() { return this.mat.uniforms.uAmt.value; }
  draw(time) {
    if (this.amount <= 0) return;
    const r = this.r, s = r.getDrawingBufferSize(this._sz), u = this.mat.uniforms;
    u.uRes.value.set(s.x, s.y);
    u.uSize.value = Math.max(1, s.y / 760);                               // Korngröße folgt der Auflösung (wie Film)
    u.uSeed.value = Math.floor(time * 24) % 97;                           // 24 Bilder/s
    const ac = r.autoClear; r.autoClear = false;
    r.setRenderTarget(null); r.render(this.quad, this.cam);
    r.autoClear = ac;
  }
}
