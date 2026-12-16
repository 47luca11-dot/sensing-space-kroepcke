// Gemeinsame Bausteine der HALCYON-Kampagnen (2026-12-15): Farben/Schriften (CI), Formate, Rechen- und Texthelfer,
// die Wortmarke, das prozedural gezeichnete Headset (Oberfläche + Drahtmodell) und die Grundelemente der Code-Ebene.
// Wird von werbung_kampagnen.js und werbung_kampagnen_1/2.js benutzt. Alles Canvas-2D, keine Bilddateien.

export const FORMATE = {
  hero: [1024, 576],      // 14 × 7,9 m, NO-Fassade, 20 m vor der Uhr
  corner: [512, 960],     // gebogen um den Eckturm NW, ~6,4 × 12 m
  vertical: [512, 1024],  // 6,5 × 13 m
  band: [2048, 160],      // Laufband 34 × 2,65 m über den Läden
  small: [768, 448],      // 6 × 3,5 m
};

export const CI = {
  name: 'HALCYON',
  produkt: 'REALITY 2.0',
  wort1: 'REALITY', wort2: '2.0',      // große zweizeilige Produkt-Wortmarke (Launch, Übernahme); Render für Unreal: werbung_render.html?marke=…
  // Oberfläche: Perlweiß, Champagner, tiefes Ultramarin, warmes Abendlicht
  perl: '#f4f1ea', champagner: '#d9c08a', ultramarin: '#0b1640', nacht: '#05070f', abend: '#ff9a62', rosé: '#f2b8c6',
  // Code: Schwarz, Scan-Cyan wie die Punktwolke des Spiels, Warn-Rot nur für die wahre Absicht
  cyan: '#7fe7ff', cyanDim: '#2a6f80', rot: '#ff3b4a', weissCode: '#dff7ff',
  serif: '"Bodoni Moda", "Didot", "Bodoni 72", "Times New Roman", serif',
  sans: '"Inter Tight", "Avenir Next", "Helvetica Neue", Arial, sans-serif',
  mono: '"JetBrains Mono", "SF Mono", Menlo, Consolas, monospace',
};

// ---------- Rechnen ----------
export const TAU = Math.PI * 2;
export const clamp = (x, a = 0, b = 1) => (x < a ? a : x > b ? b : x);
export const lerp = (a, b, t) => a + (b - a) * t;
// weiche Stufe von a nach b
export const sm = (a, b, x) => { const t = clamp((x - a) / (b - a)); return t * t * (3 - 2 * t); };
export const eo = (x) => 1 - Math.pow(1 - clamp(x), 3);            // schnell rein, sanft aus
export const eio = (x) => { x = clamp(x); return x < 0.5 ? 4 * x * x * x : 1 - Math.pow(-2 * x + 2, 3) / 2; };
// Sichtbarkeits-Fenster: blendet bei a ein (Dauer ein) und vor b aus (Dauer aus)
export const fen = (t, a, b, ein = 0.6, aus = 0.6) => sm(a, a + ein, t) * (1 - sm(b - aus, b, t));
// Hüllkurve eines Kampagnen-Slots: 0,8 s ein, 0,8 s aus
export const huell = (f) => sm(0, 0.8, f.t) * (1 - sm(f.dur - 0.8, f.dur, f.t));
export const rnd = (i) => { const s = Math.sin(i * 127.1 + 311.7) * 43758.5453; return s - Math.floor(s); };
export const rgba = (r, g, b, a) => `rgba(${r},${g},${b},${a < 0 ? 0 : a > 1 ? 1 : +a.toFixed(3)})`;
export const cyanA = (a) => rgba(127, 231, 255, a);
export const rotA = (a) => rgba(255, 59, 74, a);
export const perlA = (a) => rgba(244, 241, 234, a);
export const goldA = (a) => rgba(217, 192, 138, a);
// Tausender-Trennung ohne toLocaleString (schneller, überall gleich)
export function zahl(n, nach = 0) {
  const neg = n < 0; n = Math.abs(n);
  const g = Math.floor(n); let s = String(g), o = '';
  while (s.length > 3) { o = ',' + s.slice(-3) + o; s = s.slice(0, -3); }
  o = s + o;
  if (nach > 0) o += '.' + String(Math.floor((n - g) * Math.pow(10, nach))).padStart(nach, '0');
  return (neg ? '−' : '') + o;
}
// Schreibmaschine: p 0..1
export const tippe = (s, p) => (p >= 1 ? s : s.slice(0, Math.ceil(s.length * clamp(p))));

