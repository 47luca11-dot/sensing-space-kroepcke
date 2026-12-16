// HALCYON-Kampagnen Teil 1 (2026-12-15): launch (Produkt-Enthüllung), kapsel, immunitaet, takeover.
// Jede Kampagne: vr(ctx,f) = schöne Oberfläche, code(ctx,f) = was dahinter wirklich läuft. Vertrag: siehe werbung_kampagnen.js.
import {
  CI, TAU, clamp, lerp, sm, eo, eio, fen, huell, rnd, rgba, cyanA, rotA, perlA, goldA, zahl, tippe, lay, lager,
  txt, txtB, passGr, halo, marke, blende, brille, brilleCode, glut, codeGrund, kv, haar, ziel, rundR, verlauf, schein,
} from './werbung_kampagnen_basis.js';

// =====================================================================================================
// LAUNCH – "REALITY 2.0 — UPGRADE YOUR EXISTENCE."
// Ablauf: A (0–3,2 s) Headset taucht im Kantenlicht aus dem Dunkel auf · B (3,2–9 s) Bühne aus Licht, Mitte bleibt
// frei (dort kann das echte 3D-Headset schweben) · C (ab 9 s) heller Morgen, großer Satz.
// =====================================================================================================
function launchPlan(f) {
  const L = lay(f), { w, h, m } = L, t = f.t;
  const c = sm(8.6, 10.2, t);           // 0 = Nacht/Bühne, 1 = heller Schluss
  const P = { L, c, d: sm(2.4, 6, t) };
  if (L.band) {
    P.hx = h * 1.5; P.hy = h * 0.56; P.hR = h * 0.6; P.hA = sm(0.3, 1.6, t);
    P.gier = Math.sin(t * 0.45) * 0.42;
    P.rx = P.hx; P.ry = h * 0.5; P.rr = h * 0.42;
  } else if (L.hoch) {
    const k = eio((t - 8.4) / 2);
    P.hx = w / 2; P.hy = lerp(h * 0.43, h * 0.2, k); P.hR = lerp(w * 0.43, w * 0.36, k);
    P.hA = sm(0.3, 1.6, t) * (1 - sm(2.7, 3.5, t)) + sm(9.2, 10.4, t);
    P.gier = t < 6 ? lerp(-0.46, 0.12, eio(t / 3.6)) : 0.12 + Math.sin((t - 9) * 0.4) * 0.3;
    P.rx = w / 2; P.ry = h * 0.43; P.rr = w * 0.36;
  } else {
    const k = eio((t - 8.4) / 2);
    P.hx = w / 2; P.hy = lerp(h * 0.5, h * 0.25, k); P.hR = lerp(m * 0.47, m * 0.25, k);
    P.hA = sm(0.3, 1.6, t) * (1 - sm(2.7, 3.5, t)) + sm(9.2, 10.4, t);
    P.gier = t < 6 ? lerp(-0.46, 0.12, eio(t / 3.6)) : 0.12 + Math.sin((t - 9) * 0.4) * 0.3;
    P.rx = w / 2; P.ry = h * 0.47; P.rr = m * 0.3;
  }
  P.hA = clamp(P.hA);
  return P;
}

function launchVR(ctx, f) {
  const P = launchPlan(f), { L, c, d } = P, { w, h, m, u } = L, t = f.t;
  // Himmel: Nacht → Dämmerung → Perlweiß
  verlauf(ctx, f, [[0, '#020308'], [1, '#0a1338']]);
  if (d > 0.01 && c < 0.99) {
    ctx.globalAlpha = d;
    const g = ctx.createLinearGradient(0, 0, 0, h);
    g.addColorStop(0, '#0b1640'); g.addColorStop(0.55, '#3b2c78'); g.addColorStop(0.86, '#c7799a'); g.addColorStop(1, '#ffb27c');
    ctx.fillStyle = g; ctx.fillRect(0, 0, w, h);
    ctx.globalAlpha = 1;
  }
  if (c > 0.01) {
    ctx.globalAlpha = c;
    const g = ctx.createLinearGradient(0, 0, 0, h);
    g.addColorStop(0, '#f6f3ec'); g.addColorStop(0.6, '#f1e9dc'); g.addColorStop(1, '#ecd2c4');
    ctx.fillStyle = g; ctx.fillRect(0, 0, w, h);
    ctx.globalAlpha = 1;
  }
  const dunkel = 1 - c;
  // Bühne aus Licht: Schein + feine Ringe, die langsam atmen
  const bA = sm(1.6, 4.2, t) * dunkel;
  if (bA > 0.01) {
    const rr = P.rr * (1 + Math.sin(t * 0.5) * 0.02);
    schein(ctx, P.rx, P.ry, rr * 2.6, rgba(255, 214, 190, 0.42 * bA), 'rgba(255,200,180,0)');
    schein(ctx, P.rx, P.ry + rr * 1.15, rr * 2.2, rgba(255, 170, 120, 0.5 * bA * d), 'rgba(255,160,110,0)', 1.6, 0.22);
    ctx.lineWidth = Math.max(1, m / 420);
    for (let i = 0; i < 3; i++) {
      const ph = ((t * 0.07 + i / 3) % 1);
      ctx.strokeStyle = perlA(0.38 * bA * (1 - ph) * sm(0, 0.15, ph));
      ctx.beginPath(); ctx.arc(P.rx, P.ry, rr * (1 + ph * 1.5), 0, TAU); ctx.stroke();
    }
    if (!L.band) {
      ctx.strokeStyle = perlA(0.75 * bA * sm(3.0, 4.4, t)); ctx.lineWidth = Math.max(1.2, m / 300);
      const a0 = -Math.PI / 2 + t * 0.12, auf = eio((t - 3) / 2.2);
      ctx.beginPath(); ctx.arc(P.rx, P.ry, rr, a0, a0 + TAU * auf); ctx.stroke();
      ctx.beginPath(); ctx.ellipse(P.rx, P.ry - rr * 1.02, rr * 0.5, rr * 0.11, 0, 0, TAU * auf); ctx.stroke();
    }
  }
  // Auftritt: violettes Gegenlicht und eine Lichtlinie, die sich hinter dem Headset öffnet
  const aA = P.hA * dunkel * (1 - sm(2.6, 3.6, t));
  if (aA > 0.01 && !L.band) {
    schein(ctx, P.hx, P.hy, P.hR * 1.9, rgba(120, 90, 255, 0.34 * aA), 'rgba(90,60,220,0)', 1, 0.7);
    const b = P.hR * 2.6 * eio(t / 2.6), yl = P.hy + P.hR * 0.62;
    const gl = ctx.createLinearGradient(P.hx - b, 0, P.hx + b, 0);
    gl.addColorStop(0, 'rgba(255,240,220,0)'); gl.addColorStop(0.5, rgba(255, 240, 220, 0.85 * aA)); gl.addColorStop(1, 'rgba(255,240,220,0)');
    ctx.fillStyle = gl; ctx.fillRect(P.hx - b, yl, b * 2, Math.max(1.5, m / 300));
    schein(ctx, P.hx, yl, P.hR * 1.5, rgba(255, 200, 170, 0.3 * aA), 'rgba(255,200,170,0)', 1, 0.12);
  }
  // Headset
  if (P.hA > 0.01) {
    if (c > 0.3) schein(ctx, P.hx, P.hy + P.hR * 0.62, P.hR * 1.2, rgba(40, 30, 80, 0.28 * c * P.hA), 'rgba(40,30,80,0)', 1, 0.16);
    brille(ctx, P.hx, P.hy, P.hR, P.gier, { alpha: P.hA, licht: L.band ? 0.9 : lerp(sm(0.5, 2.4, t), 1, c), streif: (t * 0.16) % 1.4 - 0.2, warm: d });
  }
  const tinte = c > 0.5 ? CI.ultramarin : CI.perl;
  if (L.band) {
    const aB = fen(t, 1.2, 9.2, 0.8, 0.7), aC = sm(9.4, 10.4, t);
    txt(ctx, CI.produkt, w * 0.46, h * 0.68, { gr: h * 0.5, fam: CI.sans, gew: 300, lauf: 0.42, farbe: CI.perl, alpha: aB, maxB: w * 0.48 });
    txt(ctx, 'UPGRADE YOUR EXISTENCE.', w * 0.46, h * 0.7, { gr: h * 0.6, fam: CI.serif, gew: 500, lauf: 0.02, farbe: CI.ultramarin, alpha: aC, maxB: w * 0.5 });
    marke(ctx, w - L.r, h * 0.63, h * 0.25, tinte, { aus: 'r', alpha: sm(0.8, 2, t) });
  } else if (L.hoch) {
    const aB = fen(t, 4.0, 9.0, 1.0, 0.7);
    marke(ctx, w / 2, h * 0.115, w * 0.062, CI.perl, { stapel: true, alpha: fen(t, 3.4, 9.0, 1, 0.7) });
    txt(ctx, CI.wort1, w / 2, h * 0.8, { gr: w * 0.12, fam: CI.sans, gew: 300, lauf: 0.5, farbe: CI.perl, alpha: aB });
    txt(ctx, CI.wort2, w / 2, h * 0.9, { gr: w * 0.17, fam: CI.serif, gew: 400, lauf: 0.1, farbe: CI.champagner, alpha: fen(t, 4.6, 9.0, 1.0, 0.7) });
    // Schluss
    const zs = ['UPGRADE', 'YOUR', 'EXISTENCE.'];
    const gr = passGr(ctx, zs, { gr: w * 0.2, fam: CI.serif, gew: 500 }, w * 0.86);
    for (let i = 0; i < 3; i++) {
      const a = sm(9.8 + i * 0.35, 10.9 + i * 0.35, t);
      txt(ctx, zs[i], w / 2, h * 0.47 + i * gr * 1.08 + (1 - a) * u * 0.6, { gr, fam: CI.serif, gew: 500, farbe: CI.ultramarin, alpha: a });
    }
    txt(ctx, CI.produkt, w / 2, h * 0.83, { gr: w * 0.062, fam: CI.sans, gew: 400, lauf: 0.5, farbe: '#7a5a3a', alpha: sm(11.2, 12.2, t) });
    marke(ctx, w / 2, h * 0.925, w * 0.058, CI.ultramarin, { alpha: sm(11.6, 12.6, t) });
  } else {
    marke(ctx, w / 2, h * 0.125, m * 0.05, CI.perl, { alpha: fen(t, 3.4, 9.0, 1, 0.7) });
    txt(ctx, CI.produkt, w / 2, h * 0.9, { gr: m * 0.085, fam: CI.sans, gew: 300, lauf: 0.55, farbe: CI.perl, alpha: fen(t, 4.0, 9.0, 1.0, 0.7), maxB: w * 0.8 });
    const a = sm(9.8, 11, t);
    txt(ctx, 'UPGRADE YOUR EXISTENCE.', w / 2, h * 0.66 + (1 - a) * u * 0.5, { gr: m * 0.15, fam: CI.serif, gew: 500, farbe: CI.ultramarin, alpha: a, maxB: w * 0.88 });
    txt(ctx, CI.produkt, w / 2, h * 0.79, { gr: m * 0.05, fam: CI.sans, gew: 400, lauf: 0.55, farbe: '#7a5a3a', alpha: sm(10.8, 11.8, t) });
    marke(ctx, w / 2, h * 0.92, m * 0.048, CI.ultramarin, { alpha: sm(11.2, 12.2, t) });
  }
  blende(ctx, f);
}

