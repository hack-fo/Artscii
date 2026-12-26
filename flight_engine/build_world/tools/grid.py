# where in the beat do the drums fall? fold the attack of the kick on the beat, to the millisecond
import subprocess,numpy as np,sys
f,bpm,t0,t1=sys.argv[1],float(sys.argv[2]),float(sys.argv[3]),float(sys.argv[4]); sr=44100
x=np.frombuffer(subprocess.run(['ffmpeg','-v','error','-i',f,'-map','0:a:0','-ss',str(t0),'-t',str(t1-t0),'-ac','1','-f','f32le','-ar',str(sr),'-'],stdout=subprocess.PIPE).stdout,np.float32)
N,hop=512,22; w=np.hanning(N); fr=np.lib.stride_tricks.sliding_window_view(np.pad(x,(N//2,N//2)),N)[::hop]; F=np.fft.rfftfreq(N,1/sr); beat=60/bpm
t=np.arange(len(fr))*hop/sr+t0
for nm,lo,hi in (('30-120',30,130),('150-700',150,700),('2k-8k',2000,8000)):
    k=(F>=lo)&(F<hi); W=np.fft.rfft(np.eye(N),axis=0)[k]; e=np.concatenate([np.abs(np.fft.rfft(fr[i:i+4000]*w,axis=1))[:,k].sum(1) for i in range(0,len(fr),4000)]); l=np.log(e+1e-3); r=np.maximum(l[4:]-l[:-4],0); tt=t[2:-2]; ph=(tt%beat)/beat; h=np.zeros(400); c=np.zeros(400); i=(ph*400).astype(int)%400; np.add.at(h,i,r); np.add.at(c,i,1); h/=np.maximum(c,1); h=np.convolve(np.r_[h[-3:],h,h[:3]],np.ones(5)/5,'same')[3:-3]; o=np.argsort(-h)[:60]; top=[]
    for q in o:
        if all(min(abs(q-p),400-abs(q-p))>25 for p in top): top.append(q)
    print(f'{nm:8s}', '  '.join(f'{p/400*beat*1000:.1f} ms ({h[p]:.3f})' for p in top[:4]), f'(a beat is {beat*1000:.1f} ms)')
