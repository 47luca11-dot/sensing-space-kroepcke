import ctypes as C,sys
d=C.WinDLL('d3dcompiler_47.dll'); s=open(sys.argv[1],'rb').read(); b=C.c_void_p(); e=C.c_void_p()
hr=d.D3DCompile(s,C.c_size_t(len(s)),b't',None,None,b'main',b'ps_5_0',0x1000 if 0 else 0,0,C.byref(b),C.byref(e))
print('hr',hex(hr&0xffffffff))
if e:
    vt=C.cast(C.cast(e,C.POINTER(C.c_void_p))[0],C.POINTER(C.c_void_p)); gp=C.WINFUNCTYPE(C.c_void_p,C.c_void_p)(vt[3]); print(C.string_at(gp(e)).decode()[:4000])
