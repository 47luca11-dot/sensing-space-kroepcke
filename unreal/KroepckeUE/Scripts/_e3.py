s=open('_kachel.sh',encoding='utf-8').read().split(chr(10))
a=next(i for i,l in enumerate(s) if l.startswith('stufe()')); b=next(i for i,l in enumerate(s) if l.startswith('for k in'))
s[a:b]=['. ./_kachel_fkt.sh']
open('_kachel_neu.sh','w',encoding='utf-8',newline=chr(10)).write(chr(10).join(s))
