"""Lights of all the villages on the islands' map, and the lake above the sea. Run with geo/bin/python."""
import os as _os; WORK = _os.environ.get("XMAS_WORK", ".")                # folders of the workshop, see tools/README.txt
import json, numpy as np
from scipy import ndimage as nd
from rasterio.warp import transform
S=WORK + '/fo/'; E0,N0=616726.147227545,6877132.7812506575; P=json.load(open(S+'world/places.json'))
e=json.load(open(S+'raw/q3.json'))['elements']; ll=np.array([(q['center']['lon'],q['center']['lat']) if 'center' in q else (q['lon'],q['lat']) for q in e if 'center' in q or 'lat' in q]); X,Y=transform('EPSG:4326','EPSG:32629',ll[:,0].tolist(),ll[:,1].tolist()); x,z=np.array(X)-E0,N0-np.array(Y); print(len(x),'houses on the islands')
p=P['isles']; h=np.load(S+'world/isles_h.npy'); g=np.zeros(h.shape,np.float32); i,j=((x-p['x0'])/p['cell']).astype(int),((z-p['z0'])/p['cell']).astype(int); ok=(i>=0)&(j>=0)&(i<h.shape[1])&(j<h.shape[0]); np.add.at(g,(j[ok],i[ok]),1.); g=nd.gaussian_filter(g,.55)+.25*nd.gaussian_filter(g,1.6); np.save(S+'world/isles_glow.npy',g.astype(np.float32)); print('glow max',g.max(), 'cells lit',(g>.1).sum())
# the lake
p=P['lake']; h=np.load(S+'world/lake_h.npy').copy(); c=p['cell']; at=lambda X,Z:h[int((Z-p['z0'])/c),int((X-p['x0'])/c)]
for q in ((-24800,-5000),(-24600,-3000),(-24300,-2000),(-24500,-1500),(-24150,-1000)): print(q,round(float(at(*q)),2))
lv=float(np.median(h[int((-2300-p['z0'])/c):int((-1900-p['z0'])/c),int((-24050-p['x0'])/c):int((-23800-p['x0'])/c)])); m=np.abs(h-lv)<.45; lab,n=nd.label(nd.binary_opening(m,iterations=2)); k=lab[int((-2000-p['z0'])/c),int((-23900-p['x0'])/c)]; lake=lab==k; lake=nd.binary_fill_holes(nd.binary_dilation(lake,iterations=2)&(h<lv+.9)); print('level',lv,'km2',lake.sum()*c*c/1e6)
ys,xs=np.nonzero(lake); print('x',p['x0']+xs.min()*c,p['x0']+xs.max()*c,'z',p['z0']+ys.min()*c,p['z0']+ys.max()*c)
for Z in range(-2200,-500,100):
    r=lake[int((Z-p['z0'])/c)]; w=np.flatnonzero(r); print(Z,(round(p['x0']+w.min()*c),round(p['x0']+w.max()*c)) if len(w) else None, 'south coast h', [round(float(at(X,Z))) for X in range(-24800,-23500,100)])
d=nd.distance_transform_edt(lake)*c-nd.distance_transform_edt(~lake)*c; np.save(S+'world/lake_sd.npy',np.clip(d,-60,200).astype(np.float32)); h[lake]=lv; np.save(S+'world/lake_h.npy',h); P['lake']['level']=lv; json.dump(P,open(S+'world/places.json','w'))
