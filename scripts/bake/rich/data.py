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
SITE=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','..','..','site'); P=json.load(open(SITE+'/loc/dc/present/place.json')); S=SITE+P['files']  # the place as format 2 baked it
b=open(S+'place.bin','rb').read(); gw,gh=P['grid']; xs=np.frombuffer(b,'<f4',gw); ys=np.frombuffer(b,'<f4',gh,gw*4); o=(gw+gh)*4; n=gw*gh
lo=np.frombuffer(b,'u1',n,o).astype(int); hi=np.frombuffer(b,'u1',n,o+n).astype(int); z=lo|hi<<8; d=((z>>1)^-(z&1)).reshape(gh,gw); d[:,0]=np.cumsum(d[:,0]); H=np.cumsum(d,1)/8+100
from scipy.interpolate import RegularGridInterpolator as R; f=R((ys,xs),H,bounds_error=False,fill_value=None)
dem=lambda x,y:f(np.stack([np.asarray(y,float),np.asarray(x,float)],-1))
