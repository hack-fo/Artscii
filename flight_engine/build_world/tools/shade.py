import os as _os; WORK = _os.environ.get("XMAS_WORK", ".")                # folders of the workshop, see tools/README.txt
import numpy as np, json
from PIL import Image, ImageDraw
S=WORK + '/fo/'
def shade(n, size):
    d=np.load(S+f'npz/dem_{n}.npz'); z=np.nan_to_num(d['z'],nan=57.); c=float(d['cell'])
    gy,gx=np.gradient(z,c); s=(1+(-gx*-.6+gy*.6)*1.1)/np.sqrt(1+gx*gx+gy*gy)
    sea=z<57.6; g=np.clip(s*110,0,255); im=np.stack([g,g,g],-1); im[sea]=(20,40,90)
    return Image.fromarray(im.astype(np.uint8)), d
W=[]
for n in ('town','lake','kallur','vagar','isles'):
    im,d=shade(n,0); h=1000; W.append(im.resize((im.width*h//im.height,h),Image.LANCZOS))
sheet=Image.new('RGB',(sum(w.width for w in W)+20*4,1000)); x=0
for w in W: sheet.paste(w,(x,0)); x+=w.width+20
sheet.save(S+'ref/shade.png'); print(sheet.size)
# close-up of the harbour with the buildings drawn on it
im,d=shade('town',0); x0,y1,c=float(d['x0']),float(d['y1']),float(d['cell'])
from rasterio.warp import transform
b=json.load(open(S+'raw/q1.json'))['elements']; o=json.load(open(S+'raw/q2.json'))['elements']
im=im.resize((im.width*2,im.height*2)); dr=ImageDraw.Draw(im)
def xy(g): X,Y=transform('EPSG:4326','EPSG:32629',[p['lon'] for p in g],[p['lat'] for p in g]); return [((a-x0)/c*2,(y1-q)/c*2) for a,q in zip(X,Y)]
for e in o:
    t=e.get('tags',{})
    if e['type']=='way':
        col=(255,80,80) if t.get('natural')=='coastline' else (255,200,60) if t.get('man_made') in ('pier','quay','breakwater') else None
        if col: dr.line(xy(e['geometry']),fill=col,width=2)
for e in b:
    if e['type']=='way': dr.polygon(xy(e['geometry']),outline=(80,255,120))
cx,cy=xy([{'lon':-6.7705,'lat':62.0085}])[0]; im.crop((int(cx-700),int(cy-700),int(cx+700),int(cy+700))).save(S+'ref/harbour.png')
