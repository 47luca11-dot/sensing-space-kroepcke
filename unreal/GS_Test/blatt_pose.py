import sys,glob
from PIL import Image
n=sys.argv[1]; W=Image.new('RGB',(1800,1200))
for i in range(7):
    im=Image.open('Saved/Shots/pose_%s_%d.png'%(n,i)).convert('RGB')
    if i<4: im=im.crop((150,50,750,850))
    W.paste(im.resize((450,600)),((i%4)*450,(i//4)*600))
W.save(sys.argv[2],quality=90)
