// Referenzbilder des Browser-UIs (Headless-Chrome per CDP) für den 1:1-Nachbau in Unreal.
// node ui_shots.mjs <outdir> [W] [H]   (Server auf 5177 muss laufen)
import { spawn } from 'node:child_process';
import { writeFileSync, mkdirSync } from 'node:fs';
import { join } from 'node:path';

const [outDir, W_ = '1920', H_ = '1080'] = process.argv.slice(2);
const W = +W_, H = +H_, PORT = 9351;
mkdirSync(outDir, { recursive: true });
const prof = join(process.env.TEMP || '.', 'cdp_ui_' + PORT);
const chrome = spawn('C:/Program Files/Google/Chrome/Application/chrome.exe', [
  '--headless=new', `--remote-debugging-port=${PORT}`, `--user-data-dir=${prof}`, `--window-size=${W},${H}`,
  '--use-angle=d3d11', '--enable-gpu', '--ignore-gpu-blocklist', '--no-first-run', '--mute-audio', '--hide-scrollbars',
  '--disable-background-timer-throttling', '--disable-renderer-backgrounding', 'about:blank'], { stdio: 'ignore' });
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
  if (r.exceptionDetails) throw new Error(JSON.stringify(r.exceptionDetails).slice(0, 400)); return r.result.value;
};
async function shot(name, transparent = false) {
  if (transparent) await send('Emulation.setDefaultBackgroundColorOverride', { color: { r: 0, g: 0, b: 0, a: 0 } });
  const r = await send('Page.captureScreenshot', { format: 'png' });
  if (transparent) await send('Emulation.setDefaultBackgroundColorOverride', {});
  const f = join(outDir, name + '.png'); writeFileSync(f, Buffer.from(r.data, 'base64')); console.log(f);
}
const nav = async (url) => { await send('Page.navigate', { url }); await sleep(1500); };
const WANT = (process.env.NUR || 'start,spiel').split(',');
try {
  ws = new WebSocket(await connect());
  await new Promise((r) => ws.addEventListener('open', r));
  ws.addEventListener('message', (m) => { const d = JSON.parse(m.data); if (d.id && pend.has(d.id)) { const p = pend.get(d.id); pend.delete(d.id); d.error ? p.rej(new Error(d.error.message)) : p.res(d.result); } });
  await send('Page.enable'); await send('Runtime.enable');
  await send('Emulation.setDeviceMetricsOverride', { width: W, height: H, deviceScaleFactor: Number(process.env.DSF || 1), mobile: false });
  if (WANT.includes('start')) {
    await nav('http://localhost:5177/startbildschirm/');
    await ev(`new Promise(r=>{const t=setInterval(()=>{const l=document.getElementById('loading');if(l&&getComputedStyle(l).opacity<0.05){clearInterval(t);r(1)}},400);setTimeout(()=>r(0),60000)})`);
    await sleep(2500);
    await shot('b_start');
    // nur UI (transparent), ohne Welt
    await ev(`(document.getElementById('world').style.visibility='hidden', document.body.style.background='transparent', document.getElementById('stage').style.background='transparent', document.documentElement.style.background='transparent', 1)`);
    await shot('b_start_ui', true);
    // Geometrie aller UI-Elemente (Rahmen-Koordinaten 1588x991)
    const geo = await ev(`(()=>{const st=document.getElementById('stage').getBoundingClientRect();const s=st.width/1588;const o={scale:s,stage:[st.x,st.y,st.width,st.height]};
      for(const e of document.querySelectorAll('#ui *, #toast, #loading')){if(!e.id&&!e.className)continue;const r=e.getBoundingClientRect();if(!r.width)continue;
        const k=(e.id?'#'+e.id:'')+(typeof e.className==='string'&&e.className?'.'+e.className.split(' ').join('.'):'')+(e.textContent&&e.children.length===0?' '+e.textContent.slice(0,20):'');
        (o[k]=o[k]||[]).push([(r.x-st.x)/s,(r.y-st.y)/s,r.width/s,r.height/s].map(v=>+v.toFixed(1)))}return o})()`);
    writeFileSync(join(outDir, 'b_start_geo.json'), JSON.stringify(geo, null, 1));
  }
  if (WANT.includes('reiter')) {
    await send('Page.navigate', { url: 'http://localhost:5177/startbildschirm/' }); await sleep(450);
    await shot('b_lade');
    await ev(`new Promise(r=>{const t=setInterval(()=>{const l=document.getElementById('loading');if(l&&getComputedStyle(l).opacity<0.05){clearInterval(t);r(1)}},400);setTimeout(()=>r(0),60000)})`);
    await sleep(1500);
    for (const [n, sel] of [['spind', "[data-nav=locker]"], ['auftraege', "[data-nav=quests]"], ['optionen', ".nav-item[data-nav=options]"], ['zahnrad', ".gear"], ['anpassen', "#btn-custom"]]) {
      await ev(`(document.querySelector(${JSON.stringify(sel)}).click(), new Promise(r=>setTimeout(r,650)))`);
      await shot('b_reiter_' + n);
      await sleep(1300);
    }
  }
  if (WANT.includes('kulisse')) {          // Startbildschirm-Kulisse: Ruhe + Explosion (feste Stelle, Zeitpunkte wie UE-Test)
    await nav('http://localhost:5177/startbildschirm/');
    await ev(`new Promise(r=>{const t=setInterval(()=>{const l=document.getElementById('loading');if(l&&getComputedStyle(l).opacity<0.05){clearInterval(t);r(1)}},400);setTimeout(()=>r(0),60000)})`);
    await sleep(2500); await shot('b_kul_ruhe');
    await ev(`(__demo.explode([340,450]), new Promise(r=>setTimeout(r,120)))`); await shot('b_kul_boom1');
    await sleep(450); await shot('b_kul_boom2');
    await sleep(1800); await shot('b_kul_boom3');
  }
  if (WANT.includes('spiel')) {
    await nav('http://localhost:5177/?atmo&figur=bv9');
    await ev(`new Promise(r=>{const t=setInterval(()=>{if(window.__game&&__game.ready){clearInterval(t);r(1)}},500);setTimeout(()=>r(0),150000)})`);
    await sleep(3000);
    await shot('b_spielstart');
    await ev(`(__game.start(), new Promise(r=>setTimeout(r,${Number(process.env.HUDWAIT || 6000)})))`);
    await shot('b_hud');
    await ev(`(__game.player.stamina=0.55, __game.hud.toast('SCAN', 4), new Promise(r=>setTimeout(r,900)))`);
    await shot('b_hud2');
    await ev(`(document.getElementById('gl').style.visibility='hidden', document.body.style.background='transparent', document.documentElement.style.background='transparent', 1)`);
    await shot('b_hud_ui', true);
    await ev(`(document.getElementById('gl').style.visibility='', 1)`);
    await ev(`(__game.hud.setPrompt('KLICK · GELÄNDER RUNTERRUTSCHEN'), __game.hud.grapple({on:true,valid:true,has:true,x:58,y:38,dist:23.4,edge:false}), new Promise(r=>setTimeout(r,500)))`);
    await shot('b_grappler');
    await ev(`(__game.hud.setPrompt(''), __game.hud.grapple({on:false}), document.getElementById('pause').classList.remove('off'), new Promise(r=>setTimeout(r,1000)))`);
    await shot('b_pause');
    await ev(`(document.getElementById('pause').classList.add('off'), __game.karteAuf('karte'), new Promise(r=>setTimeout(r,1500)))`);
    await shot('b_karte');
    const geo = await ev(`(()=>{const o={};for(const e of document.querySelectorAll('#hud *, #pause *, #start *, #crosshair, #minimap, #minimap *, #karte *')){const r=e.getBoundingClientRect();if(!r.width)continue;
        const cs=getComputedStyle(e);const k=e.tagName+(e.id?'#'+e.id:'')+(typeof e.className==='string'&&e.className?'.'+e.className.split(' ').join('.'):'')+(e.children.length===0&&e.textContent?' '+e.textContent.slice(0,24):'');
        (o[k]=o[k]||[]).push([r.x,r.y,r.width,r.height].map(v=>+v.toFixed(1)).concat([cs.fontSize,cs.fontWeight,cs.letterSpacing,cs.fontFamily.split(',')[0]]))}return o})()`);
    writeFileSync(join(outDir, 'b_spiel_geo.json'), JSON.stringify(geo, null, 1));
  }
} catch (e) { console.error('FEHLER', e.message); }
try { ws.close(); } catch {}
chrome.kill();
process.exit(0);
