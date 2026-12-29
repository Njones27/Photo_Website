"""Bake the Cave Run pilot place: fall-toned, sun-lit ground + heights + trees. Inputs: USGS 3DEP + USGS imagery (public domain)."""
import numpy as np, math, json, sys, os
from PIL import Image
from scipy.ndimage import gaussian_filter as G, map_coordinates as MC, distance_transform_edt as EDT, zoom, binary_opening, label
from datetime import datetime, timezone, timedelta
from usgs import lat0,lon0,MX,MY
OUT=sys.argv[1]; os.makedirs(OUT,exist_ok=True); rng=np.random.default_rng(7)
LAKE=220.39
def sun(t,lat,lon):
    d=(t-datetime(2000,1,1,12,tzinfo=timezone.utc)).total_seconds()/86400
    g=math.radians((357.529+.98560028*d)%360);q=280.459+.98564736*d
    L=math.radians((q+1.915*math.sin(g)+.02*math.sin(2*g))%360);e=math.radians(23.439)
    ra=math.atan2(math.cos(e)*math.sin(L),math.cos(L));dec=math.asin(math.sin(e)*math.sin(L))
    ha=math.radians((280.46061837+360.98564736629*d+lon)%360)-ra;la=math.radians(lat)
    el=math.asin(math.sin(la)*math.sin(dec)+math.cos(la)*math.cos(dec)*math.cos(ha))
    az=math.atan2(-math.sin(ha),math.tan(dec)*math.cos(la)-math.sin(la)*math.cos(ha))
    return math.degrees(az)%360,math.degrees(el)
AZ,EL=sun(datetime(2024,10,26,18,7,tzinfo=timezone(timedelta(hours=-4))),38.1115,-83.5305); print('sun az %.1f el %.1f'%(AZ,EL))
S=np.array([math.sin(math.radians(AZ))*math.cos(math.radians(EL)),math.cos(math.radians(AZ))*math.cos(math.radians(EL)),math.sin(math.radians(EL))])
def noise(n,cell,seed):  # smooth value noise 0..1
    r=np.random.default_rng(seed); k=int(n/cell)+3
    a=MC(r.random((k,k)),np.mgrid[0:n,0:n]/cell,order=2,mode='wrap').astype('f4'); return np.clip(a,0,1)
def srgb2lin(c): return (c/255.)**2.2
PAL=srgb2lin(np.array([[158,112,46],[146,86,42],[118,60,38],[122,110,50],[80,88,44],[46,58,36],[118,92,72]],float))  # gold rust red olive green pine bare
PW=np.array([.24,.2,.09,.17,.14,.1,.06])
def fall(rgb,px,seed):
    """green canopy -> October. px = metres per pixel. Returns linear albedo and forest mask."""
    f=rgb.astype('f4');r,g,b=f[...,0],f[...,1],f[...,2];lum=(.3*r+.59*g+.11*b)
    green=np.clip((g-np.maximum(r,b)*.98)/10,0,1); dark=np.clip((150-lum)/40,0,1); forest=G(green*dark,1.2)
    n=lum.shape[0]
    pick=.30*noise(n,max(11/px,1.01),seed)+.32*noise(n,70/px,seed+1)+.38*noise(n,420/px,seed+2)
    rank=np.argsort(np.argsort(pick[::4,::4].ravel()[:200000])); q=np.quantile(pick[::4,::4],np.cumsum(PW)[:-1])
    order=[5,4,3,0,1,2,6]; q=np.quantile(pick[::4,::4],np.cumsum(PW[order])[:-1]); idx=np.searchsorted(q,pick)
    tree=PAL[np.array(order)][idx]; tree=np.dstack([G(tree[...,i],max(.8,4/px)) for i in range(3)])
    det=np.clip(lum/np.maximum(G(lum,30/px),20),.45,1.7)
    tree=tree*(det**1.25)[...,None]
    field=srgb2lin(np.dstack([r*1.04+6,g*.95,b*.80]))*.8
    return field*(1-forest[...,None])+tree*forest[...,None],forest
