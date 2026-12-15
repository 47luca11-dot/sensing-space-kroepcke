raise SystemExit  # alt
s=open('kachel_bau.py',encoding='utf-8').read()
s=s.replace('''m0 = re.match(r"k_(-?\d+)_(-?\d+)$", K); CX, CZ = int(m0.group(1)), int(m0.group(2))''','''m0 = re.match(r"k_(-?\d+)_(-?\d+)$", K); CX, CZ = (int(m0.group(1)), int(m0.group(2))) if m0 else (0, 0)
    KERN = K in ("kroepcke", "k_172_0", "k_-172_0", "k_0_172", "k_0_-172")     # Kernkacheln liegen in der Hauptkarte: nur Stufen import, material
    if KERN: KARTE = "/Game/Maps/Kroepcke"''')
s=s.replace('''        fb = os.path.join(IMP, "fuellboden"''','''        if KERN: teile = [t for t in teile if t[4] == "F" or (K in ("k_-172_0", "k_0_-172", "k_172_0") and re.search(r"_[wd]\d$", t[1]))]; Z = []
        fb = os.path.join(IMP, "fuellboden"''').replace('if os.path.exists(fb): teile','if os.path.exists(fb) and not KERN: teile')
s=s.replace('''        LES.save_current_level(); unreal.SystemLibrary.collect_garbage()
        print("IMPORT"''','''        if not KERN: LES.save_current_level()
        unreal.SystemLibrary.collect_garbage()
        print("IMPORT"''')
s=s.replace('''    if STUFE == "ausstatten":''','''    if STUFE == "ausstatten" and not KERN:''')
compile(s,'k','exec'); open('kachel_bau.py','w',encoding='utf-8').write(s); print(s.count('KERN'))