function launchCode(ctx, f) {
  const P = launchPlan(f), { L, c } = P, { w, h, m, u } = L, t = f.t, p = f.reveal;
  codeGrund(ctx, f);
  const lw = Math.max(1, m / 420);
  // Bühne → Zielring; Blickvektoren zu den erfassten Personen
  const bA = sm(1.6, 4.2, t) * (1 - c) * sm(0.1, 0.5, p);
  if (bA > 0.01 && !L.band) {
    ctx.globalAlpha = bA;
    ziel(ctx, P.rx, P.ry, P.rr, cyanA(0.7), lw);
    ctx.setLineDash([m * 0.012, m * 0.018]);
    ctx.strokeStyle = cyanA(0.3); ctx.beginPath(); ctx.arc(P.rx, P.ry, P.rr * 1.25, t * 0.1, t * 0.1 + TAU); ctx.stroke();
    ctx.setLineDash([]);
    const n = 6;
    for (let i = 0; i < n; i++) {
      const seite = i < n / 2 ? -1 : 1, j = i % (n / 2);
      const px = L.hoch ? w * (0.16 + 0.34 * j) : P.rx + seite * (P.rr * 1.6 + (w / 2 - P.rr * 1.6) * (0.3 + 0.28 * j) * 0.9);
      const py = L.hoch ? P.ry + seite * (P.rr * 1.32 + rnd(i) * h * 0.02) : h * (0.3 + 0.2 * j) + Math.sin(t * 0.4 + i) * h * 0.015;
      const k = sm(0.2 + i * 0.06, 0.6 + i * 0.06, p);
      const a = Math.atan2(py - P.ry, px - P.rx);
      const x0 = P.rx + Math.cos(a) * P.rr, y0 = P.ry + Math.sin(a) * P.rr;
      haar(ctx, x0, y0, lerp(x0, px, k), lerp(y0, py, k), cyanA(0.4), lw);
      if (k > 0.95) { ziel(ctx, px, py, m * 0.018, cyanA(0.9), lw); glut(ctx, px, py, m * 0.035, 0.8); }
      // Datenpunkt läuft zur Mitte
      const q = ((t * 0.3 + i * 0.21) % 1);
      ctx.fillStyle = CI.weissCode; ctx.fillRect(lerp(px, x0, q) - 1.5, lerp(py, y0, q) - 1.5, 3, 3);
    }
    ctx.globalAlpha = 1;
  }
  if (P.hA > 0.01) brilleCode(ctx, P.hx, P.hy, P.hR, P.gier, p, t, { alpha: P.hA, kegel: L.band ? 0.9 : 1.5 });
  const p1 = sm(0.15, 0.55, p), p2 = sm(0.45, 1, p);
  if (L.band) {
    kv(ctx, w * 0.17, h * 0.42, 'CAMPAIGN', CI.produkt, { gr: h * 0.22, p: p1 });
    kv(ctx, w * 0.17, h * 0.8, 'PHASE', 'DEPLOYMENT', { gr: h * 0.22, p: p1, hell: true });
    kv(ctx, w * 0.42, h * 0.66, 'TRUE OBJECTIVE', 'BEHAVIORAL CONTROL', { gr: h * 0.4, p: p2, rot: true, maxB: w * 0.54 });
  } else if (L.hoch) {
    kv(ctx, w / 2, h * 0.065, 'CAMPAIGN', CI.produkt, { gr: u * 1.05, p: p1, aus: 'm' });
    kv(ctx, w / 2, h * 0.065 + u * 1.5, 'PHASE', 'DEPLOYMENT', { gr: u * 1.05, p: p1, aus: 'm', hell: true });
    const y = lerp(h * 0.86, h * 0.62, c);
    txt(ctx, tippe('TRUE OBJECTIVE', p2 * 2), w / 2, y - w * 0.2, { gr: u, fam: CI.mono, lauf: 0.1, farbe: cyanA(0.65) });
    txt(ctx, tippe('BEHAVIORAL', p2 * 2 - 0.5), w / 2, y - w * 0.07, { gr: w * 0.125, fam: CI.mono, gew: 600, farbe: CI.rot });
    txt(ctx, tippe('CONTROL', p2 * 2 - 1), w / 2, y + w * 0.07, { gr: w * 0.125, fam: CI.mono, gew: 600, farbe: CI.rot });
  } else {
    kv(ctx, L.r, h * 0.13, 'CAMPAIGN', CI.produkt, { gr: u * 1.05, p: p1 });
    kv(ctx, w - L.r, h * 0.13, 'PHASE', 'DEPLOYMENT', { gr: u * 1.05, p: p1, aus: 'r', hell: true });
    const y = lerp(h * 0.9, h * 0.7, c);
    txt(ctx, tippe('TRUE OBJECTIVE', p2 * 2), w / 2, y - m * 0.115, { gr: u, fam: CI.mono, lauf: 0.1, farbe: cyanA(0.65) });
    txt(ctx, tippe('BEHAVIORAL CONTROL', p2 * 2 - 0.6), w / 2, y, { gr: m * 0.1, fam: CI.mono, gew: 600, lauf: 0.04, farbe: CI.rot, maxB: w * 0.86 });
  }
  blende(ctx, f);
}

export const launch = { vr: launchVR, code: launchCode };