// ---------- Layout ----------
// band = sehr breites Laufband, hoch = Hochformat, sonst Querformat. u = kleinste erlaubte Schriftgröße.
export function lay(f) {
  const { w, h } = f;
  const band = w / h > 4.5, hoch = h / w > 1.3, m = Math.min(w, h);
  return { w, h, band, hoch, quer: !band && !hoch, m, u: band ? h * 0.21 : hoch ? w / 19 : h / 21, r: band ? h * 0.45 : m * 0.075 };
}

// ---------- Zwischenspeicher für ruhende Ebenen ----------
const _lager = new Map();
export function lager(key, w, h, zeichne) {
  let c = _lager.get(key);
  if (!c) {
    c = document.createElement('canvas'); c.width = Math.max(1, Math.round(w)); c.height = Math.max(1, Math.round(h));
    zeichne(c.getContext('2d'), c.width, c.height);
    _lager.set(key, c);
  }
  return c;
}

// ---------- Text ----------
const _mb = new Map();
let LS = null; // kann das Canvas letterSpacing? (Chrome ja, ältere Safari nein → Zeichen einzeln setzen)
if (typeof document !== 'undefined' && document.fonts && document.fonts.addEventListener) {
  // Wenn die Webfonts fertig geladen sind, stimmen alte Messungen nicht mehr
  document.fonts.addEventListener('loadingdone', () => _mb.clear());
}
function breite100(ctx, s, fam, gew, kursiv) {
  const k = fam + gew + (kursiv ? 'i' : '') + s;
  let v = _mb.get(k);
  if (v === undefined) {
    ctx.font = `${kursiv ? 'italic ' : ''}${gew} 100px ${fam}`;
    if (LS) ctx.letterSpacing = '0px';
    v = ctx.measureText(s).width;
    if (_mb.size > 4000) _mb.clear();
    _mb.set(k, v);
  }
  return v;
}
// Breite eines Textes (o wie bei txt), ohne zu zeichnen
export function txtB(ctx, s, o) {
  if (LS === null) LS = 'letterSpacing' in ctx;
  return (breite100(ctx, s, o.fam || CI.sans, o.gew || 400, o.kursiv) / 100 + (o.lauf || 0) * Math.max(0, s.length - 1)) * o.gr;
}
// Text setzen. o = { gr Größe px, fam, gew Gewicht, lauf Laufweite in em, aus 'l'|'m'|'r', farbe, alpha, maxB größte Breite, kursiv, grund }
// Gibt die tatsächlich benutzte Größe zurück (bei maxB evtl. kleiner).
export function txt(ctx, s, x, y, o) {
  if (!s) return o.gr;
  if (LS === null) LS = 'letterSpacing' in ctx;
  const a = o.alpha === undefined ? 1 : o.alpha;
  if (a <= 0.004) return o.gr;
  const fam = o.fam || CI.sans, gew = o.gew || 400, lauf = o.lauf || 0;
  let gr = o.gr;
  let b = (breite100(ctx, s, fam, gew, o.kursiv) / 100 + lauf * Math.max(0, s.length - 1)) * gr;
  if (o.maxB && b > o.maxB) { gr *= o.maxB / b; b = o.maxB; }
  const ga = ctx.globalAlpha;
  ctx.globalAlpha = ga * clamp(a);
  ctx.font = `${o.kursiv ? 'italic ' : ''}${gew} ${gr.toFixed(1)}px ${fam}`;
  ctx.textBaseline = o.grund || 'alphabetic';
  ctx.textAlign = 'left';
  if (o.farbe) ctx.fillStyle = o.farbe;
  const aus = o.aus || 'm';
  let x0 = aus === 'm' ? x - b / 2 : aus === 'r' ? x - b : x;
  if (LS) {
    ctx.letterSpacing = (lauf * gr).toFixed(2) + 'px';
    ctx.fillText(s, x0, y);
    ctx.letterSpacing = '0px';
  } else if (lauf === 0) {
    ctx.fillText(s, x0, y);
  } else {
    for (let i = 0; i < s.length; i++) {
      const ch = s[i];
      ctx.fillText(ch, x0, y);
      x0 += breite100(ctx, ch, fam, gew, o.kursiv) / 100 * gr + lauf * gr;
      ctx.font = `${o.kursiv ? 'italic ' : ''}${gew} ${gr.toFixed(1)}px ${fam}`;
    }
  }
  ctx.globalAlpha = ga;
  return gr;
}
// Größe so wählen, dass die längste Zeile in maxB passt (für mehrzeilige Sätze mit gleicher Größe)
export function passGr(ctx, zeilen, o, maxB) {
  let gr = o.gr;
  for (const s of zeilen) { const b = txtB(ctx, s, { ...o, gr }); if (b > maxB) gr *= maxB / b; }
  return gr;
}

