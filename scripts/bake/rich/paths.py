"""Roads and paths as distance pictures, sharp at any size: the `ways` box of the settings (the near square when left out), left half roads, right half walks, gray = 128 + 20 a metre inward.
Under them the places people walk past are drawn once more, larger: the `sharp` boxes of the settings, or a box around each spot when left out. Writes WORK/paths-hd.webp, paths-phone.webp and sharp.json."""
from data import *
from shapely.geometry import box; from PIL import Image, ImageDraw; from scipy.ndimage import distance_transform_edt as edt
X0,Y1,SZ,TALL=CFG.get('ways') or [P['near'][k] for k in ('x','y','size_m','size_m')]; N=8192; NT=N*TALL//SZ; k=N/SZ
ZOOM=CFG.get('zoom',2.6)
def around():
    """A box around every spot that shows ground, up to four, spots near each other together."""
    out=[]
    for s in P['spots']:
        if P.get('wide') or s.get('sky') or not(X0+60<s['x']<X0+SZ-60 and Y1-TALL+60<s['y']<Y1-60): continue
        t=np.radians(s['yaw']); x,y=s['x']+70*np.sin(t),s['y']+70*np.cos(t); q=[max(X0,x-150),max(Y1-TALL,y-150),min(X0+SZ,x+150),min(Y1,y+150)]
        near=next((r for r in out if min(q[2],r[2])-max(q[0],r[0])>120 and min(q[3],r[3])-max(q[1],r[1])>120 and max(q[2],r[2])-min(q[0],r[0])<560 and max(q[3],r[3])-min(q[1],r[1])<560),None)
        if near: near[:]=[min(q[0],near[0]),min(q[1],near[1]),max(q[2],near[2]),max(q[3],near[3])]
        elif len(out)<4: out.append(q)
    return [tuple(int(round(v)) for v in (a,d,c-a,d-b)) for a,b,c,d in out]
SHARP=[tuple(q) for q in CFG['sharp']] if 'sharp' in CFG else around()      # x and y of the top left corner, width and height, drawn ZOOM times as large as the rest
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
def raster(shapes,x0=X0,y1=Y1,size=(N,NT),k=k):
    im=Image.new('L',size); d=ImageDraw.Draw(im); px=lambda c:[((x-x0)*k,(y1-y)*k) for x,y in c]; here=box(x0-20,y1-size[1]/k-20,x0+size[0]/k+20,y1+20)
    for g in shapes:
        for p in getattr(g,'geoms',[g]):
            if p.geom_type!='Polygon' or p.is_empty or not p.intersects(here): continue
            d.polygon(px(p.exterior.coords),fill=255)
            for h in p.interiors: d.polygon(px(h.coords),fill=0)
    return np.asarray(im)>127
def make():
    S=[a for a in load('segment') if a['g'].intersects(B)]; road,walk=[],[]
    for a in S:
        if a['subtype']!='road' or a.get('id') in CFG.get('without',[]): continue      # ways a place script lays by itself
        c=a['class']; w=width(a); low=any((r.get('value') or 0)<0 for r in a.get('level_rules') or [])
        if not w or low: continue
        one=any((r.get('access_type')=='denied' and (r.get('when') or {}).get('heading')=='backward') for r in a.get('access_restrictions') or [])
        if not one and a.get('subclass')!='link' and not any(r.get('value') for r in a.get('width_rules') or []): w={'primary':21,'secondary':17,'tertiary':12}.get(c,w)
        w=CFG.get('widths',{}).get(c,w)      # country roads are narrower than streets
        if not w: continue
        (walk if c in CFG.get('unpaved',('footway','path','cycleway','pedestrian','steps')) or any(box(*q).contains(a['g'].centroid) for q in CFG.get('gravel',[])) else road).append(a['g'].buffer(w/2,quad_segs=6))
    I=load('infrastructure'); L=load('land_use')
    laid=shapely.union_all([box(*q) for q in CFG.get('laid',[])])      # roads and lots that the place script lays as models
    if CFG.get('laid'): road=[g for g in road if not laid.contains(g.centroid)]; I=[a for a in I if not (a.get('class')=='parking' and laid.contains(a['g'].centroid))]
    road+=[a['g'] for a in I if a.get('class')=='parking' and a['g'].area>1]+[a['g'].buffer(23 if a['class']=='runway' else 11) for a in I if a.get('class') in('runway','taxiway','taxilane') and a['g'].area<=1]+[a['g'] for a in I if a.get('class') in('runway','taxiway') and a['g'].area>1]
    walk+=[a['g'] for a in I if a.get('class') in('apron','helipad') and a['g'].area>1]      # concrete, see `airfield` in the shader
    walk+=[a['g'] for a in L if a.get('class') in('pedestrian','plaza') and a['g'].area>1]
    for q,w in CFG.get('roads',[]): road.append(shapely.LineString(q).buffer(w/2,quad_segs=6))      # what the map does not have: [[x, y], ...] and how wide
    for q,w in CFG.get('walks',[]): walk.append(shapely.LineString(q).buffer(w/2,quad_segs=6))
    if CFG.get('round'): u=shapely.union_all(road); road=[u.buffer(CFG['round']).buffer(-CFG['round'])]+[]      # the corners of junctions, in metres
    return road,walk
