"""The broadcast camera stands still and only pans, tilts and zooms: one position for all frames, three numbers a frame."""
import json, numpy as np
from scipy.optimize import least_squares
src=open('trace_tzolis.py').read(); ns={}; exec(src.split("times=list(M)")[0],ns); F,M,T=ns['F'],ns['M'],ns['T']
times=list(M); CX,CY=367.5,124.0
def local(t,p):                                             # screen point -> its own cell
    x,y=p; return x-(735 if times.index(t)%4 in(1,3) else 0), y-(331 if times.index(t)%4>1 else 0)
def rot(pan,tilt):
    cp,sp,ct,st=np.cos(pan),np.sin(pan),np.cos(tilt),np.sin(tilt)
    f=np.array([-cp*ct, -sp*ct, -st])                        # looking from the near side (x large) toward x=0; pan>0 toward the goal (y small)
    r=np.array([sp,-cp,0.0]); return np.array([r,np.cross(f,r)*-1*-1,f]) if False else np.array([r,-np.cross(r,f),f])
def project(C,pan,tilt,foc,P):
    q=(np.column_stack([P,np.zeros(len(P))])-C)@rot(pan,tilt).T; return np.column_stack([CX+foc*q[:,0]/q[:,2],CY+foc*q[:,1]/q[:,2]])
W=[(t,k,local(t,p)) for t,m in M.items() for k,p in m.items() if k not in('cr',)]
def res(v,full=False):
    C=v[:3]; out=[]
    for i,t in enumerate(times):
        ks=[(k,p) for tt,k,p in W if tt==t]; pr=project(C,*v[3+3*i:6+3*i]*np.array([1,1,1000]),np.array([F[k] for k,_ in ks])); out.append((pr-np.array([p for _,p in ks])).ravel())
    return out if full else np.concatenate(out)
best=None
for y0 in(52,45,60):
    v0=np.concatenate([[110,y0,28]]+[[0.3+0.03*i,0.3,0.9] for i in range(len(times))])
    r=least_squares(res,v0,loss='soft_l1',f_scale=2,x_scale=np.concatenate([[10,10,5]]+[[.1,.1,.1]]*len(times)),max_nfev=3000)
    if best is None or r.cost<best.cost: best=r
v=best.x; print('camera',v[:3].round(1),'cost',round(best.cost,1)); print('pixel error per frame',[round(float(np.abs(e).max()),1) for e in res(v,True)])
def ground(t,p):
    i=times.index(t); pan,tilt,foc=v[3+3*i:6+3*i]*np.array([1,1,1000]); x,y=local(t,p); d=rot(pan,tilt).T@np.array([(x-CX)/foc,(y-CY)/foc,1.0]); s=-v[2]/d[2]; q=v[:3]+d*s; return float(q[0]),float(q[1])
out={}
for line in T.split("\n"):
    n,*ps=line.split(); out[n]=[[t,*[round(c,1) for c in ground(t,tuple(map(float,p.split(','))))]] for t,p in zip(times,ps) if p!='-']
json.dump(out,open("tzolis_trace.json","w"))
for n,p in out.items(): print(n,' '.join(f"{t:.1f}:{x},{y}" for t,x,y in p))