// ---------- Wortmarke ----------
// Zeichen: ein feiner Kreis mit schwebendem Heiligenschein-Oval (Halcyon = der Eisvogel, die "stillen Tage")
export function halo(ctx, cx, cy, r, farbe, alpha = 1) {
  if (alpha <= 0.004) return;
  const ga = ctx.globalAlpha; ctx.globalAlpha = ga * alpha;
  ctx.strokeStyle = farbe; ctx.lineWidth = Math.max(1.2, r * 0.085);
  ctx.beginPath(); ctx.arc(cx, cy + r * 0.24, r * 0.6, 0, TAU); ctx.stroke();
  ctx.beginPath(); ctx.ellipse(cx, cy - r * 0.52, r * 0.98, r * 0.27, -0.1, 0, TAU); ctx.stroke();
  ctx.globalAlpha = ga;
}
// Wortmarke "◯ HALCYON". y = Grundlinie der Schrift, gr = Schriftgröße. o = { aus, alpha, stapel (Zeichen über dem Wort) }
export function marke(ctx, x, y, gr, farbe, o = {}) {
  const alpha = o.alpha === undefined ? 1 : o.alpha;
  if (alpha <= 0.004) return 0;
  const to = { gr, fam: CI.serif, gew: 500, lauf: 0.36 };
  const bw = txtB(ctx, CI.name, to);
  const r = gr * 0.56, lücke = gr * 0.5;
  const aus = o.aus || 'm';
  if (o.stapel) {
    const xm = aus === 'm' ? x : aus === 'l' ? x + bw / 2 : x - bw / 2;
    halo(ctx, xm, y - gr * 1.75, r * 1.25, farbe, alpha);
    txt(ctx, CI.name, xm, y, { ...to, farbe, alpha, aus: 'm' });
    return bw;
  }
  const ges = r * 2 + lücke + bw;
  const x0 = aus === 'm' ? x - ges / 2 : aus === 'r' ? x - ges : x;
  halo(ctx, x0 + r, y - gr * 0.36, r, farbe, alpha);
  txt(ctx, CI.name, x0 + r * 2 + lücke, y, { ...to, farbe, alpha, aus: 'l' });
  return ges;
}

// ---------- Abblenden am Slot-Anfang/-Ende ----------
export function blende(ctx, f, farbe = '#000') {
  const a = 1 - huell(f);
  if (a > 0.004) { ctx.globalAlpha = a; ctx.fillStyle = farbe; ctx.fillRect(0, 0, f.w, f.h); ctx.globalAlpha = 1; }
}

