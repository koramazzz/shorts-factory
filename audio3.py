"""audio3.py <goal.json> <out.wav> [cues.json prefix]: the stadium, timed to the play (slow motion included), and the call when there is one."""
import json, sys, numpy as np, soundfile as sf
from scipy.signal import butter, sosfilt, resample_poly
R=48000; g=json.load(open(sys.argv[1])); warp=json.load(open(sys.argv[1].replace('.json','.warp.json'))); fps=g['fps']; T=len(warp)/fps
V=lambda t: float(np.interp(t,warp,np.arange(len(warp))/fps)); N=int(T*R); t=np.arange(N)/R; rng=np.random.default_rng(3); G=V(g['goalAt'])
band=lambda x,a,b,o=2: sosfilt(butter(o,[a,b],'band',fs=R,output='sos'),x)
env=lambda p: np.interp(t,*zip(*p))
def murmur(seed,a,b,rate,depth):
    r=np.random.default_rng(seed); x=band(r.normal(size=N),a,b); k=np.arange(0,T+2,1/rate); return x/x.std()*(1+depth*np.interp(t,k,r.uniform(-1,1,len(k))))
low=murmur(1,90,300,1.2,.35)*.55+murmur(2,300,800,2.2,.35)+murmur(3,800,1800,3.1,.3)*.45+murmur(4,1800,4200,4,.3)*.12
high=murmur(5,350,1100,6,.3)+murmur(6,1100,3000,7,.35)*.6+murmur(7,150,400,3,.2)*.5
gasps=[(V(a),.03) for a in g['gasps']]; h=np.zeros(N)
for a,v in gasps: h+=v*np.clip(1-np.abs(t-a-.25)/.55,0,1)
crowd=low*env([(0,.13),(G*.4,.15),(G*.7,.17),(G-.2,.13),(G+.3,.12),(T,.10)])+high*(h+env([(0,0),(G-1,.012),(G,.07),(G+.35,.34),(G+2.5,.27),(T,.16)]))
kick=np.zeros(N)
for a,v in g['kicks']:
    n=int(.08*R); s=int(V(a)*R); x=np.arange(n)/R; k=v*(np.sin(2*np.pi*150*x*np.exp(-x*12))*np.exp(-x*55)+rng.normal(size=n)*.3*np.exp(-x*170)); kick[s:s+n]+=k[:max(0,N-s)]
voice=np.zeros(N)
if len(sys.argv)>3:
    for i,at,level in json.load(open(sys.argv[3])):
        a,r=sf.read(f"{sys.argv[4]}{i}.wav"); a=a if a.ndim==1 else a[:,0]; a=resample_poly(a,R,r); a=np.tanh(a/np.abs(a).max()*2.4)*level; s=int(at*R); e=min(N,s+len(a)); voice[s:e]+=a[:e-s]
    voice=band(voice,130,7000); voice*=.62
mix=voice*.72+crowd*(.38 if voice.any() else .8)+kick*.12
mix=sosfilt(butter(4,9000,fs=R,output='sos'),mix)*env([(0,1),(T-.25,1),(T,0)]); sf.write(sys.argv[2],np.stack([mix]*2,1)*.8,R); print('seconds',round(T,1),'goal at',round(G,1), {a:round(V(a),2) for a in (2,3.3,4.5,7.9,8.8,10,10.8,11.5,12.4,13)})
