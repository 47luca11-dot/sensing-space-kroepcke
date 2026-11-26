// Gemeinsame GLSL-Bausteine der Bildschirm-Durchgänge (atmo.js, nahbereich.js, post.js, grain.js).
// Nur Quelltext – jedes Modul setzt die Stücke per Template-String in seine Shader ein.

// Vollbild-Quad (PlaneGeometry 2×2), ohne Kamera-Matrizen
export const QUAD_VERT = 'varying vec2 vUv; void main(){ vUv = uv; gl_Position = vec4(position.xy, 0.0, 1.0); }';

// Hash 2D -> [0,1) (Dave Hoskins, „hash12“) und weiches Wertrauschen darauf
export const HASH_GLSL = /* glsl */`
float h2(vec2 p){ vec3 q = fract(vec3(p.xyx) * 0.1031); q += dot(q, q.yzx + 33.33); return fract((q.x + q.y) * q.z); }`;
export const VNOISE_GLSL = /* glsl */`${HASH_GLSL}
float vn(vec2 p){ vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f);
  return mix(mix(h2(i), h2(i + vec2(1, 0)), f.x), mix(h2(i + vec2(0, 1)), h2(i + vec2(1, 1)), f.x), f.y); }`;
