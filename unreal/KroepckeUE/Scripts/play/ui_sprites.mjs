// UI-Sprites aus der Browserversion für den 1:1-Nachbau in Unreal (UMG).
// Rendert die echten DOM-Elemente (Startbildschirm, Spielstart, HUD, Pause, Karte) einzeln mit transparentem Hintergrund
// in doppelter Auflösung (2 px je CSS-px = devicePixelRatio dieses Rechners) und schreibt Import/ui/sprites/*.png + layout.json.
// node ui_sprites.mjs [nur=start,spiel]   (Server auf 5177 muss laufen)
import { spawn } from 'node:child_process';
import { writeFileSync, mkdirSync, readFileSync } from 'node:fs';
import { join } from 'node:path';

const ROOT = 'C:/Users/luca/Documents/Sensing Space/Claude Code/output/hannover';
const OUT = ROOT + '/unreal/KroepckeUE/Import/ui/sprites';
mkdirSync(OUT, { recursive: true });
const NUR = (process.argv[2] || 'start,spiel').split(',');
const PORT = 9353, DSF = 2;
const prof = join(process.env.TEMP || '.', 'cdp_sprites_' + PORT);
const chrome = spawn('C:/Program Files/Google/Chrome/Application/chrome.exe', [
  '--headless=new', `--remote-debugging-port=${PORT}`, `--user-data-dir=${prof}`, '--window-size=1920,1080',
  '--use-angle=d3d11', '--enable-gpu', '--ignore-gpu-blocklist', '--no-first-run', '--mute-audio', '--hide-scrollbars',
  '--disable-background-timer-throttling', '--disable-renderer-backgrounding', '--force-color-profile=srgb', 'about:blank'], { stdio: 'ignore' });
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
let ws, id = 0; const pend = new Map();
async function connect() {
  for (let i = 0; i < 40; i++) {
    try { const l = await (await fetch(`http://127.0.0.1:${PORT}/json/list`)).json(); const p = l.find((x) => x.type === 'page'); if (p) return p.webSocketDebuggerUrl; } catch {}
    await sleep(500);
  }
  throw new Error('kein CDP');
}
const send = (method, params = {}) => new Promise((res, rej) => { const i = ++id; pend.set(i, { res, rej }); ws.send(JSON.stringify({ id: i, method, params })); });
const ev = async (expr, timeout = 180000) => {
  const r = await send('Runtime.evaluate', { expression: expr, awaitPromise: true, returnByValue: true, timeout });
  if (r.exceptionDetails) throw new Error(expr.slice(0, 120) + ' :: ' + JSON.stringify(r.exceptionDetails).slice(0, 500)); return r.result.value;
};
const LAYOUT = (() => { try { return JSON.parse(readFileSync(OUT + '/layout.json', 'utf8')); } catch { return { sprites: {}, info: {} }; } })();
let VW = 0, VH = 0;

const HELFER = `window.__ui = {
  solo(el, hide) {
    for (const e of document.querySelectorAll('body *')) { if (e.dataset.v0 === undefined) e.dataset.v0 = e.style.visibility; e.style.visibility = 'hidden'; }
    el.style.visibility = 'visible'; for (const e of el.querySelectorAll('*')) e.style.visibility = '';
    for (const s of hide) for (const e of el.querySelectorAll(s)) e.style.visibility = 'hidden';
  },
  restore() { for (const e of document.querySelectorAll('[data-v0]')) { e.style.visibility = e.dataset.v0; delete e.dataset.v0; } },
  box(el) { const r = el.getBoundingClientRect(); return [r.x, r.y, r.width, r.height]; },
  style(el) { const c = getComputedStyle(el); return { size: c.fontSize, weight: c.fontWeight, ls: c.letterSpacing, fam: c.fontFamily, color: c.color, shadow: c.textShadow, lh: c.lineHeight, align: c.textAlign }; },
};`;

// sel: JS-Ausdruck, der das Element liefert. o: pad (CSS-px), hide (Selektoren im Element), setup/after (JS), res (px je CSS-px), anchor [ax, ay]
async function cap(name, sel, o = {}) {
  const pad = o.pad ?? 2, res = o.res ?? DSF;
  if (o.setup) await ev(`(async()=>{${o.setup}})()`);
  if (o.wait) await sleep(o.wait);
  const b = await ev(`(()=>{const el=${sel}; if(!el) return null; __ui.solo(el, ${JSON.stringify(o.hide || [])}); return __ui.box(el)})()`);
  if (!b) { console.log('FEHLT', name); await ev('__ui.restore()'); return null; }
  const x0 = Math.max(0, Math.floor(b[0] - pad)), y0 = Math.max(0, Math.floor(b[1] - pad));
  const x1 = Math.min(VW, Math.ceil(b[0] + b[2] + pad)), y1 = Math.min(VH, Math.ceil(b[1] + b[3] + pad));
  const r = await send('Page.captureScreenshot', { format: 'png', clip: { x: x0, y: y0, width: x1 - x0, height: y1 - y0, scale: res / DSF } });
  writeFileSync(join(OUT, name + '.png'), Buffer.from(r.data, 'base64'));
  await ev('__ui.restore()');
  if (o.after) await ev(`(async()=>{${o.after}})()`);
  LAYOUT.sprites[name] = { x: x0, y: y0, w: x1 - x0, h: y1 - y0, res, el: b.map((v) => +v.toFixed(2)), anchor: o.anchor || [0, 0], vw: VW, vh: VH, ...(o.extra || {}) };
  process.stdout.write(name + ' ');
  return LAYOUT.sprites[name];
}
async function seite(url, w, h, css) {
  VW = w; VH = h;
  await send('Emulation.setDeviceMetricsOverride', { width: w, height: h, deviceScaleFactor: DSF, mobile: false });
  await send('Emulation.setDefaultBackgroundColorOverride', { color: { r: 0, g: 0, b: 0, a: 0 } });
  await send('Page.navigate', { url }); await sleep(1500);
  await ev(HELFER);
  return css;
}
// Zusätze der Unreal-Fassung im Stil der Browserseite: Bolt-Roller (Hilfe, Start-Tasten, Tacho), Lautstärkeregler
const ZUSATZ = () => ev(`(()=>{
  for(const e of document.querySelectorAll('#hint li,#start .keys span')) if(e.textContent.includes('Gleichgewicht')) e.remove();   // in Unreal abgeschafft (16.12.)
  const ul=document.querySelector('#hint ul'); if(ul&&!ul.dataset.z){ul.dataset.z=1;const li=document.createElement('li');
    li.innerHTML='<kbd>E</kbd> Bolt-Roller auf-/absteigen · <kbd>W</kbd><kbd>S</kbd> Gas/Bremse · <kbd>A</kbd><kbd>D</kbd> lenken · <kbd>B</kbd> Klingel';ul.insertBefore(li,ul.children[4]);}
  const ks=document.querySelector('#start .keys'); if(ks&&!ks.dataset.z){ks.dataset.z=1;const sp=document.createElement('span');sp.innerHTML='<kbd>E</kbd> Bolt-Roller';ks.insertBefore(sp,ks.lastElementChild);}
  const box=document.getElementById('opts'); if(box&&!document.getElementById('snd-master'))
    for(const [id,l,v] of [['snd-master','Lautstärke',0.8],['snd-umgebung','Umgebungsgeräusche',1],['snd-effekte','Effekte (Schritte, Roller)',1]]){
      const row=document.createElement('label');row.className='opt';const n=document.createElement('span');n.textContent=l;const i=document.createElement('input');
      Object.assign(i,{type:'range',id,min:0,max:1,step:0.05,value:v});const o=document.createElement('output');const f=()=>o.textContent=Math.round(i.value*100)+' %';i.addEventListener('input',f);f();
      row.append(n,i,o);box.appendChild(row);}
  return 1})()`);
