// Kleine Effekte: Synthetische Geräusche (WebAudio, keine Dateien).
export class Sfx {
  constructor() { this.ctx = null; this.vol = 0.5; }
  init() {
    if (this.ctx) { if (this.ctx.state === 'suspended') this.ctx.resume(); return; }
    try {
      this.ctx = new (window.AudioContext || window.webkitAudioContext)();
      this.out = this.ctx.createGain(); this.out.gain.value = this.vol; this.out.connect(this.ctx.destination);
      const len = this.ctx.sampleRate * 0.5, b = this.ctx.createBuffer(1, len, this.ctx.sampleRate), d = b.getChannelData(0);
      for (let i = 0; i < len; i++) d[i] = Math.random() * 2 - 1;
      this.noise = b;
      // leiser Wind
      const wind = this.ctx.createBufferSource(); wind.buffer = b; wind.loop = true;
      const wf = this.ctx.createBiquadFilter(); wf.type = 'lowpass'; wf.frequency.value = 380;
      this.windGain = this.ctx.createGain(); this.windGain.gain.value = 0.05;
      wind.connect(wf).connect(this.windGain).connect(this.out); wind.start();
    } catch (e) { console.warn('Audio nicht verfügbar', e); this.ctx = null; }
  }
  step(speed, careful) {
    if (!this.ctx || this.ctx.state !== 'running') return;
    const t = this.ctx.currentTime, s = this.ctx.createBufferSource(); s.buffer = this.noise;
    s.playbackRate.value = 0.8 + Math.random() * 0.4;
    const f = this.ctx.createBiquadFilter(); f.type = 'lowpass'; f.frequency.value = 700 + speed * 260 + Math.random() * 200; f.Q.value = 0.7;
    const g = this.ctx.createGain(), v = (careful ? 0.12 : 0.22) + Math.min(0.4, speed * 0.07);
    g.gain.setValueAtTime(0, t); g.gain.linearRampToValueAtTime(v, t + 0.008); g.gain.exponentialRampToValueAtTime(0.001, t + 0.13 + speed * 0.01);
    s.connect(f).connect(g).connect(this.out); s.start(t, Math.random() * 0.3); s.stop(t + 0.2);
  }
  thud(strength = 1) {
    if (!this.ctx || this.ctx.state !== 'running') return;
    const t = this.ctx.currentTime, o = this.ctx.createOscillator(), g = this.ctx.createGain();
    o.type = 'sine'; o.frequency.setValueAtTime(120, t); o.frequency.exponentialRampToValueAtTime(45, t + 0.18);
    g.gain.setValueAtTime(0.5 * Math.min(1, strength), t); g.gain.exponentialRampToValueAtTime(0.001, t + 0.25);
    o.connect(g).connect(this.out); o.start(t); o.stop(t + 0.3);
    this.step(3, false);
  }
  scan() {
    if (!this.ctx || this.ctx.state !== 'running') return;
    const t = this.ctx.currentTime;
    for (const [f0, f1, d, v] of [[520, 1400, 0.9, 0.12], [260, 700, 1.2, 0.08]]) {
      const o = this.ctx.createOscillator(), g = this.ctx.createGain();
      o.type = 'sine'; o.frequency.setValueAtTime(f0, t); o.frequency.exponentialRampToValueAtTime(f1, t + d * 0.6);
      g.gain.setValueAtTime(0, t); g.gain.linearRampToValueAtTime(v, t + 0.03); g.gain.exponentialRampToValueAtTime(0.001, t + d);
      o.connect(g).connect(this.out); o.start(t); o.stop(t + d + 0.05);
    }
  }
  // Erfolg: kurzer Ton beim Ablegen (hoch = 0..n steigt mit jedem Teil), Dreiklang aufwärts beim erfüllten Auftrag
  ping(stufe = 0) {
    if (!this.ctx || this.ctx.state !== 'running') return;
    const t = this.ctx.currentTime, o = this.ctx.createOscillator(), g = this.ctx.createGain();
    o.type = 'triangle'; o.frequency.value = 660 * Math.pow(2, Math.min(stufe, 7) / 12);
    g.gain.setValueAtTime(0, t); g.gain.linearRampToValueAtTime(0.16 * this.vol * 2, t + 0.01); g.gain.exponentialRampToValueAtTime(0.001, t + 0.35);
    o.connect(g).connect(this.out); o.start(t); o.stop(t + 0.4);
  }
  erfolg() {
    if (!this.ctx || this.ctx.state !== 'running') return;
    const t0 = this.ctx.currentTime;
    [523.25, 659.25, 783.99, 1046.5].forEach((f, i) => {
      const t = t0 + i * 0.13, o = this.ctx.createOscillator(), g = this.ctx.createGain();
      o.type = 'triangle'; o.frequency.value = f;
      g.gain.setValueAtTime(0, t); g.gain.linearRampToValueAtTime(0.2 * this.vol * 2, t + 0.02); g.gain.exponentialRampToValueAtTime(0.001, t + (i === 3 ? 1.6 : 0.5));
      o.connect(g).connect(this.out); o.start(t); o.stop(t + 1.8);
    });
  }
  setWind(speed) { if (this.windGain) this.windGain.gain.value = 0.04 + Math.min(0.05, speed * 0.008); }
}
