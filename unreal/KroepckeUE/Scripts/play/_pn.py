import sys
from PIL import Image
ns=sys.argv[2:]; W=Image.new('RGB',(600*len(ns),800))
for i,n in enumerate(ns):
    im=Image.open('../../Saved/UI_Vergleich/ue_%s.png'%n).convert('RGB').crop((21,281,2047,1444)); w,h=im.size; W.paste(im.crop((w//2-840,0,w//2+30,h)).resize((600,800)),(i*600,0))
W.save(sys.argv[1],quality=85)