def light(h,px,canopy,ao_m=120):
    """sun with cast shadows + sky fill, on height h (row 0 = north)."""
    H=h+canopy; gy,gx=np.gradient(H,px); N=np.dstack([-gx,gy,np.ones_like(H)]);N/=np.linalg.norm(N,axis=2,keepdims=True)
    lam=np.clip((N@S+.10)/1.10,0,1)
    n=h.shape[0]; yy,xx=np.mgrid[0:n,0:n].astype('f4'); sh=np.ones_like(H); step=max(1.,12/px); t=math.tan(math.radians(EL)); Hs=G(H,1)
    dx,dy=math.sin(math.radians(AZ)),-math.cos(math.radians(AZ)); hmax=H.max(); d=step*1.5
    while d*px*t<hmax-LAKE:
        q=MC(Hs,[yy+dy*d,xx+dx*d],order=1,mode='nearest'); sh=np.minimum(sh,np.clip(.5+(Hs+d*px*t-q)/(4+d*px*.012),0,1)); d*=1.045 if d>20 else 1; d+=step
    ao=np.clip(1-(G(H,ao_m/px)-H)/70,.45,1.15); sky=.5+.5*N[...,2]
    return lam*sh,ao*sky,sh
WARM=np.array([1.0,.74,.47])*4.3; COOL=np.array([.50,.66,1.0])*.72
def tone(c): c=c*1.0; c=c/(1+c*.28); return (np.clip(c,0,1)**(1/2.2)*255).astype('u1')
def compose(alb,sunl,amb): return alb*(sunl[...,None]*WARM+amb[...,None]*COOL)
A=np.array(Image.open('dem/block.tif')); Aw=abs(A-LAKE)<.12
lab,k=label(Aw); big=np.bincount(lab.ravel())[1:].argsort()[::-1][:4]+1; Aw=np.isin(lab,[i for i in big if (lab==i).sum()>4000])
sd=EDT(Aw)-EDT(~Aw)  # +inside water, in 5 m cells
def grid(x0,y1,size,n):  # north-up pixel centres -> metres
    c=(np.arange(n)+.5)*size/n; return x0+c[None,:].repeat(n,0),y1-c[:,None].repeat(n,1)
