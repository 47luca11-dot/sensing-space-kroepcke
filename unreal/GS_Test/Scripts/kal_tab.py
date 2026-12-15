# kal_tab.py vor   -> Import/T_Kal.exr (Farbgitter 24³ Emissive)     kal_tab.py nach -> Import/T_GS2_LUT.exr (33³: Scan-sRGB -> Emissive, Umkehr des UE-Tonemappers)
import sys, numpy as np, OpenEXR
N = 24; e = np.r_[0, np.geomspace(.0015, 14, N - 1)]
def exr(p, A): OpenEXR.File({"compression": OpenEXR.ZIP_COMPRESSION, "type": OpenEXR.scanlineimage}, {"RGBA": np.ascontiguousarray(A.astype(np.float32))}).write(p)
I = np.arange(N ** 3); r, g, b = I % N, I // N % N, I // N // N
if sys.argv[1] == "vor":
    A = np.ones((96, 144, 4)); A.reshape(-1, 4)[I, :3] = np.c_[e[r], e[g], e[b]]; exr("Import/T_Kal.exr", A)
else:
    from PIL import Image; from scipy.optimize import least_squares; from scipy.interpolate import RegularGridInterpolator
    im = np.asarray(Image.open("Saved/Shots/kal.png").convert("RGB")).astype(float) / 255; im = im.reshape(96, 16, 144, 16, 3)[:, 4:12, :, 4:12].mean((1, 3)).reshape(-1, 3)
    V = np.zeros((N, N, N, 3)); V[r, g, b] = im; x = np.arange(N, dtype=float); f = RegularGridInterpolator((x, x, x), V); gr = np.array([V[i, i, i] for i in range(N)])
    print("Graukeil", gr.mean(1).round(3)); print("Rot", V[:, 0, 0, 0].round(2)); t = np.linspace(0, 1, 33) * .965; L = np.zeros((33, 33 * 33, 4)); mon = np.maximum.accumulate(gr.mean(1)) + np.arange(N) * 1e-7; last = None; fehl = []
    for k in range(33):
        for j in range(33):
            for i in range(33):
                z = np.array([t[i], t[j], t[k]]); s0 = np.interp(z, mon, x)
                R = least_squares(lambda u: np.r_[f(u)[0] - z, .0015 * (u - s0)], np.clip(s0, .05, N - 1.05), bounds=(0, N - 1), max_nfev=14); u = R.x; fehl.append(np.abs(f(u)[0] - z).max())
                L[k, i + 33 * j, :3] = np.interp(u, x, e)
    L[..., 3] = 1; exr("Import/T_GS2_LUT.exr", L); print("LUT Fehler Median/p95", np.median(fehl).round(4), np.percentile(fehl, 95).round(3), "Max-Emissive", L[..., :3].max())
