// HALCYON-Kampagnen Teil 2 (2026-12-15): reichtum, glueck, optional (Laufbänder), privat, kontrolle, identitaet.
// Jede Kampagne: vr(ctx,f) = schöne Oberfläche, code(ctx,f) = was dahinter wirklich läuft. Vertrag: siehe werbung_kampagnen.js.
import {
  CI, TAU, clamp, lerp, sm, eo, eio, fen, huell, rnd, rgba, cyanA, rotA, perlA, goldA, zahl, tippe, lay, lager,
  txt, txtB, passGr, halo, marke, blende, glut, codeGrund, kv, haar, ziel, rundR, verlauf, schein,
} from './werbung_kampagnen_basis.js';

const goldV = (ctx, y, gr) => { const g = ctx.createLinearGradient(0, y - gr * 0.8, 0, y + gr * 0.1); g.addColorStop(0, '#fff3cf'); g.addColorStop(0.55, '#d9c08a'); g.addColorStop(1, '#a07c3c'); return g; };
const mix = (a, b, t) => `rgb(${Math.round(lerp(a[0], b[0], t))},${Math.round(lerp(a[1], b[1], t))},${Math.round(lerp(a[2], b[2], t))})`;
// kleine Raute als Trenner im Laufband
function raute(ctx, x, y, r, farbe) { ctx.fillStyle = farbe; ctx.beginPath(); ctx.moveTo(x, y - r); ctx.lineTo(x + r * 0.7, y); ctx.lineTo(x, y + r); ctx.lineTo(x - r * 0.7, y); ctx.closePath(); ctx.fill(); }

// =====================================================================================================
// REICHTUM – "BE RICHER. INSTANTLY."
// VR: Luxus-Laufband, goldene Zahlen steigen. Code: dasselbe Band als Schuldenbuch, Zinsen laufen je Nutzer auf.
// =====================================================================================================
function reichKurve(ctx, x0, y0, b, hh, p, runter) {
  // wachsende Kurve (oder gespiegelt: wachsende Schuld)
  ctx.beginPath();
  const n = 28;
  for (let i = 0; i <= n * p; i++) {
    const q = i / n, v = (Math.exp(q * 2.6) - 1) / (Math.exp(2.6) - 1) + Math.sin(q * 19) * 0.018;
    const x = x0 + q * b, y = runter ? y0 + v * hh : y0 + hh - v * hh;
    if (i === 0) ctx.moveTo(x, y); else ctx.lineTo(x, y);
  }
}
function reichVR(ctx, f) {
  const L = lay(f), { w, h, m, u } = L, t = f.t;
  verlauf(ctx, f, [[0, '#1c1408'], [0.5, '#0d0904'], [1, '#050302']]);
  if (L.band) {
    schein(ctx, w * 0.5, h * 1.1, w * 0.5, goldA(0.3), goldA(0), 1, 0.25);
    const C = h * 19, v = h * 0.34, sx = -((t * v) % C);
    const wert = 1284930 + t * 48211;
    for (let k = 0; k * C + sx < w; k++) {
      const x0 = k * C + sx;
      const xs = x0 + C * 0.2, y = h * 0.7;
      txt(ctx, 'BE RICHER. INSTANTLY.', xs, y, { gr: h * 0.62, fam: CI.serif, gew: 600, farbe: goldV(ctx, y, h * 0.62) });
      raute(ctx, x0 + C * 0.415, h * 0.5, h * 0.11, CI.champagner);
      txt(ctx, 'YOUR BALANCE', x0 + C * 0.445, h * 0.62, { gr: h * 0.23, fam: CI.sans, gew: 400, lauf: 0.3, farbe: CI.perl, aus: 'l' });
      txt(ctx, '+' + zahl(wert + k * 911), x0 + C * 0.6, h * 0.72, { gr: h * 0.6, fam: CI.serif, gew: 500, farbe: goldV(ctx, h * 0.72, h * 0.6), aus: 'l' });
      raute(ctx, x0 + C * 0.83, h * 0.5, h * 0.11, CI.champagner);
      // steigende Linie
      ctx.strokeStyle = goldA(0.9); ctx.lineWidth = h * 0.025; ctx.lineJoin = 'round';
      reichKurve(ctx, x0 + C * 0.86, h * 0.22, C * 0.06, h * 0.56, 1, false); ctx.stroke();
    }
    // Glanz wandert über das Band
    const gx = ((t * 0.11) % 1.4 - 0.2) * w;
    const g = ctx.createLinearGradient(gx - h * 2, 0, gx + h * 2, 0);
    g.addColorStop(0, 'rgba(255,245,215,0)'); g.addColorStop(0.5, 'rgba(255,245,215,0.16)'); g.addColorStop(1, 'rgba(255,245,215,0)');
    ctx.fillStyle = g; ctx.fillRect(gx - h * 2, 0, h * 4, h);
    ctx.fillStyle = goldA(0.7); ctx.fillRect(0, 0, w, Math.max(1.5, h * 0.015)); ctx.fillRect(0, h - Math.max(1.5, h * 0.015), w, h * 0.015 + 1);
  } else {
    const cx = w / 2, k = L.hoch ? w : m;
    const cy = L.hoch ? h * 0.5 : h * 0.56;
    schein(ctx, cx, h, Math.max(w, h) * 0.8, goldA(0.26), goldA(0), 1, 0.6);
    // Diagramm im Hintergrund
    const p = eio((t - 0.6) / 4.5);
    const x0 = w * 0.08, b = w * 0.84, y0 = L.hoch ? h * 0.2 : h * 0.1, hh = L.hoch ? h * 0.5 : h * 0.84;
    reichKurve(ctx, x0, y0, b, hh, p, false);
    ctx.strokeStyle = goldA(0.6); ctx.lineWidth = Math.max(2, m / 160); ctx.lineJoin = 'round'; ctx.stroke();
    ctx.lineTo(x0 + b * Math.floor(28 * p) / 28, y0 + hh); ctx.lineTo(x0, y0 + hh); ctx.closePath();
    const g = ctx.createLinearGradient(0, y0, 0, y0 + hh); g.addColorStop(0, goldA(0.3)); g.addColorStop(1, goldA(0));
    ctx.fillStyle = g; ctx.fill();
    const wert = 284930 * eio(t / 3) + 1000000 * eio((t - 0.5) / 4) + t * 48211;
    const yN = cy + k * 0.07, gN = k * 0.2;
    txt(ctx, 'BE RICHER.', cx, yN - gN * 1.15, { gr: k * 0.085, fam: CI.sans, gew: 300, lauf: 0.5, farbe: CI.perl, alpha: sm(0.6, 1.6, t), maxB: w * 0.86 });
    txt(ctx, '+' + zahl(wert), cx, yN, { gr: gN, fam: CI.serif, gew: 500, farbe: goldV(ctx, yN, gN), alpha: sm(1, 2, t), maxB: w * 0.88 });
    txt(ctx, 'INSTANTLY.', cx, yN + gN * 0.95, { gr: k * 0.15, fam: CI.serif, gew: 600, kursiv: true, farbe: CI.perl, alpha: sm(3.2, 4.4, t), maxB: w * 0.86 });
    marke(ctx, cx, L.hoch ? h * 0.93 : h * 0.15, k * 0.045, CI.champagner, { alpha: sm(4, 5, t) });
  }
  blende(ctx, f);
}
function reichCode(ctx, f) {
  const L = lay(f), { w, h, m, u } = L, t = f.t, p = f.reveal;
  codeGrund(ctx, f);
  const lw = Math.max(1, m / 450);
  const p1 = sm(0.1, 0.6, p), p2 = sm(0.4, 1, p);
  if (L.band) {
    const C = h * 19, v = h * 0.34, sx = -((t * v) % C);
    for (let k = 0; k * C + sx < w; k++) {
      const x0 = k * C + sx;
      const nr = 412 + ((k + Math.floor(t * v / C)) * 37) % 500;
      const schuld = 12480.22 + nr * 3.1 + t * 7.31;
      kv(ctx, x0 + C * 0.2, h * 0.68, 'VIRTUAL WEALTH =', 'REAL DEBT.', { gr: h * 0.46, p: p2, rot: true, aus: 'm' });
      haar(ctx, x0 + C * 0.415, h * 0.2, x0 + C * 0.415, h * 0.8, cyanA(0.5), lw);
      txt(ctx, tippe('USER ' + String(nr).padStart(4, '0') + ' OWES', p1 * 2), x0 + C * 0.445, h * 0.62, { gr: h * 0.23, fam: CI.mono, gew: 400, farbe: cyanA(0.65), aus: 'l' });
      txt(ctx, tippe('−' + zahl(schuld, 2), p1 * 2 - 0.5), x0 + C * 0.6, h * 0.7, { gr: h * 0.5, fam: CI.mono, gew: 600, farbe: CI.weissCode, aus: 'l' });
      haar(ctx, x0 + C * 0.83, h * 0.2, x0 + C * 0.83, h * 0.8, cyanA(0.5), lw);
      ctx.strokeStyle = CI.cyan; ctx.lineWidth = h * 0.02; ctx.lineJoin = 'round';
      reichKurve(ctx, x0 + C * 0.86, h * 0.22, C * 0.06, h * 0.56, p1, true); ctx.stroke();
    }
  } else {
    const cx = w / 2, k = L.hoch ? w : m;
    const cy = L.hoch ? h * 0.5 : h * 0.56;
    const x0 = w * 0.08, b = w * 0.84, y0 = L.hoch ? h * 0.2 : h * 0.08, hh = L.hoch ? h * 0.5 : h * 0.84;
    // Achsen + Schuldenkurve (gespiegelt: was oben wuchs, fällt hier)
    ctx.strokeStyle = cyanA(0.3); ctx.lineWidth = lw;
    ctx.beginPath(); ctx.moveTo(x0, y0); ctx.lineTo(x0 + b, y0); ctx.moveTo(x0, y0); ctx.lineTo(x0, y0 + hh); ctx.stroke();
    reichKurve(ctx, x0, y0, b, hh, p1 * eio((t - 0.3) / 3), true);
    ctx.strokeStyle = cyanA(0.55); ctx.lineWidth = Math.max(1.5, m / 220); ctx.lineJoin = 'round'; ctx.stroke();
    const schuld = (12480.22 + t * 7.31) * eio((t - 0.2) / 3);
    const yN = cy + k * 0.07, gN = k * 0.2;
    txt(ctx, tippe('VIRTUAL WEALTH', p1 * 2), cx, yN - gN * 1.15, { gr: k * 0.075, fam: CI.mono, gew: 600, lauf: 0.08, farbe: CI.cyan, maxB: w * 0.86 });
    txt(ctx, tippe('−' + zahl(schuld, 2), p1 * 2 - 0.4), cx, yN, { gr: gN * 0.8, fam: CI.mono, gew: 600, farbe: CI.weissCode, maxB: w * 0.86 });
    txt(ctx, tippe('REAL DEBT.', p2 * 2 - 0.4), cx, yN + gN * 0.95, { gr: k * 0.15, fam: CI.mono, gew: 600, farbe: CI.rot, maxB: w * 0.86 });
    kv(ctx, cx, L.hoch ? h * 0.93 : h * 0.14, 'APR', '34.9% · COMPOUNDING', { gr: u * 1.05, p: p2, aus: 'm', hell: true, maxB: w * 0.86 });
  }
  blende(ctx, f);
}
export const reichtum = { vr: reichVR, code: reichCode };

