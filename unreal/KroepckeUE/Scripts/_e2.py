L=open('kachel_bau.py',encoding='utf-8').read().split(chr(10))
i=next(k for k,l in enumerate(L) if 're.sub(' in l and '_SETM(' in l)
L[i]='            for a, b in (("sm.set_material(", "_SETM(sm, "), ("m.set_material(", "_SETM(m, "), ("sm.static_materials", "_SM(sm)"), ("m.static_materials", "_SM(m)")): q = q.replace(a, b)'
s=chr(10).join(L); compile(s,'k','exec'); open('kachel_bau.py','w',encoding='utf-8').write(s)
for sk in ("_mat_ohne_baeume.py","glas.py","material_reparatur.py"):
    q=open(sk,encoding='utf-8').read()
    for a, b in (("sm.set_material(", "_SETM(sm, "), ("m.set_material(", "_SETM(m, "), ("sm.static_materials", "_SM(sm)"), ("m.static_materials", "_SM(m)")): q = q.replace(a, b)
    compile(q,sk,'exec'); print(sk,[l.strip()[:90] for l in q.split(chr(10)) if '_SETM' in l or '_SM(' in l])
