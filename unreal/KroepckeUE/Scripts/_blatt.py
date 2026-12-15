import sys; from PIL import Image
t,*c=sys.argv[1:]; S='../Saved/Kroepcke_Shots/'; W=Image.new('RGB',(len(c)*540,960))
for i,k in enumerate(c): W.paste(Image.open(S+'%s_%s.png'%(t,k)).convert('RGB').resize((540,960)),(i*540,0))
W.save(S+t+'_blatt.png')