// =====================================================================================================
// KAPSEL – "YOUR CAPSULE IS SMALL. YOUR WORLD DOESN'T HAVE TO BE."
// VR: ein kleines Kapselfenster öffnet sich zu einer endlosen Halle mit Abendhorizont (Zentralperspektive).
// Code: dieselbe Perspektive – die Wände bestehen aus lauter gleichen, belegten Kapseln.
// =====================================================================================================
function kapselPlan(f) {
  const L = lay(f), { w, h } = L, t = f.t;
  const P = { L };
  P.vx = w / 2; P.vy = L.band ? h * 0.82 : L.hoch ? h * 0.4 : h * 0.46;
  P.auf = eio((t - 1.8) / 2.8);                        // 0 = Kapselfenster klein, 1 = ganze Welt
  P.fw = L.band ? h * 1.1 : L.m * 0.34; P.fh = L.band ? h * 0.3 : L.m * 0.2; // Fenstergröße der Kapsel
  P.A = L.band ? w * 0.5 : w * 0.62;                   // halbe Hallenbreite in Bildpunkten bei Tiefe 1
  P.Bo = P.vy * 1.25; P.Bu = (h - P.vy) * 1.05;        // Decke / Boden bei Tiefe 1
  return P;
}
function kapselVR(ctx, f) {
  const P = kapselPlan(f), { L, vx, vy } = P, { w, h, m, u } = L, t = f.t;
  // Himmel
  let g = ctx.createLinearGradient(0, 0, 0, vy);
  g.addColorStop(0, '#0b1640'); g.addColorStop(0.5, '#4a3285'); g.addColorStop(0.85, '#e88f8a'); g.addColorStop(1, '#ffc48a');
  ctx.globalAlpha = 1; ctx.fillStyle = g; ctx.fillRect(0, 0, w, vy + 1);
  // Boden: polierter Stein, spiegelt den Himmel
  g = ctx.createLinearGradient(0, vy, 0, h);
  g.addColorStop(0, '#f0a37e'); g.addColorStop(0.12, '#8a4f6e'); g.addColorStop(0.5, '#2a1c4c'); g.addColorStop(1, '#0a0d24');
  ctx.fillStyle = g; ctx.fillRect(0, vy, w, h - vy);
  // Sonne am Fluchtpunkt
  const sr = (L.band ? h * 1.4 : m * 0.55) * (1 + Math.sin(t * 0.4) * 0.03);
  schein(ctx, vx, vy, sr, 'rgba(255,236,200,0.95)', 'rgba(255,170,120,0)');
  schein(ctx, vx, vy, sr * 1.6, 'rgba(255,200,150,0.5)', 'rgba(255,170,120,0)', 2.4, 0.12);
  ctx.fillStyle = '#fff6e4'; ctx.beginPath(); ctx.arc(vx, vy, sr * 0.085, Math.PI, TAU); ctx.fill();
  // ferne Stadt am Horizont
  ctx.drawImage(lager(`kst${w}x${h}`, w, Math.ceil(m * 0.08), (c, cw, ch) => {
    c.fillStyle = 'rgba(60,34,84,0.75)';
    const n = Math.round(cw / (m * 0.022));
    for (let i = 0; i < n; i++) {
      const x = i / n * cw, d = Math.abs(i / n - 0.5) * 2;
      const hh = ch * (0.15 + rnd(i) * 0.8 * (0.25 + d * 0.75));
      if (d > 0.06) c.fillRect(x, ch - hh, cw / n * (0.5 + rnd(i + 9) * 0.4), hh);
    }
  }), 0, vy - Math.ceil(m * 0.08) + 1);
  // Bodenfugen: laufen auf den Betrachter zu
  ctx.lineWidth = Math.max(1, m / 500);
  ctx.strokeStyle = 'rgba(255,220,200,0.16)';
  ctx.beginPath();
  for (let i = -6; i <= 6; i++) { ctx.moveTo(vx, vy); ctx.lineTo(vx + i * P.A * 0.45, h); }
  const lauf = (t * 0.12) % 1;
  for (let k = 0; k < 9; k++) { const z = 1 + (k - lauf) * 0.55; if (z < 0.9) continue; const y = vy + P.Bu / z; ctx.moveTo(0, y); ctx.lineTo(w, y); }
  ctx.stroke();
  // Pfeiler links und rechts, in die Tiefe gestaffelt (von hinten nach vorn)
  if (!L.band) {
    for (let k = 7; k >= 0; k--) {
      const z = 0.92 + (k - lauf) * 0.55; if (z < 0.6) continue;
      const x = P.A / z, bw = P.A * 0.15 / z, yo = vy - P.Bo / z, yu = vy + P.Bu / z;
      const nah = clamp(1.25 - z * 0.22);
      for (const s of [-1, 1]) {
        const x0 = vx + s * x;
        g = ctx.createLinearGradient(x0, 0, x0 + s * bw, 0);
        g.addColorStop(0, rgba(255, 214, 170, 1)); g.addColorStop(0.1, rgba(214, 140, 130, 1)); g.addColorStop(0.35, rgba(92, 58, 110, 1)); g.addColorStop(1, '#1a1238');
        ctx.fillStyle = g; ctx.fillRect(Math.min(x0, x0 + s * bw), yo, bw, yu - yo);
        // Spiegelung im Boden
        ctx.fillStyle = rgba(16, 12, 40, 0.35); ctx.fillRect(Math.min(x0, x0 + s * bw), yu, bw, (yu - vy) * 0.6);
      }
    }
    // Decke: dunkler Überhang
    g = ctx.createLinearGradient(0, 0, 0, vy * 0.5);
    g.addColorStop(0, 'rgba(6,8,24,0.85)'); g.addColorStop(1, 'rgba(6,8,24,0)');
    ctx.fillStyle = g; ctx.fillRect(0, 0, w, vy * 0.5);
  }
  // ruhige dunkle Zone unten, damit die Schrift trägt
  if (!L.band) {
    g = ctx.createLinearGradient(0, h * 0.55, 0, h);
    g.addColorStop(0, 'rgba(8,8,26,0)'); g.addColorStop(0.5, 'rgba(8,8,26,0.62)'); g.addColorStop(1, 'rgba(8,8,26,0.9)');
    ctx.fillStyle = g; ctx.fillRect(0, h * 0.55, w, h * 0.45);
  }
  // Kapselwand mit Fenster: am Anfang sieht man nur einen kleinen Ausschnitt
  if (P.auf < 0.995) {
    const fw = lerp(P.fw, w * 1.05, P.auf), fh = lerp(P.fh, h * 1.3, P.auf);
    const x0 = vx - fw / 2, y0 = vy - fh / 2;
    ctx.fillStyle = '#07080d';
    ctx.fillRect(0, 0, w, Math.max(0, y0)); ctx.fillRect(0, y0 + fh, w, Math.max(0, h - y0 - fh));
    ctx.fillRect(0, y0, Math.max(0, x0), fh); ctx.fillRect(x0 + fw, y0, Math.max(0, w - x0 - fw), fh);
    ctx.strokeStyle = rgba(255, 210, 170, 0.5 * (1 - P.auf)); ctx.lineWidth = Math.max(1.5, m / 220);
    ctx.strokeRect(x0, y0, fw, fh);
  }
  // Text
  const a1 = fen(t, 0.5, 3.6, 0.8, 0.8), a2 = sm(4.2, 5.4, t);
  if (L.band) {
    txt(ctx, 'YOUR CAPSULE IS SMALL.', w * 0.5, h * 0.3, { gr: h * 0.24, fam: CI.sans, gew: 400, lauf: 0.3, farbe: CI.perl, alpha: a1 });
    txt(ctx, "YOUR WORLD DOESN'T HAVE TO BE.", w * 0.46, h * 0.6, { gr: h * 0.5, fam: CI.serif, gew: 500, farbe: CI.perl, alpha: a2, maxB: w * 0.56 });
    marke(ctx, w - L.r, h * 0.63, h * 0.25, CI.perl, { aus: 'r', alpha: a2 });
  } else if (L.hoch) {
    txt(ctx, 'YOUR CAPSULE', w / 2, h * 0.68, { gr: w * 0.1, fam: CI.serif, gew: 400, lauf: 0.06, farbe: CI.perl, alpha: a1 });
    txt(ctx, 'IS SMALL.', w / 2, h * 0.68 + w * 0.13, { gr: w * 0.1, fam: CI.serif, gew: 400, lauf: 0.06, farbe: CI.perl, alpha: a1 });
    const zs = ['YOUR WORLD', "DOESN'T", 'HAVE TO BE.'];
    const gr = passGr(ctx, zs, { gr: w * 0.155, fam: CI.serif, gew: 500 }, w * 0.86);
    for (let i = 0; i < 3; i++) {
      const a = sm(4.2 + i * 0.4, 5.3 + i * 0.4, t);
      txt(ctx, zs[i], w / 2, h * 0.655 + i * gr * 1.1 + (1 - a) * u * 0.5, { gr, fam: CI.serif, gew: 500, kursiv: i === 1, farbe: CI.perl, alpha: a });
    }
    marke(ctx, w / 2, h * 0.945, w * 0.055, CI.champagner, { alpha: sm(6, 7, t) });
  } else {
    txt(ctx, 'YOUR CAPSULE IS SMALL.', w / 2, h * 0.84, { gr: m * 0.085, fam: CI.serif, gew: 400, lauf: 0.06, farbe: CI.perl, alpha: a1, maxB: w * 0.86 });
    txt(ctx, 'YOUR WORLD', w / 2, h * 0.7 + (1 - a2) * u * 0.5, { gr: m * 0.085, fam: CI.sans, gew: 300, lauf: 0.5, farbe: CI.perl, alpha: a2 });
    const a3 = sm(4.8, 6, t);
    txt(ctx, "DOESN'T HAVE TO BE.", w / 2, h * 0.86 + (1 - a3) * u * 0.5, { gr: m * 0.14, fam: CI.serif, gew: 500, kursiv: false, farbe: CI.perl, alpha: a3, maxB: w * 0.86 });
    marke(ctx, w / 2, h * 0.115, m * 0.045, CI.perl, { alpha: sm(6, 7, t) });
  }
  blende(ctx, f);
}
function kapselCode(ctx, f) {
  const P = kapselPlan(f), { L, vx, vy } = P, { w, h, m, u } = L, t = f.t, p = f.reveal;
  codeGrund(ctx, f);
  const lw = Math.max(1, m / 450);
  const pg = sm(0.05, 0.7, p);
  // Kapsel-Raster auf beiden Wänden: Reihen (Strahlen zum Fluchtpunkt) × Tiefe
  const R = L.band ? 2 : 5, zN = 0.8, zF = lerp(zN, L.band ? 9 : 7.5, pg);
  const lauf = (t * 0.08) % 1, dz = 0.55;
  const yw = (j) => (j < 0 ? j / R * P.Bo : j / R * P.Bu);     // Welt-Höhe der Reihe j (−R..R)
  ctx.strokeStyle = cyanA(0.34); ctx.lineWidth = lw;
  ctx.beginPath();
  for (const s of [-1, 1]) {
    for (let j = -R; j <= R; j++) {
      ctx.moveTo(vx + s * P.A / zN, vy + yw(j) / zN); ctx.lineTo(vx + s * P.A / zF, vy + yw(j) / zF);
    }
    for (let k = 0; k < 14; k++) {
      const z = zN + (k - lauf) * dz; if (z < zN || z > zF) continue;
      const x = vx + s * P.A / z; ctx.moveTo(x, vy - P.Bo / z); ctx.lineTo(x, vy + P.Bu / z);
    }
  }
  ctx.stroke();
  // ein Bewohner je Kapsel
  for (const s of [-1, 1]) for (let k = 0; k < 13; k++) {
    const z = zN + (k + 0.5 - lauf) * dz; if (z < zN + 0.1 || z > zF) continue;
    const id = k + Math.floor(t * 0.08) + (s > 0 ? 100 : 0);
    for (let j = -R; j < R; j++) {
      const x = vx + s * P.A / z, y = vy + (yw(j) + yw(j + 1)) / 2 / z;
      const d = clamp(m * 0.014 / z, 1.5, m * 0.012);
      const hell = rnd(id * 7 + j) > 0.75;
      ctx.fillStyle = hell ? CI.weissCode : cyanA(0.75);
      ctx.fillRect(x - d / 2, y - d / 2, d, d);
    }
  }
  // Mittelachse + die eigene Kapsel (das kleine Fenster vom Anfang)
  haar(ctx, vx, vy, vx, lerp(vy, h, pg), cyanA(0.18), lw);
  const k2 = sm(0.3, 0.8, p);
  if (k2 > 0.01) {
    ctx.globalAlpha = k2;
    ctx.strokeStyle = CI.weissCode; ctx.lineWidth = lw * 1.6;
    ctx.strokeRect(vx - P.fw / 2, vy - P.fh / 2, P.fw, P.fh);
    glut(ctx, vx, vy, P.fh * 0.5, 0.6 + Math.sin(t * 2.2) * 0.25);
    ctx.fillStyle = CI.weissCode; ctx.fillRect(vx - 2.5, vy - 2.5, 5, 5);
    ctx.globalAlpha = 1;
  }
  const p1 = sm(0.2, 0.6, p), p2 = sm(0.5, 1, p);
  const belegt = (99.1 + Math.sin(t * 0.3) * 0.05).toFixed(1) + '%';
  if (L.band) {
    kv(ctx, L.r, h * 0.42, 'PHYSICAL', 'CONFINEMENT', { gr: h * 0.22, p: p1 });
    kv(ctx, L.r, h * 0.78, 'UNIT', '4.2 m²', { gr: h * 0.22, p: p1, hell: true });
    kv(ctx, w - L.r, h * 0.42, 'OCCUPANCY', belegt, { gr: h * 0.22, p: p1, aus: 'r', hell: true });
    kv(ctx, w - L.r, h * 0.78, 'TRUE OBJECTIVE', 'VIRTUAL COMPENSATION', { gr: h * 0.24, p: p2, rot: true, aus: 'r' });
  } else if (L.hoch) {
    txt(ctx, tippe('PHYSICAL', p1 * 2), w / 2, h * 0.085, { gr: w * 0.09, fam: CI.mono, gew: 600, lauf: 0.12, farbe: CI.cyan });
    txt(ctx, tippe('CONFINEMENT', p1 * 2 - 0.6), w / 2, h * 0.085 + w * 0.11, { gr: w * 0.09, fam: CI.mono, gew: 600, lauf: 0.12, farbe: CI.cyan });
    txt(ctx, tippe('TRUE OBJECTIVE', p2 * 2), w / 2, h * 0.655, { gr: u, fam: CI.mono, lauf: 0.1, farbe: cyanA(0.65) });
    txt(ctx, tippe('VIRTUAL', p2 * 2 - 0.4), w / 2, h * 0.655 + w * 0.15, { gr: w * 0.13, fam: CI.mono, gew: 600, farbe: CI.rot });
    txt(ctx, tippe('COMPENSATION', p2 * 2 - 0.8), w / 2, h * 0.655 + w * 0.29, { gr: w * 0.13, fam: CI.mono, gew: 600, farbe: CI.rot, maxB: w * 0.88 });
    kv(ctx, w / 2, h * 0.9, 'UNIT', '4.2 m²', { gr: u * 1.05, p: p2, aus: 'm', hell: true });
    kv(ctx, w / 2, h * 0.9 + u * 1.6, 'OCCUPANCY', belegt, { gr: u * 1.05, p: p2, aus: 'm', hell: true });
  } else {
    kv(ctx, L.r, h * 0.13, 'PHYSICAL', 'CONFINEMENT', { gr: u * 1.05, p: p1 });
    kv(ctx, w - L.r, h * 0.13, 'OCCUPANCY', belegt, { gr: u * 1.05, p: p1, aus: 'r', hell: true });
    txt(ctx, tippe('TRUE OBJECTIVE', p2 * 2), w / 2, h * 0.86 - m * 0.13, { gr: u, fam: CI.mono, lauf: 0.1, farbe: cyanA(0.65) });
    txt(ctx, tippe('VIRTUAL COMPENSATION', p2 * 2 - 0.6), w / 2, h * 0.86, { gr: m * 0.1, fam: CI.mono, gew: 600, farbe: CI.rot, maxB: w * 0.86 });
  }
  blende(ctx, f);
}
export const kapsel = { vr: kapselVR, code: kapselCode };

