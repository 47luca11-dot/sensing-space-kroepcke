s = open("splat_knochen.py", encoding="utf-8").read()
s = s.replace("dom = bi[np.arange(n), bw.argmax(1)]\n", "dom = bi[np.arange(n), bw.argmax(1)]\ndom_orig = dom.copy()\n", 1)
a = 'hand = np.array([bool(__import__("re").match(r"^(hand|palm|thumb|f_)", j)) for j in joints])[dom]\n'
assert a in s
s = s.replace(a, '_hm = np.array([bool(__import__("re").match(r"^(hand|palm|thumb|f_)", j)) for j in joints])\nhand = _hm[dom] | _hm[dom_orig]\nif "sd" in globals(): keep &= ~(sd > float(os.environ.get("ABSTAND_MAX", "1.5")) / 100.0)   # Schwebe-Splats weit vor der Hülle\n', 1)
open("splat_knochen.py", "w", encoding="utf-8").write(s)
