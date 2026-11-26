// Headless-Chrome-Aufnahmen des Kröpcke-Spiels per CDP (Atmosphäre-Modus, echte GPU).
// node pipeline/tools/spiel_shots.mjs <outdir> <prefix> [url-suffix]; Ansichten per env VIEWS=[{"n","tp":[x,z,yaw],"cam":{yaw,pitch,dist}} | {"n","from":[..],"to":[..]}], CDP_PORT, W, H
import { spawn } from 'node:child_process';
import { writeFileSync, mkdirSync } from 'node:fs';
import { join } from 'node:path';

const [outDir, prefix = 'shot', extra = ''] = process.argv.slice(2);
mkdirSync(outDir, { recursive: true });
const PORT = Number(process.env.CDP_PORT || 9341), W = Number(process.env.W || 780), H = Number(process.env.H || 1300);
const URL_ = `http://localhost:5177/?atmo&admin${extra}`;
export const VIEWS = JSON.parse(process.env.VIEWS || 'null') || [
  { n: 'start', cam: {} },
];
const prof = join(process.env.TEMP || '.', 'cdp_prof_' + PORT);
const chrome = spawn('C:/Program Files/Google/Chrome/Application/chrome.exe', [
  '--headless=new', `--remote-debugging-port=${PORT}`, `--user-data-dir=${prof}`, `--window-size=${W},${H}`,
  '--use-angle=d3d11', '--enable-gpu', '--ignore-gpu-blocklist', '--enable-webgl', '--no-first-run', '--mute-audio',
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
const ev = async (expr, timeout = 120000) => {
  const r = await send('Runtime.evaluate', { expression: expr, awaitPromise: true, returnByValue: true, timeout });
  if (r.exceptionDetails) throw new Error(JSON.stringify(r.exceptionDetails).slice(0, 400)); return r.result.value;
};
try {
  ws = new WebSocket(await connect());
  await new Promise((r) => ws.addEventListener('open', r));
  ws.addEventListener('message', (m) => { const d = JSON.parse(m.data); if (d.id && pend.has(d.id)) { const p = pend.get(d.id); pend.delete(d.id); d.error ? p.rej(new Error(d.error.message)) : p.res(d.result); } });
  ws.addEventListener('message', (m) => { const d = JSON.parse(m.data);
    if (d.method === 'Runtime.exceptionThrown') console.log('JS-FEHLER', JSON.stringify(d.params.exceptionDetails).slice(0, 600));
    if (d.method === 'Runtime.consoleAPICalled' && (d.params.type === 'error' || d.params.type === 'warning')) console.log('KONSOLE', d.params.type, d.params.args.map((a) => a.value ?? a.description).join(' ').slice(0, 600)); });
  await send('Page.enable'); await send('Runtime.enable');
  await send('Emulation.setDeviceMetricsOverride', { width: W, height: H, deviceScaleFactor: 1, mobile: false });
  await send('Page.navigate', { url: URL_ });
  await ev(`new Promise(r=>{const t=setInterval(()=>{if(window.__game&&__game.world){clearInterval(t);r(1)}},500)})`);
  await ev(`(__game.start(), new Promise(r=>setTimeout(r,20000)))`);
  console.log('gpu', await ev(`(()=>{const g=document.querySelector('canvas').getContext('webgl2');const e=g&&g.getExtension('WEBGL_debug_renderer_info');return e?g.getParameter(e.UNMASKED_RENDERER_WEBGL):'?'})()`));
  console.log('state', JSON.stringify(await ev(`__game.state()`)));
  await ev(`(()=>{const s=document.createElement('style');s.textContent='body>*:not(canvas){visibility:hidden!important}';document.head.appendChild(s);return 1})()`);
  for (const v of VIEWS) {
    if (v.from) { await ev(`(__game.lookFrom(${v.from},${v.to}), new Promise(r=>setTimeout(r,${v.wait || 9000})))`); await ev(`(__game.lookFrom(${v.from},${v.to}), 1)`); }
    else {
      if (v.tp) await ev(`(__game.teleport(${v.tp}), 1)`);
      await ev(`(__game.pause(false), __game.setCamera(${JSON.stringify(v.cam || {})}), new Promise(r=>setTimeout(r,${v.wait || 9000})))`);
      await ev(`(__game.setCamera(${JSON.stringify(v.cam || {})}), __game.step(0.05), 1)`);
    }
    if (process.env.MS) console.log('ms', v.n, await ev(`(()=>{const gl=document.querySelector('canvas').getContext('webgl2');const m=(force)=>{const a=[];for(let i=0;i<40;i++){if(force&&window.__nah&&__nah.probe){__nah.probe.t=-1e9;__nah.probe.pos.set(1e9,0,0);}const t=performance.now();__game.render();gl.finish();a.push(performance.now()-t);}a.sort((x,y)=>x-y);return a[20].toFixed(2)};m(false);return 'normal '+m(false)+' / Sonde jedes Bild '+m(true)})()`));
    if (process.env.FPS) console.log('fps', v.n, await ev(`(__game.pause(false), new Promise(r=>{let n=0;const t0=performance.now();const f=()=>{n++;if(performance.now()-t0<4000)requestAnimationFrame(f);else r((n*1000/(performance.now()-t0)).toFixed(1))};requestAnimationFrame(f)}))`));
    const r = await send('Page.captureScreenshot', { format: 'jpeg', quality: 88 });
    const f = join(outDir, `${prefix}_${v.n}.jpg`); writeFileSync(f, Buffer.from(r.data, 'base64')); console.log(f);
  }
} catch (e) { console.error('FEHLER', e.message); }
finally { try { ws?.close(); } catch {} chrome.kill(); }