const css = (t) => ev(`(()=>{const s=document.createElement('style');s.textContent=${JSON.stringify(t)};document.head.appendChild(s);return 1})()`);

try {
  ws = new WebSocket(await connect());
  await new Promise((r) => ws.addEventListener('open', r));
  // Andis aus der Auswahl (Nutzer 3.12.): nur beim Aufnehmen aus main.js gefiltert, die Browserversion bleibt unverändert
  ws.addEventListener('message', (m) => { const d = JSON.parse(m.data); if (d.method !== 'Fetch.requestPaused') return;
    const js = readFileSync(ROOT + '/startbildschirm/main.js', 'utf8').replace(/  \{ id: 'andis'[\s\S]*?\},\r?\n\];/, '];');
    if (js.includes("id: 'andis', sh")) console.log('ANDIS NICHT GEFILTERT');
    send('Fetch.fulfillRequest', { requestId: d.params.requestId, responseCode: 200, responseHeaders: [{ name: 'Content-Type', value: 'text/javascript; charset=utf-8' }], body: Buffer.from(js, 'utf8').toString('base64') }); });
  ws.addEventListener('message', (m) => { const d = JSON.parse(m.data); if (d.id && pend.has(d.id)) { const p = pend.get(d.id); pend.delete(d.id); d.error ? p.rej(new Error(d.error.message)) : p.res(d.result); } });
  await send('Page.enable'); await send('Runtime.enable');
  await send('Fetch.enable', { patterns: [{ urlPattern: '*/startbildschirm/main.js*' }] });

  const LEICHT = process.argv[3] === 'leicht';      // ohne 3D: Splats/Meshes bzw. Spiel-Skript blockieren (wenig RAM neben dem Editor)
  if (LEICHT) { await send('Network.enable'); await send('Network.setBlockedURLs', { urls: ['*.spz*', '*.ply*', '*.glb*', '*.sog*', '*.splat*', '*.ksplat*', '*.bin*', '*5177/main.js*'] }); }
  // ======================= Startbildschirm (Rahmen 1588 x 991 = Viewport, Maßstab 1) =======================
  if (NUR.includes('start')) {
    await seite('http://localhost:5177/startbildschirm/', 1588, 991);
    await ev(`new Promise(r=>{const t=setInterval(()=>{const l=document.getElementById('loading');if(l&&getComputedStyle(l).opacity<0.05){clearInterval(t);r(1)}},400);setTimeout(()=>r(0),${LEICHT ? 5000 : 60000})})`);
    await css(`#world{visibility:hidden!important} html,body,#stage{background:transparent!important}
      *,*::before,*::after{transition:none!important;animation-play-state:paused!important}
      .nav-item.h{color:var(--bone)!important}.nav-item.h::after{transform:scaleX(1)!important}
      #play-tab.h{background:var(--teal)!important} .gear.h svg{fill:var(--bone)!important}
      .arrow.h path{fill:rgba(255,180,60,.45)!important}
      .btn.h::after{border-color:rgba(255,255,255,.55)!important}.btn.primary.h{filter:brightness(1.1)}.btn.ghost.h{background:rgba(236,232,225,.12)!important}
      .card.h{border-color:rgba(236,232,225,.6)!important} .card{background:transparent!important} .card canvas{visibility:hidden!important}
      #loading{display:none!important}`);
    await sleep(300);
    LAYOUT.info.start = { frame: [1588, 991], oy: await ev(`getComputedStyle(document.getElementById('stage')).getPropertyValue('--oy')`) };
    const A = { anchor: [0, 0] };
    await cap('st_grade', `document.getElementById('grade')`, { pad: 0, res: 0.5, ...A });
    await cap('st_topbar', `document.getElementById('topbar')`, { pad: 2, hide: ['.nav-item', '#play-tab', '.gear svg'], ...A });
    const NAV = ['spind', 'auftraege', 'optionen'];
    for (let i = 0; i < 3; i++) {
      const s = `document.querySelectorAll('.nav-item')[${i}]`;
      await cap('st_nav_' + NAV[i], s, A);
      await cap('st_nav_' + NAV[i] + '_h', s, { ...A, setup: `${s}.classList.add('h')`, after: `${s}.classList.remove('h')` });
    }
    await cap('st_play', `document.getElementById('play-tab')`, A);
    await cap('st_play_h', `document.getElementById('play-tab')`, { ...A, setup: `document.getElementById('play-tab').classList.add('h')`, after: `document.getElementById('play-tab').classList.remove('h')` });
    await cap('st_gear', `document.querySelector('.gear svg')`, A);
    await cap('st_gear_h', `document.querySelector('.gear svg')`, { ...A, setup: `document.querySelector('.gear').classList.add('h')`, after: `document.querySelector('.gear').classList.remove('h')` });
    for (const a of ['prev', 'next']) {
      await cap('st_' + a, `document.getElementById('${a}')`, { pad: 14, ...A });
      await cap('st_' + a + '_h', `document.getElementById('${a}')`, { pad: 14, ...A, setup: `document.getElementById('${a}').classList.add('h')`, after: `document.getElementById('${a}').classList.remove('h')` });
    }
    await cap('st_panelbg', `document.getElementById('panel')`, { pad: 100, hide: [':scope > *'], ...A });
    await cap('st_rule', `document.querySelector('.rule')`, { pad: 3, hide: ['span'], ...A });
    for (const [b, n] of [['btn-ready', 'ready'], ['btn-custom', 'custom']]) {
      await cap('st_' + n, `document.getElementById('${b}')`, { pad: 3, ...A });
      await cap('st_' + n + '_h', `document.getElementById('${b}')`, { pad: 3, ...A, setup: `document.getElementById('${b}').classList.add('h')`, after: `document.getElementById('${b}').classList.remove('h')` });
    }
    await cap('st_rosterline', `document.getElementById('roster')`, { pad: 20, hide: ['.card'], ...A });
    for (let i = 0; i < 4; i++) {
      await ev(`document.querySelectorAll('.card')[${i}].click()`); await sleep(450);
      await cap('st_role_' + i, `document.querySelector('.role')`, { pad: 3, ...A });
      await cap('st_name_' + i, `document.getElementById('c-name')`, { pad: 34, ...A });
      await cap('st_index_' + i, `document.querySelector('.rule span')`, { pad: 2, ...A });
      await cap('st_stats_' + i, `document.getElementById('stats')`, { pad: 22, ...A });
      await cap('st_bio_' + i, `document.getElementById('c-bio')`, { pad: 3, ...A });
      const c = `document.querySelectorAll('.card')[${i}]`, c2 = `document.querySelectorAll('.card')[${(i + 1) % 4}]`;
      await cap(`st_card_${i}_a`, c, { pad: 26, ...A });
      await cap(`st_card_${(i + 1) % 4}_n`, c2, { pad: 26, ...A });
      await cap(`st_card_${(i + 1) % 4}_h`, c2, { pad: 26, ...A, setup: `${c2}.classList.add('h')`, after: `${c2}.classList.remove('h')` });
    }
    await ev(`document.querySelectorAll('.card')[0].click()`); await sleep(450);
    LAYOUT.info.start.cards = await ev(`[...document.querySelectorAll('.card')].map(e=>__ui.box(e))`);
    await cap('st_hint', `document.getElementById('hint')`, { pad: 2, ...A });
    // Ladeanzeige (#loading: LÄDT + Spur; der laufende Balken ist i::after, 40 % breit, 1,1 s ease-in-out)
    await css(`#loading.zeig{display:flex!important;opacity:1!important} #loading.ohnebalken i::after{display:none!important}
      #loading.nurbalken span{visibility:hidden!important} #loading.nurbalken i{background:transparent!important} #loading.nurbalken i::after{animation:none!important;left:30%!important}`);
    await cap('st_lade', `document.getElementById('loading')`, { pad: 2, ...A, setup: `document.getElementById('loading').className='zeig ohnebalken'` });
    LAYOUT.info.start.lade_spur = await ev(`__ui.box(document.querySelector('#loading i'))`);
    await cap('st_lade_seg', `document.getElementById('loading')`, { pad: 2, ...A, setup: `document.getElementById('loading').className='zeig nurbalken'`, after: `document.getElementById('loading').className=''` });
    const TOASTS = ['SPIND', 'AUFTRÄGE', 'OPTIONEN', 'ANPASSEN', 'LUCA 1 · EINSATZ', 'LUCA 2 · EINSATZ', 'MO · EINSATZ', 'CARLOS · EINSATZ'];
    LAYOUT.info.start.toasts = {};
    for (let i = 0; i < TOASTS.length; i++) {
      LAYOUT.info.start.toasts[TOASTS[i]] = 'st_toast_' + i;
      await cap('st_toast_' + i, `document.getElementById('toast')`, { pad: 34, ...A, setup: `const t=document.getElementById('toast');t.textContent=${JSON.stringify(TOASTS[i])};t.style.opacity=1`, after: `document.getElementById('toast').style.opacity=0` });
    }
    console.log('\nStart fertig');
  }

  // ======================= Nur Neues der Spielseite ohne Spiel-Skript (3.12.): Hilfe, Start-Panel, Tacho, Pause =======================
  if (NUR.includes('neu')) {
    const I = LAYOUT.info.spiel, opt0 = I.optionen.filter((o) => !o.id.startsWith('snd-'));
    const FMT = { 'atmo-time': `(x)=>String(Math.floor(x)).padStart(2,'0')+':'+String(Math.round((x%1)*60)).padStart(2,'0')`, 'atmo-weather': `(x)=>['Klar','Diesig','Nebel','Bedeckt','Regen'][x]`, 'atmo-fog': `(x)=>x+'×'`,
      'atmo-ev': `(x)=>x+' EV'`, 'atmo-con': `(x)=>x+'×'`, 'atmo-view': `(x)=>x+' m'`, 'atmo-kpx3': `(x)=>x+' px'`, 'atmo-size3': `(x)=>x+'×'`, 'opt-dup': `(x)=>x+'×'`, 'opt-res': `(x)=>x+' %'` };
    const basis = `(()=>{const b=document.getElementById('opts');for(const o of ${JSON.stringify(opt0.map((o) => ({ id: o.id, label: o.label, min: o.min, max: o.max, step: o.step, wert: o.wert })))}){
      const F={${Object.entries(FMT).map(([k, f]) => `'${k}':${f}`).join(',')}}; const row=document.createElement('label');row.className='opt';const n=document.createElement('span');n.textContent=o.label;
      const i=document.createElement('input');Object.assign(i,{type:'range',id:o.id,min:o.min,max:o.max,step:o.step,value:o.wert});const u=document.createElement('output');const f=()=>u.textContent=(F[o.id]||((x)=>x+''))(+i.value);i.addEventListener('input',f);f();row.append(n,i,u);b.appendChild(row);}return 1})()`;
    const grund = `#gl{visibility:hidden!important} html,body{background:transparent!important} *,*::before,*::after{transition:none!important;animation:none!important}
      .menu-btn.h{border-color:var(--accent)!important;color:var(--accent)!important} .menu-btn.primary.h{background:var(--accent)!important;border-color:var(--accent)!important;color:#0c1014!important}
      .menu-btn.exit.h{border-color:var(--bad)!important;color:var(--bad)!important} #hud{opacity:1!important;visibility:visible}`;
    await seite('http://localhost:5177/?atmo&figur=bv9', 1920, 1080); await ev(basis); await ZUSATZ(); await css(grund); await sleep(800);
    const SPANEL = `(()=>{document.getElementById('source').textContent='Unreal Engine 5.8 · Lumen · Stadtmodell Hannover-Mitte';const s=document.getElementById('status');s.classList.add('done');s.querySelector('span').textContent='Bereit';document.getElementById('go').disabled=false;return 1})()`;
    await ev(SPANEL);
    await cap('sp_panel', `document.querySelector('#start .panel')`, { pad: 3, hide: ['#go'], anchor: [0.5, 0.5] }); await cap('sp_go', `document.getElementById('go')`, { pad: 3, anchor: [0.5, 0.5] });
    await ev(`(()=>{document.getElementById('hint').classList.remove('off');for(const e of [document.getElementById('hud')]){e.classList.remove('off');e.style.opacity=1}return 1})()`);
    await cap('hud_hint', `document.getElementById('hint')`, { pad: 2, anchor: [0, 1] });
    // Tacho (Bolt-Roller): Ziffern als Text (Teko), Rest als Bild; Stil wie #stamina
    await ev(`(()=>{const t=document.createElement('div');t.id='tacho';t.style.cssText='position:fixed;left:50%;bottom:64px;width:240px;height:96px;margin-left:-120px;z-index:30;font-family:Rajdhani,sans-serif;color:#f2f5f7;text-shadow:0 1px 3px rgba(0,0,0,.45)';
      t.innerHTML='<b id="t-ziff" style="position:absolute;left:0;top:0;width:132px;text-align:right;font:500 78px/78px Teko,sans-serif">20</b><span id="t-kmh" style="position:absolute;left:142px;top:38px;font-weight:600;font-size:17px;letter-spacing:.18em">KM/H</span><span id="t-max" style="position:absolute;left:142px;top:22px;font-weight:600;font-size:11px;letter-spacing:.2em;color:rgba(159,224,255,.85)">BOLT</span><i id="t-spur" style="position:absolute;left:20px;right:20px;top:82px;height:3px;background:rgba(255,255,255,.22)"></i><i id="t-fuell" style="position:absolute;left:20px;right:20px;top:82px;height:3px;background:#9fe0ff;box-shadow:0 0 8px rgba(79,184,255,.7)"></i>';
      document.body.appendChild(t);return 1})()`);
    await sleep(400);
    for (const [n, id] of [['kmh', 't-kmh'], ['max', 't-max'], ['spur', 't-spur'], ['fuell', 't-fuell']]) await cap('hud_tacho_' + n, `document.getElementById('${id}')`, { pad: n === 'fuell' ? 10 : 2, anchor: [0.5, 1] });
    I.tacho = { ziffern: await ev(`__ui.box(document.getElementById('t-ziff'))`), px: 78 };
    await ev(`(document.getElementById('tacho').remove(),1)`);
    await ev(`(document.getElementById('pause').classList.remove('off'),1)`); await sleep(300);
    await cap('pz_panel', `document.querySelector('#pause .menu')`, { pad: 2, hide: ['.menu-btn', 'input', 'output'], anchor: [0.5, 0.5] });
    await ev(`(document.getElementById('opt-mesh').textContent='Punktwolken-Ansicht',1)`);
    for (const b of ['resume', 'opt-mesh', 'opt-reset', 'to-start']) { const s = `document.getElementById('${b}')`;
      await cap('pz_' + b, s, { pad: 2, anchor: [0.5, 0.5] }); await cap('pz_' + b + '_h', s, { pad: 2, anchor: [0.5, 0.5], setup: `${s}.classList.add('h')`, after: `${s}.classList.remove('h')` }); }
    I.optionen = [];
    for (const idn of await ev(`[...document.querySelectorAll('#opts input')].map(e=>e.id)`)) I.optionen.push(await ev(`(()=>{const e=document.getElementById(${JSON.stringify(idn)});const row=e.closest('.opt');const out=row.querySelector('output');
      const v=e.value, werte=[];const n=Math.min(400,Math.round((+e.max - +e.min)/(+e.step||1)));for(let k=0;k<=n;k++){e.value=+e.min+(+e.max - +e.min)*k/n;e.dispatchEvent(new Event('input'));werte.push([+e.value,out.textContent]);}
      e.value=v;e.dispatchEvent(new Event('input'));return {id:e.id,label:row.querySelector('span').textContent,min:+e.min,max:+e.max,step:+e.step,wert:+e.value,box:__ui.box(e),out:__ui.box(out),werte,stil:__ui.style(out)}})()`));
    // Regler-Sprites: gleiche Optik wie bisher, aber neue Lage -> el/x/y von der ersten Zeile neu messen
    for (const [n, f] of [['min', 'e.min'], ['max', 'e.max'], ['mid', '(+e.min + +e.max)/2']]) await cap('pz_rng_' + n, `document.getElementById('atmo-ev')`, { pad: 3, anchor: [0.5, 0.5], setup: `const e=document.getElementById('atmo-ev');e.value=${f}` });
    await cap('pz_chk_on', `document.getElementById('opt-hint')`, { pad: 2, anchor: [0.5, 0.5], setup: `document.getElementById('opt-hint').checked=true` });
    await cap('pz_chk_off', `document.getElementById('opt-hint')`, { pad: 2, anchor: [0.5, 0.5], setup: `document.getElementById('opt-hint').checked=false` });
    I.checks = await ev(`['opt-hint','opt-brille','opt-admin'].map(i=>({id:i,box:__ui.box(document.getElementById(i))}))`); I.panel = await ev(`__ui.box(document.querySelector('#pause .menu'))`);
    LAYOUT.info.sp_varianten = [];
    for (const [w, h] of [[640, 360], [960, 540], [1014, 582], [1280, 720], [1280, 800], [1440, 900], [1600, 900], [1920, 1080]]) {
      await seite('http://localhost:5177/?atmo&figur=bv9', w, h); await ZUSATZ(); await css(grund); await ev(SPANEL); await sleep(400);
      await cap(`sp_panel_${w}x${h}`, `document.querySelector('#start .panel')`, { pad: 3, hide: ['#go'], anchor: [0.5, 0.5] }); await cap(`sp_go_${w}x${h}`, `document.getElementById('go')`, { pad: 3, anchor: [0.5, 0.5] }); LAYOUT.info.sp_varianten.push([w, h]);
    }
    await seite('http://localhost:5177/?atmo&figur=bv9', 1920, 1080); await ZUSATZ(); await css(grund + '#hint{max-width:300px!important;font-size:11.5px!important}');
    await ev(`(document.getElementById('hint').classList.remove('off'),document.getElementById('hud').classList.remove('off'),1)`); await sleep(400);
    await cap('hud_hint_schmal', `document.getElementById('hint')`, { pad: 2, anchor: [0, 1] });
    console.log('\nNeu fertig');
  }
  // ======================= Spielseite (1920 x 1080) =======================
  if (NUR.includes('spiel')) {
    await seite('http://localhost:5177/?atmo&figur=bv9', 1920, 1080);
    await ev(`new Promise(r=>{const t=setInterval(()=>{if(window.__game&&__game.ready){clearInterval(t);r(1)}},500);setTimeout(()=>r(0),170000)})`);
    await ev(HELFER); await ZUSATZ();
    await css(`#gl{visibility:hidden!important} html,body{background:transparent!important}
      *,*::before,*::after{transition:none!important;animation:none!important}
      #compass{-webkit-mask-image:none!important;mask-image:none!important}
      .menu-btn.h{border-color:var(--accent)!important;color:var(--accent)!important}
      .menu-btn.primary.h{background:var(--accent)!important;border-color:var(--accent)!important;color:#0c1014!important}
      .menu-btn.exit.h{border-color:var(--bad)!important;color:var(--bad)!important}
      #minimap canvas{visibility:hidden!important} #meters{opacity:1!important} #hud{opacity:1!important}`);
    await sleep(500);
    const I = LAYOUT.info.spiel = { vp: [1920, 1080] };
    // --- Spielstart-Panel (HANNOVER) ---
    await ev(`(()=>{document.getElementById('source').textContent='Unreal Engine 5.8 · Lumen · Stadtmodell Hannover-Mitte';const s=document.getElementById('status');s.classList.add('done');s.querySelector('span').textContent='Bereit';document.getElementById('go').disabled=false;return 1})()`);
    await cap('sp_panel', `document.querySelector('#start .panel')`, { pad: 3, hide: ['#go'], anchor: [0.5, 0.5] });
    await cap('sp_go', `document.getElementById('go')`, { pad: 3, anchor: [0.5, 0.5] });
    I.start_style = await ev(`__ui.style(document.getElementById('start'))`);
    // --- HUD ---
    await ev(`(__game.start(), __game.hud.show(true), new Promise(r=>setTimeout(r,1500)))`);
    await ev(`(()=>{document.getElementById('hint').classList.remove('off');document.getElementById('meters').style.opacity=1;return 1})()`);
    await cap('hud_hint', `document.getElementById('hint')`, { pad: 2, anchor: [0, 1] });
    I.compass = await ev(`__ui.box(document.getElementById('compass'))`);
    const LAB = ['N', 'NO', 'O', 'SO', 'S', 'SW', 'W', 'NW'];
    for (const l of LAB) {
      const s = `[...document.querySelectorAll('#compass-strip b')].find(e=>e.textContent===${JSON.stringify(l)})`;
      await cap('hud_k_' + l, s, { pad: 3, anchor: [0.5, 0], setup: `const e=${s};e.style.display='';e.style.left='220px'`, extra: { cx: I.compass[0] + 220 } });
    }
    await cap('hud_k_tick', `document.querySelector('#compass-strip i')`, { pad: 1, anchor: [0.5, 0], setup: `const e=document.querySelector('#compass-strip i');e.style.display='';e.style.left='220px'`, extra: { cx: I.compass[0] + 220 } });
    await cap('hud_k_needle', `document.querySelector('#compass .needle')`, { pad: 2, anchor: [0.5, 0] });
    // Orte (aus manifest.json labels)
    const man = JSON.parse(readFileSync(ROOT + '/web/assets/city/manifest.json', 'utf8'));
    I.orte = {};
    const orte = [...new Set((man.labels || []).map((l) => l.name))];
    for (let i = 0; i < orte.length; i++) {
      I.orte[orte[i]] = 'hud_ort_' + i;
      await cap('hud_ort_' + i, `document.getElementById('place')`, { pad: 3, anchor: [0.5, 0], setup: `const p=document.getElementById('place');p.querySelector('span').textContent=${JSON.stringify(orte[i])};p.classList.add('on')` });
    }
    I.place_style = await ev(`__ui.style(document.querySelector('#place span'))`);
    // Gleichgewicht + Ausdauer + Modus
    const mt = await ev(`document.getElementById('bal-marker').getAttribute('transform')`);
    await cap('hud_bal', `document.getElementById('balance')`, { pad: 6, hide: ['#bal-marker'], anchor: [0.5, 1], extra: { svg: await ev(`__ui.box(document.getElementById('balance'))`) } });
    for (const [c, n] of [['', 'n'], ['warn', 'w'], ['bad', 'b']])
      await cap('hud_mark_' + n, `document.getElementById('bal-marker')`, { pad: 3, anchor: [0.5, 1], setup: `const m=document.getElementById('bal-marker');m.setAttribute('class',${JSON.stringify(c)});m.style.visibility='visible'`, extra: { transform: mt } });
    for (const k of ['kQ', 'kE']) for (const [c, n] of [['', 'n'], ['need', 'need'], ['held', 'held']])
      await cap(`hud_${k}_${n}`, `document.getElementById('${k}')`, { pad: 6, anchor: [0.5, 1], setup: `document.getElementById('${k}').className=${JSON.stringify(c)}`, after: `document.getElementById('${k}').className=''` });
    await cap('hud_stam_track', `document.getElementById('stamina')`, { pad: 1, hide: ['i', 'span'], anchor: [0.5, 1] });
    for (const [c, n] of [['', 'n'], ['low', 'low'], ['empty', 'empty']])
      await cap('hud_stam_' + n, `document.querySelector('#stamina i')`, { pad: 1, anchor: [0.5, 1], setup: `const s=document.getElementById('stamina');s.className=${JSON.stringify(c)};s.querySelector('i').style.transform='scaleX(1)'`, after: `document.getElementById('stamina').className=''` });
    await cap('hud_stam_lbl', `document.querySelector('#stamina span')`, { pad: 2, anchor: [0.5, 1] });
    I.modi = {};
    const MODI = ['LAUFEN', 'SCHLEICHEN', 'GESTOLPERT', 'RUTSCHEN', 'DECKUNG', 'STABILISIEREN', 'AM SEIL', 'ZIELEN', 'GELÄNDER', 'ROLLER'];
    for (let i = 0; i < MODI.length; i++) {
      I.modi[MODI[i]] = 'hud_mode_' + i;
      await cap('hud_mode_' + i, `document.getElementById('mode')`, { pad: 3, anchor: [0.5, 1], setup: `document.getElementById('mode').textContent=${JSON.stringify(MODI[i])}` });
    }
    I.mode_style = await ev(`__ui.style(document.getElementById('mode'))`);
    I.meters = await ev(`__ui.box(document.getElementById('meters'))`);
    // Tacho (Bolt-Roller): Ziffern als Text (Teko), Rest als Bild; Stil wie #stamina
    await ev(`(()=>{const t=document.createElement('div');t.id='tacho';t.style.cssText='position:fixed;left:50%;bottom:64px;width:240px;height:96px;margin-left:-120px;z-index:30;font-family:Rajdhani,sans-serif;color:#f2f5f7;text-shadow:0 1px 3px rgba(0,0,0,.45)';
      t.innerHTML='<b id="t-ziff" style="position:absolute;left:0;top:0;width:132px;text-align:right;font:500 78px/78px Teko,sans-serif">20</b><span id="t-kmh" style="position:absolute;left:142px;top:38px;font-weight:600;font-size:17px;letter-spacing:.18em">KM/H</span><span id="t-max" style="position:absolute;left:142px;top:22px;font-weight:600;font-size:11px;letter-spacing:.2em;color:rgba(159,224,255,.85)">BOLT</span><i id="t-spur" style="position:absolute;left:20px;right:20px;top:82px;height:3px;background:rgba(255,255,255,.22)"></i><i id="t-fuell" style="position:absolute;left:20px;right:20px;top:82px;height:3px;background:#9fe0ff;box-shadow:0 0 8px rgba(79,184,255,.7)"></i>';
      document.body.appendChild(t);return 1})()`);
    await sleep(400);
    for (const [n, id] of [['kmh', 't-kmh'], ['max', 't-max'], ['spur', 't-spur'], ['fuell', 't-fuell']]) await cap('hud_tacho_' + n, `document.getElementById('${id}')`, { pad: n === 'fuell' ? 10 : 2, anchor: [0.5, 1] });
    I.tacho = { ziffern: await ev(`__ui.box(document.getElementById('t-ziff'))`), px: 78 };
    await ev(`(document.getElementById('tacho').remove(),1)`);
    // Meldungen (Toast) – bekannte Texte als Bild, andere als Text mit derselben Schrift
    const TOASTS = JSON.parse(readFileSync(ROOT + '/unreal/KroepckeUE/Scripts/play/toasts.json', 'utf8'));
    I.toasts = {};
    for (let i = 0; i < TOASTS.length; i++) {
      I.toasts[TOASTS[i]] = 'hud_toast_' + i;
      await cap('hud_toast_' + i, `document.getElementById('toast')`, { pad: 4, anchor: [0.5, 0.32], setup: `const t=document.getElementById('toast');t.textContent=${JSON.stringify(TOASTS[i])};t.classList.add('on')` });
    }
    I.toast_style = await ev(`__ui.style(document.getElementById('toast'))`);
    I.toast_box = await ev(`__ui.box(document.getElementById('toast'))`);
    await ev(`document.getElementById('toast').classList.remove('on')`);
    // Hinweis unter dem Fadenkreuz
    I.prompts = {};
    const PROMPTS = ['KLICK · GELÄNDER RUNTERRUTSCHEN', 'E · BOLT FAHREN', 'E · ABSTEIGEN'];
    for (let i = 0; i < PROMPTS.length; i++) {
      I.prompts[PROMPTS[i]] = 'hud_prompt_' + i;
      await cap('hud_prompt_' + i, `document.getElementById('prompt')||(__game.hud.setPrompt(${JSON.stringify(PROMPTS[i])}),document.getElementById('prompt'))`, { pad: 16, anchor: [0.5, 0.58], setup: `const h=__game.hud;if(h._sp)h.setPrompt=h._sp;h.setPrompt('');h.setPrompt(${JSON.stringify(PROMPTS[i])});h._sp=h.setPrompt;h.setPrompt=()=>{};document.getElementById('prompt').style.opacity=1` });
    }
    await ev(`(__game.hud._sp&&(__game.hud.setPrompt=__game.hud._sp), __game.hud.setPrompt(''),1)`);
    // Grappler-Fadenkreuz
    const G = (o) => `(__game.hud.grapple(${JSON.stringify(o)}), document.getElementById('grap').classList.add('on'), document.getElementById('grap').style.opacity=1)`;
    await cap('hud_grap_ring', `document.querySelector('#grap .ring')`, { pad: 12, anchor: [0.5, 0.5], setup: G({ on: true, valid: true, has: true, x: 70, y: 30, dist: 20 }) });
    await cap('hud_grap_ring_bad', `document.querySelector('#grap .ring')`, { pad: 12, anchor: [0.5, 0.5], setup: G({ on: true, valid: false, has: true, x: 70, y: 30, why: 'ZU WEIT' }) });
    await cap('hud_grap_tgt', `document.querySelector('#grap .tgt')`, { pad: 12, anchor: [0, 0], setup: G({ on: true, valid: true, has: true, x: 50, y: 50, dist: 20 }) });
    await cap('hud_grap_tgt_bad', `document.querySelector('#grap .tgt')`, { pad: 12, anchor: [0, 0], setup: G({ on: true, valid: false, has: true, x: 50, y: 50, why: 'ZU WEIT' }) });
    await cap('hud_grap_tgt_edge', `document.querySelector('#grap .tgt')`, { pad: 14, anchor: [0, 0], setup: G({ on: true, valid: true, edge: true, has: true, x: 50, y: 50, dist: 20 }) });
    I.grap_lab = await ev(`(${G({ on: true, valid: true, has: true, x: 50, y: 50, dist: 20 })}, {box:__ui.box(document.querySelector('#grap .lab')), style:__ui.style(document.querySelector('#grap .lab'))})`);
    I.grap_lab_bad = await ev(`(${G({ on: true, valid: false, has: true, x: 50, y: 50, why: 'ZU WEIT' })}, __ui.style(document.querySelector('#grap .lab')))`);
    await ev(`(${G({ on: false })},1)`);
    // Minikarte
    await cap('hud_mini', `document.getElementById('minimap')`, { pad: 30, hide: ['b', '.hint'], anchor: [1, 0] });
    I.mini = await ev(`__ui.box(document.getElementById('minimap'))`);
    await cap('hud_mini_n', `document.querySelector('#minimap b')`, { pad: 3, anchor: [1, 0] });
    await cap('hud_mini_hint', `document.querySelector('#minimap .hint')`, { pad: 3, anchor: [1, 0] });
    // Canvas-Zeichnungen (Spielerpfeil, U-Symbol, Beschriftungen) mit demselben Code wie karte.js
    const ZEICHNE = (w, h, code) => `(()=>{let c=document.getElementById('zz');if(c)c.remove();c=document.createElement('canvas');c.id='zz';c.width=${w * 2};c.height=${h * 2};
      c.style.cssText='position:fixed;left:400px;top:300px;width:${w}px;height:${h}px;z-index:99';document.body.appendChild(c);const g=c.getContext('2d');${code};return 1})()`;
    const zz = `document.getElementById('zz')`;
    await cap('ka_pfeil_mini', zz, { pad: 0, setup: ZEICHNE(60, 60, `g.translate(60,60);g.fillStyle='#9fe0ff';g.shadowColor='#4fb8ff';g.shadowBlur=14;g.beginPath();g.moveTo(0,-15);g.lineTo(10,11);g.lineTo(0,5);g.lineTo(-10,11);g.closePath();g.fill()`), extra: { mitte: [30, 30] } });
    await cap('ka_pfeil_gross', zz, { pad: 0, setup: ZEICHNE(90, 90, `g.translate(90,90);g.fillStyle='#9fe0ff';g.shadowColor='#4fb8ff';g.shadowBlur=36;const k=2.2;g.beginPath();g.moveTo(0,-14*k);g.lineTo(10*k,10*k);g.lineTo(0,5*k);g.lineTo(-10*k,10*k);g.closePath();g.fill()`), extra: { mitte: [45, 45] } });
    const U = (r, hell) => `g.translate(40,40);g.fillStyle=${hell ? "'#1c6fd6'" : "'rgba(28,111,214,.85)'"};g.strokeStyle='#e8f4ff';g.lineWidth=Math.max(1.2,${r}*0.16);g.beginPath();g.rect(-${r},-${r},${2 * r},${2 * r});g.fill();g.stroke();g.fillStyle='#fff';g.font='700 '+Math.round(${r}*1.4)+'px sans-serif';g.textAlign='center';g.textBaseline='middle';g.fillText('U',0,${r}*0.08)`;
    await cap('ka_u_mini', zz, { pad: 0, setup: ZEICHNE(40, 40, U(9, false)), extra: { mitte: [20, 20] } });
    await cap('ka_u_gross', zz, { pad: 0, setup: ZEICHNE(40, 40, U(24, false)), extra: { mitte: [20, 20] } });
    const stat = JSON.parse(readFileSync(ROOT + '/web/assets/city/karte/stationen.json', 'utf8')).stationen;
    I.stationen = stat.map((s, i) => ({ name: s.name, punkt: s.punkt, sprite: 'ka_st_' + i }));
    for (let i = 0; i < stat.length; i++)
      await cap('ka_st_' + i, zz, { pad: 0, setup: ZEICHNE(400, 40, `g.font='600 24px monospace';g.fillStyle='#e4f2ff';g.shadowColor='#000';g.shadowBlur=6;g.fillText(${JSON.stringify(stat[i].name.toUpperCase())},12,48)`), extra: { links: [6, 24] } });
    await cap('ka_100m', zz, { pad: 0, setup: ZEICHNE(80, 30, `g.fillStyle='rgba(200,225,255,.7)';g.font='500 22px monospace';g.fillText('100 m',4,40)`), extra: { links: [2, 20] } });
    await ev(`(document.getElementById('zz').remove(),1)`);
    // Pause
    await ev(`(document.getElementById('pause').classList.remove('off'),1)`);
    // Unreal hat dynamisches Licht: Tageszeit-Zeile wie im Browser-Modus ohne gebackenes Licht (4–23:30 Uhr)
    await ev(`(()=>{const e=document.getElementById('atmo-time');if(!e)return 0;e.min=4;e.max=23.5;e.step=0.25;e.value=15.5;e.closest('.opt').querySelector('span').textContent='Tageszeit';return 1})()`);
    await sleep(300);
    await cap('pz_panel', `document.querySelector('#pause .menu')`, { pad: 2, hide: ['.menu-btn', 'input', 'output'], anchor: [0.5, 0.5] });
    for (const b of ['resume', 'opt-mesh', 'opt-reset', 'to-start']) {
      const s = `document.getElementById('${b}')`;
      if (b === 'opt-mesh') await ev(`(document.getElementById('opt-mesh').textContent='Punktwolken-Ansicht',1)`);
      await cap('pz_' + b, s, { pad: 2, anchor: [0.5, 0.5] });
      await cap('pz_' + b + '_h', s, { pad: 2, anchor: [0.5, 0.5], setup: `${s}.classList.add('h')`, after: `${s}.classList.remove('h')` });
    }
    const r0 = `([...document.querySelectorAll('#opts input')].find(e=>+e.max>+e.min&&e.id.includes('exp'))||[...document.querySelectorAll('#opts input')].find(e=>+e.max>+e.min))`;
    const ids = await ev(`[...document.querySelectorAll('#opts input')].map(e=>e.id)`);
    const v0 = await ev(`${r0}.value`);
    for (const [n, f] of [['min', 'min'], ['max', 'max'], ['mid', '(+e.min + +e.max)/2']])
      await cap('pz_rng_' + n, r0, { pad: 3, anchor: [0.5, 0.5], setup: `const e=${r0};e.value=${f === 'min' || f === 'max' ? 'e.' + f : f}` });
    await ev(`(${r0}.value=${JSON.stringify(v0)},1)`);
    I.optionen = [];
    for (const idn of ids) {
      const o = await ev(`(()=>{const e=document.getElementById(${JSON.stringify(idn)});const row=e.closest('.opt');const out=row.querySelector('output');
        const v=e.value, werte=[];const n=Math.min(400,Math.round((+e.max - +e.min)/(+e.step||1)));
        for(let k=0;k<=n;k++){const x=+e.min+(+e.max - +e.min)*k/n;e.value=x;e.dispatchEvent(new Event('input'));werte.push([+e.value,out.textContent]);}
        e.value=v; e.dispatchEvent(new Event('input'));
        return {id:e.id,label:row.querySelector('span').textContent,min:+e.min,max:+e.max,step:+e.step,wert:+e.value,box:__ui.box(e),out:__ui.box(out),werte,stil:__ui.style(out)}})()`);
      I.optionen.push(o);
    }
    await cap('pz_chk_on', `document.getElementById('opt-hint')`, { pad: 2, anchor: [0.5, 0.5], setup: `document.getElementById('opt-hint').checked=true` });
    await cap('pz_chk_off', `document.getElementById('opt-hint')`, { pad: 2, anchor: [0.5, 0.5], setup: `document.getElementById('opt-hint').checked=false` });
    I.checks = await ev(`['opt-hint','opt-brille','opt-admin'].map(i=>({id:i,box:__ui.box(document.getElementById(i))}))`);
    I.panel = await ev(`__ui.box(document.querySelector('#pause .menu'))`);
    I.pause_bg = await ev(`getComputedStyle(document.getElementById('pause')).backgroundColor`);
    await ev(`(document.getElementById('pause').classList.add('off'),1)`);
    // Große Karte
    await ev(`(__game.karteAuf('karte'), new Promise(r=>setTimeout(r,800)))`);
    await ev(`(document.querySelector('#karte canvas').style.visibility='hidden',1)`);
    await cap('ka_kopfbg', `document.querySelector('#karte .kopf')`, { pad: 0, res: 0.25, hide: ['h2', 'span'], anchor: [0, 0] });
    await cap('ka_kopf', `document.querySelector('#karte .kopf')`, { pad: 0, anchor: [0, 0], setup: `const k=document.querySelector('#karte .kopf');k.dataset.bg=k.style.background;k.style.background='none'`, after: `document.querySelector('#karte .kopf').style.background=''` });
    await cap('ka_fuss', `document.querySelector('#karte .fuss')`, { pad: 3, anchor: [0, 1] });
    // Zuschreibung
    await cap('hud_attrib', `document.getElementById('attrib')`, { pad: 2, anchor: [1, 1] });
    console.log('\nSpiel fertig');
  }
  // ======================= Spielstart-Panel je Fenstergröße (h1/sub/status nutzen clamp() mit vw/vh) =======================
  if (NUR.includes('sp')) {
    const GR = [[640, 360], [960, 540], [1014, 582], [1280, 720], [1280, 800], [1440, 900], [1600, 900], [1920, 1080]];
    LAYOUT.info.sp_varianten = [];
    for (const [w, h] of GR) {
      await seite('http://localhost:5177/?atmo&figur=bv9', w, h);
      await ev(`new Promise(r=>{const t=setInterval(()=>{if(window.__game&&__game.ready){clearInterval(t);r(1)}},500);setTimeout(()=>r(0),170000)})`);
      await ev(HELFER); await ZUSATZ();
      await css(`#gl{visibility:hidden!important} html,body{background:transparent!important} *,*::before,*::after{transition:none!important;animation:none!important}`);
      await ev(`(()=>{document.getElementById('source').textContent='Unreal Engine 5.8 · Lumen · Stadtmodell Hannover-Mitte';const s=document.getElementById('status');s.classList.add('done');s.querySelector('span').textContent='Bereit';document.getElementById('go').disabled=false;return 1})()`);
      await sleep(400);
      await cap(`sp_panel_${w}x${h}`, `document.querySelector('#start .panel')`, { pad: 3, hide: ['#go'], anchor: [0.5, 0.5] });
      await cap(`sp_go_${w}x${h}`, `document.getElementById('go')`, { pad: 3, anchor: [0.5, 0.5] });
      LAYOUT.info.sp_varianten.push([w, h]);
    }
    console.log('\nSpielstart-Varianten fertig');
  }
  // ======================= Steuerungshilfe schmal (@media max-width 1100px / max-height 700px) =======================
  if (NUR.includes('hint')) {
    await seite('http://localhost:5177/?atmo&figur=bv9', 1920, 1080);
    await ev(`new Promise(r=>{const t=setInterval(()=>{if(window.__game&&__game.ready){clearInterval(t);r(1)}},500);setTimeout(()=>r(0),170000)})`);
    await ev(HELFER); await ZUSATZ();
    await css(`#gl{visibility:hidden!important} html,body{background:transparent!important} *,*::before,*::after{transition:none!important;animation:none!important}
      #hint{max-width:300px!important;font-size:11.5px!important}`);
    await ev(`(__game.start(), __game.hud.show(true), document.getElementById('hint').classList.remove('off'), new Promise(r=>setTimeout(r,1500)))`);
    await cap('hud_hint_schmal', `document.getElementById('hint')`, { pad: 2, anchor: [0, 1] });
    console.log('\nHinweis fertig');
  }
} catch (e) { console.error('\nFEHLER', e.message); }
writeFileSync(OUT + '/layout.json', JSON.stringify(LAYOUT, null, 1));
try { ws.close(); } catch {}
chrome.kill();
process.exit(0);
