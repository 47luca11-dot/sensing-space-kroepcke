# blatt_ue.py <ziel.jpg>: Kontaktblatt der Mini-Projekt-Aufnahmen (je Figur Kopf vorn/45/hinten + ganz)
import sys
from PIL import Image
W=Image.new('RGB',(1800,2400))
for j,n in enumerate(('Luca1','Luca2','Mo','Carlos')):
  for i,k in enumerate(('kopf_090','kopf_045','kopf_270','ganz_090')):
    im=Image.open('Saved/Shots/%s_%s.png'%(n,k)).convert('RGB')
    if i==3: im=im.crop((270,200,690,760+200)).resize((450,600))
    W.paste(im.resize((450,600)),(i*450,j*600))
W.save(sys.argv[1],quality=88)