// =====================================================================================================
// IMMUNITAET – "GET AWAY WITH MURDER. UPGRADE TO IMMUNITY+."
// VR: Staatsästhetik – Marmorbüste im Profil mit goldenem Lorbeer vor einem Strahlenkranz, goldene Schrift.
// Code: die Büste als vermessene Punktwolke; der Regler "MORAL FRICTION" läuft auf null.
// =====================================================================================================
const BUESTE = [
  [0.80, 1.24], [0.74, 1.08], [0.60, 0.93], [0.585, 0.80], [0.62, 0.755], [0.73, 0.745], [0.775, 0.70], [0.755, 0.655],
  [0.785, 0.622], [0.765, 0.598], [0.795, 0.572], [0.775, 0.535], [0.875, 0.505], [0.81, 0.42], [0.775, 0.355], [0.80, 0.31],
  [0.775, 0.20], [0.66, 0.085], [0.45, 0.04], [0.24, 0.11], [0.12, 0.28], [0.13, 0.44], [0.24, 0.60], [0.28, 0.76],
  [0.20, 0.95], [0.06, 1.24],
];
let _bPfad = null, _bPunkte = null, _bRand = null;
function buestePfad() {
  if (_bPfad) return _bPfad;
  const p = new Path2D(), n = BUESTE.length;
  p.moveTo(BUESTE[0][0], BUESTE[0][1]);
  for (let i = 0; i < n - 1; i++) {
    const a = BUESTE[Math.max(0, i - 1)], b = BUESTE[i], c = BUESTE[i + 1], d = BUESTE[Math.min(n - 1, i + 2)];
    p.bezierCurveTo(b[0] + (c[0] - a[0]) / 6, b[1] + (c[1] - a[1]) / 6, c[0] - (d[0] - b[0]) / 6, c[1] - (d[1] - b[1]) / 6, c[0], c[1]);
  }
  p.closePath();
  return (_bPfad = p);
}
// einmalig: Punkte im Inneren der Büste (für die Punktwolke der Code-Ebene) und Punkte auf dem Umriss
function buestePunkte() {
  if (_bPunkte) return _bPunkte;
  const c = document.createElement('canvas').getContext('2d'), pf = buestePfad();
  const pts = [];
  for (let j = 0; j < 62; j++) for (let i = 0; i < 44; i++) {
    const x = (i + 0.5 + (rnd(i * 31 + j * 17) - 0.5) * 0.9) / 44, y = (j + 0.5 + (rnd(i * 13 + j * 29 + 5) - 0.5) * 0.9) / 62 * 1.24;
    if (c.isPointInPath(pf, x, y)) pts.push(x, y, rnd(i * 7 + j * 3));
  }
  _bPunkte = new Float32Array(pts);
  const rand = [], n = BUESTE.length;
  for (let i = 0; i < n - 1; i++) {
    const a = BUESTE[Math.max(0, i - 1)], b = BUESTE[i], cc = BUESTE[i + 1], d = BUESTE[Math.min(n - 1, i + 2)];
    for (let k = 0; k < 4; k++) {
      const s = k / 4, s2 = s * s, s3 = s2 * s;
      rand.push(0.5 * ((2 * b[0]) + (-a[0] + cc[0]) * s + (2 * a[0] - 5 * b[0] + 4 * cc[0] - d[0]) * s2 + (-a[0] + 3 * b[0] - 3 * cc[0] + d[0]) * s3),
        0.5 * ((2 * b[1]) + (-a[1] + cc[1]) * s + (2 * a[1] - 5 * b[1] + 4 * cc[1] - d[1]) * s2 + (-a[1] + 3 * b[1] - 3 * cc[1] + d[1]) * s3));
    }
  }
  _bRand = new Float32Array(rand);
  return _bPunkte;
}
function immuPlan(f) {
  const L = lay(f), { w, h, m } = L, t = f.t;
  const P = { L };
  const zoom = 1 + sm(0, 16, t) * 0.05;
  if (L.band) { P.s = h * 1.75 * zoom; P.bx = h * 0.55; P.by = -h * 0.12; }
  else if (L.hoch) { P.s = w * 0.9 * zoom; P.bx = w / 2 - P.s * 0.47; P.by = h * 0.1; }
  else { P.s = h * 0.82 * zoom; P.bx = w * 0.24 - P.s * 0.47; P.by = h * 0.1; }
  P.kx = P.bx + P.s * 0.47; P.ky = P.by + P.s * 0.36;     // Kopfmitte
  return P;
}
function immuVR(ctx, f) {
  const P = immuPlan(f), { L, s, bx, by, kx, ky } = P, { w, h, m, u } = L, t = f.t;
  // warmes Dunkel, Licht von oben
  verlauf(ctx, f, [[0, '#191208'], [0.55, '#0b0805'], [1, '#050403']]);
  const ein = sm(0.4, 2.6, t);
  // Strahlenkranz hinter dem Kopf
  const rr = L.band ? w * 0.5 : Math.hypot(w, h) * 0.75;
  ctx.save(); ctx.translate(kx, ky); ctx.rotate(t * 0.025);
  const g0 = ctx.createRadialGradient(0, 0, s * 0.2, 0, 0, rr);
  g0.addColorStop(0, goldA(0.42 * ein)); g0.addColorStop(0.45, goldA(0.13 * ein)); g0.addColorStop(1, goldA(0));
  ctx.fillStyle = g0; ctx.beginPath();
  const N = 28;
  for (let i = 0; i < N; i++) { const a = i / N * TAU, b = a + TAU / N * 0.42; ctx.moveTo(0, 0); ctx.lineTo(Math.cos(a) * rr, Math.sin(a) * rr); ctx.lineTo(Math.cos(b) * rr, Math.sin(b) * rr); }
  ctx.fill(); ctx.restore();
  schein(ctx, kx, ky, s * 0.75, rgba(255, 226, 170, 0.5 * ein), 'rgba(255,220,160,0)');
  // Büste aus Marmor
  ctx.save(); ctx.translate(bx, by); ctx.scale(s, s);
  const pf = buestePfad();
  let g = ctx.createLinearGradient(0.1, 0, 0.9, 0.25);
  g.addColorStop(0, '#3d3644'); g.addColorStop(0.45, '#a59c98'); g.addColorStop(0.8, '#efe9de'); g.addColorStop(1, '#fffaf0');
  ctx.globalAlpha = ein; ctx.fillStyle = g; ctx.fill(pf);
  ctx.clip(pf);
  // Schatten unter Kinn und am Hinterkopf, wanderndes Licht
  g = ctx.createRadialGradient(0.55, 0.86, 0, 0.55, 0.86, 0.3);
  g.addColorStop(0, 'rgba(40,30,46,0.6)'); g.addColorStop(1, 'rgba(40,30,46,0)');
  ctx.fillStyle = g; ctx.fillRect(0.2, 0.55, 0.7, 0.6);
  const lx = 0.2 + ((t * 0.09) % 1.6);
  g = ctx.createLinearGradient(lx - 0.25, 0, lx + 0.1, 0.3);
  g.addColorStop(0, 'rgba(255,240,210,0)'); g.addColorStop(0.5, 'rgba(255,240,210,0.3)'); g.addColorStop(1, 'rgba(255,240,210,0)');
  ctx.fillStyle = g; ctx.fillRect(0, 0, 1, 1.3);
  // geschlossenes Auge, Ohr, Kieferlinie – nur angedeutet
  ctx.strokeStyle = 'rgba(70,58,70,0.55)'; ctx.lineWidth = 0.008; ctx.lineCap = 'round';
  ctx.beginPath(); ctx.moveTo(0.655, 0.375); ctx.quadraticCurveTo(0.7, 0.4, 0.745, 0.378); ctx.stroke();
  ctx.beginPath(); ctx.moveTo(0.64, 0.325); ctx.quadraticCurveTo(0.7, 0.3, 0.765, 0.325); ctx.stroke();
  ctx.beginPath(); ctx.moveTo(0.44, 0.38); ctx.bezierCurveTo(0.36, 0.36, 0.36, 0.5, 0.43, 0.53); ctx.stroke();
  ctx.strokeStyle = 'rgba(70,58,70,0.3)';
  ctx.beginPath(); ctx.moveTo(0.42, 0.56); ctx.quadraticCurveTo(0.5, 0.72, 0.68, 0.745); ctx.stroke();
  ctx.restore();
  // Lorbeer aus Gold
  ctx.save(); ctx.translate(bx, by); ctx.scale(s, s); ctx.globalAlpha = ein;
  for (let i = 0; i < 9; i++) {
    const q = i / 8, x = lerp(0.2, 0.78, q), y = 0.33 - Math.sin(q * Math.PI * 0.9 + 0.2) * 0.17 + q * 0.03;
    const w0 = lerp(-0.9, 0.5, q);
    for (const o of [-1, 1]) {
      ctx.save(); ctx.translate(x, y); ctx.rotate(w0 + o * 0.55);
      const gl = ctx.createLinearGradient(0, -0.02, 0, 0.02);
      gl.addColorStop(0, '#fff0c0'); gl.addColorStop(0.5, '#d9c08a'); gl.addColorStop(1, '#8a6a30');
      ctx.fillStyle = gl; ctx.beginPath(); ctx.ellipse(0.04, 0, 0.055, 0.017, 0, 0, TAU); ctx.fill();
      ctx.restore();
    }
  }
  ctx.restore();
  // die Büste läuft unten ins Dunkel aus (Platz für die Schrift)
  if (L.hoch) {
    const gd = ctx.createLinearGradient(0, h * 0.52, 0, h * 0.68);
    gd.addColorStop(0, 'rgba(8,6,4,0)'); gd.addColorStop(1, 'rgba(8,6,4,0.96)');
    ctx.fillStyle = gd; ctx.fillRect(0, h * 0.52, w, h * 0.48);
  } else if (!L.band) {
    const gd = ctx.createLinearGradient(0, h * 0.7, 0, h);
    gd.addColorStop(0, 'rgba(8,6,4,0)'); gd.addColorStop(1, 'rgba(8,6,4,0.9)');
    ctx.fillStyle = gd; ctx.fillRect(0, h * 0.7, w * 0.5, h * 0.3);
  }
  // feiner Goldrahmen
  if (!L.band) {
    const r = m * 0.035;
    ctx.strokeStyle = goldA(0.7 * ein); ctx.lineWidth = Math.max(1, m / 380);
    ctx.strokeRect(r, r, w - 2 * r, h - 2 * r);
    ctx.strokeStyle = goldA(0.3 * ein); ctx.strokeRect(r * 1.4, r * 1.4, w - 2.8 * r, h - 2.8 * r);
  }
  // Schrift: erst das Versprechen, dann das Produkt
  const A = fen(t, 1.4, 9.2, 0.9, 0.8), B = sm(9.6, 10.8, t);
  const gold = (y, gr) => { const gg = ctx.createLinearGradient(0, y - gr * 0.8, 0, y + gr * 0.1); gg.addColorStop(0, '#fff3cf'); gg.addColorStop(0.55, '#d9c08a'); gg.addColorStop(1, '#a07c3c'); return gg; };
  if (L.band) {
    const y = h * 0.7, x = w * 0.5;
    txt(ctx, 'GET AWAY WITH MURDER.', x, y, { gr: h * 0.6, fam: CI.serif, gew: 600, farbe: gold(y, h * 0.6), alpha: A, maxB: w * 0.5 });
    txt(ctx, 'UPGRADE TO IMMUNITY+', x, y, { gr: h * 0.6, fam: CI.serif, gew: 600, farbe: gold(y, h * 0.6), alpha: B, maxB: w * 0.5 });
    marke(ctx, w - L.r, h * 0.63, h * 0.25, CI.champagner, { aus: 'r', alpha: ein });
  } else {
    const x = L.hoch ? w / 2 : w * 0.725, y1 = L.hoch ? h * 0.715 : h * 0.36, bmax = L.hoch ? w * 0.84 : w * 0.45;
    const g1 = L.hoch ? w * 0.088 : m * 0.085, g2 = L.hoch ? w * 0.24 : m * 0.24;
    const y2 = y1 + g2 * 0.92;
    txt(ctx, 'GET AWAY WITH', x, y1, { gr: g1, fam: CI.sans, gew: 300, lauf: 0.36, farbe: CI.perl, alpha: A, maxB: bmax });
    txt(ctx, 'MURDER.', x, y2, { gr: g2, fam: CI.serif, gew: 600, farbe: gold(y2, g2), alpha: fen(t, 2.2, 9.2, 1.0, 0.8), maxB: bmax });
    txt(ctx, 'UPGRADE TO', x, y1, { gr: g1, fam: CI.sans, gew: 300, lauf: 0.36, farbe: CI.perl, alpha: B, maxB: bmax });
    txt(ctx, 'IMMUNITY+', x, y2, { gr: g2, fam: CI.serif, gew: 600, farbe: gold(y2, g2), alpha: sm(10.2, 11.4, t), maxB: bmax });
    txt(ctx, 'NO CONSEQUENCES. EVER.', x, y2 + g2 * 0.42, { gr: u, fam: CI.sans, gew: 400, lauf: 0.2, farbe: CI.champagner, alpha: sm(3.6, 4.8, t), maxB: bmax });
    marke(ctx, x, L.hoch ? h * 0.955 : h * 0.87, L.hoch ? w * 0.05 : m * 0.045, CI.champagner, { alpha: sm(4.4, 5.6, t) });
  }
  blende(ctx, f);
}
function immuCode(ctx, f) {
  const P = immuPlan(f), { L, s, bx, by, kx, ky } = P, { w, h, m, u } = L, t = f.t, p = f.reveal;
  codeGrund(ctx, f);
  const lw = Math.max(1, m / 450);
  const pts = buestePunkte();
  // Punktwolke der Büste
  const pg = sm(0, 0.6, p);
  const d = Math.max(1.6, s * 0.0052);
  const abt = ((t * 0.22) % 1.3) * 1.24;                  // Abtast-Zeile läuft von oben nach unten
  // in drei Helligkeits-Stufen gebündelt zeichnen (ein Pfad je Stufe – schnell)
  for (let st = 0; st < 3; st++) {
    const lo = st / 3, hi = Math.min(pg, (st + 1) / 3);
    if (hi <= lo) break;
    ctx.fillStyle = cyanA(0.4 + st * 0.22);
    ctx.beginPath();
    for (let i = 0; i < pts.length; i += 3) {
      const r = pts[i + 2];
      if (r >= lo && r < hi) ctx.rect(bx + pts[i] * s - d / 2, by + pts[i + 1] * s - d / 2, d, d);
    }
    ctx.fill();
  }
  ctx.fillStyle = CI.weissCode; ctx.beginPath();
  for (let i = 0; i < pts.length; i += 3) {
    if (pts[i + 2] < pg && Math.abs(pts[i + 1] - abt) < 0.03) ctx.rect(bx + pts[i] * s - d * 0.8, by + pts[i + 1] * s - d * 0.8, d * 1.6, d * 1.6);
  }
  ctx.fill();
  ctx.fillStyle = cyanA(0.9);
  for (let i = 0; i < _bRand.length; i += 2) ctx.fillRect(bx + _bRand[i] * s - d * 0.6, by + _bRand[i + 1] * s - d * 0.6, d * 1.2, d * 1.2);
  if (!L.band) haar(ctx, bx, by + abt * s, bx + s, by + abt * s, cyanA(0.25), lw);
  // Messpunkte im Gesicht
  const mp = [[0.7, 0.36], [0.42, 0.45], [0.77, 0.6], [0.5, 0.2]];
  const k1 = sm(0.3, 0.7, p);
  if (k1 > 0.01 && !L.band) {
    ctx.globalAlpha = k1;
    for (let i = 0; i < mp.length; i++) {
      const x = bx + mp[i][0] * s, y = by + mp[i][1] * s;
      ziel(ctx, x, y, s * 0.028, CI.weissCode, lw);
      if (i > 0) haar(ctx, bx + mp[i - 1][0] * s, by + mp[i - 1][1] * s, x, y, cyanA(0.5), lw);
    }
    haar(ctx, bx + mp[3][0] * s, by + mp[3][1] * s, bx + mp[0][0] * s, by + mp[0][1] * s, cyanA(0.5), lw);
    ctx.globalAlpha = 1;
  }
  // Regler: moralische Reibung läuft auf null
  const reib = 0.82 * (1 - eio((t - 2) / 6)) * 1;
  const p1 = sm(0.2, 0.6, p), p2 = sm(0.5, 1, p);
  const balken = (x, y, b, hh) => {
    ctx.strokeStyle = cyanA(0.6); ctx.lineWidth = lw; ctx.strokeRect(x, y, b, hh);
    ctx.fillStyle = reib > 0.02 ? cyanA(0.8) : CI.rot; ctx.fillRect(x, y, Math.max(lw * 2, b * reib), hh);
  };
  const wert = reib.toFixed(2);
  if (L.band) {
    kv(ctx, w * 0.44, h * 0.42, 'VIRTUAL IMPUNITY ·', 'MORAL FRICTION ' + wert, { gr: h * 0.22, p: p1, aus: 'm', hell: true });
    kv(ctx, w * 0.44, h * 0.8, 'TRUE OBJECTIVE', 'MORAL DESENSITIZATION', { gr: h * 0.3, p: p2, aus: 'm', rot: true, maxB: w * 0.5 });
    kv(ctx, w - L.r, h * 0.64, 'PROFILE', 'HIGH ESCAPISM', { gr: h * 0.2, p: p1, aus: 'r', hell: true });
  } else {
    const x = L.hoch ? w / 2 : w * 0.725, y1 = L.hoch ? h * 0.715 : h * 0.36, bmax = L.hoch ? w * 0.84 : w * 0.45;
    const g2 = L.hoch ? w * 0.24 : m * 0.24, y2 = y1 + g2 * 0.92;
    if (L.hoch) kv(ctx, w / 2, h * 0.07, 'PROFILE', 'HIGH ESCAPISM', { gr: u * 1.05, p: p1, aus: 'm', hell: true });
    else kv(ctx, x, h * 0.16, 'PROFILE', 'HIGH ESCAPISM', { gr: u * 1.05, p: p1, aus: 'm', hell: true });
    txt(ctx, tippe('VIRTUAL IMPUNITY', p1 * 2), x, y1, { gr: L.hoch ? w * 0.075 : m * 0.07, fam: CI.mono, gew: 600, lauf: 0.06, farbe: CI.cyan, maxB: bmax });
    txt(ctx, tippe('MORAL', p2 * 2 - 0.3), x, y2 - g2 * 0.42, { gr: g2 * 0.4, fam: CI.mono, gew: 600, farbe: CI.rot, maxB: bmax });
    txt(ctx, tippe('DESENSITIZATION', p2 * 2 - 0.7), x, y2, { gr: g2 * 0.4, fam: CI.mono, gew: 600, farbe: CI.rot, maxB: bmax });
    const yb = y2 + g2 * 0.3;
    if (p1 > 0.3) balken(x - bmax / 2, yb, bmax, u * 0.5);
    kv(ctx, x, yb + u * 1.75, 'MORAL FRICTION', wert, { gr: u * 1.05, p: p1, aus: 'm', rot: reib < 0.02, hell: true });
  }
  blende(ctx, f);
}
export const immunitaet = { vr: immuVR, code: immuCode };