def smp(a,X,Y,o=1): return MC(a,[999.5-Y/5,999.5+X/5],order=o,mode='nearest')
SRC=Image.open('img/block.png')
def patch(x0,y1,size,n,seed,name,q):
    X,Y=grid(x0,y1,size,n);px=size/n
    box=[(x0+5000)*.4096,(5000-y1)*.4096,(x0+size+5000)*.4096,(5000-y1+size)*.4096]
    rgb=np.array(SRC.resize((n,n),Image.LANCZOS,box=box)); h=smp(A,X,Y); w=np.clip(smp(sd,X,Y)*5/px+.5,0,1)
    alb,f=fall(rgb,px,seed); f=f*(1-w)
    can=f*(13+ (5*noise(n,max(8/px,1.01),seed+9) if px<6 else 0)); can=G(can,.6)
    s,a,sh=light(h,px,can); c=compose(alb,s,a)
    # shoreline: a pale rock and silt rim, as in the photos
    rim=np.exp(-(np.clip(-smp(sd,X,Y)*5,0,99)/7)**2)*(1-w); c=c*(1-.65*rim[...,None])+(.65*rim[...,None])*compose(np.broadcast_to(srgb2lin(np.array([168,146,112.])),c.shape),s,a)
    c=c*(1-w[...,None])+w[...,None]*np.array([.012,.035,.075])
    Image.fromarray(tone(c)).save(f'{OUT}/{name}.webp',quality=q,method=6); print(name,os.path.getsize(f'{OUT}/{name}.webp')//1024,'KB'); return f,sh,c
f0,sh0,_=patch(-5000,5000,10000,2048,11,'ground',72)
NX0,NY1,NS=-2700,3900,3200
f1,sh1,c1=patch(NX0,NY1,NS,2048,31,'near',74)
# water mask as a distance field: crisp shoreline at any zoom
n=1024;X,Y=grid(-5000,5000,10000,n); Image.fromarray(np.clip(128+smp(sd,X,Y)*5*2.2,0,255).astype('u1')).save(f'{OUT}/water.png',optimize=True)
# far ring
F=np.load('dem/far.npy'); n=1024; X,Y=grid(-15000,15000,30000,n); h=MC(F,[374.5-Y/40,374.5+X/40],order=1,mode='nearest'); rgb=np.array(Image.open('img/far.png').resize((n,n),Image.LANCZOS))
alb,f=fall(rgb,30000/n,51); s,a,_=light(h,30000/n,f*13,300); w=G((abs(h-LAKE)<.3).astype('f4'),.6)[...,None]; c=compose(alb,s,a)*(1-w)+w*np.array([.02,.06,.12]); Image.fromarray(tone(c)).save(f'{OUT}/far.webp',quality=66,method=6)
# non-uniform grid: fine lines around the drone spots, coarse elsewhere
def lines(a,b,fine=9.,coarse=27.):
    L=[a]
    while L[-1]<b: x=L[-1]; L.append(min(b,x+fine+(coarse-fine)*min(1,abs(x-a)/900)))
    R=[a]
    while R[0]>-5000: x=R[0]; R.insert(0,max(-5000,x-(fine+(coarse-fine)*min(1,abs(a-x)/900))))
    return R,L
def axis(lo,hi):
    m=list(np.arange(lo,hi,9.)); l=[m[0]]
    while l[0]>-5000: l.insert(0,max(-5000,l[0]-min(28,9+(m[0]-l[0])*.02)))
    r=[m[-1]]
    while r[-1]<5000: r.append(min(5000,r[-1]+min(28,9+(r[-1]-m[-1])*.02)))
    a=l[:-1]+m+r[1:]
    if (len(a)-1)%2: a.insert(-1,(a[-1]+a[-2])/2)   # even count of cells, so phones can take every other line
    return np.array(a,'f4')
gx=axis(-2100,-100);gy=axis(1000,3500); XX,YY=np.meshgrid(gx,gy)  # gy south -> north
hh=smp(A,XX,YY); canopy=smp(zoom(f0,2000/2048,order=1),XX,YY)*10; hh=hh+canopy*(smp(sd,XX,YY)<-1); hh=np.where(smp(sd,XX,YY)>.6,LAKE-6,hh)
def pack(h):  # 0.125 m steps, delta along rows, low bytes then high bytes: gzips well
    q=np.round((h-100)*8).astype('i4'); d=np.diff(q,axis=1,prepend=0); d[1:,0]=np.diff(q[:,0]); z=((d<<1)^(d>>31)).astype('u2').ravel(); return np.r_[(z&255).astype('u1'),(z>>8).astype('u1')].tobytes()
fx=np.linspace(-15000,15000,241); FX,FY=np.meshgrid(fx,fx); fh=MC(F,[374.5-FY/40,374.5+FX/40],order=1,mode='nearest')+9
# trees: fill each photo's view, nearest first
SP=json.load(open('spots.json')); T=[]; seen=set()
shN=lambda x,y,a:MC(a,[(NY1-y)/NS*2048-.5,(x-NX0)/NS*2048-.5],order=1,mode='nearest')
for s_ in SP:
    X0,Y0=s_['x'],s_['y'];n=150000; ang=math.radians(s_['yaw'])+rng.uniform(-1,1,n)*math.radians(180); r=np.sqrt(rng.random(n))*900+8; fw=np.abs((ang-math.radians(s_['yaw'])+math.pi)%(2*math.pi)-math.pi)<math.radians(62)
    x=X0+np.sin(ang)*r;y=Y0+np.cos(ang)*r; ok=(shN(x,y,f1)>.45)&(fw|(r<330))
    x,y,r=x[ok],y[ok],r[ok]; o=np.argsort(r)
    for i in o:
        cell=6.2 if r[i]<260 else 8.2 if r[i]<520 else 11
        key=(round(x[i]/cell),round(y[i]/cell),cell)
        if key in seen: continue
        seen.add(key); T.append((r[i],x[i],y[i],cell))
T.sort(); T=np.array(T[:34000]); x,y=T[:,1],T[:,2]
pick=rng.choice(7,len(T),p=[.24,.22,.08,.16,.14,.1,.06]); size=np.clip(T[:,3]*rng.normal(1.12,.2,len(T)),4,15); lit=np.clip(MC(sh1,[(NY1-y)/NS*2048-.5,(x-NX0)/NS*2048-.5],order=1),0,1)
gz=smp(A,x,y)
rec=np.zeros(len(T),dtype=[('x','<i2'),('y','<i2'),('z','<u2'),('s','u1'),('c','u1')]); rec['x']=np.round((x+1100)*8);rec['y']=np.round((y-2300)*8);rec['z']=np.round((gz-100)*32);rec['s']=np.round(size*16);rec['c']=pick*32+np.round(lit*31)
B=[gx.astype('<f4').tobytes(),gy.astype('<f4').tobytes(),pack(hh),fx.astype('<f4').tobytes(),pack(fh),rec.tobytes()]
open(f'{OUT}/place.bin','wb').write(b''.join(B))
json.dump(dict(lake=LAKE,sun=[round(float(v),4) for v in S],grid=[len(gx),len(gy)],far=len(fx),trees=len(T),near=[NX0,NY1,NS],palette=[[round(float(v),4) for v in p] for p in PAL],spots=SP),open(f'{OUT}/place.json','w'),indent=1)
print('grid',len(gx),len(gy),'trees',len(T)); import gzip; print({f:os.path.getsize(f'{OUT}/{f}')//1024 for f in os.listdir(OUT)},'bin gz',len(gzip.compress(b''.join(B)))//1024)
