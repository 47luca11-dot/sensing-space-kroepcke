// Medienfassaden -> Videos für das Unreal-Spiel (2026-12-16).
// Treibt web/werbung_render.html in einem Chrome mit Remote-Debugging und speichert je Screen ein MP4 (oben VR, unten Code)
// plus einen gemeinsamen Zeitplan (Kampagnen-Slots, Übernahme, Lichtfarben je 0,25 s) als JSON.
//
// Ablauf (Node ≥ 22, keine Pakete nötig):
//   1. Dev-Server für web/ starten (.claude/launch.json "hannover", Port 5177)
//   2. Chrome mit Debug-Port: chrome --headless=new --remote-debugging-port=9333 --user-data-dir=<leerer Ordner>
//   3. node pipeline/werbung_video/render.mjs [screen-ids …]
// Umgebung: PORT (Chrome, 9333), URL (Render-Seite), AUS (MP4-Ordner), PLAN (JSON-Datei), MARKE/PRODUKT/WORT1/WORT2 (Namen),
//           SEK (nur die ersten n s, Test), KBIT (Bitrate, sonst aus der Bildgröße)
// Standard-Ziele: unreal/KroepckeUE/Content/Movies/Werbung/<id>.mp4 und unreal/KroepckeUE/Import/werbung/werbung_plan.json
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const WURZEL = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..', '..');
const PORT = process.env.PORT || 9333;
const AUS = process.env.AUS || path.join(WURZEL, 'unreal', 'KroepckeUE', 'Content', 'Movies', 'Werbung');
const PLAN = process.env.PLAN || path.join(WURZEL, 'unreal', 'KroepckeUE', 'Import', 'werbung', 'werbung_plan.json');
// Namen aus Lucas Story (unreal/KroepckeUE/Scripts/spiel/story.py NAMEN, Stand 14.12.): Studio MERIDIAN verkauft das Gerät TORQ
// für die virtuelle Welt NOON. Platzhalter wie dort: zum Umbenennen hier ändern und neu rendern.
const NAMEN = { marke: process.env.MARKE || 'MERIDIAN', produkt: process.env.PRODUKT || 'TORQ', wort1: process.env.WORT1 || 'TORQ', wort2: process.env.WORT2 || 'NOON' };
const qs = new URLSearchParams(NAMEN);
if (process.env.SEK) qs.set('sek', process.env.SEK);
if (process.env.KBIT) qs.set('kbit', process.env.KBIT);
const URL_ = (process.env.URL || 'http://localhost:5177/werbung_render.html') + '?' + qs;

const ziele = await (await fetch(`http://localhost:${PORT}/json`)).json();
const seite = ziele.find((t) => t.type === 'page');
if (!seite) throw new Error('Chrome ohne offene Seite auf Port ' + PORT);
const ws = new WebSocket(seite.webSocketDebuggerUrl);
await new Promise((r, f) => { ws.onopen = r; ws.onerror = f; });
let nr = 0; const warte = new Map();
ws.onmessage = (e) => { const m = JSON.parse(e.data); if (m.id && warte.has(m.id)) { warte.get(m.id)(m); warte.delete(m.id); } };
const send = (method, params = {}) => new Promise((r) => { const i = ++nr; warte.set(i, r); ws.send(JSON.stringify({ id: i, method, params })); });
async function js(ausdruck) {
  const r = await send('Runtime.evaluate', { expression: ausdruck, awaitPromise: true, returnByValue: true, timeout: 3600000 });
  if (r.result && r.result.exceptionDetails) throw new Error(JSON.stringify(r.result.exceptionDetails).slice(0, 800));
  return r.result.result.value;
}

await send('Page.enable');
await send('Page.navigate', { url: URL_ });
for (let k = 0; k < 120 && !(await js('window.__bereit === true').catch(() => false)); k++) await new Promise((r) => setTimeout(r, 500));
const alle = await js('__screens()');
const nur = process.argv.slice(2).length ? process.argv.slice(2) : alle;
fs.mkdirSync(AUS, { recursive: true }); fs.mkdirSync(path.dirname(PLAN), { recursive: true });
let gesamt = {};
try { gesamt = JSON.parse(fs.readFileSync(PLAN, 'utf8')); } catch { gesamt = {}; }
gesamt.screens ||= {};
for (const id of nur) {
  const t0 = Date.now();
  const meta = await js(`__render(${JSON.stringify(id)})`);
  const teile = [], STK = 4 << 20;
  for (let ab = 0; ab < meta.bytes; ab += STK) teile.push(Buffer.from(await js(`__stueck(${ab}, ${STK})`), 'base64'));
  const datei = Buffer.concat(teile);
  if (datei.length !== meta.bytes) throw new Error(`${id}: ${datei.length} statt ${meta.bytes} Bytes`);
  fs.writeFileSync(path.join(AUS, id + '.mp4'), datei);
  gesamt.screens[id] = meta;
  console.log(`${id}: ${(meta.bytes / 1e6).toFixed(1)} MB, ${meta.bilder} Bilder, ${((Date.now() - t0) / 1000).toFixed(0)} s`);
}
Object.assign(gesamt, { erzeugt: new Date().toISOString(), namen: NAMEN, quelle: 'web/werbung_render.html via pipeline/werbung_video/render.mjs' });
fs.writeFileSync(PLAN, JSON.stringify(gesamt, null, 1));
console.log('Plan:', PLAN);
ws.close();
process.exit(0);
