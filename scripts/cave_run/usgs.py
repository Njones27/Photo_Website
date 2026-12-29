import math,subprocess,urllib.parse,os,sys
from concurrent.futures import ThreadPoolExecutor
from PIL import Image
import numpy as np
from scipy.ndimage import map_coordinates
lat0,lon0=38.095,-83.515
MY=110990; MX=111320*math.cos(math.radians(lat0))
E3='https://elevation.nationalmap.gov/arcgis/rest/services/3DEPElevation/ImageServer/exportImage'
T='https://basemap.nationalmap.gov/arcgis/rest/services/USGSImageryOnly/MapServer/tile/%d/%d/%d'
def curl(u,o):
    if os.path.exists(o) and os.path.getsize(o)>200: return True
    return subprocess.run(['curl','-fsS','--retry','4','--retry-all-errors','--max-time','60','-o',o,u],capture_output=True).returncode==0
def bbox(h): return lon0-h/MX,lat0-h/MY,lon0+h/MX,lat0+h/MY
def dem(h,n,name):
    R=6378137; w,s_,e,N=bbox(h); X=lambda l:R*math.radians(l); Y=lambda l:R*math.asinh(math.tan(math.radians(l)))
    # web mercator keeps the box square, so the server does not pad the extent
    q=dict(bbox='%f,%f,%f,%f'%(X(w),Y(s_),X(e),Y(N)),bboxSR=3857,imageSR=3857,size=f'{n},{n}',format='tiff',pixelType='F32',interpolation='RSP_BilinearInterpolation',f='image')
    print(name,curl(E3+'?'+urllib.parse.urlencode(q),f'dem/{name}.tif'))
def merc(lat,lon,z):
    n=256*2**z; return (lon+180)/360*n,(1-math.asinh(math.tan(math.radians(lat)))/math.pi)/2*n
def img(h,z,n,name):
    w,s,e,N=bbox(h); x0,y0=merc(N,w,z); x1,y1=merc(s,e,z)
    tx=range(int(x0//256),int(x1//256)+1); ty=range(int(y0//256),int(y1//256)+1)
    jobs=[(x,y) for x in tx for y in ty]
    with ThreadPoolExecutor(8) as ex: ok=list(ex.map(lambda j:curl(T%(z,j[1],j[0]),f'tiles/{z}_{j[0]}_{j[1]}.jpg'),jobs))
    print(name,len(jobs),'tiles, failed',ok.count(False))
    M=Image.new('RGB',(256*len(tx),256*len(ty)))
    for x,y in jobs:
        try: M.paste(Image.open(f'tiles/{z}_{x}_{y}.jpg').convert('RGB'),((x-tx[0])*256,(y-ty[0])*256))
        except Exception as err: print('bad',x,y)
    # mercator is linear in lat over this span to well under a pixel at our sizes
    M.crop((round(x0-tx[0]*256),round(y0-ty[0]*256),round(x1-tx[0]*256),round(y1-ty[0]*256))).resize((n,n),Image.LANCZOS).save(f'img/{name}.png')
if __name__=='__main__':
    dem(5000,2000,'block'); dem(24000,1600,'far')
    img(5000,16,4096,'block'); img(24000,13,2048,'far')
