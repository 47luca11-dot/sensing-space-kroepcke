import sys
from PIL import Image
N=sys.argv[2:]; I=[Image.open("../Saved/UI_Vergleich/ue_%s.png"%n).convert("RGB") for n in N]
w,h=I[0].size; I=[i.crop((int(w*.0),int(h*.14),int(w*.795),int(h*.95))).resize((1000,600)) for i in I]
B=Image.new("RGB",(2000,600*((len(I)+1)//2)))
for k,i in enumerate(I): B.paste(i,((k%2)*1000,(k//2)*600))
B.save("../Saved/UI_Vergleich/%s.png"%sys.argv[1])
