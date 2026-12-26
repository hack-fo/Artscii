"""fetch.py <name> <lat> <lon> <half width m> <half height m> <cell m> <2m|10m> : a window of the ArcticDEM mosaic (Polar Geospatial Center, CC-BY 4.0) in UTM 29N, heights above the ellipsoid."""
import os, sys
os.environ.update(GDAL_DISABLE_READDIR_ON_OPEN='EMPTY_DIR', CPL_VSIL_CURL_ALLOWED_EXTENSIONS='.tif', GDAL_HTTP_MULTIPLEX='NO', GDAL_CACHEMAX='256', VSI_CACHE='TRUE', GDAL_HTTP_MAX_RETRY='4', GDAL_HTTP_RETRY_DELAY='1')
import numpy as np, rasterio
from rasterio.vrt import WarpedVRT
from rasterio.enums import Resampling
from rasterio.transform import from_origin
from rasterio.warp import transform
B = '/vsicurl/https://pgc-opendata-dems.s3.us-west-2.amazonaws.com/arcticdem/mosaics/v4.1/'
name, lat, lon, hw, hh, cell, res = sys.argv[1], *map(float, sys.argv[2:7]), sys.argv[7]
x, y = (v[0] for v in transform('EPSG:4326', 'EPSG:32629', [lon], [lat]))
x0, y1 = round((x - hw) / cell) * cell, round((y + hh) / cell) * cell; nx, ny = int(2 * hw / cell), int(2 * hh / cell); tr = from_origin(x0, y1, cell, cell)
subs = [f'{t}/{t}_{a}_{b}_2m_v4.1_dem.tif' for t in ('16_60', '16_59', '17_59', '17_60') for a in (1, 2) for b in (1, 2)] if res == '2m' else [f'{t}/{t}_10m_v4.1_dem.tif' for t in ('16_60', '16_59', '17_59', '17_60')]
out = np.full((ny, nx), np.nan, np.float32)
for s in subs:
    try:
        with rasterio.open(B + res + '/' + s) as src:
            l, b, r, t = src.bounds
            cx, cy = transform('EPSG:32629', src.crs, [x0, x0 + nx * cell, x0, x0 + nx * cell], [y1, y1, y1 - ny * cell, y1 - ny * cell])
            if max(cx) < l or min(cx) > r or max(cy) < b or min(cy) > t: continue
            with WarpedVRT(src, crs='EPSG:32629', transform=tr, width=nx, height=ny, resampling=Resampling.bilinear if cell <= 4 else Resampling.average, src_nodata=src.nodata, nodata=-9999.) as v:
                a = v.read(1); m = (a > -9000) & np.isnan(out); out[m] = a[m]; print(name, s, 'filled', round(m.mean() * 100, 1), '%', flush=True)
    except rasterio.errors.RasterioIOError as e: print('  no', s, str(e)[:90])
q = out[np.isfinite(out)]; print(name, out.shape, 'have', round(np.isfinite(out).mean() * 100, 1), '% heights', np.percentile(q, [0, 1, 5, 25, 50, 75, 99, 100]).round(1))
np.savez_compressed(f'npz/dem_{name}.npz', z=out, x0=x0, y1=y1, cell=cell)
