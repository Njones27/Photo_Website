"""Roads and paths as distance pictures, sharp at any size: the near square and on south past the airport, left half roads, right half walks, gray = 128 + 20 a metre inward. Writes WORK/paths-hd.webp and paths-phone.webp."""
from data import *
from shapely.geometry import box; from PIL import Image, ImageDraw; from scipy.ndimage import distance_transform_edt as edt
X0,Y1,SZ,TALL=-2477,1528,4000,6000; N=8192; NT=N*TALL//SZ; k=N/SZ      # washington.json has the same numbers as `ways`
B=box(X0-20,Y1-TALL-20,X0+SZ+20,Y1+20)
W=dict(motorway=11.5,trunk=11.5,primary=11,secondary=11,tertiary=10,residential=9,unclassified=8,service=5.5,living_street=6,
       footway=2.6,path=2,cycleway=3.2,pedestrian=6,steps=3,track=3)
def width(a):
    c=a.get('class'); w=W.get(c)
    for r in a.get('width_rules') or []: 
        if r.get('value'): w=float(r['value'])
    if a.get('subclass')=='sidewalk': w=max(w or 0,2.8)
    if a.get('subclass')=='crosswalk': return None
    return w
def raster(shapes):
    im=Image.new('L',(N,NT)); d=ImageDraw.Draw(im); px=lambda c:[((x-X0)*k,(Y1-y)*k) for x,y in c]
    for g in shapes:
        for p in getattr(g,'geoms',[g]):
            if p.geom_type!='Polygon' or p.is_empty: continue
            d.polygon(px(p.exterior.coords),fill=255)
            for h in p.interiors: d.polygon(px(h.coords),fill=0)
    return np.asarray(im)>127
def make():
    S=[a for a in load('segment') if a['g'].intersects(B)]; road,walk=[],[]
    for a in S:
        if a['subtype']!='road': continue
        c=a['class']; w=width(a); low=any((r.get('value') or 0)<0 for r in a.get('level_rules') or [])
        if not w or low: continue
        one=any((r.get('access_type')=='denied' and (r.get('when') or {}).get('heading')=='backward') for r in a.get('access_restrictions') or [])
        if not one and a.get('subclass')!='link' and not any(r.get('value') for r in a.get('width_rules') or []): w={'primary':21,'secondary':17,'tertiary':12}.get(c,w)
        (walk if c in('footway','path','cycleway','pedestrian','steps') else road).append(a['g'].buffer(w/2,quad_segs=6))
    I=load('infrastructure'); L=load('land_use')
    road+=[a['g'] for a in I if a.get('class')=='parking' and a['g'].area>1]+[a['g'].buffer(23 if a['class']=='runway' else 11) for a in I if a.get('class') in('runway','taxiway','taxilane') and a['g'].area<=1]+[a['g'] for a in I if a.get('class') in('runway','taxiway') and a['g'].area>1]
    walk+=[a['g'] for a in I if a.get('class') in('apron','helipad') and a['g'].area>1]      # concrete, see `airfield` in the shader
    walk+=[a['g'] for a in L if a.get('class') in('pedestrian','plaza') and a['g'].area>1]
    return raster(road),raster(walk)
def sdf(m): # a strip at a time with 8 metres to spare, because nothing further than 6 is kept
    out=np.zeros(m.shape,'f4'); far=int(8*k)
    for y in range(0,NT,1024): a=max(0,y-far); s=m[a:y+1024+far]; out[y:y+1024]=((edt(s)-edt(~s))/k)[y-a:y-a+1024]
    return out
if __name__=='__main__':
    R,P=make(); from multiprocessing import Pool; D=np.stack(Pool(2).map(sdf,(R,P))).reshape(2,NT//2,2,N//2,2).mean((2,4)); v=np.clip(np.round(128+D*20),48,255).astype('u1')      # 4 metres outside is far enough, and flat ground costs nothing
    for n,name,q in((3072,'hd',56),(1792,'phone',48)):
        im=np.concatenate([np.asarray(Image.fromarray(x).resize((n,n*TALL//SZ),Image.BOX)) for x in v],1); f=f'{WORK}/paths-{name}.webp'; Image.fromarray(im).save(f,quality=q,method=4); b=np.asarray(Image.open(f).convert('L')); import os; print(name,os.path.getsize(f)//1024,'KB err',np.abs(b.astype(int)-im)[(im>60)&(im<200)].mean()/20)