// =====================================================================================================
// GLUECK – "HAPPINESS IS NOW A SUBSCRIPTION."
// VR: helles Pastell, drei Tarife als Pillen, eine sanfte Welle. Code: Abwanderungs-Risiko, Belohnungs-Takt, Bindung.
// =====================================================================================================
const TARIFE = ['BASIC JOY', 'PREMIUM BLISS', 'ETERNAL'];
const TARIFE_CODE = [['CHURN RISK', '0.03'], ['DOPAMINE', 'VARIABLE'], ['RETENTION', '97.4%']];
function glueckPlan(f) {
  const L = lay(f), { w, h, m } = L;
  const P = { L, px: [], py: [], pb: 0, ph: 0 };
  if (L.band) {
    P.pb = w * 0.12; P.ph = h * 0.52;
    for (let i = 0; i < 3; i++) { P.px.push(w * 0.535 + i * (P.pb + w * 0.012)); P.py.push(h * 0.2); }
  } else if (L.hoch) {
    P.pb = w * 0.74; P.ph = h * 0.085;
    for (let i = 0; i < 3; i++) { P.px.push(w * 0.13); P.py.push(h * 0.5 + i * h * 0.115); }
  } else {
    P.pb = w * 0.27; P.ph = h * 0.15;
    for (let i = 0; i < 3; i++) { P.px.push(w * 0.07 + i * (P.pb + w * 0.025)); P.py.push(h * 0.62); }
  }
  return P;
}
function glueckVR(ctx, f) {
  const P = glueckPlan(f), { L } = P, { w, h, m, u } = L, t = f.t;
  // Pastellhimmel
  const g = L.band ? ctx.createLinearGradient(0, 0, w, 0) : ctx.createLinearGradient(0, 0, w * 0.3, h);
  g.addColorStop(0, '#ffe9d6'); g.addColorStop(0.5, '#f9c9cf'); g.addColorStop(1, '#f6b08e');
  ctx.globalAlpha = 1; ctx.fillStyle = g; ctx.fillRect(0, 0, w, h);
  // Sonne
  const sx = L.band ? w * 0.03 : L.hoch ? w * 0.5 : w * 0.82, sy = L.band ? h * 0.5 : L.hoch ? h * 0.2 : h * 0.3;
  const sr = (L.band ? h * 1.6 : m * 0.42) * (1 + Math.sin(t * 0.8) * 0.03);
  schein(ctx, sx, sy, sr * 1.7, 'rgba(255,255,255,0.85)', 'rgba(255,240,220,0)');
  if (!L.band) { ctx.fillStyle = 'rgba(255,252,244,0.9)'; ctx.beginPath(); ctx.arc(sx, sy, sr * 0.42, 0, TAU); ctx.fill(); }
  // sanfte Welle (im Code wird daraus der Belohnungs-Takt)
  const wy = L.band ? h * 0.86 : L.hoch ? h * 0.41 : h * 0.5;
  ctx.strokeStyle = 'rgba(255,255,255,0.85)'; ctx.lineWidth = Math.max(1.5, m / 200);
  for (let k = 0; k < 2; k++) {
    ctx.beginPath();
    for (let x = 0; x <= w; x += w / 48) { const y = wy + Math.sin(x / w * (L.band ? 26 : 7) + t * 0.9 + k * 1.4) * (L.band ? h * 0.06 : m * 0.02) + k * m * 0.015; if (x === 0) ctx.moveTo(x, y); else ctx.lineTo(x, y); }
    ctx.globalAlpha = k ? 0.4 : 0.85; ctx.stroke();
  }
  ctx.globalAlpha = 1;
  const tinte = '#3a1d4a';
  // Tarife: der leuchtende wandert alle 2,8 s weiter
  const akt = (t / 2.8) % 3;
  for (let i = 0; i < 3; i++) {
    let d = Math.abs(akt - i - 0.5); d = Math.min(d, 3 - d);
    const an = 1 - sm(0.3, 0.75, d);
    const a = sm(1.2 + i * 0.3, 2 + i * 0.3, t);
    const x = P.px[i], y = P.py[i], b = P.pb, hh = P.ph;
    ctx.globalAlpha = a;
    if (an > 0.02) schein(ctx, x + b / 2, y + hh / 2, b * 0.75, rgba(255, 255, 255, 0.75 * an), 'rgba(255,255,255,0)', 1, hh / b * 1.6);
    rundR(ctx, x, y, b, hh, hh / 2);
    ctx.fillStyle = rgba(255, 255, 255, 0.28 + 0.67 * an); ctx.fill();
    ctx.strokeStyle = rgba(58, 29, 74, 0.55); ctx.lineWidth = Math.max(1, m / 380); ctx.stroke();
    txt(ctx, TARIFE[i], x + b / 2, y + hh * 0.5, { gr: hh * 0.4, fam: CI.sans, gew: i === 2 ? 600 : 500, lauf: 0.22, farbe: tinte, grund: 'middle', maxB: b * 0.84 });
    ctx.globalAlpha = 1;
  }
  const a0 = sm(0.4, 1.5, t);
  if (L.band) {
    txt(ctx, 'HAPPINESS IS NOW A SUBSCRIPTION.', w * 0.045, h * 0.68, { gr: h * 0.52, fam: CI.serif, gew: 500, farbe: tinte, alpha: a0, aus: 'l', maxB: w * 0.49 });
    halo(ctx, w - L.r * 0.9, h * 0.5, h * 0.24, tinte, a0);
  } else if (L.hoch) {
    const zs = ['HAPPINESS', 'IS NOW A', 'SUBSCRIPTION.'];
    const gr = passGr(ctx, zs, { gr: w * 0.17, fam: CI.serif, gew: 500 }, w * 0.86);
    for (let i = 0; i < 3; i++) txt(ctx, zs[i], w / 2, h * 0.14 + (i + 1) * gr * 1.1, { gr, fam: CI.serif, gew: 500, kursiv: i === 1, farbe: tinte, alpha: sm(0.4 + i * 0.3, 1.4 + i * 0.3, t) });
    marke(ctx, w / 2, h * 0.93, w * 0.055, tinte, { alpha: sm(2.5, 3.5, t) });
  } else {
    txt(ctx, 'HAPPINESS IS NOW', w * 0.07, h * 0.27, { gr: m * 0.13, fam: CI.serif, gew: 500, farbe: tinte, alpha: a0, aus: 'l', maxB: w * 0.62 });
    txt(ctx, 'A SUBSCRIPTION.', w * 0.07, h * 0.27 + m * 0.15, { gr: m * 0.13, fam: CI.serif, gew: 500, kursiv: true, farbe: tinte, alpha: sm(0.8, 1.9, t), aus: 'l', maxB: w * 0.62 });
    marke(ctx, w * 0.07, h * 0.92, m * 0.045, tinte, { aus: 'l', alpha: sm(2.5, 3.5, t) });
  }
  blende(ctx, f);
}
function glueckCode(ctx, f) {
  const P = glueckPlan(f), { L } = P, { w, h, m, u } = L, t = f.t, p = f.reveal;
  codeGrund(ctx, f);
  const lw = Math.max(1, m / 450);
  const p1 = sm(0.1, 0.6, p), p2 = sm(0.4, 1, p);
  // Belohnungs-Takt: unregelmäßige Ausschläge (variable Verstärkung hält am stärksten fest)
  const wy = L.band ? h * 0.92 : L.hoch ? h * 0.41 : h * 0.5, amp = L.band ? h * 0.13 : m * 0.07;
  const schritt = w / 96, lauf = t * 2.2;
  ctx.strokeStyle = cyanA(0.8); ctx.lineWidth = lw * 1.3; ctx.lineJoin = 'miter';
  ctx.beginPath();
  for (let i = 0; i <= 96 * p1; i++) {
    const id = Math.floor(i + lauf), fr = (i + lauf) - id;
    const spitze = rnd(id * 3.7) > 0.86 ? 1 : 0;
    const x = (i - (lauf % 1)) * schritt;
    if (i === 0) ctx.moveTo(x, wy);
    if (spitze) { ctx.lineTo(x, wy); ctx.lineTo(x + schritt * 0.25, wy - amp * (0.5 + rnd(id) * 0.5)); ctx.lineTo(x + schritt * 0.5, wy + amp * 0.15); ctx.lineTo(x + schritt * 0.75, wy); }
    else ctx.lineTo(x + schritt, wy);
  }
  ctx.stroke();
  for (let i = 0; i < 3; i++) {
    const a = sm(0.15 + i * 0.12, 0.5 + i * 0.12, p);
    if (a <= 0.01) continue;
    const x = P.px[i], y = P.py[i], b = P.pb, hh = P.ph;
    ctx.globalAlpha = a;
    ctx.strokeStyle = cyanA(0.7); ctx.lineWidth = lw; ctx.strokeRect(x, y, b, hh);
    ctx.fillStyle = CI.cyan; ctx.fillRect(x, y, Math.max(3, m * 0.008), hh);
    const churn = i === 0 ? (0.82 - 0.79 * eio((t - 1) / 6)).toFixed(2) : TARIFE_CODE[i][1];
    ctx.globalAlpha = 1;
    kv(ctx, x + b / 2, y + hh * 0.64, TARIFE_CODE[i][0], churn, { gr: hh * 0.34, aus: 'm', p: a, hell: true, maxB: b * 0.84 });
  }
  if (L.band) {
    txt(ctx, tippe('SUCCESS METRIC', p2 * 2), w * 0.045, h * 0.32, { gr: h * 0.2, fam: CI.mono, lauf: 0.1, farbe: cyanA(0.65), aus: 'l' });
    txt(ctx, tippe('EMOTIONAL_DEPENDENCY', p2 * 2 - 0.5), w * 0.045, h * 0.74, { gr: h * 0.42, fam: CI.mono, gew: 600, farbe: CI.rot, aus: 'l', maxB: w * 0.46 });
  } else if (L.hoch) {
    txt(ctx, tippe('SUCCESS METRIC', p2 * 2), w / 2, h * 0.16, { gr: u, fam: CI.mono, lauf: 0.1, farbe: cyanA(0.65) });
    txt(ctx, tippe('EMOTIONAL_', p2 * 2 - 0.4), w / 2, h * 0.16 + w * 0.17, { gr: w * 0.13, fam: CI.mono, gew: 600, farbe: CI.rot, maxB: w * 0.86 });
    txt(ctx, tippe('DEPENDENCY', p2 * 2 - 0.8), w / 2, h * 0.16 + w * 0.32, { gr: w * 0.13, fam: CI.mono, gew: 600, farbe: CI.rot, maxB: w * 0.86 });
    kv(ctx, w / 2, h * 0.93, 'BILLING', 'FOREVER', { gr: u * 1.05, p: p2, aus: 'm', hell: true });
  } else {
    txt(ctx, tippe('SUCCESS METRIC', p2 * 2), w * 0.07, h * 0.17, { gr: u, fam: CI.mono, lauf: 0.1, farbe: cyanA(0.65), aus: 'l' });
    txt(ctx, tippe('EMOTIONAL_DEPENDENCY', p2 * 2 - 0.5), w * 0.07, h * 0.17 + m * 0.15, { gr: m * 0.12, fam: CI.mono, gew: 600, farbe: CI.rot, aus: 'l', maxB: w * 0.86 });
    kv(ctx, w * 0.07, h * 0.92, 'BILLING', 'FOREVER', { gr: u * 1.05, p: p2, hell: true });
  }
  blende(ctx, f);
}
export const glueck = { vr: glueckVR, code: glueckCode };

