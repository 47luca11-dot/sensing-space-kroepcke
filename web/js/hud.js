// Minimales HUD: Kompass, Ortsname, Gleichgewicht (Bogen), Ausdauer, Hinweise, Meldungen.
const $ = (id) => document.getElementById(id);
const clamp = (v, a, b) => Math.max(a, Math.min(b, v));

// Bogen unter der Bildmitte: Mittelpunkt (120, 0), Radius 66, ±ARC um die Senkrechte
const CX = 120, CY = 4, RAD = 66, ARC = 52 * Math.PI / 180;
const pt = (a, r = RAD) => [CX + Math.sin(a) * r, CY + Math.cos(a) * r];
const arcPath = (a0, a1, r = RAD) => { const [x0, y0] = pt(a0, r), [x1, y1] = pt(a1, r); return `M${x0.toFixed(1)} ${y0.toFixed(1)} A${r} ${r} 0 0 0 ${x1.toFixed(1)} ${y1.toFixed(1)}`; };

export class Hud {
  constructor() {
    this.el = $('hud');
    this.marker = $('bal-marker'); this.kQ = $('kQ'); this.kE = $('kE');
    this.stam = $('stamina'); this.stamBar = this.stam.querySelector('i');
    this.adminEl = $('admin');
    this.meters = $('meters'); this.mode = $('mode');
    this.place = $('place'); this.placeName = this.place.querySelector('span');
    this.streamEl = $('stream');
    this.hint = $('hint'); this.toastEl = $('toast'); this.flash = $('scanflash'); this.fps = $('fps');
    // Bogen: von links (a = -ARC) nach rechts (a = +ARC) über den tiefsten Punkt
    $('bal-track').setAttribute('d', arcPath(-ARC, ARC));
    $('bal-warnL').setAttribute('d', arcPath(-ARC, -ARC * 0.72));
    $('bal-warnR').setAttribute('d', arcPath(ARC * 0.72, ARC));
    const [cx0, cy0] = pt(0, RAD - 8), [cx1, cy1] = pt(0, RAD + 8);
    const c = $('bal-center'); c.setAttribute('x1', cx0); c.setAttribute('y1', cy0); c.setAttribute('x2', cx1); c.setAttribute('y2', cy1);
    // Kompass
    this.strip = $('compass-strip'); this.ticks = [];
    const names = { 0: 'N', 45: 'NO', 90: 'O', 135: 'SO', 180: 'S', 225: 'SW', 270: 'W', 315: 'NW' };
    for (let d = 0; d < 360; d += 15) {
      const e = document.createElement(names[d] !== undefined ? 'b' : 'i');
      if (names[d] !== undefined) { e.textContent = names[d]; if (d === 0) e.className = 'n'; }
      this.strip.appendChild(e); this.ticks.push({ e, d });
    }
    this.hintT = 16; this.toastT = 0; this.flashT = 0; this.vis = 1; this.lastPlace = null; this.debug = false;
    this.cache = {};
  }
  set(k, v, fn) { if (this.cache[k] !== v) { this.cache[k] = v; fn(v); } }
  show(on) { this.el.classList.toggle('off', !on); }
  toast(text, sec = 1.8) { this.toastEl.textContent = text; this.toastEl.classList.add('on'); this.toastT = sec; }
  scanFlash() { this.flashT = 1; }
  // Hinweis unter dem Fadenkreuz (z. B. Geländer zum Runterrutschen)
  setPrompt(t) {
    if (!this.promptEl) {
      const e = document.createElement('div'); e.id = 'prompt';
      e.style.cssText = 'position:absolute;left:50%;top:58%;transform:translateX(-50%);font:600 12px/1 var(--mono,monospace);letter-spacing:.2em;color:#bfe8ff;text-shadow:0 0 12px #3fb0ff;padding:8px 14px;border:1px solid rgba(140,210,255,.45);background:rgba(4,12,20,.55);pointer-events:none;opacity:0;transition:opacity .15s';
      this.el.appendChild(e); this.promptEl = e;
    }
    if (t === this._prompt) return; this._prompt = t;
    if (t) this.promptEl.textContent = t;
    this.promptEl.style.opacity = t ? 1 : 0;
    const ch = $('crosshair'); if (ch) ch.classList.toggle('aim', !!t);
  }
  // Grappler-Fadenkreuz: Ring in der Bildmitte (gültig hell / ungültig rot), Raute am anvisierten Ankerpunkt (x/y in %),
  // „KANTE“ beim Einrasten auf eine Dachkante, Entfernung bzw. Grund für ungültig
  grapple(s) {
    if (!this.grEl) {
      const css = document.createElement('style');
      css.textContent = `#grap{position:fixed;inset:0;pointer-events:none;opacity:0;transition:opacity .12s}#grap.on{opacity:1}
#grap .ring{position:absolute;left:50%;top:50%;width:30px;height:30px;margin:-15px 0 0 -15px;border-radius:50%;border:1.5px solid rgba(255,255,255,.85);box-shadow:0 0 6px rgba(0,0,0,.6)}
#grap .ring:before,#grap .ring:after{content:'';position:absolute;background:rgba(255,255,255,.9)}
#grap .ring:before{left:50%;top:-7px;width:1.5px;height:44px;margin-left:-.75px;-webkit-mask:linear-gradient(#000 0 6px,transparent 6px 38px,#000 38px)}
#grap .ring:after{top:50%;left:-7px;height:1.5px;width:44px;margin-top:-.75px;-webkit-mask:linear-gradient(90deg,#000 0 6px,transparent 6px 38px,#000 38px)}
#grap.bad .ring{border-color:rgba(255,90,70,.9);transform:scale(.86)}#grap.bad .ring:before,#grap.bad .ring:after{background:rgba(255,90,70,.9)}
#grap .tgt{position:absolute;width:12px;height:12px;margin:-6px 0 0 -6px;border:1.5px solid #9fe3ff;transform:rotate(45deg);box-shadow:0 0 8px #3fb0ff;transition:none}
#grap.bad .tgt{border-color:rgba(255,90,70,.75);box-shadow:none;width:8px;height:8px;margin:-4px 0 0 -4px}
#grap.edge .tgt{border-color:#ffe08a;box-shadow:0 0 10px #ffb02e;width:16px;height:16px;margin:-8px 0 0 -8px}
#grap .lab{position:absolute;left:50%;top:50%;margin:22px 0 0 18px;font:600 11px/1.2 var(--mono,monospace);letter-spacing:.16em;color:#dff4ff;text-shadow:0 0 6px #000,0 0 2px #000;white-space:nowrap}
#grap.bad .lab{color:#ffb3a6}
#grap .fok{position:absolute;left:50%;top:50%;margin:42px 0 0 -24px;width:48px;height:3px;background:rgba(255,255,255,.18);opacity:0;transition:opacity .15s}
#grap .fok i{display:block;height:100%;background:#9fe3ff;box-shadow:0 0 6px #3fb0ff}
#grap.luft .fok{opacity:1}#grap.leer .fok i{background:#ff7a66;box-shadow:none}
#grap:after{content:'';position:absolute;inset:0;box-shadow:inset 0 0 20vmin 3vmin rgba(70,160,255,.5);opacity:0;transition:opacity .18s}
#grap.slow:after{opacity:1}`;
      document.head.appendChild(css);
      const e = document.createElement('div'); e.id = 'grap'; e.innerHTML = '<div class="ring"></div><div class="tgt"></div><div class="lab"></div><div class="fok"><i></i></div>';
      document.body.appendChild(e);
      this.grEl = e; this.grTgt = e.querySelector('.tgt'); this.grLab = e.querySelector('.lab'); this.grFok = e.querySelector('.fok i');
    }
    const on = !!s.on && !this.el.classList.contains('off');
    this.set('gr_on', on, (v) => { this.grEl.classList.toggle('on', v); const ch = $('crosshair'); if (ch) ch.style.opacity = v ? '0' : ''; });
    if (!on) return;
    this.set('gr_bad', !s.valid, (v) => this.grEl.classList.toggle('bad', v));
    this.set('gr_edge', !!(s.valid && s.edge), (v) => this.grEl.classList.toggle('edge', v));
    const vis = s.has && s.x !== null;
    this.grTgt.style.display = vis ? '' : 'none';
    if (vis) { this.grTgt.style.left = s.x.toFixed(2) + '%'; this.grTgt.style.top = s.y.toFixed(2) + '%'; }
    // Fokus (Zeitlupe beim Zielen in der Luft): Balken unter dem Fadenkreuz, blauer Rand solange die Zeitlupe läuft
    this.set('gr_luft', !!s.luft && s.fokus !== null && s.fokus !== undefined, (v) => this.grEl.classList.toggle('luft', v));
    this.set('gr_slow', !!s.slow, (v) => this.grEl.classList.toggle('slow', v));
    if (s.fokus !== null && s.fokus !== undefined) {
      this.set('gr_fok', Math.round(s.fokus * 48), (v) => (this.grFok.style.width = v + 'px'));
      this.set('gr_leer', s.fokus < 0.02, (v) => this.grEl.classList.toggle('leer', v));
    }
    const lab = s.valid ? (s.drohne ? 'DROHNE · ' : s.edge ? 'KANTE · ' : '') + Math.round(s.dist) + ' M' : (s.why || 'KEIN ZIEL');
    this.set('gr_lab', lab, (v) => (this.grLab.textContent = v));
  }
  // kleines "+ SAATGUT", das in der Bildmitte aufsteigt (jedes Teil auf dem Tresen)
  plus(text) {
    this._erfolgCss();
    const e = document.createElement('div'); e.className = 'plusfx'; e.textContent = text; document.body.appendChild(e);
    setTimeout(() => e.remove(), 1100);
  }
  // großer Erfolgs-Moment: grüner Lichtrand, Haken im Kreis, Schriftzug – verschwindet von selbst
  erfolg(titel, unter = '') {
    this._erfolgCss();
    if (this.erfEl) this.erfEl.remove();
    const e = document.createElement('div'); e.id = 'erfolg';
    e.innerHTML = `<svg viewBox="0 0 120 120" aria-hidden="true"><circle cx="60" cy="60" r="52"/><path d="M36 62 L54 80 L86 44"/></svg><h3>${titel}</h3><p>${unter}</p>`;
    document.body.appendChild(e); this.erfEl = e;
    clearTimeout(this.erfT); this.erfT = setTimeout(() => { e.classList.add('weg'); setTimeout(() => e.remove(), 900); }, 4200);
  }
  _erfolgCss() {
    if (this._erfCss) return; this._erfCss = true;
    const css = document.createElement('style');
    css.textContent = `#erfolg{position:fixed;inset:0;z-index:30;pointer-events:none;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:14px;
  font-family:var(--mono,monospace);color:#eaffd8;text-align:center;box-shadow:inset 0 0 26vmin 6vmin rgba(120,255,110,.45);animation:erfRand 4.2s ease-out both;transition:opacity .9s}
#erfolg.weg{opacity:0}
#erfolg svg{width:min(150px,22vmin);height:auto;fill:none;stroke:#9be36a;stroke-width:6;stroke-linecap:round;stroke-linejoin:round;filter:drop-shadow(0 0 14px #5fe04a);animation:erfPop .55s cubic-bezier(.2,1.5,.4,1) both}
#erfolg circle{stroke-dasharray:327;stroke-dashoffset:327;animation:erfZug .7s .1s ease-out forwards}
#erfolg path{stroke-dasharray:80;stroke-dashoffset:80;animation:erfZug .45s .6s ease-out forwards}
#erfolg h3{margin:0;font-weight:700;font-size:clamp(22px,4.4vw,44px);line-height:1.1;letter-spacing:.3em;padding-left:.3em;text-shadow:0 0 22px #5fe04a,0 2px 4px #000;animation:erfText .6s .75s both}
#erfolg p{margin:0;font-size:clamp(10px,1.4vw,13px);letter-spacing:.24em;color:#cfeebb;text-shadow:0 1px 3px #000;animation:erfText .6s 1.05s both}
@keyframes erfPop{from{transform:scale(.3);opacity:0}to{transform:scale(1);opacity:1}}
@keyframes erfZug{to{stroke-dashoffset:0}}
@keyframes erfText{from{opacity:0;transform:translateY(14px)}to{opacity:1;transform:none}}
@keyframes erfRand{0%{background:rgba(160,255,140,.35)}12%{background:rgba(160,255,140,0)}100%{background:rgba(160,255,140,0)}}
.plusfx{position:fixed;left:50%;top:46%;z-index:29;pointer-events:none;transform:translateX(-50%);font:700 18px/1 var(--mono,monospace);letter-spacing:.24em;color:#eaffd8;text-shadow:0 0 14px #5fe04a,0 1px 3px #000;animation:plusAuf 1.05s ease-out both}
@keyframes plusAuf{0%{opacity:0;transform:translate(-50%,18px) scale(.8)}18%{opacity:1;transform:translate(-50%,0) scale(1.08)}100%{opacity:0;transform:translate(-50%,-70px) scale(1)}}`;
    document.head.appendChild(css);
  }
  // Auftrag links (unter dem Alarm): Titel, Zähler je Art, Ziel mit Entfernung; dazu eine Raute im Kompass in Zielrichtung
  auftrag(s) {
    if (!this.auEl) {
      const css = document.createElement('style');
      css.textContent = `#auftrag{position:absolute;left:18px;top:84px;font:600 11px/1.7 var(--mono,monospace);letter-spacing:.16em;color:#cfe6ff;text-align:left;min-width:230px}
#auftrag h4{margin:0 0 4px;font:700 10px/1 var(--mono,monospace);letter-spacing:.3em;color:#7fb6e6}
#auftrag h4 b{color:#e8f4ff;font-weight:700}
#auftrag .z{display:flex;justify-content:space-between;gap:18px}#auftrag .z.ok{color:#9be36a}
#auftrag .z small{font-size:9px;color:#e9c98a;letter-spacing:.14em}
#auftrag .ziel{margin-top:6px;padding-top:6px;border-top:1px solid rgba(160,210,255,.25);color:#ffe08a;font-size:10px}
#auftrag.fertig h4,#auftrag.fertig h4 b{color:#9be36a}
#compass-strip u.zielm{position:absolute;top:19px;width:9px;height:9px;margin-left:-4.5px;background:#ffe08a;transform:rotate(45deg);box-shadow:0 0 8px #ffb02e;text-decoration:none}`;
      document.head.appendChild(css);
      const e = document.createElement('div'); e.id = 'auftrag'; this.el.appendChild(e);
      const m = document.createElement('u'); m.className = 'zielm'; this.strip.appendChild(m);
      this.auEl = e; this.auM = m;
    }
    const zeilen = s.zeilen.map((z) => `<div class="z${z.hat >= z.soll ? ' ok' : ''}"><span>${z.name}${z.trag > 0 ? ` <small>+${z.trag} IM RUCKSACK</small>` : ''}</span><span>${z.hat} / ${z.soll}</span></div>`).join('');
    const kopf = s.fertig ? '<h4>AUFTRAG ERFÜLLT · <b>' + s.titel + '</b></h4>' : '<h4>AUFTRAG · <b>' + s.titel + '</b></h4>';
    const dist = s.dist === null ? '' : ' · ' + (s.dist < 1000 ? Math.round(s.dist / 5) * 5 + ' M' : (s.dist / 1000).toFixed(1).replace('.', ',') + ' KM');
    const ziel = s.ziel ? `<div class="ziel">◆ ${s.ziel}${dist}</div>` : s.fertig && s.vorrat ? `<div class="ziel">VORRAT IM DORF: ${s.vorrat}</div>` : '';
    this.set('au_html', kopf + zeilen + ziel, (v) => (this.auEl.innerHTML = v));
    this.set('au_f', !!s.fertig, (v) => this.auEl.classList.toggle('fertig', v));
    // Raute im Kompass (am Rand festgehalten, wenn das Ziel hinter einem liegt)
    if (s.winkel === null || this.lastBearing === undefined) { this.set('au_m', '', () => (this.auM.style.display = 'none')); return; }
    let d = s.winkel - this.lastBearing; d = ((d + 540) % 360) - 180;
    const W = this.stripW || 440, x = W / 2 + clamp(d, -58, 58) * (W / 150);
    this.set('au_m', x.toFixed(0), (v) => { this.auM.style.display = ''; this.auM.style.left = v + 'px'; });
  }
  // Rucksack: Gewichtsbalken unter der Ausdauer + Hinweis zum Aufheben unter dem Fadenkreuz
  beute(s) {
    if (!this.beEl) {
      const css = document.createElement('style');
      css.textContent = `#ruck{margin:8px auto 0;width:190px;white-space:nowrap;font:600 10px/1 var(--mono,monospace);letter-spacing:.2em;color:#e9dcc0;opacity:0;transition:opacity .4s;text-align:center}
#ruck.on{opacity:1}#ruck b{display:block;height:4px;margin-bottom:5px;background:rgba(255,255,255,.16);overflow:hidden}
#ruck i{display:block;height:100%;transform-origin:0 50%;transform:scaleX(0);background:#e9c98a;transition:transform .25s}
#ruck.schwer i{background:#ff9a4a}#ruck.voll i{background:#ff5a48}#ruck.voll{color:#ffb3a6}
#nimm{position:absolute;left:50%;top:64%;transform:translateX(-50%);font:600 12px/1 var(--mono,monospace);letter-spacing:.2em;color:#fff2d0;text-shadow:0 0 12px #ffb02e;padding:8px 14px;border:1px solid rgba(255,200,120,.5);background:rgba(20,12,4,.55);white-space:nowrap;opacity:0;transition:opacity .15s}`;
      document.head.appendChild(css);
      const r = document.createElement('div'); r.id = 'ruck'; r.innerHTML = '<b><i></i></b><span></span>';
      this.mode.parentNode.insertBefore(r, this.mode);
      const n = document.createElement('div'); n.id = 'nimm'; this.el.appendChild(n);
      this.beEl = r; this.beBar = r.querySelector('i'); this.beLab = r.querySelector('span'); this.beNimm = n;
    }
    this.beLast = s.n > 0;
    this.set('be_on', s.n > 0, (v) => this.beEl.classList.toggle('on', v));
    this.set('be_bar', s.last.toFixed(3), (v) => (this.beBar.style.transform = `scaleX(${v})`));
    this.set('be_cls', s.last > 0.9 ? 'voll' : s.last > 0.55 ? 'schwer' : '', (v) => { this.beEl.classList.toggle('voll', v === 'voll'); this.beEl.classList.toggle('schwer', v === 'schwer'); });
    this.set('be_lab', 'RUCKSACK ' + s.kg.toFixed(1).replace('.', ',') + ' / ' + s.max + ' KG', (v) => (this.beLab.textContent = v));
    this.set('be_hin', s.hinweis, (v) => { if (v) this.beNimm.textContent = v; this.beNimm.style.opacity = v ? 1 : 0; });
  }
  // Alarm-Anzeige oben links: drei Felder (füllen sich mit dem Pegel), Stufenname, bei Stufe 3 Balken bis zur Räumung
  alarm(s) {
    if (!this.alEl) {
      const css = document.createElement('style');
      css.textContent = `#alarm{position:absolute;left:18px;top:18px;text-align:left;font:600 11px/1 var(--mono,monospace);letter-spacing:.22em;color:#ffd9a0;opacity:0;transition:opacity .5s}
#alarm.on{opacity:1}#alarm .seg{display:flex;gap:4px;justify-content:flex-start;margin-bottom:7px}
#alarm .seg b{display:block;width:34px;height:6px;background:rgba(255,255,255,.16);overflow:hidden}
#alarm .seg i{display:block;height:100%;width:100%;transform-origin:0 50%;transform:scaleX(0);background:#ffb02e;box-shadow:0 0 8px #ff9a1f}
#alarm.s2{color:#ffb38a}#alarm.s2 .seg i{background:#ff7a3c;box-shadow:0 0 8px #ff5a1f}
#alarm.s3{color:#ff8f80}#alarm.s3 .seg i{background:#ff3b2a;box-shadow:0 0 10px #ff2a18}
#alarm .sub{margin-top:6px;font-size:9px;letter-spacing:.2em;opacity:.7;min-height:9px}
#alarm .fang{margin:7px 0 0 0;width:110px;height:3px;background:rgba(255,255,255,.16);display:none}#alarm.fest .fang{display:block}
#fangmitte{position:fixed;left:50%;top:27%;transform:translateX(-50%);z-index:28;pointer-events:none;text-align:center;font-family:var(--mono,monospace);color:#ffd2ca;opacity:0;transition:opacity .15s}
#fangmitte.on{opacity:1}#fangmitte b{display:block;font-weight:700;font-size:clamp(54px,11vw,110px);line-height:1;color:#fff;text-shadow:0 0 26px #ff2a18,0 0 8px #ff2a18,0 3px 6px #000}
#fangmitte span{display:block;margin-top:8px;font:700 clamp(11px,1.6vw,15px)/1.5 var(--mono,monospace);letter-spacing:.22em;text-shadow:0 1px 4px #000,0 0 12px #000}
#fangmitte i{display:block;margin:10px auto 0;width:min(320px,50vw);height:5px;background:rgba(255,255,255,.2);font-style:normal;overflow:hidden}#fangmitte i u{display:block;height:100%;background:#ff4a36;transform-origin:0 50%}
#alarm .fang i{display:block;height:100%;background:#fff;transform-origin:0 50%;transform:scaleX(0)}
#alrand{position:fixed;inset:0;pointer-events:none;box-shadow:inset 0 0 22vmin 4vmin rgba(255,40,20,.55);opacity:0;transition:opacity .25s}
#blende{position:fixed;inset:0;background:#000;display:flex;align-items:center;justify-content:center;font:600 22px/1 var(--mono,monospace);letter-spacing:.5em;color:#ff5a48;opacity:0;pointer-events:none;transition:opacity 1.6s}
#blende.on{opacity:1;transition:none}`;
      document.head.appendChild(css);
      const e = document.createElement('div'); e.id = 'alarm';
      e.innerHTML = '<div class="seg"><b><i></i></b><b><i></i></b><b><i></i></b></div><span class="lab"></span><div class="sub"></div><div class="fang"><i></i></div>';
      this.el.appendChild(e);
      const r = document.createElement('div'); r.id = 'alrand'; document.body.appendChild(r);
      this.alEl = e; this.alSeg = [...e.querySelectorAll('.seg i')]; this.alLab = e.querySelector('.lab'); this.alSub = e.querySelector('.sub');
      this.alFang = e.querySelector('.fang i'); this.alRand = r;
      const m = document.createElement('div'); m.id = 'fangmitte'; m.innerHTML = '<b></b><span>FESTGEHALTEN<br>G HALTEN + KLICK AUF DIE DROHNE</span><i><u></u></i>'; document.body.appendChild(m);
      this.fmEl = m; this.fmZahl = m.querySelector('b'); this.fmBar = m.querySelector('u');
    }
    this.set('al_on', s.pegel > 0.01 || s.fang > 0, (v) => this.alEl.classList.toggle('on', v));
    for (let i = 0; i < 3; i++) this.set('al_s' + i, clamp(s.pegel - i, 0, 1).toFixed(2), (v) => (this.alSeg[i].style.transform = `scaleX(${v})`));
    this.set('al_st', s.stufe, (v) => { for (let k = 1; k <= 3; k++) this.alEl.classList.toggle('s' + k, v === k); this.alLab.textContent = ['LÄRM', 'AUFMERKSAM', 'GESUCHT', 'RÄUMUNG'][v]; });
    this.set('al_sub', s.fang > 0.02 ? 'FESTGEHALTEN' : s.sinkt ? 'SINKT' : '', (v) => (this.alSub.textContent = v));
    this.set('al_fang', s.fang.toFixed(2), (v) => (this.alFang.style.transform = `scaleX(${v})`));
    const fest = s.fang > 0 || s.rest > 0;
    this.set('al_rand', (fest ? 0.15 + 0.25 * s.fang : s.stufe >= 3 ? 0.35 : s.stufe === 2 ? 0.15 : 0).toFixed(2), (v) => (this.alRand.style.opacity = v));
    this.set('al_fest', fest, (v) => { this.alEl.classList.toggle('fest', v); this.fmEl.classList.toggle('on', v); });
    if (fest) { this.set('fm_z', Math.max(1, Math.ceil(s.rest || 0)), (v) => (this.fmZahl.textContent = v)); this.fmBar.style.transform = `scaleX(${(1 - s.fang).toFixed(3)})`; }
  }
  // Schwarzblende mit Wort (Räumung): sofort schwarz, blendet dann langsam auf
  blende(text) {
    if (!this.blEl) { this.alarm({ pegel: 0, stufe: 0, fang: 0, sinkt: false }); const e = document.createElement('div'); e.id = 'blende'; document.body.appendChild(e); this.blEl = e; }
    this.blEl.textContent = text; this.blEl.classList.add('on');
    clearTimeout(this.blT); this.blT = setTimeout(() => this.blEl.classList.remove('on'), 900);
  }
  toggleHint() { this.hintT =this.hint.classList.contains('off') ? 1e9 : 0; }

