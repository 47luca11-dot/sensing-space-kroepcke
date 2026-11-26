import sys, json, numpy as np
from scipy import ndimage as ndi
from PIL import Image, ImageDraw
s=sys.argv[1]; d=np.load(s+'/ana/xyz_op.npy'); x,y,z,op=d.T; FL=-1.262
t=np.radians(np.load(s+'/ana/angle.npy')[0]); U=x*np.cos(t)+z*np.sin(t); V=-x*np.sin(t)+z*np.cos(t)
P=np.array(json.load(open(s+'/ana/keep_poly.json')))
G=0.1; U0,V0=-4.4,-3.8; NU,NV=int(9.0/G),int(8.0/G); DY=0.05; NY=int(2.5/DY)
m=(op>0.6)&(y>FL+0.08)&(y<FL+0.08+NY*DY)
iu=((U[m]-U0)/G).astype(int); iv=((V[m]-V0)/G).astype(int); iy=((y[m]-FL-0.08)/DY).astype(int)
ok=(iu>=0)&(iu<NU)&(iv>=0)&(iv<NV)&(iy>=0)&(iy<NY)
vox=np.zeros((NV,NU,NY),np.int32); np.add.at(vox,(iv[ok],iu[ok],iy[ok]),1)
K=int(sys.argv[2]) if len(sys.argv)>2 else 6
solid=vox>=K
top=np.where(solid.any(2), (NY-1-np.argmax(solid[:,:,::-1],2))*DY+0.08+DY, 0.0)
# Polygonmaske
uu,vv=np.meshgrid(U0+(np.arange(NU)+0.5)*G, V0+(np.arange(NV)+0.5)*G)
def inpoly(px,py,poly):
    ins=np.zeros(px.shape,bool); n=len(poly)
    for i in range(n):
        x1,y1=poly[i]; x2,y2=poly[(i+1)%n]; c=((y1>py)!=(y2>py))&(px<(x2-x1)*(py-y1)/(y2-y1+1e-12)+x1); ins^=c
    return ins
inside=inpoly(uu,vv,P)
obst=(top>=0.35)&inside
obst=ndi.binary_opening(obst,np.ones((2,2)))
lab,n=ndi.label(obst); sizes=ndi.sum(obst,lab,range(1,n+1))
for i,sz in enumerate(sizes,1):
    if sz<4: obst[lab==i]=False
obst=ndi.binary_closing(obst,np.ones((2,2)))&inside
# Hoehe je Zelle: Median der Tops in 3x3 Nachbarschaft (glaettet Ausreisser)
topm=ndi.median_filter(np.where(obst,top,0),size=3); topm=np.where(obst,np.maximum(topm,0.35),0)
q=np.round(topm/0.25)*0.25; q=np.where(obst,np.maximum(q,0.5),0)
# Greedy-Rechtecke je Hoehenstufe
boxes=[]; used=np.zeros_like(obst)
for lv in sorted(set(q[obst].tolist()),reverse=True):
    cell=(q==lv)&~used
    while cell.any():
        r,c=np.argwhere(cell)[0]; c2=c
        while c2+1<NU and cell[r,c2+1]: c2+=1
        r2=r
        while r2+1<NV and cell[r2+1,c:c2+1].all(): r2+=1
        cell[r:r2+1,c:c2+1]=False; used[r:r2+1,c:c2+1]=True
        boxes.append([U0+c*G,U0+(c2+1)*G,V0+r*G,V0+(r2+1)*G,float(lv)])
print('obstacle cells',int(obst.sum()),'boxes',len(boxes))
json.dump(boxes,open(s+'/ana/obst_boxes.json','w'))
# Overlay
im=Image.open(s+'/ana/crop_top.png').convert('RGB').resize((1000,1000)); dr=ImageDraw.Draw(im,'RGBA'); ppm=100; uc=vc=0.3
f=lambda u,v:((u-uc)*ppm+500,(v-vc)*ppm+500)
for b in boxes:
    c=int(255*min(1,b[4]/2.5)); dr.rectangle([f(b[0],b[2]),f(b[1],b[3])],fill=(255,c,0,90),outline=(255,c,0,200))
for i in range(len(P)): dr.line([f(*P[i]),f(*P[(i+1)%len(P)])],fill=(0,255,255,255),width=2)
for g in range(-5,6):
    dr.text((f(g,0)[0]+3,4),f'u{g}',fill=(255,255,0)); dr.text((4,f(0,g)[1]+3),f'v{g}',fill=(255,255,0))
im.save(s+'/ana/obst_overlay.png')
