import usgs as F, numpy as np, os
from PIL import Image
from concurrent.futures import ThreadPoolExecutor
import urllib.parse,math
R=6378137
cx=R*math.radians(F.lon0); cy=R*math.asinh(math.tan(math.radians(F.lat0))); k=1/math.cos(math.radians(F.lat0))
def job(ij):
    i,j=ij; s=10000*k; x=cx+(i-.5)*s; y=cy+(j-.5)*s; o=f'dem/f_{i}_{j}.tif'
    for t in range(4):
        q=dict(bbox='%f,%f,%f,%f'%(x,y,x+s,y+s),bboxSR=3857,imageSR=3857,size='1250,1250',format='tiff',pixelType='F32',interpolation='RSP_BilinearInterpolation',f='image')
        if F.curl(F.E3+'?'+urllib.parse.urlencode(q),o):
            a=np.array(Image.open(o)); b=~(np.isfinite(a)&(a>50)&(a<900))
            if b.mean()<.001: return ij,0.,a
        else: b=np.ones(1)
        os.path.exists(o) and os.remove(o)
    return ij,b.mean(),None
G=[(i,j) for i in(-1,0,1) for j in(-1,0,1)]
with ThreadPoolExecutor(3) as ex: r=list(ex.map(job,G))
print([(x[0],round(float(x[1]),3)) for x in r])
M=np.full((750,750),np.nan,'f4')
for (i,j),b,a in r:
    if a is not None: M[(1-j)*250:(2-j)*250,(i+1)*250:(i+2)*250]=a.reshape(250,5,250,5).mean((1,3))
np.save('dem/far.npy',M);print(np.isnan(M).mean(),np.nanmin(M),np.nanmax(M))
F.img(15000,14,2048,'far')