// =====================================================================================================
// OPTIONAL – "THE REAL WORLD IS OPTIONAL."
// VR: Abendpanorama der virtuellen Stadt, ein eleganter Schalter legt "REAL WORLD" um auf AUS.
// Code: jeder Mensch allein in seinem Kästchen, alle Verbindungen gekappt.
// =====================================================================================================
function optSchicht(w, h, nr) {
  // eine Reihe weicher Türme (Silhouette), nahtlos wiederholbar
  return lager(`opt${nr}_${w}x${h}`, w, h, (c, cw, ch) => {
    c.fillStyle = ['rgba(92,52,120,0.55)', 'rgba(52,30,92,0.8)', 'rgba(22,16,56,0.95)'][nr];
    const n = [46, 30, 18][nr];
    for (let i = 0; i < n; i++) {
      const b = cw / n, hh = ch * (0.2 + rnd(i * 3 + nr * 50) * 0.75), bb = b * (0.45 + rnd(i + nr * 9) * 0.45);
      c.fillRect(i * b, ch - hh, bb, hh);
      if (rnd(i * 5 + nr) > 0.6) c.fillRect(i * b + bb * 0.4, ch - hh - ch * 0.12, bb * 0.12, ch * 0.12);
    }
  });
}
function optPlan(f) {
  const L = lay(f), { w, h, m } = L, t = f.t;
  const P = { L, um: eio((t - 2.6) / 1.2) };                    // 0 = an, 1 = aus
  if (L.band) { P.sb = h * 1.3; P.sh = h * 0.5; P.sx = h * 0.7; P.sy = h * 0.2; P.hy = h * 1.0; }
  else if (L.hoch) { P.sb = w * 0.46; P.sh = w * 0.19; P.sx = w / 2 - P.sb / 2; P.sy = h * 0.36; P.hy = h * 0.3; }
  else { P.sb = m * 0.34; P.sh = m * 0.13; P.sx = w / 2 - P.sb / 2; P.sy = h * 0.65; P.hy = h * 0.6; }
  return P;
}
function optVR(ctx, f) {
  const P = optPlan(f), { L } = P, { w, h, m, u } = L, t = f.t;
  const hy = P.hy;
  let g = ctx.createLinearGradient(0, 0, 0, hy);
  g.addColorStop(0, '#101a52'); g.addColorStop(0.55, '#5b3a94'); g.addColorStop(0.88, '#f08e8c'); g.addColorStop(1, '#ffc68e');
  ctx.globalAlpha = 1; ctx.fillStyle = g; ctx.fillRect(0, 0, w, hy + 1);
  g = ctx.createLinearGradient(0, hy, 0, h);
  g.addColorStop(0, '#2a1a5a'); g.addColorStop(1, '#0a0c26');
  ctx.fillStyle = g; ctx.fillRect(0, hy, w, h - hy);
  const sx = L.band ? w * 0.74 : w * 0.5;
  schein(ctx, sx, hy, L.band ? h * 2.4 : m * 0.6, 'rgba(255,240,205,0.95)', 'rgba(255,180,130,0)', L.band ? 2 : 1.3, L.band ? 0.5 : 0.9);
  // Stadt in drei Ebenen, gleitet langsam (Parallaxe)
  const sh = L.band ? h * 0.36 : m * 0.16;
  for (let k = 0; k < 3; k++) {
    const c = optSchicht(Math.round(L.band ? w * 0.6 : w * 1.2), Math.round(sh * (0.6 + k * 0.2)), k);
    const off = (t * (4 + k * 5) * m / 500) % c.width;
    for (let x = -off; x < w; x += c.width) ctx.drawImage(c, x, hy - c.height + 1);
  }
  // Spiegelung/Wasser
  schein(ctx, sx, hy, L.band ? h * 1.2 : m * 0.5, 'rgba(255,200,150,0.55)', 'rgba(255,180,130,0)', L.band ? 3 : 0.35, L.band ? 0.3 : 1.6);
  // Schalter
  const { sx: x, sy: y, sb: b, sh: hh, um } = P;
  const a = sm(0.8, 1.8, t);
  ctx.globalAlpha = a;
  rundR(ctx, x, y, b, hh, hh / 2);
  ctx.fillStyle = mix([255, 190, 140], [30, 26, 70], um); ctx.fill();
  ctx.strokeStyle = perlA(0.8); ctx.lineWidth = Math.max(1.2, m / 300); ctx.stroke();
  const kx = lerp(x + b - hh / 2, x + hh / 2, um), ky = y + hh / 2;
  schein(ctx, kx, ky, hh * 0.9, 'rgba(255,255,255,0.5)', 'rgba(255,255,255,0)');
  ctx.fillStyle = CI.perl; ctx.beginPath(); ctx.arc(kx, ky, hh * 0.4, 0, TAU); ctx.fill();
  ctx.globalAlpha = 1;
  if (L.band) {
    txt(ctx, 'THE REAL WORLD IS OPTIONAL.', w * 0.475, h * 0.62, { gr: h * 0.5, fam: CI.serif, gew: 500, farbe: CI.perl, alpha: sm(3.2, 4.4, t), maxB: w * 0.53 });
    marke(ctx, w - L.r, h * 0.57, h * 0.25, CI.perl, { aus: 'r', alpha: sm(4, 5, t) });
  } else {
    const k = L.hoch ? w : m;
    txt(ctx, 'REAL WORLD  ' + (um > 0.5 ? 'OFF' : 'ON'), w / 2, y + hh + u * 1.5, { gr: u * 1.05, fam: CI.sans, gew: 500, lauf: 0.3, farbe: CI.perl, alpha: a * (0.4 + Math.abs(um - 0.5) * 1.2) });
    if (L.hoch) {
      const zs = ['THE REAL', 'WORLD IS', 'OPTIONAL.'];
      const gr = passGr(ctx, zs, { gr: w * 0.17, fam: CI.serif, gew: 500 }, w * 0.86);
      for (let i = 0; i < 3; i++) txt(ctx, zs[i], w / 2, h * 0.62 + i * gr * 1.1, { gr, fam: CI.serif, gew: 500, kursiv: i === 2, farbe: CI.perl, alpha: sm(3.4 + i * 0.35, 4.5 + i * 0.35, t) });
      marke(ctx, w / 2, h * 0.94, w * 0.055, CI.champagner, { alpha: sm(5, 6, t) });
    } else {
      txt(ctx, 'THE REAL WORLD', w / 2, h * 0.16, { gr: k * 0.085, fam: CI.sans, gew: 300, lauf: 0.5, farbe: CI.perl, alpha: sm(3.2, 4.4, t), maxB: w * 0.86 });
      txt(ctx, 'IS OPTIONAL.', w / 2, h * 0.16 + k * 0.17, { gr: k * 0.16, fam: CI.serif, gew: 500, kursiv: true, farbe: CI.perl, alpha: sm(3.7, 4.9, t), maxB: w * 0.86 });
      marke(ctx, w / 2, h * 0.955, k * 0.04, CI.champagner, { alpha: sm(5, 6, t) });
    }
  }
  blende(ctx, f);
}
function optCode(ctx, f) {
  const P = optPlan(f), { L } = P, { w, h, m, u } = L, t = f.t, p = f.reveal;
  codeGrund(ctx, f);
  const lw = Math.max(1, m / 450);
  const p1 = sm(0.1, 0.6, p), p2 = sm(0.4, 1, p);
  // Reihe der Bewohner: jeder in seinem Kästchen, Verbindungen gekappt
  const hy = L.band ? h * 0.5 : P.hy, n = L.band ? 30 : L.hoch ? 7 : 11;
  const zb = w / n, kb = Math.min(zb * 0.5, L.band ? h * 0.5 : m * 0.085);
  for (let i = 0; i < n * p1; i++) {
    const x = (i + 0.5) * zb, y = hy - kb * 0.5;
    if (L.band && x > w * 0.27 && x < w * 0.76) continue;        // Mitte frei für die Schrift
    ctx.strokeStyle = cyanA(0.6); ctx.lineWidth = lw; ctx.strokeRect(x - kb / 2, y - kb / 2, kb, kb);
    const puls = 0.6 + Math.sin(t * 1.6 + i * 1.9) * 0.3;
    glut(ctx, x, y, kb * 0.5, puls);
    ctx.fillStyle = CI.weissCode; ctx.fillRect(x - 2, y - 2, 4, 4);
    // gekappte Verbindung zum Nachbarn
    if (i < n - 1) {
      ctx.strokeStyle = cyanA(0.35); ctx.beginPath();
      ctx.moveTo(x + kb / 2, y); ctx.lineTo(x + kb / 2 + (zb - kb) * 0.28, y);
      ctx.moveTo(x + zb - kb / 2, y); ctx.lineTo(x + zb - kb / 2 - (zb - kb) * 0.28, y); ctx.stroke();
    }
  }
  // Schalter → Ausgang gesperrt
  const { sx: x, sy: y, sb: b, sh: hh } = P;
  if (!L.band) {
    ctx.strokeStyle = cyanA(0.8 * p1); ctx.lineWidth = lw * 1.3;
    rundR(ctx, x, y, b, hh, hh / 2); ctx.stroke();
    ctx.beginPath(); ctx.arc(x + hh / 2, y + hh / 2, hh * 0.36, 0, TAU); ctx.stroke();
    haar(ctx, x + hh * 1.1, y + hh / 2, x + b - hh * 0.3, y + hh / 2, cyanA(0.4 * p1), lw);
    kv(ctx, w / 2, y + hh + u * 1.5, 'EXIT', 'DISABLED', { gr: u * 1.05, p: p1, aus: 'm', hell: true });
  }
  const tage = String(412 + Math.floor(t / 4));
  if (L.band) {
    txt(ctx, tippe('REALITY_AVOIDANCE', p1 * 2), w * 0.51, h * 0.36, { gr: h * 0.24, fam: CI.mono, gew: 600, lauf: 0.08, farbe: CI.cyan });
    kv(ctx, w * 0.51, h * 0.8, 'TRUE OBJECTIVE', 'SOCIAL_ISOLATION', { gr: h * 0.36, p: p2, aus: 'm', rot: true, maxB: w * 0.46 });
  } else if (L.hoch) {
    kv(ctx, w / 2, h * 0.1, 'DAYS INSIDE', tage, { gr: u * 1.05, p: p1, aus: 'm', hell: true });
    kv(ctx, w / 2, h * 0.1 + u * 1.7, 'CONTACTS', '0', { gr: u * 1.05, p: p1, aus: 'm', hell: true });
    txt(ctx, tippe('REALITY_AVOIDANCE', p1 * 2), w / 2, h * 0.62, { gr: w * 0.075, fam: CI.mono, gew: 600, farbe: CI.cyan, maxB: w * 0.86 });
    txt(ctx, tippe('TRUE OBJECTIVE', p2 * 2), w / 2, h * 0.7, { gr: u, fam: CI.mono, lauf: 0.1, farbe: cyanA(0.65) });
    txt(ctx, tippe('SOCIAL_', p2 * 2 - 0.4), w / 2, h * 0.7 + w * 0.16, { gr: w * 0.14, fam: CI.mono, gew: 600, farbe: CI.rot });
    txt(ctx, tippe('ISOLATION', p2 * 2 - 0.8), w / 2, h * 0.7 + w * 0.32, { gr: w * 0.14, fam: CI.mono, gew: 600, farbe: CI.rot });
  } else {
    txt(ctx, tippe('REALITY_AVOIDANCE', p1 * 2), w / 2, h * 0.16, { gr: m * 0.07, fam: CI.mono, gew: 600, lauf: 0.08, farbe: CI.cyan, maxB: w * 0.86 });
    txt(ctx, tippe('SOCIAL_ISOLATION', p2 * 2 - 0.4), w / 2, h * 0.16 + m * 0.17, { gr: m * 0.12, fam: CI.mono, gew: 600, farbe: CI.rot, maxB: w * 0.86 });
    kv(ctx, w / 2, h * 0.955, 'DAYS INSIDE ' + tage + ' · CONTACTS', '0', { gr: u, p: p2, aus: 'm', hell: true, maxB: w * 0.86 });
  }
  blende(ctx, f);
}
export const optional = { vr: optVR, code: optCode };