def sdf(m,k=k): # a strip at a time with 8 metres to spare, because nothing further than 6 is kept
    out=np.zeros(m.shape,'f4'); far=int(8*k)
    for y in range(0,len(m),1024): a=max(0,y-far); s=m[a:y+1024+far]; out[y:y+1024]=((edt(s)-edt(~s))/k)[y-a:y-a+1024]
    return out
def packed():      # the sharp ones in rows under the map: where the corner of each lies, in metres of that map
    at,x,y,tall=[],0,TALL,0
    for q in SHARP:
        w,h=q[2]*ZOOM,q[3]*ZOOM
        if x and x+w>SZ: x,y,tall=0,y+tall,0
        at.append((x,y)); x+=w+4; tall=max(tall,h+4)
    return at,int(y+tall)
if __name__=='__main__':
    shapes=make(); from multiprocessing import Pool; D=np.stack(Pool(2).map(sdf,[raster(q) for q in shapes])).reshape(2,NT//2,2,N//2,2).mean((2,4)); gray_=lambda D:np.clip(np.round(128+D*20),48,255).astype('u1'); v=gray_(D)      # 4 metres outside is far enough, and flat ground costs nothing
    at,total=packed() if SHARP else ([],TALL); k2=6; near=[[gray_(sdf(raster(q,x,y,(int(w*k2),int(h*k2)),k2),k2)) for q in shapes] for x,y,w,h in SHARP]
    json.dump(dict(total=total,zoom=ZOOM,at=[[*q,round(X0+x,2),round(Y1-y,2)] for q,(x,y) in zip(SHARP,at)]),open(WORK+'/sharp.json','w')) if SHARP else open(WORK+'/sharp.json','w').write('null')
    for n,name,q in((CFG.get('paths',3072),'hd',CFG.get('quality',{}).get('paths-hd.webp',88)),(CFG.get('paths_phone',1792),'phone',CFG.get('quality',{}).get('paths.webp',76))):
        px=n/SZ; im=[]
        for x,far in enumerate(v):
            a=Image.new('L',(n,round(total*px)),48); a.paste(Image.fromarray(far).resize((n,round(TALL*px)),Image.BOX))
            for (x0,y0),(_,_,w,h),g in zip(at,SHARP,near):
                u,t=x0*px,y0*px; u0,t0=int(np.ceil(u)),int(np.ceil(t)); W2,H2=int(u+w*ZOOM*px)-u0,int(t+h*ZOOM*px)-t0; s=k2/ZOOM/px      # whole pixels, so that nothing shifts
                a.paste(Image.fromarray(g[x]).resize((W2,H2),Image.BOX,box=((u0-u)*s,(t0-t)*s,min(g[x].shape[1],(u0-u+W2)*s),min(g[x].shape[0],(t0-t+H2)*s))),(u0,t0))
            im.append(np.asarray(a))
        im=np.concatenate(im,1); f=f'{WORK}/paths-{name}.webp'; Image.fromarray(im).save(f,quality=q,method=4); b=np.asarray(Image.open(f).convert('L')); import os; print(name,im.shape,os.path.getsize(f)//1024,'KB err',np.abs(b.astype(int)-im)[(im>60)&(im<200)].mean()/20)
