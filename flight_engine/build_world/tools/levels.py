# level of each band around the likely bar lines: where does the music really change?
import subprocess,numpy as np,sys,glob
f=glob.glob(sys.argv[1])[0]; bpm=float(sys.argv[2]); sr=44100
x=np.frombuffer(subprocess.run(['ffmpeg','-v','error','-i',f,'-map','0:a:0','-ac','1','-f','f32le','-ar',str(sr),'-'],stdout=subprocess.PIPE).stdout,np.float32)
beat=60/bpm; N,hop=1024,256; w=np.hanning(N); a,b=[float(v) for v in sys.argv[3:5]]
i0=int(a*sr); y=x[i0:int(b*sr)]; fr=np.lib.stride_tricks.sliding_window_view(y,N)[::hop]; M=np.abs(np.fft.rfft(fr*w,axis=1)); F=np.fft.rfftfreq(N,1/sr); t=a+(np.arange(len(fr))*hop+N/2)/sr
n0=int(np.ceil(a/beat))
print('beat  bar.beat  time   sub  low  mid  high air (dB)')
for n in range(n0,int(b/beat)):
    m=(t>=n*beat)&(t<(n+1)*beat); print(f'{n:4d} {n//4:3d}.{n%4+1}  {n*beat:7.3f}', ' '.join(f'{10*np.log10((M[m][:,(F>=lo)&(F<hi)]**2).sum(1).mean()+1e-9):5.0f}' for lo,hi in ((25,90),(90,300),(300,2500),(2500,7000),(7000,16000))))
