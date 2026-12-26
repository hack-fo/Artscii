import subprocess,numpy as np,sys
sr=44100
def an(name,bpm,off,secs):
    bar=240/bpm
    for a,b in secs:
        x=np.frombuffer(subprocess.run(['ffmpeg','-v','error','-ss',str(off+a*bar-.5),'-t',str((b-a)*bar+1),'-i',f'songs/{name}.flac','-ac','1','-f','f32le','-ar',str(sr),'-'],stdout=subprocess.PIPE).stdout,np.float32)
        N,hop=1024,64; w=np.hanning(N); n=(len(x)-N)//hop; M=np.abs(np.fft.rfft(np.lib.stride_tricks.sliding_window_view(x,N)[::hop][:n]*w,axis=1)); f=np.fft.rfftfreq(N,1/sr); t=(np.arange(n)*hop+N/2)/sr-.5
        print(name,a,b)
        for nm,lo,hi in (('sub',25,75),('low',75,170),('lomid',170,500),('mid',500,2500),('hi',2500,7000),('air',7000,16000)):
            e=np.log(M[:,(f>=lo)&(f<hi)].sum(1)+1e-3); r=np.maximum(e[8:]-e[:-8],0); r=np.r_[np.zeros(8),r]; g=np.zeros(32)
            for k in range(b-a):
                for j in range(32): c=(k+j/32)*bar; m=(t>=c-.012)&(t<c+.030); g[j]+=r[m].max(initial=0)
            g/=b-a; print(f'  {nm:6s}',' '.join(f'{int(v*10):2d}' if j%2==0 else ('.' if v*10<4 else '\''+str(int(v*10))) for j,v in enumerate(g)))
an('comedown',134,0.,[(32,40),(40,47),(48,56),(56,63)]) if len(sys.argv)<2 else [an(sys.argv[1],float(sys.argv[2]),0.,[(int(q),int(q)+1)]) for q in sys.argv[3:]]
