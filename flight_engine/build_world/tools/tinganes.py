import os as _os; WORK = _os.environ.get("XMAS_WORK", ".")                # folders of the workshop, see tools/README.txt
import json, numpy as np
from PIL import Image, ImageDraw, ImageFont
from rasterio.warp import transform
S=WORK + '/fo/'
E0,N0=(v[0] for v in transform('EPSG:4326','EPSG:32629',[-6.7705],[62.0085])); print('origin', E0, N0)
b=json.load(open(S+'raw/q1.json'))['elements']; o=json.load(open(S+'raw/q2.json'))['elements']
Z=5.2; W,H=1500,1500; cx,cy=20,-10
im=Image.new('RGB',(W,H),(12,14,22)); d=ImageDraw.Draw(im); f=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf',11)
def xy(g): X,Y=transform('EPSG:4326','EPSG:32629',[p['lon'] for p in g],[p['lat'] for p in g]); return [((x-E0-cx)*Z+W/2, H/2-(y-N0-cy)*Z) for x,y in zip(X,Y)]
for e in o:
    t=e.get('tags',{})
    if e['type']!='way': continue
    if t.get('natural')=='coastline': d.line(xy(e['geometry']),fill=(90,130,255),width=3)
    elif t.get('highway') in ('service','residential','footway','pedestrian','steps','unclassified','tertiary','secondary','path'): d.line(xy(e['geometry']),fill=(70,60,40),width=2)
k=0
for e in b:
    if e['type']!='way': continue
    p=xy(e['geometry']); mx,my=np.mean([q[0] for q in p]),np.mean([q[1] for q in p])
    if not(0<mx<W and 0<my<H): continue
    d.polygon(p,outline=(90,255,120)); t=e['tags']; k+=1
    d.text((mx-18,my-6),str(e['id'])[-5:]+(' '+t['name'][:14] if 'name' in t else ''),font=f,fill=(255,220,120) if 'name' in t else (200,200,200))
for q in range(-140,150,20):
    x=(q-cx)*Z+W/2; y=H/2-(q-cy)*Z; d.text((x,2),str(q),font=f,fill=(255,90,90)); d.text((2,y),str(q),font=f,fill=(255,90,90))
im.save(S+'ref/tinganes.png'); print(k,'buildings')