// =====================================================================================================
// PRIVAT – "YOUR PRIVACY. OUR PRIORITY."
// VR: hell und still – ein geschlossenes Auge in einem schützenden Ring. Code: das Auge geht auf und ist eine Kamera;
// vier Datenströme (Blick, Puls, Stimme, Ort) fließen ab.
// =====================================================================================================
function privPlan(f) {
  const L = lay(f), { w, h, m } = L;
  const P = { L };
  if (L.band) { P.ex = h * 1.3; P.ey = h * 0.46; P.a = h * 0.62; }
  else if (L.hoch) { P.ex = w / 2; P.ey = h * 0.3; P.a = w * 0.3; }
  else { P.ex = w * 0.25; P.ey = h * 0.47; P.a = m * 0.24; }
  return P;
}
function privVR(ctx, f) {
  const P = privPlan(f), { L, ex, ey, a } = P, { w, h, m, u } = L, t = f.t;
  const g = ctx.createLinearGradient(0, 0, w * (L.band ? 1 : 0.2), h);
  g.addColorStop(0, '#f7f4ee'); g.addColorStop(0.6, '#f3e6e2'); g.addColorStop(1, '#eccfd2');
  ctx.globalAlpha = 1; ctx.fillStyle = g; ctx.fillRect(0, 0, w, h);
  const atem = Math.sin(t * 0.9);
  const ein = sm(0.3, 1.8, t);
  schein(ctx, ex, ey, a * 2.3, 'rgba(255,255,255,0.95)', 'rgba(255,255,255,0)');
  // schützende Ringe
  const tinte = CI.ultramarin;
  ctx.lineWidth = Math.max(1.2, m / 320);
  for (let i = 0; i < 3; i++) {
    const r = a * (1.42 + i * 0.2 + atem * 0.012 * (i + 1));
    ctx.strokeStyle = i === 0 ? rgba(11, 22, 64, 0.85 * ein) : rgba(190, 150, 90, (0.55 - i * 0.18) * ein);
    const auf = eio((t - 0.4 - i * 0.25) / 2);
    ctx.beginPath(); ctx.arc(ex, ey, r, -Math.PI / 2 - Math.PI * auf, -Math.PI / 2 + Math.PI * auf); ctx.stroke();
  }
  // geschlossenes Lid + Wimpern
  const yL = ey - a * 0.12 + atem * a * 0.008;
  ctx.strokeStyle = rgba(11, 22, 64, ein); ctx.lineWidth = Math.max(2, a * 0.035); ctx.lineCap = 'round';
  ctx.beginPath(); ctx.moveTo(ex - a, yL); ctx.quadraticCurveTo(ex, yL + a * 0.78, ex + a, yL); ctx.stroke();
  ctx.lineWidth = Math.max(1.5, a * 0.022);
  ctx.beginPath();
  for (let i = 1; i < 8; i++) {
    const q = i / 8, x = ex - a + 2 * a * q, y = yL + a * 0.78 * 2 * q * (1 - q);
    const wk = (q - 0.5) * 1.3, l = a * (0.2 + Math.sin(q * Math.PI) * 0.08);
    ctx.moveTo(x, y); ctx.lineTo(x + Math.sin(wk) * l, y + Math.cos(wk) * l);
  }
  ctx.stroke(); ctx.lineCap = 'butt';
  if (L.band) {
    txt(ctx, 'YOUR PRIVACY. OUR PRIORITY.', w * 0.47, h * 0.7, { gr: h * 0.58, fam: CI.serif, gew: 500, farbe: tinte, alpha: sm(1, 2.2, t), maxB: w * 0.5 });
    marke(ctx, w - L.r, h * 0.63, h * 0.25, tinte, { aus: 'r', alpha: sm(2, 3, t) });
  } else {
    const x = L.hoch ? w / 2 : w * 0.74, k = L.hoch ? w : m, bmax = L.hoch ? w * 0.86 : w * 0.45;
    const y1 = L.hoch ? h * 0.66 : h * 0.38, gr = k * (L.hoch ? 0.145 : 0.13);
    txt(ctx, 'YOUR PRIVACY.', x, y1, { gr, fam: CI.serif, gew: 500, farbe: tinte, alpha: sm(1.2, 2.4, t), maxB: bmax });
    txt(ctx, 'OUR PRIORITY.', x, y1 + gr * 1.12, { gr, fam: CI.serif, gew: 500, kursiv: true, farbe: tinte, alpha: sm(2.0, 3.2, t), maxB: bmax });
    txt(ctx, 'NOTHING LEAVES YOUR MIND.', x, y1 + gr * 2.05, { gr: u, fam: CI.sans, gew: 500, lauf: 0.18, farbe: '#8a6a4a', alpha: sm(3.4, 4.6, t), maxB: bmax });
    marke(ctx, x, L.hoch ? h * 0.93 : h * 0.86, k * 0.05, tinte, { alpha: sm(4, 5, t) });
  }
  blende(ctx, f, '#000');
}
const STROEME = ['GAZE', 'PULSE', 'VOICE', 'LOCATION'];
function privCode(ctx, f) {
  const P = privPlan(f), { L, ex, ey, a } = P, { w, h, m, u } = L, t = f.t, p = f.reveal;
  codeGrund(ctx, f);
  const lw = Math.max(1, m / 450);
  const auf = eio(sm(0.05, 0.6, p));                         // das Lid öffnet sich
  const p1 = sm(0.3, 0.7, p), p2 = sm(0.5, 1, p);
  const yL = ey - a * 0.12;
  // Ringe → Erfassungsbereich
  ctx.strokeStyle = cyanA(0.3); ctx.lineWidth = lw;
  ctx.setLineDash([a * 0.04, a * 0.05]);
  ctx.beginPath(); ctx.arc(ex, ey, a * 1.42, t * 0.15, t * 0.15 + TAU); ctx.stroke();
  ctx.setLineDash([]);
  // Augenform (clip), darin die Linse
  ctx.save();
  ctx.beginPath(); ctx.moveTo(ex - a, yL); ctx.quadraticCurveTo(ex, yL - a * 1.25 * auf + a * 0.78 * (1 - auf), ex + a, yL);
  ctx.quadraticCurveTo(ex, yL + a * 0.78, ex - a, yL); ctx.closePath();
  ctx.fillStyle = '#000a0e'; ctx.fill(); ctx.clip();
  const bx = ex + Math.sin(t * 0.7) * a * 0.22 + Math.sin(t * 1.9) * a * 0.05, by = yL + a * 0.02 + Math.cos(t * 0.9) * a * 0.07;
  const ir = a * 0.46;
  glut(ctx, bx, by, ir * 2.2, 0.55);
  ctx.strokeStyle = CI.cyan; ctx.lineWidth = lw * 1.4;
  for (let i = 0; i < 4; i++) { ctx.globalAlpha = 1 - i * 0.2; ctx.beginPath(); ctx.arc(bx, by, ir * (1 - i * 0.22), 0, TAU); ctx.stroke(); }
  ctx.globalAlpha = 1;
  // Blendenlamellen
  ctx.strokeStyle = cyanA(0.5); ctx.lineWidth = lw; ctx.beginPath();
  for (let i = 0; i < 12; i++) { const w0 = i / 12 * TAU + t * 0.2; ctx.moveTo(bx + Math.cos(w0) * ir * 0.56, by + Math.sin(w0) * ir * 0.56); ctx.lineTo(bx + Math.cos(w0 + 0.5) * ir * 0.78, by + Math.sin(w0 + 0.5) * ir * 0.78); }
  ctx.stroke();
  ctx.fillStyle = CI.weissCode; ctx.beginPath(); ctx.arc(bx, by, ir * 0.14, 0, TAU); ctx.fill();
  ctx.restore();
  // Lidkanten
  ctx.strokeStyle = CI.cyan; ctx.lineWidth = lw * 1.8;
  ctx.beginPath(); ctx.moveTo(ex - a, yL); ctx.quadraticCurveTo(ex, yL - a * 1.25 * auf + a * 0.78 * (1 - auf), ex + a, yL);
  ctx.quadraticCurveTo(ex, yL + a * 0.78, ex - a, yL); ctx.stroke();
  // Fadenkreuz über das Auge
  if (auf > 0.5) { ctx.globalAlpha = (auf - 0.5) * 2; haar(ctx, ex - a * 1.3, by, ex + a * 1.3, by, cyanA(0.3), lw); haar(ctx, bx, ey - a * 1.1, bx, ey + a * 0.9, cyanA(0.3), lw); ctx.globalAlpha = 1; }
  if (L.band) {
    kv(ctx, w * 0.5, h * 0.4, 'SURVEILLANCE ·', 'GAZE · PULSE · VOICE · LOCATION', { gr: h * 0.22, p: p1, aus: 'm', hell: true });
    kv(ctx, w * 0.5, h * 0.8, 'TRUE OBJECTIVE', 'DATA_EXTRACTION', { gr: h * 0.34, p: p2, aus: 'm', rot: true });
    kv(ctx, w - L.r, h * 0.64, 'PRIVACY', 'DECORATIVE', { gr: h * 0.2, p: p1, aus: 'r' });
  } else if (L.hoch) {
    txt(ctx, tippe('SURVEILLANCE', p1 * 2), w / 2, h * 0.09, { gr: w * 0.095, fam: CI.mono, gew: 600, lauf: 0.1, farbe: CI.cyan });
    // vier Ströme vom Auge nach unten in die Senke
    const y0 = ey + a * 0.75, y1 = h * 0.55, y2 = h * 0.635;
    for (let i = 0; i < 4; i++) {
      const x = w * (0.14 + i * 0.24), k = sm(0.3 + i * 0.06, 0.7 + i * 0.06, p);
      if (k <= 0) continue;
      ctx.strokeStyle = cyanA(0.45); ctx.lineWidth = lw;
      ctx.beginPath(); ctx.moveTo(ex + (x - ex) * 0.35, y0); ctx.lineTo(x, lerp(y0, y1 - u * 1.3, k)); ctx.stroke();
      for (let j = 0; j < 4; j++) {
        const q = ((t * 0.5 + j / 4 + i * 0.13) % 1) * k;
        const px = lerp(ex + (x - ex) * 0.35, x, q), py = lerp(y0, y1 - u * 1.3, q);
        ctx.fillStyle = CI.weissCode; ctx.fillRect(px - 2, py - 2, 4, 4);
      }
      txt(ctx, tippe(STROEME[i], k * 1.5), x, y1, { gr: u * 0.92, fam: CI.mono, gew: 600, farbe: CI.weissCode, maxB: w * 0.23 });
      if (k > 0.9) haar(ctx, x, y1 + u * 0.5, w / 2 + (x - w / 2) * 0.3, lerp(y1 + u * 0.5, y2, p2), cyanA(0.45), lw);
    }
    txt(ctx, tippe('TRUE OBJECTIVE', p2 * 2), w / 2, h * 0.69, { gr: u, fam: CI.mono, lauf: 0.1, farbe: cyanA(0.65) });
    txt(ctx, tippe('DATA_', p2 * 2 - 0.4), w / 2, h * 0.69 + w * 0.17, { gr: w * 0.15, fam: CI.mono, gew: 600, farbe: CI.rot });
    txt(ctx, tippe('EXTRACTION', p2 * 2 - 0.8), w / 2, h * 0.69 + w * 0.34, { gr: w * 0.15, fam: CI.mono, gew: 600, farbe: CI.rot, maxB: w * 0.86 });
    kv(ctx, w / 2, h * 0.93, 'PRIVACY SETTING', 'DECORATIVE', { gr: u * 1.05, p: p2, aus: 'm', hell: true, maxB: w * 0.86 });
  } else {
    const x = w * 0.74, bmax = w * 0.45, y1 = h * 0.38, gr = m * 0.13;
    txt(ctx, tippe('SURVEILLANCE', p1 * 2), x, y1, { gr: gr * 0.7, fam: CI.mono, gew: 600, lauf: 0.08, farbe: CI.cyan, maxB: bmax });
    txt(ctx, tippe('DATA_EXTRACTION', p2 * 2 - 0.4), x, y1 + gr * 1.12, { gr: gr * 0.8, fam: CI.mono, gew: 600, farbe: CI.rot, maxB: bmax });
    // Ströme vom Auge zur Schrift
    for (let i = 0; i < 4; i++) {
      const yy = h * (0.62 + i * 0.085), k = sm(0.3 + i * 0.06, 0.7 + i * 0.06, p);
      if (k <= 0) continue;
      haar(ctx, ex + a * 0.9, ey + a * 0.3, lerp(ex + a * 0.9, x - bmax / 2, k), lerp(ey + a * 0.3, yy - u * 0.3, k), cyanA(0.4), lw);
      const q = ((t * 0.5 + i * 0.23) % 1) * k;
      ctx.fillStyle = CI.weissCode; ctx.fillRect(lerp(ex + a * 0.9, x - bmax / 2, q) - 2, lerp(ey + a * 0.3, yy - u * 0.3, q) - 2, 4, 4);
      kv(ctx, x - bmax / 2 + u * 0.5, yy, STROEME[i], ['CAPTURED', 'CAPTURED', 'CAPTURED', 'TRACKED'][i], { gr: u, p: k, hell: true });
    }
  }
  blende(ctx, f);
}
export const privat = { vr: privVR, code: privCode };

