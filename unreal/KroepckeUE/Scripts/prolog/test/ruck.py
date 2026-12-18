import unreal, time, spiel.kern as K
R=K._ru=[]; Z=dict(alt=time.time(),t0=time.time(),n=0)
def tick(dt):
    j=time.time(); d=j-Z["alt"]; Z["alt"]=j; Z["n"]+=1
    if d>.2 and Z["n"]>3: R.append((time.strftime("%H:%M:%S"),round(d,2),{k:round(v*1000) for k,v in getattr(K,"_tm",{}).items() if v>.02}))
    if j-Z["t0"]>95: R.append(("ENDE",round(Z["n"]/(j-Z["t0"])))); unreal.unregister_slate_post_tick_callback(h)
h=unreal.register_slate_post_tick_callback(tick); print("an")
