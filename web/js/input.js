// Tastatur/Maus (Pointer Lock oder Ersatzmodus) + skriptbare Eingabe für Tests (window.__game.setInput)
// Kamera drehen geht IMMER: Maus (gefangen), Maus ziehen / an den Bildrand fahren (Ersatzmodus),
// Pfeiltasten ← → (drehen) und Bild↑/Bild↓ (neigen), auch per Skript (lookX/lookY).
export class Input {
  constructor(canvas) {
    this.canvas = canvas;
    this.keys = new Set(); this.edges = new Set();
    this.mouseL = false; this.mouseR = false;
    this.dx = 0; this.dy = 0; this.wheel = 0;
    this.script = {};
    this.locked = false;
    this.free = false;                 // Ersatzmodus ohne Pointer Lock
    this.careful = false;              // C schaltet um
    this.px = 0.5; this.py = 0.5; this.inside = false; this.lastX = null; this.lastY = null;
    this.keyTurn = 2.4;                // rad/s für Pfeiltasten
    addEventListener('keydown', (e) => {
      if (!this.active && !this.script.__enabled) return;
      if (['Space', 'Tab', 'KeyF', 'KeyQ', 'KeyE', 'ShiftLeft', 'ShiftRight', 'F3', 'ArrowLeft', 'ArrowRight', 'ArrowUp', 'ArrowDown', 'PageUp', 'PageDown'].includes(e.code)) e.preventDefault();
      if (!e.repeat) this.edges.add(e.code);
      this.keys.add(e.code);
    });
    addEventListener('keyup', (e) => this.keys.delete(e.code));
    addEventListener('blur', () => { this.keys.clear(); this.mouseL = this.mouseR = false; });
    addEventListener('mousemove', (e) => {
      this.px = e.clientX / Math.max(1, innerWidth); this.py = e.clientY / Math.max(1, innerHeight); this.inside = true;
      let mx = e.movementX, my = e.movementY;
      // manche eingebetteten Browser liefern ohne Pointer Lock keine movementX -> selbst aus clientX ableiten
      if (!this.locked && this.lastX !== null && (mx === undefined || (mx === 0 && my === 0))) { mx = e.clientX - this.lastX; my = e.clientY - this.lastY; }
      this.lastX = e.clientX; this.lastY = e.clientY;
      if (!this.active) return;
      if (this.locked) { this.dx += mx || 0; this.dy += my || 0; }
      else { this.dx += (mx || 0) * 1.4; this.dy += (my || 0) * 1.0; }   // Ersatzmodus: Maus bewegt die Kamera direkt
    });
    document.addEventListener('mouseleave', () => { this.inside = false; });
    addEventListener('mouseout', (e) => { if (!e.relatedTarget) this.inside = false; });
    addEventListener('mousedown', (e) => { if (!this.active) return; if (e.button === 0) { this.mouseL = true; this.edges.add('Mouse0'); } if (e.button === 2) this.mouseR = true; });
    addEventListener('mouseup', (e) => { if (e.button === 0) this.mouseL = false; if (e.button === 2) this.mouseR = false; });
    addEventListener('contextmenu', (e) => e.preventDefault());
    addEventListener('wheel', (e) => { if (this.active) this.wheel += e.deltaY; }, { passive: true });
    document.addEventListener('pointerlockchange', () => {
      this.locked = document.pointerLockElement === canvas;
      if (!this.locked && !this.free) { this.keys.clear(); this.mouseL = this.mouseR = false; }
    });
  }
  get active() { return this.locked || this.free; }
  lock() {
    const plain = () => { try { const p = this.canvas.requestPointerLock(); if (p && p.catch) p.catch(() => {}); } catch { /* Ersatzmodus übernimmt */ } };
    try { const p = this.canvas.requestPointerLock({ unadjustedMovement: true }); if (p && p.catch) p.catch(plain); } catch { plain(); }
  }
  k(...codes) { return codes.some((c) => this.keys.has(c)); }
  // aktueller Steuerzustand; edge = einmalige Tastendrücke seit dem letzten Aufruf
  state() {
    const s = this.script;
    const aim = this.k('KeyG') || (this.locked && this.mouseR) || !!s.aim;
    const st = {
      forward: this.k('KeyW', 'ArrowUp') || !!s.forward,
      back: this.k('KeyS', 'ArrowDown') || !!s.back,
      left: this.k('KeyA') || !!s.left,
      right: this.k('KeyD') || !!s.right,
      run: this.k('ShiftLeft', 'ShiftRight') || !!s.run,
      careful: !!s.careful,                                   // Schleichen schaltet der Spieler um (C, siehe crouchTap)
      crouchTap: this.edges.has('KeyC') || !!s.crouchTap,     // C: Schleichen an/aus, beim Sprinten Rutschen
      cover: this.edges.has('KeyX') || !!s.cover,             // X: Deckung an einer Wand
      // Maustasten nur bei gefangener Maus fürs Gleichgewicht (im Ersatzmodus dient Ziehen dem Drehen)
      balL: this.k('KeyQ') || (this.locked && this.mouseL && !aim) || !!s.balL,
      balR: this.k('KeyE') || !!s.balR,                      // rechte Maustaste = Grappler zielen
      // Grappler: G / rechte Maustaste halten = zielen, dabei linke Maustaste oder R = Haken abschießen; R ohne Zielen = Seil lösen;
      // Umschalt am Seil = einholen, C halten = nachlassen
      aim,
      fire: this.edges.has('KeyR') || (aim && this.edges.has('Mouse0')) || !!s.fire,
      reel: !!s.reel,
      lower: this.k('KeyC') || !!s.lower,
      jump: this.edges.has('Space') || !!s.jump,
      flip: this.edges.has('KeyT') || !!s.flip,                // T: Rückwärtssalto (nur Mech)
      schub: this.edges.has('KeyZ') || this.edges.has('KeyY') || !!s.schub,   // Y: Düsen-Schub in Bewegungsrichtung (beide Tasten: deutsche/US-Belegung)
      scan: this.edges.has('KeyF') || !!s.scan,
      nimm: this.edges.has('KeyE') || !!s.nimm,               // E: Gegenstand aufheben (js/beute.js), sonst Gleichgewicht
      ablegen: this.edges.has('KeyB') || !!s.ablegen,         // B: letzten Gegenstand ablegen
      swap: this.edges.has('KeyV'),
      help: this.edges.has('KeyH'),
      admin: !!s.admin,                                      // Admin-Modus nur noch über das Optionen-Menü
      karte: this.edges.has('KeyM'),
      debug: this.edges.has('F3') || this.edges.has('Backquote'),
    };
    s.nimm = false; s.ablegen = false; s.jump = false; s.flip = false; s.schub = false; s.scan = false; s.admin = false; s.crouchTap = false; s.cover = false; s.fire = false;     // Skript-Impulse nur einmal
    this.edges.clear();
    return st;
  }
  // dt: Sekunden seit dem letzten Aufruf. Liefert Kamera-Drehung in "Pixeln" (CameraRig.sens rad/px).
  consumeLook(dt = 1 / 60, sens = 0.0021) {
    let dx = this.dx, dy = this.dy;
    if (this.active || this.script.__enabled) {
      const s = this.script, px = this.keyTurn * dt / sens;
      // Pfeiltasten / Skript: drehen und neigen
      const turn = (this.k('ArrowRight', 'Numpad6', 'KeyL') ? 1 : 0) - (this.k('ArrowLeft', 'Numpad4', 'KeyJ') ? 1 : 0) + (s.lookX || 0);
      const tilt = (this.k('PageDown', 'Numpad2', 'KeyK') ? 1 : 0) - (this.k('PageUp', 'Numpad8', 'KeyI') ? 1 : 0) + (s.lookY || 0);
      dx += turn * px; dy += tilt * px * 0.5;
      // Ersatzmodus ohne gefangene Maus: am linken/rechten Bildrand dreht die Kamera weiter (sonst endet die Drehung am Fensterrand)
      if (this.free && !this.locked && this.inside) {
        const edge = 0.1;
        if (this.px < edge) dx -= ((edge - this.px) / edge) * px * 1.1;
        else if (this.px > 1 - edge) dx += ((this.px - (1 - edge)) / edge) * px * 1.1;
      }
    }
    const o = { dx, dy, wheel: this.wheel }; this.dx = this.dy = this.wheel = 0; return o;
  }
}
