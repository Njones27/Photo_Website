from PIL import Image,ImageDraw; import numpy as np,math,os,sys
from scipy.ndimage import map_coordinates
from usgs import lat0,lon0,MX,MY
A=np.array(Image.open('dem/block.tif'));wm=abs(A-220.39)<.12
C=A+np.where(wm,0,14); FA=np.load('dem/far.npy'); FW=abs(FA-220.39)<.3; FC=FA+np.where(FW,0,14)
R=os.path.join(os.path.dirname(os.path.abspath(__file__)),'../../site/p/')
c='cr24-dji-fly-20241026-'
P={'cover':(6.68958,31.83186,155.4,-8.1,54.7,c+'180700-0090-1729996156127-photo-enhanced-nr-2'),
'shore':(7.26204,31.75674,18.9,-14.1,59.2,'caverun-shore'),
'point':(7.27788,31.63368,90.4,-.9,59.2,c+'181304-0097-1729996115892-photo-2'),
'ridge':(7.29576,31.54014,49.8,-8.7,56.3,c+'181334-0098-1729996111222-photo'),
'bluff':(7.36344,31.52004,125,-7.7,92.2,c+'181432-0103-1729996089145-photo'),
'dam':(7.02282,31.37136,-49.2,-4.7,84.7,c+'181536-0105-1729996080266-photo'),
'tower':(6.71808,31.71198,-63.3,-11.3,118.3,c+'175814-0077-1729996231920-photo')}
def xy(la,lo): return (-(83+lo/60)-lon0)*MX,(38+la/60-lat0)*MY
def H(x,y):
    b=map_coordinates(C,[1000-y/5,1000+x/5],order=1,mode='nearest'); f=map_coordinates(FC,[375-y/40,375+x/40],order=1,mode='nearest')
    return np.where((abs(x)<4990)&(abs(y)<4990),b,f)
def edges(p,z0,dy=0,dp=0,hf=71.6,W=900):
    la,lo,yaw,pit,rel,_=P[p];X,Y=xy(la,lo);Z=z0+rel;Hh=W*9//16;f=W/2/math.tan(math.radians(hf/2))
    yaw=math.radians(yaw+dy);pit=math.radians(pit+dp)
    u=(np.arange(W)-W/2+.5)/f; r=np.geomspace(60,14000,1100)[:,None]
    # ray plane: for each column at horizontal distance r along the azimuth of that column (at pitch ~ 0 approximation corrected below)
    fx,fy=math.sin(yaw),math.cos(yaw);rx,ry=fy,-fx
    dx=fx+u*rx;dy_=fy+u*ry  # per unit forward horizontal distance (small-pitch model)
    h=H(X+dx*r,Y+dy_*r)-Z-(r*np.hypot(1,u))**2/(2*6371000*1.15)
    # project (forward=r, right=u*r, up=h) with pitch
    cp,sp=math.cos(pit),math.sin(pit); zc=r*cp+h*sp; yc=-r*sp+h*cp; xc=u*r
    sx=W/2+f*xc/zc; sy=Hh/2-f*yc/zc
    return sx,sy,r,W,Hh
def draw(p,z0,out,**k):
    sx,sy,r,W,Hh=edges(p,z0,**k)
    im=Image.open(R+P[p][5]+'.jpg').convert('RGB').resize((W,Hh));d=ImageDraw.Draw(im)
    m=np.minimum.accumulate(sy,0); vis=sy<=m+1e-6
    for cidx in range(W):
        v=np.where(vis[:,cidx])[0]
        j=np.where(np.diff(v)>6)[0]
        for a in list(v[j])+[v[-1]]:
            d.point((sx[a,cidx],sy[a,cidx]),fill=(255,0,60) if r[a,0]>1500 else (255,255,0)); d.point((sx[a,cidx],sy[a,cidx]+1),fill=(255,0,60) if r[a,0]>1500 else (255,255,0))
    d.text((5,5),f'{p} z0={z0} {k}',fill='white');return im
if __name__=='__main__':
    L=[draw(p,z,'')for p,z in(('cover',228),('cover',238),('point',228),('bluff',228),('dam',228),('tower',228))]
    S=Image.new('RGB',(1800,1518))
    for i,im in enumerate(L): S.paste(im,((i%2)*900,i//2*506))
    S.save('reg.png')
