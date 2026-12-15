# Störgeräusch für den Punktwolken-Sturm (09.12.): 16-s-Schleife, Stereo 44,1 kHz. Leises, bitreduziertes Rauschen als Grund,
# darüber zufällige Ereignisse: bitreduzierte Rauschstöße, stotternde Rechteck-Piepser, Modem-Zirpen, Klicks, kurze Aussetzer.
# python stoer_ton.py <ausgabe.wav>
import sys, wave, numpy as np
SR = 44100; DAUER = 16.0; rng = np.random.default_rng(7)
n = int(SR * DAUER); out = np.zeros((n, 2))

def crush(x, bits, srate):
    k = max(1, int(SR / srate)); y = np.repeat(x[::k], k)[:len(x)]; q = 2 ** (bits - 1); return np.round(y * q) / q

def huelle(m, a=0.003, d=0.02):
    e = np.ones(m); ia, id_ = int(a * SR), int(d * SR)
    if ia: e[:ia] = np.linspace(0, 1, ia)
    if id_: e[-id_:] *= np.linspace(1, 0, id_)
    return e

grund = rng.standard_normal(n) * 0.5
grund = crush(np.convolve(grund, np.ones(6) / 6, "same"), 6, 9000) * 0.035
out += grund[:, None]
t = 0.0
while t < DAUER - 0.3:
    t += rng.exponential(0.22) + 0.03
    i0 = int(t * SR); art = rng.random(); pan = rng.uniform(-0.8, 0.8)
    if art < 0.32:                                   # bitreduzierter Rauschstoß
        m = int(rng.uniform(0.02, 0.16) * SR); x = crush(rng.standard_normal(m) * 0.6, rng.integers(2, 5), rng.uniform(1500, 7000)) * huelle(m)
        g = rng.uniform(0.15, 0.45)
    elif art < 0.55:                                 # stotternder Piepser
        f = rng.choice([880, 1200, 1760, 2400, 3150, 4000]) * rng.uniform(0.97, 1.03); st = int(rng.integers(2, 8)); seg = rng.uniform(0.012, 0.035)
        m = int(st * seg * 2 * SR); tt = np.arange(m) / SR; x = np.sign(np.sin(2 * np.pi * f * tt)) * (np.floor(tt / seg) % 2 == 0) * 0.5
        x = crush(x, 4, 11025) * huelle(m, 0.001, 0.005); g = rng.uniform(0.06, 0.16)
    elif art < 0.68:                                 # Modem-Zirpen
        m = int(rng.uniform(0.04, 0.1) * SR); tt = np.arange(m) / SR; f = 600 + 3800 * np.abs(np.sin(2 * np.pi * rng.uniform(25, 70) * tt))
        x = np.sin(2 * np.pi * np.cumsum(f) / SR) * huelle(m, 0.002, 0.01); g = rng.uniform(0.05, 0.12)
    elif art < 0.9:                                  # Klick / Knacken
        m = int(0.006 * SR); x = rng.standard_normal(m) * np.exp(-np.arange(m) / (0.0008 * SR)); g = rng.uniform(0.3, 0.8)
    else:                                            # Aussetzer: alles kurz stumm
        m = int(rng.uniform(0.03, 0.12) * SR); i1 = min(n, i0 + m); out[i0:i1] *= 0.05; continue
    i1 = min(n, i0 + len(x)); x = x[:i1 - i0] * g
    out[i0:i1, 0] += x * np.sqrt(0.5 * (1 - pan)); out[i0:i1, 1] += x * np.sqrt(0.5 * (1 + pan))
k = int(0.05 * SR); w = np.linspace(0, 1, k)[:, None]           # Schleife: Ende in den Anfang überblenden
out[:k] = out[:k] * w + out[-k:] * (1 - w); out = out[:-k]
out *= 0.7 / np.max(np.abs(out))
print("Spitze", round(float(np.max(np.abs(out))), 3), "RMS dBFS", round(float(20 * np.log10(np.sqrt(np.mean(out ** 2)))), 1), "Dauer", round(len(out) / SR, 2))
with wave.open(sys.argv[1], "wb") as f:
    f.setnchannels(2); f.setsampwidth(2); f.setframerate(SR); f.writeframes((out * 32767).astype("<i2").tobytes())