// =====================================================================================================
// KONTROLLE – "YOU ARE ALWAYS IN CONTROL."
// VR: zwei elegante Knöpfe, ein Lichtpunkt wählt "ACCEPT". Code: beide Knöpfe führen zum selben Ergebnis.
// =====================================================================================================
function ktrPlan(f) {
  const L = lay(f), { w, h, m } = L;
  const P = { L };
  if (L.band) { P.kb = w * 0.1; P.kh = h * 0.54; P.ky = h * 0.23; P.k1 = w * 0.55; P.k2 = w * 0.665; }
  else if (L.hoch) { P.kb = w * 0.38; P.kh = w * 0.16; P.ky = h * 0.52; P.k1 = w * 0.09; P.k2 = w * 0.53; }
  else { P.kb = w * 0.27; P.kh = h * 0.17; P.ky = h * 0.6; P.k1 = w * 0.2; P.k2 = w * 0.53; }
  // Auswahl-Schleife: 6 s – Lichtpunkt wandert von DECLINE zu ACCEPT, drückt
  const z = (f.t - 1.5) % 6.5;
  P.z = f.t < 1.5 ? 0 : z;
  P.wahl = f.t < 1.5 ? 0 : eio((z - 1.2) / 1.6);
  P.druck = f.t < 1.5 ? 0 : fen(z, 3.1, 4.6, 0.3, 0.9);
  return P;
}
function ktrVR(ctx, f) {
  const P = ktrPlan(f), { L, kb, kh, ky, k1, k2 } = P, { w, h, m, u } = L, t = f.t;
  verlauf(ctx, f, [[0, '#0a1238'], [1, '#141c58']]);
  schein(ctx, w * 0.5, h * 1.05, Math.max(w, h) * 0.7, 'rgba(120,110,230,0.45)', 'rgba(120,110,230,0)', 1, L.band ? 0.4 : 0.7);
  const ein = sm(1.0, 2.0, t);
  ctx.globalAlpha = ein;
  // DECLINE: zart
  rundR(ctx, k1, ky, kb, kh, kh / 2);
  ctx.strokeStyle = perlA(0.55); ctx.lineWidth = Math.max(1.2, m / 300); ctx.stroke();
  txt(ctx, 'DECLINE', k1 + kb / 2, ky + kh / 2, { gr: kh * 0.34, fam: CI.sans, gew: 400, lauf: 0.3, farbe: perlA(0.7), grund: 'middle', maxB: kb * 0.8 });
  // ACCEPT: leuchtend
  const dr = P.druck, sk = 1 - dr * 0.04;
  const ax = k2 + kb / 2, ay = ky + kh / 2;
  schein(ctx, ax, ay, kb * 0.9, rgba(255, 226, 170, 0.35 + 0.4 * dr), 'rgba(255,226,170,0)', 1, kh / kb * 1.8);
  rundR(ctx, ax - kb / 2 * sk, ay - kh / 2 * sk, kb * sk, kh * sk, kh / 2);
  const g = ctx.createLinearGradient(0, ky, 0, ky + kh); g.addColorStop(0, '#fff6dc'); g.addColorStop(1, '#d9c08a');
  ctx.fillStyle = g; ctx.fill();
  txt(ctx, 'ACCEPT', ax, ay, { gr: kh * 0.36 * sk, fam: CI.sans, gew: 600, lauf: 0.3, farbe: CI.ultramarin, grund: 'middle', maxB: kb * 0.8 });
  // Welle beim Drücken
  if (P.z > 3.1 && P.z < 5.2) {
    const q = (P.z - 3.1) / 2.1;
    ctx.strokeStyle = rgba(255, 236, 190, 0.7 * (1 - q)); ctx.lineWidth = Math.max(1.5, m / 250);
    rundR(ctx, ax - kb / 2 - q * kh * 0.6, ay - kh / 2 - q * kh * 0.6, kb + q * kh * 1.2, kh + q * kh * 1.2, kh); ctx.stroke();
  }
  // Lichtpunkt (die "freie" Hand)
  const lx = lerp(k1 + kb * 0.5, ax + kb * 0.18, P.wahl), ly = ky + kh * (0.75 + Math.sin(P.wahl * Math.PI) * -0.5);
  schein(ctx, lx, ly, kh * 0.6, 'rgba(255,255,255,0.9)', 'rgba(255,255,255,0)');
  ctx.fillStyle = '#fff'; ctx.beginPath(); ctx.arc(lx, ly, kh * 0.09, 0, TAU); ctx.fill();
  ctx.globalAlpha = 1;
  if (L.band) {
    txt(ctx, 'YOU ARE ALWAYS IN CONTROL.', w * 0.28, h * 0.7, { gr: h * 0.56, fam: CI.serif, gew: 500, farbe: CI.perl, alpha: sm(0.3, 1.4, t), maxB: w * 0.46 });
    marke(ctx, w - L.r, h * 0.63, h * 0.25, CI.perl, { aus: 'r', alpha: ein });
  } else if (L.hoch) {
    txt(ctx, 'YOU ARE ALWAYS', w / 2, h * 0.2, { gr: w * 0.075, fam: CI.sans, gew: 300, lauf: 0.36, farbe: CI.perl, alpha: sm(0.3, 1.4, t), maxB: w * 0.86 });
    txt(ctx, 'IN', w / 2, h * 0.2 + w * 0.2, { gr: w * 0.2, fam: CI.serif, gew: 500, kursiv: true, farbe: CI.perl, alpha: sm(0.7, 1.8, t) });
    txt(ctx, 'CONTROL.', w / 2, h * 0.2 + w * 0.4, { gr: w * 0.2, fam: CI.serif, gew: 500, farbe: CI.perl, alpha: sm(0.9, 2, t), maxB: w * 0.86 });
    txt(ctx, 'EVERY CHOICE IS YOURS.', w / 2, h * 0.76, { gr: u, fam: CI.sans, gew: 400, lauf: 0.2, farbe: CI.champagner, alpha: sm(2.4, 3.4, t), maxB: w * 0.86 });
    marke(ctx, w / 2, h * 0.93, w * 0.055, CI.perl, { alpha: sm(2.4, 3.4, t) });
  } else {
    txt(ctx, 'YOU ARE ALWAYS', w / 2, h * 0.2, { gr: m * 0.075, fam: CI.sans, gew: 300, lauf: 0.5, farbe: CI.perl, alpha: sm(0.3, 1.4, t), maxB: w * 0.86 });
    txt(ctx, 'IN CONTROL.', w / 2, h * 0.2 + m * 0.24, { gr: m * 0.23, fam: CI.serif, gew: 500, farbe: CI.perl, alpha: sm(0.7, 1.8, t), maxB: w * 0.86 });
    marke(ctx, w / 2, h * 0.93, m * 0.045, CI.champagner, { alpha: sm(2.4, 3.4, t) });
  }
  blende(ctx, f);
}
function ktrCode(ctx, f) {
  const P = ktrPlan(f), { L, kb, kh, ky, k1, k2 } = P, { w, h, m, u } = L, t = f.t, p = f.reveal;
  codeGrund(ctx, f);
  const lw = Math.max(1, m / 450);
  const p1 = sm(0.1, 0.55, p), p2 = sm(0.45, 1, p);
  // beide Knöpfe als Schaltflächen-Rahmen
  ctx.lineWidth = lw * 1.4; ctx.strokeStyle = CI.cyan;
  for (const [x, name] of [[k1, 'DECLINE'], [k2, 'ACCEPT']]) {
    rundR(ctx, x, ky, kb, kh, kh / 2); ctx.stroke();
    txt(ctx, name, x + kb / 2, ky + kh / 2, { gr: kh * 0.34, fam: CI.mono, gew: 600, lauf: 0.1, farbe: CI.weissCode, grund: 'middle', maxB: kb * 0.8 });
  }
  // Leitungen: beide münden in denselben Knoten
  const x1 = k1 + kb / 2, x2 = k2 + kb / 2;
  let zx, zy, yA;
  if (L.band) { zx = k2 + kb + h * 0.45; zy = h * 0.5; yA = ky + kh / 2; }
  else { zx = (x1 + x2) / 2; zy = ky + kh + (L.hoch ? h * 0.09 : h * 0.07); yA = ky + kh; }
  ctx.strokeStyle = cyanA(0.7); ctx.lineWidth = lw * 1.2;
  ctx.beginPath();
  if (L.band) {
    ctx.moveTo(x1, ky + kh); ctx.lineTo(x1, ky + kh + h * 0.12); ctx.lineTo(lerp(x1, zx, p1), ky + kh + h * 0.12); if (p1 >= 1) ctx.lineTo(zx, zy);
    ctx.moveTo(k2 + kb, yA); ctx.lineTo(lerp(k2 + kb, zx, p1), yA);
  } else {
    for (const x of [x1, x2]) { ctx.moveTo(x, yA); ctx.lineTo(x, lerp(yA, zy, p1)); if (p1 >= 1) ctx.lineTo(zx, zy); }
  }
  ctx.stroke();
  if (p1 >= 1) {
    // Datenpunkte laufen von beiden Knöpfen zum selben Ziel
    for (let i = 0; i < 2; i++) for (let j = 0; j < 3; j++) {
      const q = (t * 0.45 + j / 3 + i * 0.17) % 1, xs = i ? x2 : x1;
      let px, py;
      if (L.band) { px = lerp(i ? k2 + kb : x1, zx, q); py = i ? yA : (ky + kh + h * 0.12); }
      else if (q < 0.5) { px = xs; py = lerp(yA, zy, q * 2); } else { px = lerp(xs, zx, q * 2 - 1); py = zy; }
      ctx.fillStyle = CI.weissCode; ctx.fillRect(px - 2.5, py - 2.5, 5, 5);
    }
    glut(ctx, zx, zy, kh * 0.6, 0.8 + Math.sin(t * 3) * 0.15);
    ctx.fillStyle = '#000'; ctx.beginPath(); ctx.arc(zx, zy, kh * 0.14, 0, TAU); ctx.fill();
    ctx.strokeStyle = CI.weissCode; ctx.lineWidth = lw * 2; ctx.stroke();
  }
  if (L.band) {
    txt(ctx, tippe('CONSENT_SIMULATION', p1 * 2), w * 0.28, h * 0.36, { gr: h * 0.24, fam: CI.mono, gew: 600, lauf: 0.08, farbe: CI.cyan });
    kv(ctx, w * 0.28, h * 0.8, 'TRUE OBJECTIVE', 'AUTONOMY_OVERRIDE', { gr: h * 0.34, p: p2, aus: 'm', rot: true, maxB: w * 0.46 });
    kv(ctx, zx + h * 0.3, h * 0.58, 'OUTCOME', 'OPT_IN', { gr: h * 0.21, p: p2, hell: true, maxB: w - L.r * 0.5 - zx - h * 0.3 });
  } else if (L.hoch) {
    txt(ctx, tippe('CONSENT_SIMULATION', p1 * 2), w / 2, h * 0.2, { gr: w * 0.075, fam: CI.mono, gew: 600, farbe: CI.cyan, maxB: w * 0.86 });
    txt(ctx, tippe('AUTONOMY_', p2 * 2 - 0.4), w / 2, h * 0.2 + w * 0.2, { gr: w * 0.14, fam: CI.mono, gew: 600, farbe: CI.rot, maxB: w * 0.86 });
    txt(ctx, tippe('OVERRIDE', p2 * 2 - 0.8), w / 2, h * 0.2 + w * 0.4, { gr: w * 0.14, fam: CI.mono, gew: 600, farbe: CI.rot, maxB: w * 0.86 });
    kv(ctx, w / 2, zy + u * 2.2, 'OUTCOME', 'OPT_IN', { gr: u * 1.05, p: p2, aus: 'm', hell: true });
    kv(ctx, w / 2, zy + u * 3.9, 'CONSENT', 'SIMULATED', { gr: u * 1.05, p: p2, aus: 'm', hell: true });
  } else {
    txt(ctx, tippe('CONSENT_SIMULATION', p1 * 2), w / 2, h * 0.2, { gr: m * 0.075, fam: CI.mono, gew: 600, lauf: 0.08, farbe: CI.cyan, maxB: w * 0.86 });
    txt(ctx, tippe('AUTONOMY_OVERRIDE', p2 * 2 - 0.4), w / 2, h * 0.2 + m * 0.22, { gr: m * 0.14, fam: CI.mono, gew: 600, farbe: CI.rot, maxB: w * 0.86 });
    kv(ctx, w / 2, zy + u * 2.0, 'OUTCOME OPT_IN · CONSENT', 'SIMULATED', { gr: u * 1.05, p: p2, aus: 'm', hell: true, maxB: w * 0.86 });
  }
  blende(ctx, f);
}
export const kontrolle = { vr: ktrVR, code: ktrCode };

