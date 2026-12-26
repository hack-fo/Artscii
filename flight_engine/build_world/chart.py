# a daylight chart of the town with every house, with coordinates, to plan flights
from fly import *
import sys
from PIL import ImageDraw
T=Type(4,4,sx=4,sy=4); T.w,T.h=1080,1920
town(); 
DAY=Look(M=unit((-.5,.8,.4)),MC=(.9,.88,.8),A=(.45,.5,.6),G=(.2,.2,.2),LAMP=0,WIN=.0,FOG=0,FLOOD=.0,SEA=(.02,.10,.22),Z=(.1,.2,.4),H=(.3,.4,.5),GRASS=1,REFL=.1,WAVE=.2)
def chart(cx,cz,half,name,step):
    h=half/math.tan(math.radians(4)); e=Eye((cx,h,cz),pitch=-math.pi/2+1e-4,yaw=0,fov=4,k=0)
    shot(e,DAY,raw=True,typ=T,detail=.2,reflect=False); a=light(); a=np.clip(a*1.6,0,1)**.45; im=Image.fromarray((a*255).astype(np.uint8)); d=ImageDraw.Draw(im); s=540/half
    f=ImageFont.truetype(FONT,20)
    for v in range(int((cx-half)//step*step),int(cx+half)+1,step):
        x=540+(v-cx)*s; d.line([(x,0),(x,1920)],fill=(255,255,0),width=1); d.text((x+2,2),str(v),font=f,fill=(255,60,60))
    hz=half*1920/1080
    for v in range(int((cz-hz)//step*step),int(cz+hz)+1,step):
        y=960+(v-cz)*s; d.line([(0,y),(1080,y)],fill=(255,255,0),width=1); d.text((2,y+2),str(v),font=f,fill=(255,60,60))
    im.save(name)
if __name__=='__main__': chart(60,20,110,'chart_tinganes.png',20); chart(-40,-60,200,'chart_centre.png',50)
