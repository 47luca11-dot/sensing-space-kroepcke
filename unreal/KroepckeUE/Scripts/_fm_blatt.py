import sys; from PIL import Image; import numpy as np
S=r"C:/Users/luca/AppData/Local/Temp/claude/86a9b6371061b51e/d1e6dc1d-9905-44dd-a67c-bab9a45947bd/scratchpad/"
ns=sys.argv[1:]; W=Image.new("RGB",(230*len(ns),310))
for i,n in enumerate(ns):
    im=Image.open("../Saved/UI_Vergleich/ue_fm_%s.png"%n).convert("RGB"); a=np.asarray(im.crop((640,1060,820,1300))).astype(float); print(n,"Ruecken %.1f  Boden %.1f"%(a.mean(),np.asarray(im.crop((250,1200,430,1300))).astype(float).mean())); W.paste(im.crop((470,761,970,1441)).resize((228,310)),(i*230,0))
W.save(S+"z2.jpg",quality=88)