// =====================================================================================================
// IDENTITAET – "BE ANYONE. LEAVE YOUR OLD SELF BEHIND."
// VR: abstrakte Porträts (alle mit dem Visier) fließen ineinander. Code: der Datensatz wird überschrieben,
// das alte Ich archiviert und verkauft.
// =====================================================================================================
// kw/kh Kopf, kf Kiefer, hb/ht/hl Haar (Breite, Höhe, Länge), fr Stirnhaar, sw Schultern; Farben Haut, Haar, Stoff, Grund oben/unten
const LOOKS = [
  { kw: 0.30, kh: 0.40, kf: 0.35, hb: 1.22, ht: 1.28, hl: 2.3, fr: 0.62, sw: 0.86, haut: [232, 184, 150], haar: [26, 18, 40], stoff: [255, 154, 98], g0: [11, 22, 64], g1: [58, 44, 130] },
  { kw: 0.32, kh: 0.38, kf: 0.75, hb: 1.04, ht: 1.14, hl: 0.25, fr: 0.86, sw: 1.05, haut: [244, 214, 196], haar: [236, 222, 190], stoff: [11, 22, 64], g0: [242, 184, 198], g1: [255, 214, 180] },
  { kw: 0.29, kh: 0.39, kf: 0.5, hb: 1.72, ht: 1.7, hl: 0.75, fr: 0.7, sw: 0.92, haut: [150, 98, 74], haar: [20, 14, 22], stoff: [244, 241, 234], g0: [217, 192, 138], g1: [240, 150, 110] },
  { kw: 0.30, kh: 0.41, kf: 0.6, hb: 1.0, ht: 1.02, hl: 0.0, fr: 1.02, sw: 1.0, haut: [206, 190, 214], haar: [120, 110, 160], stoff: [20, 20, 34], g0: [30, 26, 80], g1: [140, 100, 220] },
];
const _lk = {};
function lookBei(t) {
  const per = 3.6, i = Math.floor(t / per), k = eio((t / per - i - 0.62) / 0.38);
  const a = LOOKS[i % LOOKS.length], b = LOOKS[(i + 1) % LOOKS.length];
  for (const key in a) _lk[key] = typeof a[key] === 'number' ? lerp(a[key], b[key], k) : [lerp(a[key][0], b[key][0], k), lerp(a[key][1], b[key][1], k), lerp(a[key][2], b[key][2], k)];
  _lk.nr = i; _lk.k = k;
  return _lk;
}
const rgb = (c) => `rgb(${c[0] | 0},${c[1] | 0},${c[2] | 0})`;
function kopfPfad(ctx, cx, cy, hw, hh, kf) {
  ctx.beginPath();
  ctx.moveTo(cx - hw, cy);
  ctx.bezierCurveTo(cx - hw, cy - hh * 1.32, cx + hw, cy - hh * 1.32, cx + hw, cy);
  ctx.bezierCurveTo(cx + hw, cy + hh * (0.45 + 0.3 * kf), cx + hw * (0.3 + 0.45 * kf), cy + hh, cx, cy + hh);
  ctx.bezierCurveTo(cx - hw * (0.3 + 0.45 * kf), cy + hh, cx - hw, cy + hh * (0.45 + 0.3 * kf), cx - hw, cy);
  ctx.closePath();
}
function haarPfad(ctx, cx, cy, hw, hh, q) {
  const b = hw * q.hb, o = hh * q.ht, l = hh * q.hl;
  ctx.beginPath();
  ctx.moveTo(cx - b, cy);
  ctx.bezierCurveTo(cx - b, cy - o * 1.3, cx + b, cy - o * 1.3, cx + b, cy);
  ctx.lineTo(cx + b * 0.96, cy + l);
  ctx.quadraticCurveTo(cx, cy + l + hh * 0.18, cx - b * 0.96, cy + l);
  ctx.closePath();
}
function schulterPfad(ctx, cx, ys, S, sw, unten) {
  const b = S * sw;
  ctx.beginPath();
  ctx.moveTo(cx - S * 0.13, ys - S * 0.12);
  ctx.bezierCurveTo(cx - S * 0.15, ys + S * 0.06, cx - b, ys + S * 0.02, cx - b, ys + S * 0.42);
  ctx.lineTo(cx - b, unten); ctx.lineTo(cx + b, unten); ctx.lineTo(cx + b, ys + S * 0.42);
  ctx.bezierCurveTo(cx + b, ys + S * 0.02, cx + S * 0.15, ys + S * 0.06, cx + S * 0.13, ys - S * 0.12);
  ctx.closePath();
}
function idPlan(f) {
  const L = lay(f), { w, h, m } = L;
  const P = { L, q: lookBei(f.t) };
  if (L.band) { P.S = h * 1.0; P.cx = h * 1.2; P.cy = h * 0.5; P.unten = h; }
  else if (L.hoch) { P.S = w * 0.86; P.cx = w / 2; P.cy = h * 0.27; P.unten = h * 0.7; }
  else { P.S = h * 0.82; P.cx = w * 0.27; P.cy = h * 0.4; P.unten = h; }
  return P;
}
function idVR(ctx, f) {
  const P = idPlan(f), { L, q, S, cx, cy } = P, { w, h, m, u } = L, t = f.t;
  const g = ctx.createLinearGradient(0, 0, 0, h);
  g.addColorStop(0, rgb(q.g0)); g.addColorStop(1, rgb(q.g1));
  ctx.globalAlpha = 1; ctx.fillStyle = g; ctx.fillRect(0, 0, w, h);
  const hw = S * q.kw, hh = S * q.kh, ys = cy + hh * 1.28;
  schein(ctx, cx, cy, S * 1.1, 'rgba(255,255,255,0.3)', 'rgba(255,255,255,0)');
  // Haar hinten
  haarPfad(ctx, cx, cy - hh * 0.1, hw, hh, q); ctx.fillStyle = rgb(q.haar); ctx.fill();
  // Hals + Schultern
  ctx.fillStyle = mix(q.haut, [60, 30, 60], 0.25); ctx.fillRect(cx - hw * 0.42, cy + hh * 0.5, hw * 0.84, hh * 1.0);
  schulterPfad(ctx, cx, ys, S, q.sw * 0.5, P.unten); ctx.fillStyle = rgb(q.stoff); ctx.fill();
  // Kopf
  kopfPfad(ctx, cx, cy, hw, hh, q.kf);
  const gk = ctx.createLinearGradient(cx - hw, 0, cx + hw, 0);
  gk.addColorStop(0, mix(q.haut, [255, 255, 255], 0.18)); gk.addColorStop(0.6, rgb(q.haut)); gk.addColorStop(1, mix(q.haut, [70, 30, 70], 0.3));
  ctx.fillStyle = gk; ctx.fill();
  // Stirnhaar
  ctx.save(); kopfPfad(ctx, cx, cy, hw * 1.03, hh * 1.03, q.kf); ctx.clip();
  ctx.fillStyle = rgb(q.haar);
  ctx.beginPath(); ctx.ellipse(cx - hw * 0.2, cy - hh * (0.62 + q.fr * 0.9), hw * 1.6, hh * 0.95, -0.12, 0, TAU); ctx.fill();
  ctx.restore();
  // Nase/Lippen nur als Hauch
  ctx.strokeStyle = 'rgba(70,30,60,0.28)'; ctx.lineWidth = Math.max(1.5, S * 0.008); ctx.lineCap = 'round';
  ctx.beginPath(); ctx.moveTo(cx + hw * 0.04, cy + hh * 0.12); ctx.quadraticCurveTo(cx + hw * 0.16, cy + hh * 0.36, cx - hw * 0.04, cy + hh * 0.4); ctx.stroke();
  ctx.strokeStyle = 'rgba(120,30,50,0.4)'; ctx.lineWidth = Math.max(2, S * 0.014);
  ctx.beginPath(); ctx.moveTo(cx - hw * 0.26, cy + hh * 0.64); ctx.quadraticCurveTo(cx, cy + hh * 0.7, cx + hw * 0.26, cy + hh * 0.64); ctx.stroke();
  ctx.lineCap = 'butt';
  // das Visier – alle tragen es
  const vy = cy - hh * 0.2, vh = hh * 0.36, vb = hw * 2.22;
  rundR(ctx, cx - vb / 2, vy - vh / 2, vb, vh, vh * 0.45);
  const gv = ctx.createLinearGradient(0, vy - vh / 2, 0, vy + vh / 2);
  gv.addColorStop(0, '#2a2058'); gv.addColorStop(0.5, '#0b0a1e'); gv.addColorStop(1, '#05050c');
  ctx.fillStyle = gv; ctx.fill();
  ctx.save(); ctx.clip();
  const sxx = cx + ((t * 0.3) % 2 - 1) * vb;
  const gs = ctx.createLinearGradient(sxx - vb * 0.2, 0, sxx + vb * 0.2, 0);
  gs.addColorStop(0, 'rgba(170,130,255,0)'); gs.addColorStop(0.5, 'rgba(190,160,255,0.55)'); gs.addColorStop(1, 'rgba(170,130,255,0)');
  ctx.fillStyle = gs; ctx.fillRect(cx - vb / 2, vy - vh / 2, vb, vh);
  ctx.restore();
  ctx.strokeStyle = 'rgba(255,255,255,0.6)'; ctx.lineWidth = Math.max(1, S * 0.005);
  ctx.beginPath(); ctx.moveTo(cx - vb * 0.42, vy - vh * 0.42); ctx.lineTo(cx + vb * 0.42, vy - vh * 0.42); ctx.stroke();
  // Schrift
  const tinte = CI.perl;
  if (L.band) {
    const gd = ctx.createLinearGradient(h * 1.6, 0, h * 3.2, 0);
    gd.addColorStop(0, 'rgba(8,8,30,0)'); gd.addColorStop(1, 'rgba(8,8,30,0.62)');
    ctx.fillStyle = gd; ctx.fillRect(h * 1.6, 0, w, h);
    txt(ctx, 'BE ANYONE.', w * 0.3, h * 0.72, { gr: h * 0.64, fam: CI.serif, gew: 500, farbe: tinte, alpha: sm(0.5, 1.6, t) });
    txt(ctx, 'LEAVE YOUR OLD SELF BEHIND.', w * 0.48, h * 0.64, { gr: h * 0.25, fam: CI.sans, gew: 400, lauf: 0.26, farbe: tinte, alpha: sm(1.6, 2.8, t), maxB: w * 0.3, aus: 'l' });
    marke(ctx, w - L.r, h * 0.63, h * 0.25, tinte, { aus: 'r', alpha: sm(2.4, 3.4, t) });
  } else if (L.hoch) {
    const gd = ctx.createLinearGradient(0, h * 0.6, 0, h * 0.74);
    gd.addColorStop(0, 'rgba(8,8,30,0)'); gd.addColorStop(1, 'rgba(8,8,30,0.82)');
    ctx.fillStyle = gd; ctx.fillRect(0, h * 0.6, w, h * 0.4);
    txt(ctx, 'BE ANYONE.', w / 2, h * 0.795, { gr: w * 0.17, fam: CI.serif, gew: 500, farbe: tinte, alpha: sm(0.5, 1.6, t), maxB: w * 0.88 });
    txt(ctx, 'LEAVE YOUR OLD SELF', w / 2, h * 0.855, { gr: u, fam: CI.sans, gew: 400, lauf: 0.24, farbe: tinte, alpha: sm(1.6, 2.8, t), maxB: w * 0.86 });
    txt(ctx, 'BEHIND.', w / 2, h * 0.855 + u * 1.45, { gr: u, fam: CI.sans, gew: 400, lauf: 0.24, farbe: tinte, alpha: sm(2, 3.2, t) });
    marke(ctx, w / 2, h * 0.955, w * 0.05, CI.champagner, { alpha: sm(2.8, 3.8, t) });
  } else {
    const gd = ctx.createLinearGradient(w * 0.4, 0, w * 0.6, 0);
    gd.addColorStop(0, 'rgba(8,8,30,0)'); gd.addColorStop(1, 'rgba(8,8,30,0.6)');
    ctx.fillStyle = gd; ctx.fillRect(w * 0.4, 0, w * 0.6, h);
    txt(ctx, 'BE ANYONE.', w * 0.73, h * 0.46, { gr: m * 0.17, fam: CI.serif, gew: 500, farbe: tinte, alpha: sm(0.5, 1.6, t), maxB: w * 0.46 });
    txt(ctx, 'LEAVE YOUR OLD SELF', w * 0.73, h * 0.6, { gr: u, fam: CI.sans, gew: 400, lauf: 0.24, farbe: tinte, alpha: sm(1.6, 2.8, t), maxB: w * 0.46 });
    txt(ctx, 'BEHIND.', w * 0.73, h * 0.6 + u * 1.45, { gr: u, fam: CI.sans, gew: 400, lauf: 0.24, farbe: tinte, alpha: sm(2, 3.2, t) });
    marke(ctx, w * 0.73, h * 0.88, m * 0.045, CI.champagner, { alpha: sm(2.8, 3.8, t) });
  }
  blende(ctx, f);
}
const ZEICHEN = '█▓▒░#%&@';
function idCode(ctx, f) {
  const P = idPlan(f), { L, q, S, cx, cy } = P, { w, h, m, u } = L, t = f.t, p = f.reveal;
  codeGrund(ctx, f);
  const lw = Math.max(1, m / 450);
  const p0 = sm(0, 0.5, p), p1 = sm(0.2, 0.65, p), p2 = sm(0.5, 1, p);
  const hw = S * q.kw, hh = S * q.kh, ys = cy + hh * 1.28;
  ctx.globalAlpha = p0;
  ctx.lineWidth = lw; ctx.strokeStyle = cyanA(0.35);
  haarPfad(ctx, cx, cy - hh * 0.1, hw, hh, q); ctx.stroke();
  schulterPfad(ctx, cx, ys, S, q.sw * 0.5, P.unten); ctx.stroke();
  kopfPfad(ctx, cx, cy, hw, hh, q.kf); ctx.fillStyle = '#00090d'; ctx.fill();
  ctx.strokeStyle = CI.cyan; ctx.lineWidth = lw * 1.5; ctx.stroke();
  // Gesichtsnetz: Längen- und Breitenlinien
  ctx.save(); ctx.clip();
  ctx.strokeStyle = cyanA(0.3); ctx.lineWidth = lw;
  ctx.beginPath();
  for (let i = -3; i <= 3; i++) { ctx.moveTo(cx + i * hw * 0.1, cy - hh * 1.1); ctx.quadraticCurveTo(cx + i * hw * 0.42, cy, cx + i * hw * 0.1, cy + hh * 1.05); }
  for (let j = -3; j <= 4; j++) { const y = cy + j * hh * 0.24; ctx.moveTo(cx - hw, y); ctx.quadraticCurveTo(cx, y + hh * 0.1, cx + hw, y); }
  ctx.stroke();
  ctx.fillStyle = CI.weissCode;
  for (let i = -3; i <= 3; i++) for (let j = -3; j <= 4; j++) {
    const y0 = cy + j * hh * 0.24, s = (y0 - (cy - hh * 1.1)) / (hh * 2.15);
    const x = cx + i * hw * (0.1 + 0.64 * s * (1 - s) * 2 * 0.5 * 2);
    ctx.fillRect(x - 1.5, y0 + hh * 0.05 * (1 - Math.abs(i) / 3) - 1.5, 3, 3);
  }
  ctx.restore();
  // Visier = Abtastbalken
  const vy = cy - hh * 0.2, vh = hh * 0.36, vb = hw * 2.22;
  ctx.fillStyle = 'rgba(0,10,14,0.9)'; rundR(ctx, cx - vb / 2, vy - vh / 2, vb, vh, vh * 0.45); ctx.fill();
  ctx.strokeStyle = CI.weissCode; ctx.lineWidth = lw * 1.5; ctx.stroke();
  const sxx = cx + Math.sin(t * 1.4) * vb * 0.4;
  glut(ctx, sxx, vy, vh * 1.1, 0.9); ctx.fillStyle = CI.weissCode; ctx.fillRect(sxx - lw, vy - vh * 0.4, lw * 2, vh * 0.8);
  ctx.globalAlpha = 1;
  // Datensatz: Name wird überschrieben
  const wechsel = q.k > 0.02 && q.k < 0.98;
  let name = 'USER_' + String(4120 + (q.nr % 4) * 173);
  if (wechsel) { let s = ''; for (let i = 0; i < 9; i++) s += ZEICHEN[Math.floor(rnd(i * 3 + Math.floor(t * 8)) * ZEICHEN.length)]; name = s; }
  const verk = String(14 + q.nr * 3);
  if (L.band) {
    kv(ctx, w * 0.13, h * 0.42, 'IDENTITY_REWRITE ·', name, { gr: h * 0.23, p: p1, hell: true, maxB: w * 0.3 });
    kv(ctx, w * 0.13, h * 0.8, 'OLD SELF', 'ARCHIVED · SOLD ×' + verk, { gr: h * 0.23, p: p1, hell: true, maxB: w * 0.3 });
    kv(ctx, w * 0.7, h * 0.66, 'TRUE OBJECTIVE', 'PROFILE_MONETIZATION', { gr: h * 0.34, p: p2, aus: 'm', rot: true, maxB: w * 0.5 });
  } else if (L.hoch) {
    txt(ctx, tippe('IDENTITY_REWRITE', p1 * 2), w / 2, h * 0.055, { gr: w * 0.08, fam: CI.mono, gew: 600, farbe: CI.cyan, maxB: w * 0.86 });
    kv(ctx, w / 2, h * 0.695, 'RECORD', name, { gr: u * 1.05, p: p1, aus: 'm', hell: true });
    kv(ctx, w / 2, h * 0.695 + u * 1.6, 'OLD SELF', 'ARCHIVED', { gr: u * 1.05, p: p1, aus: 'm', hell: true });
    kv(ctx, w / 2, h * 0.695 + u * 3.2, 'SOLD TO', verk + ' BUYERS', { gr: u * 1.05, p: p2, aus: 'm', hell: true });
    txt(ctx, tippe('PROFILE_', p2 * 2 - 0.4), w / 2, h * 0.89, { gr: w * 0.115, fam: CI.mono, gew: 600, farbe: CI.rot });
    txt(ctx, tippe('MONETIZATION', p2 * 2 - 0.8), w / 2, h * 0.89 + w * 0.125, { gr: w * 0.115, fam: CI.mono, gew: 600, farbe: CI.rot, maxB: w * 0.88 });
  } else {
    const x = w * 0.73, bmax = w * 0.46;
    txt(ctx, tippe('IDENTITY_REWRITE', p1 * 2), x, h * 0.2, { gr: m * 0.075, fam: CI.mono, gew: 600, farbe: CI.cyan, maxB: bmax });
    txt(ctx, tippe('PROFILE_', p2 * 2 - 0.4), x, h * 0.4, { gr: m * 0.105, fam: CI.mono, gew: 600, farbe: CI.rot, maxB: bmax });
    txt(ctx, tippe('MONETIZATION', p2 * 2 - 0.8), x, h * 0.4 + m * 0.12, { gr: m * 0.105, fam: CI.mono, gew: 600, farbe: CI.rot, maxB: bmax });
    kv(ctx, x, h * 0.72, 'RECORD', name, { gr: u * 1.05, p: p1, aus: 'm', hell: true, maxB: bmax });
    kv(ctx, x, h * 0.72 + u * 1.6, 'OLD SELF', 'ARCHIVED', { gr: u * 1.05, p: p1, aus: 'm', hell: true, maxB: bmax });
    kv(ctx, x, h * 0.72 + u * 3.2, 'SOLD TO', verk + ' BUYERS', { gr: u * 1.05, p: p2, aus: 'm', hell: true, maxB: bmax });
  }
  blende(ctx, f);
}
export const identitaet = { vr: idVR, code: idCode };
