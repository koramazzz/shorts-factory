"""mood.py <wav>...: how excited a piece of speech is: median and top pitch (Hz), loudness swing."""
import sys,numpy as np,soundfile as sf
for f in sys.argv[1:]:
    a,r=sf.read(f); a=a if a.ndim==1 else a[:,0]; n=int(.04*r); p=[]
    for i in range(0,len(a)-n,n//2):
        x=a[i:i+n]-a[i:i+n].mean()
        if np.sqrt((x**2).mean())<.03: continue
        X=np.fft.rfft(x*np.hanning(n),2*n); c=np.fft.irfft(abs(X)**2)[:n]; lo,hi=int(r/650),int(r/75); q=c[lo:hi]/c[0]; k=np.nonzero(q>.9*q.max())[0][0]
        if q.max()>.4: p.append(r/(lo+k))
    print(f.split('/')[-1],"pitch %d top %d"%(np.median(p),np.percentile(p,90)) if p else "-","%.2fs"%(len(a)/r))
