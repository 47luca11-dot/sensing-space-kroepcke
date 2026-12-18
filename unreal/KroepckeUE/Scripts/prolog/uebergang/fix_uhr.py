# 17.12.: Flüstern darf Rileys Gespräch nicht ersetzen (sonst wartet die Uhr-Szene für immer). python fix_uhr.py <prolog.py> ...
import sys, os, ast
E = [('    fl = _sz("fluestern", None)\n', '    fl = _sz("fluestern", None) if PR.get("dialog") is None else None      # 17.12.: nie in ein laufendes Gespräch, der Satz kommt beim nächsten Glitch\n'),
     ('            elif PR.get("uhr_fertig") is not None:\n                if PR.get("uhr_flacker")', '            elif PR.get("uhr_fertig") is None:                         # 17.12. Sicherung: Gespräch weg, aber nicht als fertig gemeldet\n                PR["uhr_still"] = PR.get("uhr_still", 0.0) + dt if PR.get("dialog") is None else 0.0\n                if PR["uhr_still"] > 1.5: PR["uhr_still"] = 0.0; PR["uhr_fertig"] = PR["t"]; K.log("prolog Uhr: Gespräch ging verloren, weiter")\n            else:\n                if PR.get("uhr_flacker")')]
for p in sys.argv[1:]:
    s = open(p, encoding="utf-8", newline="").read(); c = "\r\n" in s; s = s.replace("\r\n", "\n")
    if "uhr_still" in s: print("schon drin", p); continue
    for a, b in E: assert s.count(a) == 1, (p, a, s.count(a)); s = s.replace(a, b)
    ast.parse(s); open(p + ".neu", "w", encoding="utf-8", newline="").write(s.replace("\n", "\r\n") if c else s); os.replace(p + ".neu", p); print("ok", p)
