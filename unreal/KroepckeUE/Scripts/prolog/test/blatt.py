# Kontaktbogen aus einer Bildserie (fenster.py serie): python blatt.py <ordner> <aus.jpg> <spalten> <breite> <helligkeit> <zeitstempel oder von-bis ...>
import sys,os
from PIL import Image,ImageDraw
o,aus,sp,b=sys.argv[1],sys.argv[2],int(sys.argv[3]),int(sys.argv[4]); hell=float(sys.argv[5]); F=sorted(os.listdir(o)); W=[]
for a in sys.argv[6:]:
    if "-" in a: x,y=a.split("-"); W+=[f for f in F if x<=f[:6]<=y]
    else: W+=[f for f in F if f.startswith(a)][:1]
B=[Image.open(os.path.join(o,f)).convert("RGB") for f in W]; H=int(b*B[0].size[1]/B[0].size[0]); im=Image.new("RGB",(sp*b,H*-(-len(B)//sp)))
for i,(f,x) in enumerate(zip(W,B)):
    x=x.resize((b,H)).point(lambda v:min(255,int(v*hell))); ImageDraw.Draw(x).text((4,4),f[2:-4],fill="yellow"); im.paste(x,((i%sp)*b,(i//sp)*H))
im.save(aus,quality=88); print(len(W),im.size)