// ---------- Headset "REALITY 2.0" ----------
// Pseudo-3D: alles liegt auf einem Zylinder um den Kopf; gier dreht ihn (rad, ±0,5), Blick leicht von oben.
const NEIG = 0.2;
const VIS_N = 30, VIS_W = 1.15, MOD_W = 0.84;
const _vo = new Float32Array((VIS_N + 1) * 2), _vu = new Float32Array((VIS_N + 1) * 2);
const _mo = new Float32Array((VIS_N + 1) * 2), _mu = new Float32Array((VIS_N + 1) * 2);
function brillenGeo(cx, cy, R, gier) {
  for (let i = 0; i <= VIS_N; i++) {
    const k = i / VIS_N * 2 - 1;
    // Visier
    let th = k * VIS_W, a = th + gier, s = Math.abs(k);
    let X = Math.sin(a), Z = Math.cos(a);
    const yo = -0.2 + 0.07 * s * s;
    const yu = 0.22 - 0.28 * Math.pow(s, 2.3) - 0.1 * Math.exp(-(th * th) / 0.02);
    _vo[i * 2] = cx + X * R; _vo[i * 2 + 1] = cy + (yo + Z * NEIG) * R;
    _vu[i * 2] = cx + X * R; _vu[i * 2 + 1] = cy + (yu + Z * NEIG) * R;
    // Stirnmodul (steht etwas vor)
    th = k * MOD_W; a = th + gier; X = Math.sin(a) * 1.035; Z = Math.cos(a) * 1.035;
    const mo = -0.41 + 0.05 * s * s, mu = -0.17 + 0.015 * s * s;
    _mo[i * 2] = cx + X * R; _mo[i * 2 + 1] = cy + (mo + Z * NEIG) * R;
    _mu[i * 2] = cx + X * R; _mu[i * 2 + 1] = cy + (mu + Z * NEIG) * R;
  }
}
function bahn(ctx, oben, unten) {
  ctx.beginPath();
  ctx.moveTo(oben[0], oben[1]);
  for (let i = 1; i <= VIS_N; i++) ctx.lineTo(oben[i * 2], oben[i * 2 + 1]);
  for (let i = VIS_N; i >= 0; i--) ctx.lineTo(unten[i * 2], unten[i * 2 + 1]);
  ctx.closePath();
}
function linie(ctx, p, von = 0, bis = VIS_N) {
  ctx.beginPath(); ctx.moveTo(p[von * 2], p[von * 2 + 1]);
  for (let i = von + 1; i <= bis; i++) ctx.lineTo(p[i * 2], p[i * 2 + 1]);
}
// Position eines Sensors k = -2..2 auf dem Stirnmodul
function sensor(cx, cy, R, gier, k) {
  const a = k * 0.3 + gier;
  return [cx + Math.sin(a) * 1.045 * R, cy + (-0.285 + Math.cos(a) * 1.045 * NEIG) * R, Math.cos(a)];
}

