"""place.py <goal.json> <call dir> <take> <out prefix>: cuts a take at its phrases and times each to the play."""
import json, sys, numpy as np, soundfile as sf
goal, folder, take, out = sys.argv[1:5]; g=json.load(open(goal)); warp=json.load(open(goal.replace('.json','.warp.json'))); fps=g['fps']
V=lambda t: float(np.interp(t,warp,np.arange(len(warp))/fps))
a,r=sf.read(f"{folder}/{take}.wav"); a=a if a.ndim==1 else a[:,0]; words=json.load(open(f"{folder}/{take}.words.json")); T=len(a)/r
PHRASES=[("rice",None,0.05),("goes",None,V(.34)+.25),("over",None,None),("kills",-1,V(3.95)-.35),("off",None,V(4.5)-.05),("back",None,None),("drives",None,V(5.75)),("he's",None,None),("still",None,None),("oh",-1,V(7.5)),("oh",None,V(8.12)-.05),("what",None,None),("top",None,None),("arsenal",None,None)]
norm=lambda w: ''.join(c for c in w.lower() if c.isalnum() or c=="'")
h=int(.01*r); level=np.array([np.sqrt((a[i:i+h*3]**2).mean()) for i in range(0,len(a),h)])
def quiet(t,back=.22,ahead=.06):
    i,j=max(0,int((t-back)*100)),int((t+ahead)*100)+1; return (i+int(np.argmin(level[i:j])))/100 if t>.1 else 0.0
cuts=[];k=0
for key,off,at in PHRASES:
    i=next((i for i in range(k,len(words)) if norm(words[i][0])==key or (key=="arsenal" and i>k and words[i][0].strip().lower().startswith(("ars","ask")))),None)
    if i is None: print("not heard",key); continue
    i+=off or 0; k=i+(1 if off is None else 1); cuts.append((quiet(words[i][1]),at,key))
cues=[];end=0;SKIP={"rice":words[1][1]}
for n,(s,at,key) in enumerate(cuts):
    e=cuts[n+1][0] if n+1<len(cuts) else T
    if key in SKIP: e=quiet(SKIP[key],.05,.25)
    p=a[int(s*r):int(e*r)].copy(); loud=np.nonzero(np.abs(p)>.02)[0]; p=p[max(0,loud[0]-200):loud[-1]+600]; f=int(.012*r); p[:f]*=np.linspace(0,1,f); p[-f:]*=np.linspace(1,0,f)
    start=max(end+.04,at if at is not None else 0); cues.append([n,round(start,2)]); end=start+len(p)/r; sf.write(f"{out}{n}.wav",p,r); print(key,f"{start:.2f}-{end:.2f}", "late %.2f"%(start-at) if at and start-at>.05 else "")
json.dump(cues,open(out+"cues.json","w"))
