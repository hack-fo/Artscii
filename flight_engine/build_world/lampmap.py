"""Lamp light on the ground, without the floodlights that ended up over the water."""
import numpy as np
W='world/'; P=np.load(W+'town_lamps.npy'); 
if (P[:,4]==1).any(): np.save(W+'town_lamps_all.npy',P); P=P[P[:,4]!=1]; np.save(W+'town_lamps.npy',P)
G=2048; half=2048; Lm=np.zeros((G,G,3),np.float32); TINT=np.array([(1.,.60,.24),(.86,.94,1.),(1.,.76,.44)],np.float32); yy,xx=np.mgrid[-24:25,-24:25]*2.
for x,y,z,e,c in P:
    h=7.5 if (c==2 and e>1.1) else 5.6; R=max(5.5,h*1.05); i,j=int((x+half)/2),int((z+half)/2)
    if not (25<i<G-26 and 25<j<G-26): continue
    r2=xx**2+yy**2; f=e*(h/5.6)**.3/(1+r2/R**2)**1.6; f=np.maximum(f-.012,0)*np.clip((48-np.sqrt(r2))/16,0,1); Lm[j-24:j+25,i-24:i+25]+=f[...,None]*TINT[int(c)]
np.save(W+'town_lamp.npy',np.clip(np.sqrt(Lm/3)*255,0,255).astype(np.uint8)); print(len(P),'lamps')
