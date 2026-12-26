"""bars.py <song> <bpm> <first bar> <last bar>: what every bar does, a letter per sixteenth."""
import sys, subprocess, numpy as np
name, bpm, a, b = sys.argv[1], float(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]); bar = 240 / bpm; sr = 44100
x = np.frombuffer(subprocess.run(['ffmpeg','-v','error','-ss',str(max(0,a*bar-1)),'-t',str((b-a)*bar+3),'-i',f'songs/{name}.flac','-ac','2','-f','f32le','-ar',str(sr),'-'],stdout=subprocess.PIPE).stdout,np.float32).reshape(-1,2)
off = min(1.,a*bar); m, sd = x.mean(1), (x[:,0]-x[:,1])/2
N, hop = 2048, 128; w = np.hanning(N); pad = np.pad(m,(N//2,N)); f = np.fft.rfftfreq(N,1/sr); n = len(m)//hop
M = np.abs(np.fft.rfft(np.stack([pad[i*hop:i*hop+N]*w for i in range(n)]),axis=1)); t = np.arange(n)*hop/sr-off
def bd(lo,hi): return (M[:,(f>=lo)&(f<hi)]**2).sum(1)
sub, low, mid, voc, hi, air = bd(25,65), bd(65,160), bd(160,700), bd(700,3500), bd(3500,8000), bd(8000,16000)
db = lambda e: 10*np.log10(e+1e-9)
def rise(e, lag=.022): k=int(lag*sr/hop); d=db(e); r=np.zeros_like(d); r[k:]=d[k:]-d[:-k]; return np.maximum(r,0)*(d>d.max()-32)
st = bar/16
def grid(e, how='max', wide=.045): return np.array([[e[(t>=(i*16+j)*st-.02+a*bar*0)&(t<(i*16+j)*st+wide)].max(initial=0) if how=='max' else e[(t>=(i*16+j)*st)&(t<(i*16+j+1)*st)].mean() for j in range(16)] for i in range(b-a)])
def chars(v, ref, s=' .:-=+*#@'): return ''.join(s[int(np.clip(q/ref*(len(s)-1),0,len(s)-1))] for q in v)
rk, rs, rh = grid(rise(low)), grid(rise(mid)+rise(hi)), grid(rise(air))
g = {k: grid(e,'mean') for k,e in dict(sub=sub,low=low,mid=mid,voc=voc,air=air).items()}
top = {k: np.percentile(db(v),96) for k,v in g.items()}
lev = lambda k,i: chars(np.clip((db(g[k][i])-top[k]+24)/24,0,1),1.)
flux = np.maximum(np.diff(np.log(M+1e-4),axis=0),0).sum(1); flux = np.r_[0,flux]
print('bar  time     |kick-ish rise   |snare/clap rise |hat rise        |sub level       |low level       |mid level       |voice/lead lev  |air level       | loud')
for i in range(b-a):
    lo = db((sub+low+mid+voc+hi+air)[(t>=i*bar)&(t<(i+1)*bar)].mean())
    T=(a+i)*bar
    print(f'{a+i:3d} {int(T//60)}:{T%60:05.2f} |{chars(rk[i],14)}|{chars(rs[i],26)}|{chars(rh[i],16)}|{lev("sub",i)}|{lev("low",i)}|{lev("mid",i)}|{lev("voc",i)}|{lev("air",i)}| {lo:.0f}')