  update(dt, s) {
    // --- Kompass: Blickrichtung der Kamera (0° = Norden = -Z) ---
    const bearing = ((-s.camYaw * 180 / Math.PI) % 360 + 360) % 360;
    if (this.stripW === undefined || (this.frameN = (this.frameN || 0) + 1) % 60 === 0) this.stripW = this.strip.clientWidth || 440;   // Layout-Abfrage nur selten
    const W = this.stripW, pxPerDeg = W / 150;
    const bearingNeu = Math.abs(bearing - (this.lastBearing ?? -999)) > 0.05 || this.lastW !== W;
    if (bearingNeu) { this.lastBearing = bearing; this.lastW = W; }
    if (bearingNeu) for (const t of this.ticks) {
      let d = t.d - bearing; d = ((d + 540) % 360) - 180;
      const x = W / 2 + d * pxPerDeg;
      const vis = Math.abs(d) < 80;
      t.e.style.display = vis ? '' : 'none';
      if (vis) t.e.style.left = x.toFixed(1) + 'px';
    }
    // --- Ort ---
    const name = s.place ? s.place.name : null;
    if (name !== this.lastPlace) {
      this.lastPlace = name;
      if (name) { this.placeName.textContent = name; this.place.classList.add('on'); }
      else this.place.classList.remove('on');
    }
    // --- Gleichgewicht ---
    const bx = clamp(s.bal.x, -1.1, 1.1), by = clamp(s.bal.y, -1.1, 1.1);
    const a = bx * ARC, r = RAD + by * 9;                 // rechts kippen -> Marker nach rechts; vorn -> nach außen
    const [mx, my] = pt(a, r);
    this.set('mpos', `translate(${mx.toFixed(1)} ${my.toFixed(1)})`, (v) => this.marker.setAttribute('transform', v));
    const m = Math.max(Math.abs(bx), Math.abs(by));
    this.set('mcls', m > 0.72 ? 'bad' : m > 0.42 ? 'warn' : '', (v) => this.marker.setAttribute('class', v));
    this.set('kQ', s.inp.balL ? 'held' : bx < -0.42 ? 'need' : '', (v) => (this.kQ.className = v));
    this.set('kE', s.inp.balR ? 'held' : bx > 0.42 ? 'need' : '', (v) => (this.kE.className = v));
    // --- Ausdauer ---
    this.set('admin', s.admin ? 'on' : '', (v) => { this.stam.style.display = v ? 'none' : ''; if (this.adminEl) this.adminEl.classList.toggle('on', !!v); });
    if (this.adminEl && s.admin) this.set('aspd', `ADMIN-MODUS · ${Math.round((s.speed || 0) * 3.6)} KM/H`, (v) => (this.adminEl.textContent = v));
    this.set('stam', `scaleX(${s.stamina.toFixed(3)})`, (v) => (this.stamBar.style.transform = v));
    this.set('scls', s.exhausted ? 'empty' : s.stamina < 0.3 ? 'low' : '', (v) => (this.stam.className = v));
    const modeText = { run: 'LAUFEN', careful: 'SCHLEICHEN', stumble: 'GESTOLPERT', slide: 'RUTSCHEN', cover: 'DECKUNG', air: '', walk: '' }[s.mode] || '';
    this.set('mode', s.stabilize ? 'STABILISIEREN' : modeText, (v) => (this.mode.textContent = v));
    // HUD-Elemente blenden sich zurück, wenn alles ruhig ist
    const busy = this.beLast || s.admin || m > 0.2 || s.stamina < 0.98 || s.mode === 'run' || s.inp.balL || s.inp.balR || s.mode === 'careful';
    this.vis += ((busy ? 1 : 0.28) - this.vis) * Math.min(1, dt * (busy ? 6 : 0.8));
    this.set('mvis', this.vis.toFixed(2), (v) => (this.meters.style.opacity = v));
    // --- Hinweise / Meldungen ---
    if (this.hintT > 0) { this.hintT -= dt; if (this.hintT <= 0) this.hint.classList.add('off'); else this.hint.classList.remove('off'); }
    if (this.toastT > 0) { this.toastT -= dt; if (this.toastT <= 0) this.toastEl.classList.remove('on'); }
    if (this.flashT > 0) { this.flashT = Math.max(0, this.flashT - dt * 1.5); this.set('flash', this.flashT.toFixed(2), (v) => (this.flash.style.opacity = v)); }
    if (this.debug) this.fps.textContent = s.debugText || '';
    const st = s.stream;
    this.set('stream', st && st.active ? `STADT LÄDT … ${st.loaded}/${st.total}` : '', (v) => (this.streamEl.textContent = v));
  }
  toggleDebug() { this.debug = !this.debug; this.fps.classList.toggle('on', this.debug); }
}
