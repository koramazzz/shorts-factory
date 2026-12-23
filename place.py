"""place.py <goal.json> <call.json> <call dir> <take> <out prefix>: cuts a take into the call's lines and
starts each at its moment of the play ("at", goal seconds), never over the line before."""
import json, sys, numpy as np, soundfile as sf
SPEECH, BREATH, PAUSE = .018, .14, .10                        # level that counts as speech; silence that ends a stretch; the longest pause kept inside a line
goal, call, folder, take, out = sys.argv[1:6]
warp=json.load(open(goal.replace('.json','.warp.json'))); fps=json.load(open(goal))['fps']; V=lambda t: float(np.interp(t,warp,np.arange(len(warp))/fps))
QUIET=.42                                                     # how loud the call starts, as a share of the goal's roar
goal_at=json.load(open(goal))['goalAt']
lines=json.load(open(call))["lines"]; a,r=sf.read(f"{folder}/{take}.wav"); a=a if a.ndim==1 else a[:,0]


def stretches():
    h=r//100; on=[np.sqrt((a[i:i+2*h]**2).mean())>SPEECH for i in range(0,len(a)-h,h)]; got=[]
    for i in np.nonzero(on)[0]/100:
        if got and i-got[-1][1]<=BREATH: got[-1][1]=i
        else: got.append([i,i])
    return [(max(0,s-.02),e+.05) for s,e in got if e-s>.05]


def share(segs, texts, letters_a_second=14):
    """Which stretches make up each line: in order, each about as long as its text takes to say, and the
    longest silences between the lines."""
    said=[len(" ".join(w for w in t.split() if not w.startswith("<")))/letters_a_second for t in texts]; best={(0,0):(0,[])}
    for k,want in enumerate(said):
        for i in range(len(segs)):
            if (k,i) not in best: continue
            for j in range(i+1,len(segs)+1):
                cost=best[k,i][0]+abs(sum(e-s for s,e in segs[i:j])-want)+sum(segs[m+1][0]-segs[m][1] for m in range(i,j-1))-(min(1.5,segs[j][0]-segs[j-1][1]) if j<len(segs) else 0)
                if (k+1,j) not in best or cost<best[k+1,j][0]: best[k+1,j]=(cost,best[k,i][1]+[segs[i:j]])
    return best[len(said),len(segs)][1]


def by_words(segs, texts):
    """The stretches of each line from the words a recogniser heard, when it heard as many as were written."""
    heard=json.load(open(f"{folder}/{take}.words.json")); counts=[sum(any(c.isalnum() for c in w) for w in t.split() if not w.startswith("<")) for t in texts]
    if sum(counts)!=len(heard): return None
    firsts=np.cumsum([0]+counts); starts=[(heard[i-1][2]+heard[i][1])/2 if i else 0 for i in firsts[:-1]]+[1e9]
    got=[[(s,e) for s,e in segs if a<=(s+e)/2<b] for a,b in zip(starts,starts[1:])]
    return got if all(got) else None


texts=[l["text"] for l in lines]
groups=by_words(stretches(),texts) or share(stretches(),texts)
cues=[];end=0
for k,l in enumerate(lines):
    mine=groups[k]
    f=int(.012*r); parts=[]
    for s,e in mine:
        p=a[int(s*r):int(e*r)].copy(); p[:f]*=np.linspace(0,1,f); p[-f:]*=np.linspace(1,0,f); parts+=[p,np.zeros(int(PAUSE*r))]
    p=np.concatenate(parts[:-1]); want=V(l["at"]); start=max(end+.08,want); cues.append([k,round(start,2),round(QUIET+(1-QUIET)*min(1,l['at']/goal_at)**1.4,2)]); end=start+len(p)/r; sf.write(f"{out}{k}.wav",p,r); print(f"[{mine[0][0]:.1f}-{mine[-1][1]:.1f}] {start:5.2f}-{end:5.2f}",f"late {start-want:.2f}" if start-want>.08 else "         ",l["text"])
json.dump(cues,open(out+"cues.json","w"))
