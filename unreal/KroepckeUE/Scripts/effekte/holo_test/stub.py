import ast,sys,types
sp=sys.argv[1]; g='GS_Test/Scripts/'
u=types.ModuleType('unreal'); 
class X:
    def __getattr__(s,n): return X()
    def __call__(s,*a,**k): return X()
u.__getattr__=lambda n: X(); sys.modules['unreal']=u; sys.path.insert(0,g); sys.dont_write_bytecode=True
import gs2_mat as GM
src=open(g+'holo4_bau.py',encoding='utf-8').read(); t=ast.parse(src); ns={'unreal':u}
for n in t.body:
    if isinstance(n,ast.FunctionDef) and n.name=='hf_code' or isinstance(n,ast.Assign) and getattr(n.targets[0],'id','') in('CODE','HF_WPO','HF_FARBE','HF_PIX','HF_OPA'):
        exec(compile(ast.Module([n],[]),'x','exec'),ns)
WPO,FARBE=ns['hf_code'](GM)
kopf='''struct Mpc{float4 Vectors[256];}; cbuffer A:register(b0){Mpc MaterialCollection0;};
struct Vw{float3 ViewForward,ViewRight,ViewUp;float4 ViewSizeAndInvSize;float4x4 ViewToClip;}; cbuffer B:register(b1){Vw View;};
float4 GetSceneTextureViewSize(uint i){return View.ViewSizeAndInvSize;}
Texture2D<float4> TD:register(t0),TO:register(t1),TL:register(t2),ST:register(t3);
float2 ViewportUVToSceneTextureUV(float2 v,int i){return v;} float4 SceneTextureLookup(float2 v,int i,bool f){return ST.Load(int3(v*1000,i));}
'''
G='float2 UV1,float ZR,float NN,float3 Xw,float3 Yw,float3 Zw,float3 Ow'
T=','.join('float4 T%d'%i for i in range(1,8))+',float4 TP'
open(sp+'/t.hlsl','w',encoding='utf-8').write(kopf+'float3 pp(float2 UV,float2 VS,float3 CP,float3 CV){'+ns['CODE']+'}\nfloat3 wpo('+G+',float2 UV0,float3 Dw,float3 Rw,float3 Uw,float3 Fw,float KS,float PX,'+T+'){'+WPO+'}\nfloat4 fa('+G+'){'+FARBE+'}\nfloat3 pix(float4 V,float GA){'+ns['HF_PIX']+'}\nfloat opa(float4 V,float2 UV0,float KS,float PD,float4 CD){'+ns['HF_OPA']+'}\n'
 'float4 main(float4 p:SV_Position,float4 q:TEXCOORD0):SV_Target{return float4(pp(q.xy,q.zw,q.xyz,q.yzw)+wpo(q.xy,1,q.x,q.xyz,q.xyz,q.xyz,q.xyz,q.xy,q.xyz,q.xyz,q.xyz,q.xyz,3,1,q,q,q,q,q,q,q,q)+pix(q,1)+opa(q,q.xy,3,1,q),1)+fa(q.xy,1,q.x,q.xyz,q.xyz,q.xyz,q.xyz);}')