// Oberfläche: glänzendes Headset. o = { alpha, licht 0..1 (Kantenlicht), streif 0..1 (wandernde Spiegelung), warm 0..1 (Abendlicht im Glas) }
export function brille(ctx, cx, cy, R, gier, o = {}) {
  const alpha = o.alpha === undefined ? 1 : o.alpha;
  if (alpha <= 0.004) return;
  const licht = o.licht === undefined ? 1 : o.licht, streif = o.streif === undefined ? 0.4 : o.streif, warm = o.warm || 0;
  const ga = ctx.globalAlpha; ctx.globalAlpha = ga * alpha;
  brillenGeo(cx, cy, R, gier);
  const yB = cy - 0.15 * R, ry = NEIG * 1.12 * R;
  // Kopfband (Ring) – hinterer Teil sichtbar, vorderer verschwindet hinter Visier und Modul
  let g = ctx.createLinearGradient(cx - R, 0, cx + R, 0);
  const hl = clamp(0.5 - gier * 0.7, 0.1, 0.9);
  g.addColorStop(0, '#14161f'); g.addColorStop(hl, rgba(120, 126, 150, 0.35 + 0.65 * licht)); g.addColorStop(1, '#14161f');
  ctx.strokeStyle = g; ctx.lineWidth = R * 0.105; ctx.lineCap = 'round';
  ctx.beginPath(); ctx.ellipse(cx, yB, R * 0.985, ry, 0, 0, TAU); ctx.stroke();
  // Polster/Akku hinten
  const ph = Math.atan2(-Math.cos(gier), -Math.sin(gier));
  ctx.strokeStyle = '#0c0d13'; ctx.lineWidth = R * 0.17;
  ctx.beginPath(); ctx.ellipse(cx, yB, R * 0.985, ry, 0, ph - 0.3, ph + 0.3); ctx.stroke();
  ctx.strokeStyle = rgba(190, 196, 220, 0.5 * licht); ctx.lineWidth = Math.max(1, R * 0.012);
  ctx.beginPath(); ctx.ellipse(cx, yB - R * 0.045, R * 0.985, ry, 0, Math.PI * 1.08, Math.PI * 1.92); ctx.stroke();
  ctx.lineCap = 'butt';

  // Visier
  const yo = cy - 0.05 * R, yu = cy + 0.5 * R;
  g = ctx.createLinearGradient(0, yo, 0, yu);
  g.addColorStop(0, '#221a4a'); g.addColorStop(0.45, '#0d0c22'); g.addColorStop(1, '#04040a');
  ctx.save();
  bahn(ctx, _vo, _vu); ctx.fillStyle = g; ctx.fill(); ctx.clip();
  // violetter Schimmer von innen
  const vx = cx + Math.sin(gier - 0.25) * R * 0.75, vy = cy + R * 0.2;
  g = ctx.createRadialGradient(vx, vy, 0, vx, vy, R * 0.8);
  g.addColorStop(0, rgba(160, 110, 255, 0.62)); g.addColorStop(0.5, rgba(96, 70, 230, 0.22)); g.addColorStop(1, rgba(60, 40, 200, 0));
  ctx.fillStyle = g; ctx.fillRect(cx - R * 1.1, cy - R * 0.2, R * 2.2, R * 0.8);
  // Abendhimmel spiegelt sich unten im Glas
  if (warm > 0.01) {
    const wx = cx + Math.sin(gier + 0.45) * R * 0.8, wy = cy + R * 0.42;
    g = ctx.createRadialGradient(wx, wy, 0, wx, wy, R * 0.6);
    g.addColorStop(0, rgba(255, 154, 98, 0.5 * warm)); g.addColorStop(1, rgba(255, 154, 98, 0));
    ctx.fillStyle = g; ctx.fillRect(cx - R * 1.1, cy - R * 0.2, R * 2.2, R * 0.8);
  }
  // wandernde Spiegelung (schräger Lichtstreifen)
  const sx = cx + (streif * 2.8 - 1.4) * R;
  g = ctx.createLinearGradient(sx - R * 0.28, yo, sx + R * 0.28, yo + R * 0.35);
  g.addColorStop(0, 'rgba(255,255,255,0)'); g.addColorStop(0.5, rgba(235, 230, 255, 0.34 * licht)); g.addColorStop(1, 'rgba(255,255,255,0)');
  ctx.fillStyle = g; ctx.fillRect(sx - R * 0.6, cy - R * 0.2, R * 1.2, R * 0.8);
  ctx.restore();
  // Kantenlicht oben/unten
  g = ctx.createLinearGradient(cx - R, 0, cx + R, 0);
  g.addColorStop(0, rgba(200, 190, 255, 0.08)); g.addColorStop(hl, rgba(255, 250, 240, 0.95 * licht)); g.addColorStop(1, rgba(200, 190, 255, 0.08));
  ctx.strokeStyle = g; ctx.lineWidth = Math.max(1, R * 0.011); ctx.lineJoin = 'round';
  linie(ctx, _vu); ctx.stroke();

  // Stirnmodul: schwarz glänzend
  const mo = cy - 0.24 * R, mu = cy + 0.06 * R;
  g = ctx.createLinearGradient(0, mo, 0, mu);
  g.addColorStop(0, rgba(88, 92, 112, 1)); g.addColorStop(0.16, '#15161d'); g.addColorStop(0.6, '#050508'); g.addColorStop(1, '#16161f');
  bahn(ctx, _mo, _mu); ctx.fillStyle = g; ctx.fill();
  g = ctx.createLinearGradient(cx - R, 0, cx + R, 0);
  g.addColorStop(0, 'rgba(255,255,255,0.05)'); g.addColorStop(hl, rgba(255, 255, 255, 0.9 * licht)); g.addColorStop(1, 'rgba(255,255,255,0.05)');
  ctx.strokeStyle = g; ctx.lineWidth = Math.max(1, R * 0.012);
  linie(ctx, _mo); ctx.stroke();
  // fünf Sensoren
  for (let k = -2; k <= 2; k++) {
    const [x, y, z] = sensor(cx, cy, R, gier, k);
    if (z < 0.15) continue;
    const r = R * 0.03;
    ctx.fillStyle = '#000'; ctx.beginPath(); ctx.ellipse(x, y, r * z, r, 0, 0, TAU); ctx.fill();
    ctx.strokeStyle = rgba(120, 124, 150, 0.7); ctx.lineWidth = Math.max(0.8, R * 0.006); ctx.stroke();
    ctx.fillStyle = k === 0 ? rgba(170, 130, 255, 0.95) : rgba(200, 210, 255, 0.55);
    ctx.beginPath(); ctx.arc(x - r * 0.25, y - r * 0.25, r * 0.3, 0, TAU); ctx.fill();
  }
  ctx.globalAlpha = ga;
}

