// Ausrüstungs-Inventar (Taste I): Gegenstände am Körper an- und ablegen.
// Die Mechaniken fragen inventar.hat('brille' | 'grappler' | 'duesen') ab (main.js sperrt die Tasten,
// player.duesen schaltet den Doppelsprung). Stand wird lokal gemerkt (localStorage, pro Browser).
export class Inventar {
  constructor(hud) {
    this.hud = hud;
    this.offen = false;
    this.onClose = null;                        // setzt main.js (state.ui zurücknehmen)
    this.items = [
      { id: 'brille', slot: 'KOPF', name: 'SCAN-BRILLE', taste: 'N', text: 'Atmosphären-Sicht direkt vor den Augen: Tageszeit, Wetter, Scan-Overlay.' },
      { id: 'grappler', slot: 'RECHTER ARM', name: 'GRAPPLER', taste: 'G + KLICK', text: 'Seilwerfer am Unterarm: zielen, Haken schießen, schwingen, hochziehen.' },
      { id: 'duesen', slot: 'RÜCKEN + WADEN', name: 'SPRUNGDÜSEN', taste: 'LEERTASTE ×2', text: 'Zünden in der Luft ein zweites Mal: Doppelsprung mit Schub nach vorn.' },
    ];
    this.an = {};
    let alt = null;
    try { alt = JSON.parse(localStorage.getItem('inventar') || 'null'); } catch (e) { alt = null; }   // privater Modus o. ä.
    for (const it of this.items) this.an[it.id] = alt && typeof alt[it.id] === 'boolean' ? alt[it.id] : true;
    this._bau();
  }

  hat(id) { return !!this.an[id] && !this.gesperrt?.[id]; }

  // Gegenstand für diese Figur nicht verfügbar (z. B. Sprungdüsen nur am Mech verbaut)
  sperren(id, grund = 'NICHT AN BORD') {
    (this.gesperrt || (this.gesperrt = {}))[id] = grund;
    this._zeigen();
  }

  _merken() {
    try { localStorage.setItem('inventar', JSON.stringify(this.an)); } catch (e) { /* nur Komfort */ }
  }

  _bau() {
    const css = document.createElement('style');
    css.textContent = `
#inventar { position: fixed; inset: 0; display: none; align-items: center; justify-content: center;
  background: rgba(2, 4, 6, 0.78); z-index: 40; font-family: inherit; }
#inventar.auf { display: flex; }
#inventar .inv-box { width: min(560px, 92vw); border: 1px solid rgba(140, 220, 255, 0.35);
  background: rgba(6, 10, 14, 0.92); padding: 26px 30px 20px; box-shadow: 0 0 40px rgba(0, 0, 0, 0.6); }
#inventar h2 { margin: 0 0 4px; font-size: 15px; letter-spacing: 0.5em; color: var(--accent, #7fd8ff); font-weight: 600; }
#inventar .inv-u { font-size: 11px; letter-spacing: 0.2em; color: var(--dim, #9ab); margin-bottom: 18px; }
#inventar .inv-item { display: grid; grid-template-columns: 1fr 120px; gap: 4px 14px; align-items: center;
  border: 1px solid rgba(140, 220, 255, 0.16); padding: 12px 14px; margin-bottom: 10px; }
#inventar .inv-item.aus { opacity: 0.75; }
#inventar .inv-slot { font-size: 10px; letter-spacing: 0.3em; color: var(--dim, #9ab); }
#inventar .inv-name { font-size: 14px; letter-spacing: 0.14em; color: #e8f4ff; }
#inventar .inv-name kbd { font-size: 10px; border: 1px solid rgba(140, 220, 255, 0.4); padding: 1px 5px; margin-left: 8px; color: var(--accent, #7fd8ff); }
#inventar .inv-text { grid-column: 1; font-size: 12px; color: var(--dim, #9ab); line-height: 1.45; }
#inventar .inv-btn { grid-column: 2; grid-row: 1 / span 3; justify-self: end; align-self: center;
  background: none; border: 1px solid var(--accent, #7fd8ff); color: var(--accent, #7fd8ff);
  font: inherit; font-size: 11px; letter-spacing: 0.22em; padding: 9px 0; width: 118px; cursor: pointer; }
#inventar .inv-item.aus .inv-btn { border-color: rgba(154, 170, 190, 0.55); color: var(--dim, #9ab); }
#inventar .inv-btn:hover { background: rgba(140, 220, 255, 0.12); }
#inventar .inv-fuss { margin-top: 14px; font-size: 10px; letter-spacing: 0.25em; color: var(--dim, #9ab); text-align: center; }`;
    document.head.appendChild(css);

    const d = document.createElement('div');
    d.id = 'inventar';
    d.innerHTML = `<div class="inv-box"><h2>AUSRÜSTUNG</h2><div class="inv-u">AM KÖRPER GETRAGENE SYSTEME</div>
      <div class="inv-liste"></div><div class="inv-fuss">I / ESC SCHLIESSEN</div></div>`;
    document.body.appendChild(d);
    this.el = d;
    const liste = d.querySelector('.inv-liste');
    for (const it of this.items) {
      const z = document.createElement('div');
      z.className = 'inv-item'; z.dataset.id = it.id;
      z.innerHTML = `<div class="inv-slot">${it.slot}</div><button class="inv-btn"></button>
        <div class="inv-name">${it.name}<kbd>${it.taste}</kbd></div><div class="inv-text">${it.text}</div>`;
      z.querySelector('.inv-btn').addEventListener('click', () => {
        this.an[it.id] = !this.an[it.id]; this._merken(); this._zeigen();
        if (this.hud) this.hud.toast(`${it.name} ${this.an[it.id] ? 'ANGELEGT' : 'ABGELEGT'}`, 1.2);
      });
      liste.appendChild(z);
    }
    d.addEventListener('click', (e) => { if (e.target === d) this.schliessen(); });
    this._zeigen();
  }

  _zeigen() {
    for (const z of this.el.querySelectorAll('.inv-item')) {
      const sperre = this.gesperrt?.[z.dataset.id], an = this.an[z.dataset.id] && !sperre;
      z.classList.toggle('aus', !an);
      const b = z.querySelector('.inv-btn');
      b.textContent = sperre || (an ? 'ANGELEGT ●' : 'ANLEGEN');
      b.disabled = !!sperre; b.style.pointerEvents = sperre ? 'none' : '';
    }
  }

  oeffnen() { this.offen = true; this.el.classList.add('auf'); this._zeigen(); }
  schliessen() { if (!this.offen) return; this.offen = false; this.el.classList.remove('auf'); if (this.onClose) this.onClose(); }
}
