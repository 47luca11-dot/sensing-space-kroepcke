import sys, json, numpy as np
sys.path.insert(0, sys.argv[1]+'/tools'); from splatio import load_ply
s=sys.argv[1]; src=sys.argv[2]; dst=sys.argv[3]
a,hdr,props=load_ply(src)
x=np.asarray(a['x']); y=np.asarray(a['y']); z=np.asarray(a['z']); op=1/(1+np.exp(-np.asarray(a['opacity'])))
FL=-1.262; t=np.radians(np.load(s+'/ana/angle.npy')[0])
U=x*np.cos(t)+z*np.sin(t); V=-x*np.sin(t)+z*np.cos(t)
P=np.array(json.load(open(s+'/ana/keep_poly.json')))
def inpoly(px,py,poly):
    ins=np.zeros(len(px),bool); n=len(poly)
    for i in range(n):
        x1,y1=poly[i]; x2,y2=poly[(i+1)%n]
        c=((y1>py)!=(y2>py)) & (px < (x2-x1)*(py-y1)/(y2-y1+1e-12)+x1)
        ins^=c
    return ins
keep=inpoly(U,V,P)
m=keep&(op>0.5)
h=np.histogram(y[m],bins=40,range=(FL+2.0,FL+4.0)); print('y above floor (inside):',[(round(h[1][i]-FL,2),int(h[0][i])) for i in range(len(h[0])) if h[0][i]>2000])
TOP=float(sys.argv[4]); keep&=(y>FL-0.15)&(y<FL+TOP)
# Kundenstopper
sb=json.load(open(s+'/ana/sign_box.json'))
sign=(U>sb['u'][0])&(U<sb['u'][1])&(V>sb['v'][0])&(V<sb['v'][1])&(y>FL+sb['y'][0])&(y<FL+sb['y'][1])
print('sign splats', int((sign&keep).sum()))
keep&=~sign
print('keep', int(keep.sum()), 'of', len(x))
sel=np.flatnonzero(keep)
lines=hdr.decode().split('\n'); lines=[ (f'element vertex {len(sel)}' if l.startswith('element vertex') else l) for l in lines]
with open(dst,'wb') as f:
    f.write('\n'.join(lines).encode())
    for i in range(0,len(sel),500000): f.write(np.asarray(a[sel[i:i+500000]]).tobytes())
print('wrote', dst)