// Code-Ebene: dasselbe Headset als Erfassungs-System. p 0..1 = wie weit enthüllt; t = Zeit für die Abtast-Bewegung.
// o = { kegel Länge der Sensor-Kegel in R (0 = keine), alpha }
export function brilleCode(ctx, cx, cy, R, gier, p, t, o = {}) {
  const alpha = (o.alpha === undefined ? 1 : o.alpha);
  if (alpha <= 0.004) return;
  const ga = ctx.globalAlpha; ctx.globalAlpha = ga * alpha;
  brillenGeo(cx, cy, R, gier);
  const lw = Math.max(1, R * 0.008);
  const yB = cy - 0.15 * R, ry = NEIG * 1.12 * R;
  ctx.lineWidth = lw; ctx.strokeStyle = cyanA(0.35);
  ctx.beginPath(); ctx.ellipse(cx, yB, R * 0.985, ry, 0, Math.PI, TAU); ctx.stroke();
  // Sensor-Kegel: was das Gerät wirklich tut – es schaut auf den Menschen
  const L = (o.kegel === undefined ? 1.5 : o.kegel) * R * sm(0.15, 0.8, p);
  if (L > 2) {
    for (let k = -2; k <= 2; k++) {
      const [x, y, z] = sensor(cx, cy, R, gier, k);
      if (z < 0.15) continue;
      const ri = Math.PI / 2 - (k * 0.3 + gier) * 1.05 + Math.sin(t * 0.7 + k * 1.3) * 0.06;
      const öff = 0.2;
      const g = ctx.createRadialGradient(x, y, 0, x, y, L);
      g.addColorStop(0, cyanA(0.3)); g.addColorStop(1, cyanA(0));
      ctx.fillStyle = g;
      ctx.beginPath(); ctx.moveTo(x, y); ctx.arc(x, y, L, ri - öff, ri + öff); ctx.closePath(); ctx.fill();
      ctx.strokeStyle = cyanA(0.28); ctx.lineWidth = lw * 0.8;
      ctx.beginPath(); ctx.moveTo(x + Math.cos(ri - öff) * L, y + Math.sin(ri - öff) * L); ctx.lineTo(x, y); ctx.lineTo(x + Math.cos(ri + öff) * L, y + Math.sin(ri + öff) * L); ctx.stroke();
      // Abtast-Bogen läuft nach außen
      const lauf = ((t * 0.35 + k * 0.17) % 1 + 1) % 1;
      ctx.strokeStyle = cyanA(0.55 * (1 - lauf)); ctx.lineWidth = lw;
      ctx.beginPath(); ctx.arc(x, y, L * lauf, ri - öff, ri + öff); ctx.stroke();
    }
  }
  // Drahtmodell
  ctx.fillStyle = 'rgba(0,8,12,0.82)';
  bahn(ctx, _vo, _vu); ctx.fill();
  ctx.strokeStyle = cyanA(0.85); ctx.lineWidth = lw * 1.3; ctx.lineJoin = 'round'; ctx.stroke();
  bahn(ctx, _mo, _mu); ctx.fillStyle = 'rgba(0,8,12,0.9)'; ctx.fill(); ctx.stroke();
  // Längsrippen im Visier + Punkte an den Stützstellen
  ctx.strokeStyle = cyanA(0.22); ctx.lineWidth = lw * 0.7;
  ctx.beginPath();
  for (let i = 3; i < VIS_N; i += 3) { ctx.moveTo(_vo[i * 2], _vo[i * 2 + 1]); ctx.lineTo(_vu[i * 2], _vu[i * 2 + 1]); }
  ctx.stroke();
  ctx.fillStyle = CI.cyan;
  const d = Math.max(1.5, R * 0.014);
  for (let i = 0; i <= VIS_N; i += 3) {
    ctx.fillRect(_vo[i * 2] - d / 2, _vo[i * 2 + 1] - d / 2, d, d);
    ctx.fillRect(_vu[i * 2] - d / 2, _vu[i * 2 + 1] - d / 2, d, d);
  }
  for (let k = -2; k <= 2; k++) {
    const [x, y, z] = sensor(cx, cy, R, gier, k);
    if (z < 0.15) continue;
    glut(ctx, x, y, R * 0.09, 0.9);
    ctx.fillStyle = CI.weissCode; ctx.beginPath(); ctx.arc(x, y, Math.max(1.5, R * 0.017), 0, TAU); ctx.fill();
  }
  ctx.globalAlpha = ga;
}

