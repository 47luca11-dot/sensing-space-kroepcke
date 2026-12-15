import json,struct,sys,numpy as np,os
for p in sys.argv[1:]:
    b=open(p,'rb').read(); n=struct.unpack('<I',b[12:16])[0]; J=json.loads(b[20:20+n]); B=b[28+n:]
    T={5123:'<u2',5125:'<u4',5126:'<f4'}
    print(os.path.basename(p),J.get('extensionsUsed'),len(J['meshes']),[ (x.get('translation'),x.get('rotation')) for x in J['nodes']][:2])
    for me in J['meshes']:
        for pr in me['primitives']:
            a=J['accessors'][pr['attributes']['POSITION']]; mn,mx=a['min'],a['max']
            if 'bufferView' not in a: continue
            v=J['bufferViews'][a['bufferView']]
            if v.get('extensions'): print('komprimiert'); break
            P=np.frombuffer(B,'<f4',a['count']*3,v.get('byteOffset',0)+a.get('byteOffset',0)).reshape(-1,3)
            m=(P[:,0]>110)&(P[:,0]<250)&(P[:,2]>-235)&(P[:,2]<-185)
            if m.sum()>300 and P[m][:,1].max()>3: mt=J['materials'][pr['material']]; print('  ',mt['name'],int(m.sum()),'y',P[m][:,1].min().round(1),P[m][:,1].max().round(1),mt.get('alphaMode'))
