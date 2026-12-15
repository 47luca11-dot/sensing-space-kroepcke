# Spektrogramm-Übersicht (Hochformat) -> Saved/Sound/spektren.png
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from klang import *
A = [("schritt_pflaster_gehen_1", "Schritt Pflaster"), ("schritt_metall_gehen_1", "Schritt Metallgitter"), ("schritt_kies_gehen_1", "Schritt Kies"), ("schritt_gras_gehen_1", "Schritt Gras"),
     ("stadtbahn_1", "Stadtbahn fährt vorbei"), ("auto_vorbei_1", "Auto fährt vorbei"), ("menschen_dicht", "Menschenmenge"), ("regen_pflaster", "Regen auf Pflaster"),
     ("roller_motor_last", "Roller, Motor unter Last"), ("roller_klingel_1", "Rollerklingel"), ("grappler_schuss_1", "Grappler-Schuss"), ("Taube_Abflug2", "Taube fliegt auf")]
f, ax = plt.subplots(6, 2, figsize=(9, 15), dpi=110); f.patch.set_facecolor("white")
for a, (n, t) in zip(ax.flat, A):
    sr, x = wavfile.read(os.path.join(HIER, "fertig", n + ".wav")); x = x.astype(float) / 32768; x = x.mean(1) if x.ndim > 1 else x; x = x[:sr * 8]; ns = 1024 if len(x) > sr else 512
    fr, ti, s = signal.spectrogram(x, sr, nperseg=ns, noverlap=ns * 3 // 4); d = 10 * np.log10(s + 1e-14); a.pcolormesh(ti, fr, d, vmin=d.max() - 75, vmax=d.max(), cmap="magma", shading="auto", rasterized=True)
    a.set_yscale("log"); a.set_ylim(60, 20000); a.set_title(t, fontsize=12, loc="left"); a.set_yticks([100, 1000, 10000], ["100 Hz", "1 kHz", "10 kHz"]); a.tick_params(labelsize=8); a.set_xlabel("Sekunden", fontsize=8)
f.tight_layout(); f.savefig(os.path.join(HIER, "..", "..", "Saved", "Sound", "spektren.png"))