// ---------- Code-Ebene: Grundelemente ----------
// weicher Leuchtpunkt (vorgerendert), farbe 'c' cyan | 'r' rot
function glutBild(farbe) {
  return lager('glut' + farbe, 64, 64, (c) => {
    const g = c.createRadialGradient(32, 32, 0, 32, 32, 32);
    const rgb = farbe === 'r' ? '255,59,74' : '127,231,255';
    g.addColorStop(0, `rgba(${rgb},0.9)`); g.addColorStop(0.25, `rgba(${rgb},0.35)`); g.addColorStop(1, `rgba(${rgb},0)`);
    c.fillStyle = g; c.fillRect(0, 0, 64, 64);
  });
}
export function glut(ctx, x, y, r, a = 1, farbe = 'c') {
  if (a <= 0.004) return;
  const ga = ctx.globalAlpha; ctx.globalAlpha = ga * clamp(a);
  ctx.drawImage(glutBild(farbe), x - r, y - r, r * 2, r * 2);
  ctx.globalAlpha = ga;
}
// Schwarzer Grund mit feinem Punktraster, leichter Tiefe und Eckmarken – die "Rückseite" des Screens
export function codeGrund(ctx, f) {
  const { w, h } = f;
  const c = lager(`cg${w}x${h}`, w, h, (c2) => {
    c2.fillStyle = '#000'; c2.fillRect(0, 0, w, h);
    const m = Math.max(w, h);
    const g = c2.createRadialGradient(w / 2, h / 2, 0, w / 2, h / 2, m * 0.62);
    g.addColorStop(0, '#04161d'); g.addColorStop(1, '#000');
    c2.fillStyle = g; c2.fillRect(0, 0, w, h);
    const s = Math.max(16, Math.round(Math.min(w, h) / 18));
    c2.fillStyle = 'rgba(127,231,255,0.13)';
    for (let y = s / 2; y < h; y += s) for (let x = s / 2; x < w; x += s) c2.fillRect(x, y, 1.5, 1.5);
    // Eckmarken
    const e = Math.min(w, h) * 0.05, r = Math.min(w, h) * 0.025;
    c2.strokeStyle = 'rgba(127,231,255,0.45)'; c2.lineWidth = Math.max(1, Math.min(w, h) / 400);
    c2.beginPath();
    for (const [x, y, dx, dy] of [[r, r, 1, 1], [w - r, r, -1, 1], [r, h - r, 1, -1], [w - r, h - r, -1, -1]]) {
      c2.moveTo(x + dx * e, y); c2.lineTo(x, y); c2.lineTo(x, y + dy * e);
    }
    c2.stroke();
  });
  ctx.globalAlpha = 1; ctx.globalCompositeOperation = 'source-over';
  ctx.drawImage(c, 0, 0);
}
// Zeile "SCHLÜSSEL  WERT" der Code-Ebene. Schlüssel gedimmt, Wert hell (oder rot). p = Tipp-Fortschritt 0..1.
// o = { gr, aus, rot, maxB, alpha, hell }. Bei stapel: Schlüssel klein über dem Wert.
export function kv(ctx, x, y, key, val, o) {
  const p = o.p === undefined ? 1 : o.p;
  if (p <= 0) return;
  const gr = o.gr, aus = o.aus || 'l';
  const a = (o.alpha === undefined ? 1 : o.alpha);
  const farbeW = o.rot ? CI.rot : (o.hell ? CI.weissCode : CI.cyan);
  if (o.stapel) {
    txt(ctx, tippe(key, p * 2), x, y - gr * 1.12, { gr: gr * 0.62, fam: CI.mono, gew: 400, lauf: 0.08, aus, farbe: cyanA(0.62), alpha: a, maxB: o.maxB });
    txt(ctx, tippe(val, p * 2 - 0.8), x, y, { gr, fam: CI.mono, gew: 600, lauf: 0.02, aus, farbe: farbeW, alpha: a, maxB: o.maxB });
    return;
  }
  const ks = key + '  ';
  const to = { gr, fam: CI.mono, gew: 400, lauf: 0 };
  let bk = txtB(ctx, ks, to), bv = txtB(ctx, val, { ...to, gew: 600 });
  let k = 1;
  if (o.maxB && bk + bv > o.maxB) k = o.maxB / (bk + bv);
  const g2 = gr * k; bk *= k; bv *= k;
  const x0 = aus === 'm' ? x - (bk + bv) / 2 : aus === 'r' ? x - bk - bv : x;
  txt(ctx, tippe(ks, p * 2), x0, y, { gr: g2, fam: CI.mono, gew: 400, aus: 'l', farbe: cyanA(0.62), alpha: a });
  txt(ctx, tippe(val, p * 2 - 0.8), x0 + bk, y, { gr: g2, fam: CI.mono, gew: 600, aus: 'l', farbe: farbeW, alpha: a });
}
// dünne Haarlinie
export function haar(ctx, x1, y1, x2, y2, farbe, lw = 1) {
  ctx.strokeStyle = farbe; ctx.lineWidth = lw;
  ctx.beginPath(); ctx.moveTo(x1, y1); ctx.lineTo(x2, y2); ctx.stroke();
}
// Fadenkreuz-Ring (Ziel-Markierung)
export function ziel(ctx, x, y, r, farbe, lw = 1) {
  ctx.strokeStyle = farbe; ctx.lineWidth = lw;
  ctx.beginPath(); ctx.arc(x, y, r, 0, TAU);
  for (let i = 0; i < 4; i++) {
    const a = i * Math.PI / 2, c = Math.cos(a), s = Math.sin(a);
    ctx.moveTo(x + c * r * 0.7, y + s * r * 0.7); ctx.lineTo(x + c * r * 1.35, y + s * r * 1.35);
  }
  ctx.stroke();
}
// abgerundetes Rechteck als Pfad
export function rundR(ctx, x, y, w, h, r) {
  r = Math.min(r, w / 2, h / 2);
  ctx.beginPath();
  ctx.moveTo(x + r, y); ctx.lineTo(x + w - r, y); ctx.arcTo(x + w, y, x + w, y + r, r);
  ctx.lineTo(x + w, y + h - r); ctx.arcTo(x + w, y + h, x + w - r, y + h, r);
  ctx.lineTo(x + r, y + h); ctx.arcTo(x, y + h, x, y + h - r, r);
  ctx.lineTo(x, y + r); ctx.arcTo(x, y, x + r, y, r); ctx.closePath();
}
// Hintergrund-Verlauf über die ganze Fläche; stops = [[pos, farbe], ...], senkrecht (oder waagrecht)
export function verlauf(ctx, f, stops, waag = false) {
  const g = waag ? ctx.createLinearGradient(0, 0, f.w, 0) : ctx.createLinearGradient(0, 0, 0, f.h);
  for (const [p, c] of stops) g.addColorStop(p, c);
  ctx.globalAlpha = 1; ctx.globalCompositeOperation = 'source-over';
  ctx.fillStyle = g; ctx.fillRect(0, 0, f.w, f.h);
}
// weicher Lichtfleck (additiv gedacht, aber ohne Composite-Wechsel)
export function schein(ctx, x, y, r, farbe0, farbe1, sx = 1, sy = 1) {
  const g = ctx.createRadialGradient(0, 0, 0, 0, 0, r);
  g.addColorStop(0, farbe0); g.addColorStop(1, farbe1);
  ctx.save(); ctx.translate(x, y); ctx.scale(sx, sy);
  ctx.fillStyle = g; ctx.fillRect(-r, -r, r * 2, r * 2);
  ctx.restore();
}
