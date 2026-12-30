"""Where things are, in metres from the middle of the place (x east, y north): map features and the height of the ground."""
import os; WORK=os.environ.get("RICH_WORK","/tmp/rich")
import pyarrow.parquet as pq, shapely, numpy as np, math, sys, json
from shapely import transform
LAT,LNG=38.88,-77.036
r=math.radians(LAT); my=111132.92-559.82*math.cos(2*r)+1.175*math.cos(4*r); mx=111412.84*math.cos(r)-93.5*math.cos(3*r)
def load(t,half=4000):
    T=pq.read_table(f'{WORK}/ov_{t}.parquet').to_pylist(); out=[]
    for a in T:
        g=shapely.from_wkb(a['geometry']); g=transform(g,lambda c:np.column_stack([(c[:,0]-LNG)*mx,(c[:,1]-LAT)*my])); a['g']=g; out.append(a)
    return out
name=lambda a:((a.get('names') or {}).get('primary') or '')

import json,numpy as np
SITE=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','..','..','site'); P=json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'base','dc.json'))); S=SITE+P['files']  # the place as format 2 baked it
b=open(S+'place.bin','rb').read(); gw,gh=P['grid']; xs=np.frombuffer(b,'<f4',gw); ys=np.frombuffer(b,'<f4',gh,gw*4); o=(gw+gh)*4; n=gw*gh
lo=np.frombuffer(b,'u1',n,o).astype(int); hi=np.frombuffer(b,'u1',n,o+n).astype(int); z=lo|hi<<8; d=((z>>1)^-(z&1)).reshape(gh,gw); d[:,0]=np.cumsum(d[:,0]); H=np.cumsum(d,1)/8+100
# the plaza of the World War II Memorial: the laser survey saw the bottom of its drained pool, 6 m too low
X_,Y_=np.meshgrid(xs,ys); inner=(X_>-420)&(X_<-350)&(Y_>1008)&(Y_<1080); rim=(X_>-460)&(X_<-330)&(Y_>975)&(Y_<1112)&~inner; H[inner]=.25; H[rim]=np.maximum(H[rim],np.where(X_[rim]<-420,1.62,np.where(X_[rim]>-350,1.0,2.25))); H=np.round(H*8)/8
def heights():
    """The start of place.bin again, with the corrected ground."""
    v=np.round((H-100)*8).astype(int); d=np.diff(v,axis=1,prepend=0); d[:,0]=np.diff(v[:,0],prepend=0); d=d.ravel(); zz=np.where(d<0,-2*d-1,2*d); return b[:o]+(zz&255).astype('u1').tobytes()+(zz>>8).astype('u1').tobytes()
def dem(x,y):
    """Height of the ground as it is drawn: two triangles to a cell, parted from its south east to its north west corner."""
    x,y=np.broadcast_arrays(np.asarray(x,float),np.asarray(y,float)); i=np.clip(np.searchsorted(xs,x,'right')-1,0,gw-2); j=np.clip(np.searchsorted(ys,y,'right')-1,0,gh-2); u=(x-xs[i])/(xs[i+1]-xs[i]); v=(y-ys[j])/(ys[j+1]-ys[j]); h=lambda dj,di:H[j+dj,i+di]
    return np.where(u+v<=1,h(0,0)+(h(0,1)-h(0,0))*u+(h(1,0)-h(0,0))*v,h(1,1)+(h(1,0)-h(1,1))*(1-u)+(h(0,1)-h(1,1))*(1-v))