// =====================================================================================================
// TAKEOVER – der gemeinsame Launch-Moment aller Screens (läuft nach f.t = Zeit seit Beginn der Übernahme, 14 s; das Screen-System startet sie für alle gleichzeitig)
// 0–1 dunkel · 1–6 Countdown 5…1 · 6–7,8 eine Lichtwelle läuft über alle Screens (f.part) · 7,8–13 "REALITY 2.0" · 13–14 aus
// =====================================================================================================
const TK_D = 14;
function tkPlan(f) {
  const L = lay(f), tt = clamp(f.t ?? (((f.T % TK_D) + TK_D) % TK_D), 0, TK_D);   // f.t = Zeit seit Übernahme-Beginn (für alle Screens gleich)
  const part = f.part || { i: 0, n: 1 }, n = Math.max(1, part.n || 1), i = clamp(part.i || 0, 0, n - 1);
  // Lichtwelle: globale Position 0..1 über alle Screens → lokale x-Position
  const g = lerp(-0.25, 1.3, clamp((tt - 6) / 2.2));
  const wx = (g * n - i) * L.w;
  const sync = f.sync === undefined ? 1 : clamp(f.sync);
  return { L, tt, n, i, wx, sync, hell: 0.5 + 0.5 * sync, aus: sm(0, 0.8, tt) * (1 - sm(TK_D - 0.9, TK_D, tt)) };
}
function tkVR(ctx, f) {
  const P = tkPlan(f), { L, tt, wx } = P, { w, h, m, u } = L;
  ctx.globalAlpha = 1; ctx.fillStyle = '#020308'; ctx.fillRect(0, 0, w, h);
  const cx = w / 2, cy = L.band ? h * 0.5 : L.hoch ? h * 0.44 : h * 0.47;
  // Countdown
  if (tt > 0.8 && tt < 6.3) {
    const q = tt - 1, nr = 5 - Math.floor(clamp(q, 0, 4.999)), lok = q - Math.floor(q);
    const a = sm(0, 0.32, lok) * (1 - sm(0.68, 1, lok)) * sm(0.8, 1.1, tt);
    const gr = L.band ? h * 1.0 : m * 0.5;
    txt(ctx, String(nr), cx, cy + gr * 0.36, { gr: gr * (0.97 + lok * 0.05), fam: CI.serif, gew: 400, farbe: CI.perl, alpha: a });
    const rA = sm(0.8, 1.6, tt) * (1 - sm(5.8, 6.3, tt));
    ctx.lineWidth = Math.max(1.2, m / 300);
    if (L.band) {
      const b = w * 0.36 * (1 - q / 5);
      ctx.strokeStyle = goldA(0.8 * rA);
      ctx.beginPath(); ctx.moveTo(cx - h * 0.7 - b, cy); ctx.lineTo(cx - h * 0.7, cy); ctx.moveTo(cx + h * 0.7, cy); ctx.lineTo(cx + h * 0.7 + b, cy); ctx.stroke();
    } else {
      const r = m * 0.37;
      ctx.strokeStyle = perlA(0.16 * rA); ctx.beginPath(); ctx.arc(cx, cy, r, 0, TAU); ctx.stroke();
      ctx.strokeStyle = goldA(0.9 * rA); ctx.beginPath(); ctx.arc(cx, cy, r, -Math.PI / 2, -Math.PI / 2 + TAU * (1 - q / 5)); ctx.stroke();
      halo(ctx, cx, L.hoch ? h * 0.9 : h * 0.91, m * 0.035, CI.champagner, 0.8 * rA);
    }
  }
  // Schlussbild – wird von der Lichtwelle freigelegt
  if (tt >= 6) {
    const weich = w * 0.5;
    ctx.save();
    ctx.beginPath(); ctx.rect(0, 0, clamp(wx + weich, 0, w), h); ctx.clip();
    let g = ctx.createLinearGradient(0, 0, 0, h);
    g.addColorStop(0, '#0b1640'); g.addColorStop(0.5, '#2a2a7a'); g.addColorStop(0.82, '#d98aa0'); g.addColorStop(1, '#ffc08a');
    ctx.fillStyle = g; ctx.fillRect(0, 0, w, h);
    const sy = L.band ? h * 1.1 : h * 0.86, sr = (L.band ? h * 2.2 : m * 0.95) * (1 + Math.sin(tt * 0.6) * 0.02);
    schein(ctx, cx, sy, sr, rgba(255, 240, 215, 0.85 * P.hell), 'rgba(255,190,140,0)', L.band ? 3 : 1.3, L.band ? 0.5 : 0.55);
    // feine Strahlen
    ctx.save(); ctx.translate(cx, sy); ctx.rotate((tt - 7) * 0.02);
    const rr = Math.hypot(w, h);
    const gs = ctx.createRadialGradient(0, 0, 0, 0, 0, rr * 0.8);
    gs.addColorStop(0, perlA(0.2 * P.sync)); gs.addColorStop(1, perlA(0));
    ctx.fillStyle = gs; ctx.beginPath();
    for (let k = 0; k < 24; k++) { const a = Math.PI + k / 24 * Math.PI, b = a + Math.PI / 24 * 0.4; ctx.moveTo(0, 0); ctx.lineTo(Math.cos(a) * rr, Math.sin(a) * rr); ctx.lineTo(Math.cos(b) * rr, Math.sin(b) * rr); }
    ctx.fill(); ctx.restore();
    const a1 = sm(7.6, 8.6, tt), a2 = sm(8.2, 9.2, tt), a3 = sm(9.0, 10, tt);
    if (L.band) {
      txt(ctx, CI.wort1, cx - h * 0.2, h * 0.7, { gr: h * 0.56, fam: CI.sans, gew: 300, lauf: 0.5, farbe: CI.perl, alpha: a1, aus: 'r' });
      txt(ctx, CI.wort2, cx + h * 0.25, h * 0.72, { gr: h * 0.74, fam: CI.serif, gew: 500, farbe: '#ffe7b8', alpha: a2, aus: 'l' });
      marke(ctx, w - L.r, h * 0.63, h * 0.25, CI.perl, { aus: 'r', alpha: a3 });
    } else {
      const k = L.hoch ? w : m;
      txt(ctx, CI.wort1, cx, cy - k * 0.02, { gr: k * (L.hoch ? 0.13 : 0.15), fam: CI.sans, gew: 300, lauf: 0.5, farbe: CI.perl, alpha: a1, maxB: w * 0.88 });
      txt(ctx, CI.wort2, cx, cy + k * (L.hoch ? 0.36 : 0.3), { gr: k * (L.hoch ? 0.42 : 0.34), fam: CI.serif, gew: 500, farbe: '#ffe7b8', alpha: a2 });
      marke(ctx, cx, L.hoch ? h * 0.13 : h * 0.14, k * 0.055, CI.perl, { alpha: a3, stapel: L.hoch });
      txt(ctx, 'NOW LIVE. EVERYWHERE.', cx, L.hoch ? h * 0.9 : h * 0.91, { gr: u * 1.05, fam: CI.sans, gew: 400, lauf: 0.3, farbe: CI.ultramarin, alpha: a3, maxB: w * 0.86 });
    }
    ctx.restore();
    // weiche Kante + Lichtfront
    if (wx - weich < w && wx + weich > 0) {
      let gk = ctx.createLinearGradient(wx - weich, 0, wx + weich, 0);
      gk.addColorStop(0, 'rgba(2,3,8,0)'); gk.addColorStop(1, 'rgba(2,3,8,1)');
      ctx.fillStyle = gk; ctx.fillRect(wx - weich, 0, weich * 2, h);
      gk = ctx.createLinearGradient(wx - weich * 1.2, 0, wx + weich * 0.9, 0);
      gk.addColorStop(0, 'rgba(255,236,205,0)'); gk.addColorStop(0.6, rgba(255, 240, 215, 0.75 * P.hell)); gk.addColorStop(1, 'rgba(255,236,205,0)');
      ctx.fillStyle = gk; ctx.fillRect(wx - weich * 1.2, 0, weich * 2.1, h);
    }
  }
  // Stärke der Übernahme + Ein-/Ausblenden
  const dunkel = 1 - P.aus * (0.45 + 0.55 * P.sync);
  if (dunkel > 0.004) { ctx.globalAlpha = dunkel; ctx.fillStyle = '#020308'; ctx.fillRect(0, 0, w, h); ctx.globalAlpha = 1; }
}
function tkCode(ctx, f) {
  const P = tkPlan(f), { L, tt, n, i } = P, { w, h, m, u } = L, p = f.reveal;
  codeGrund(ctx, f);
  const lw = Math.max(1, m / 420);
  const p1 = sm(0.1, 0.5, p), p2 = sm(0.4, 1, p);
  // Knoten = die Screens des Platzes; der eigene ist hervorgehoben; ein Takt-Impuls läuft synchron durch alle
  const gx = lerp(-0.25, 1.3, clamp((tt - 6) / 2.2));
  const knoten = (x0, x1, y) => {
    haar(ctx, x0, y, lerp(x0, x1, p1), y, cyanA(0.4), lw);
    for (let k = 0; k < n; k++) {
      const x = n === 1 ? (x0 + x1) / 2 : lerp(x0, x1, k / (n - 1));
      if ((x - x0) / Math.max(1, x1 - x0) > p1 + 0.01) continue;
      const selbst = k === i, r = (L.band ? h * 0.11 : m * 0.022) * (selbst ? 1.5 : 1);
      const puls = tt < 6 ? Math.pow(1 - ((tt + 0.001) % 1), 3) : Math.exp(-Math.pow((gx - (k + 0.5) / n) * 4, 2));
      glut(ctx, x, y, r * (2.5 + puls * 3), 0.5 + puls * 0.5);
      ctx.fillStyle = '#000'; ctx.beginPath(); ctx.arc(x, y, r, 0, TAU); ctx.fill();
      ctx.strokeStyle = selbst ? CI.weissCode : CI.cyan; ctx.lineWidth = lw * (selbst ? 2 : 1.2); ctx.stroke();
      if (selbst) { ctx.fillStyle = CI.weissCode; ctx.beginPath(); ctx.arc(x, y, r * 0.45, 0, TAU); ctx.fill(); }
    }
  };
  const tMinus = tt < 6 ? 'T−' + (6 - tt).toFixed(1) + 's' : 'LOCKED';
  const auf = (61 + 37.7 * eio((tt - 1) / 7)).toFixed(1) + '%';
  if (L.band) {
    knoten(w * 0.36, w * 0.6, h * 0.5);
    kv(ctx, L.r, h * 0.42, 'COORDINATED', 'DEPLOYMENT', { gr: h * 0.23, p: p1 });
    kv(ctx, L.r, h * 0.8, 'SYNC', tMinus, { gr: h * 0.23, p: p1, hell: true });
    kv(ctx, w - L.r, h * 0.42, 'SUBJECTS IN RANGE', '1', { gr: h * 0.23, p: p2, aus: 'r', hell: true });
    kv(ctx, w - L.r, h * 0.8, 'ATTENTION CAPTURE', auf, { gr: h * 0.25, p: p2, aus: 'r', rot: true });
  } else if (L.hoch) {
    txt(ctx, tippe('COORDINATED', p1 * 2), w / 2, h * 0.1, { gr: w * 0.09, fam: CI.mono, gew: 600, lauf: 0.1, farbe: CI.cyan });
    txt(ctx, tippe('DEPLOYMENT', p1 * 2 - 0.6), w / 2, h * 0.1 + w * 0.115, { gr: w * 0.09, fam: CI.mono, gew: 600, lauf: 0.1, farbe: CI.cyan });
    knoten(w * 0.14, w * 0.86, h * 0.3);
    txt(ctx, tMinus, w / 2, h * 0.5, { gr: w * 0.18, fam: CI.mono, gew: 600, farbe: CI.weissCode, alpha: p1 });
    kv(ctx, w / 2, h * 0.62, 'SCREENS SYNCED', n + '/' + n, { gr: u * 1.05, p: p1, aus: 'm', hell: true });
    kv(ctx, w / 2, h * 0.62 + u * 1.7, 'SUBJECTS IN RANGE', '1', { gr: u * 1.05, p: p2, aus: 'm', hell: true });
    txt(ctx, tippe('ATTENTION CAPTURE', p2 * 2), w / 2, h * 0.8, { gr: u, fam: CI.mono, lauf: 0.1, farbe: cyanA(0.65) });
    txt(ctx, tippe(auf, p2 * 2 - 0.6), w / 2, h * 0.8 + w * 0.2, { gr: w * 0.2, fam: CI.mono, gew: 600, farbe: CI.rot });
  } else {
    kv(ctx, L.r, h * 0.14, 'COORDINATED', 'DEPLOYMENT', { gr: u * 1.15, p: p1 });
    kv(ctx, w - L.r, h * 0.14, 'SYNC', tMinus, { gr: u * 1.15, p: p1, aus: 'r', hell: true });
    knoten(w * 0.16, w * 0.84, h * 0.36);
    kv(ctx, w / 2, h * 0.56, 'SCREENS SYNCED ' + n + '/' + n + ' · SUBJECTS IN RANGE', '1', { gr: u * 1.05, p: p1, aus: 'm', hell: true, maxB: w * 0.86 });
    txt(ctx, tippe('ATTENTION CAPTURE', p2 * 2), w / 2, h * 0.7, { gr: u, fam: CI.mono, lauf: 0.1, farbe: cyanA(0.65) });
    txt(ctx, tippe(auf, p2 * 2 - 0.6), w / 2, h * 0.7 + m * 0.2, { gr: m * 0.2, fam: CI.mono, gew: 600, farbe: CI.rot });
  }
  const dunkel = 1 - P.aus;
  if (dunkel > 0.004) { ctx.globalAlpha = dunkel; ctx.fillStyle = '#000'; ctx.fillRect(0, 0, w, h); ctx.globalAlpha = 1; }
}
export const takeover = { vr: tkVR, code: tkCode };
