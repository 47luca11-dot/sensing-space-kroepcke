s = open("e_fuellen.py", encoding="utf-8").read()
a = s[s.index("B = A[y0:y1, x0:x1].copy()"):s.index("Image.fromarray")]
neu = '''sub = A[y0:y1, x0:x1]; z = Z[y0:y1, x0:x1]; q = Q[y0:y1, x0:x1]
_, (iy, ix) = ndimage.distance_transform_edt(~q, return_indices=True)    # nächster Quell-Texel je Ziel-Texel
F = sub[iy, ix]
F = ndimage.uniform_filter(F, size=(9, 9, 1))                              # Streifen der Nächster-Nachbar-Füllung glätten
rng = np.random.default_rng(2); qv = sub[q]
F = F + (rng.standard_normal(F.shape) * qv.std(0) * 0.45).astype(np.float32)
sub[z] = np.clip(F[z], 0, 1); gef = z
'''
s = s.replace(a, neu)
s = s.replace('print("gefüllt", int(gef.sum()), "von", int(z.sum()), "Quelle", int(Q.sum()))', 'print("gefüllt", int(gef.sum()), "Quelle", int(Q.sum()))')
open("e_fuellen.py", "w", encoding="utf-8").write(s)
