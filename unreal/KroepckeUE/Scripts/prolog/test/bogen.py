import sys,os,time
from PIL import Image,ImageDraw
# bogen.py ordner t0(HHMMSS) von bis schritt aus [spalten] [breite]
o,t0,a,b,st,aus=sys.argv[1:7]; sp=int(sys.argv[7]) if len(sys.argv)>7 else 4; W=int(sys.argv[8]) if len(sys.argv)>8 else 480
s=lambda h:int(h[:2])*3600+int(h[2:4])*60+int(h[4:6]); F=sorted(f for f in os.listdir(o) if f.endswith(".jpg")); L=[]; n=float(a)
for f in F:
    t=s(f)-s(t0)
    if t>=n and t<=float(b): L.append((t,f)); n=t+float(st)
H=W*9//16; im=Image.new("RGB",(sp*W,((len(L)+sp-1)//sp)*H)); d=ImageDraw.Draw(im)
for i,(t,f) in enumerate(L):
    x,y=(i%sp)*W,(i//sp)*H; im.paste(Image.open(os.path.join(o,f)).resize((W,H)),(x,y)); d.rectangle((x,y,x+44,y+14),fill=(0,0,0)); d.text((x+3,y+1),str(t),fill=(255,255,0))
im.save(aus,quality=86); print(len(L),im.size)
