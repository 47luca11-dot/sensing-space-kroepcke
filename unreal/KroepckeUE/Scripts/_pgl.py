import re,sys
q='?'
for l in open('_pg.txt',encoding='utf-8',errors='replace'):
    m=re.search(r'(\w+) pipeline \d',l)
    if m: q=m.group(1); Z=[]; print('==',q)
    c=l.split('┃')
    if len(c)>=4:
        t=re.findall(r'([\d.]+) ms',l)
        if len(t)>=2 and (float(t[0])>=1.5 or float(t[1])>=4): print('%7s excl %7s incl  %s'%(t[0],t[1],c[-2].rstrip()[:95]))
