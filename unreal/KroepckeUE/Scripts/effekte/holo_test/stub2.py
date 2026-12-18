import sys,ast
sp=sys.argv[1]; t=ast.parse(open('GS_Test/Scripts/holo5_punkte.py',encoding='utf-8').read()); ns={}
for n in t.body:
    if isinstance(n,ast.Assign) and getattr(n.targets[0],'id','') in ('GEM','WPO','FARBE','PIX','LEER','KOERPER'): exec(compile(ast.Module([n],[]),'x','exec'),ns)
k=open(sp+'/t.hlsl',encoding='utf-8').read(); k=k[:k.index('float3 pp(')]
G='float2 UV1,float3 I0,float3 I1,float3 I2,float3 I3,float3 I4,float3 CP'
open(sp+'/t2.hlsl','w',encoding='utf-8').write(k.replace('TD:register(t0)','TD:register(t0),TP:register(t5)')+'float3 w('+G+',float2 UV0,float3 DW){'+ns['WPO']+'}\nfloat4 f('+G+'){'+ns['FARBE']+'}\nfloat3 x(float4 V,float2 UV0,float PD,float4 SD,float4 CD){'+ns['PIX']+'}\nfloat3 l(float4 S0,float4 S1,float4 S2,float4 S3){'+ns['LEER']+'}\nfloat3 ko(float3 LP,float PD,float4 SD){'+ns['KOERPER']+'}\nfloat4 main(float4 p:SV_Position,float4 q:TEXCOORD0):SV_Target{return float4(w(q.xy,q.xyz,q.xyz,q.xyz,q.xyz,q.xyz,q.xyz,q.xy,q.xyz)+x(q,q.xy,1,q,q)+l(q,q,q,q)+ko(q.xyz,1,q),1)+f(q.xy,q.xyz,q.xyz,q.xyz,q.xyz,q.xyz,q.xyz);}')
