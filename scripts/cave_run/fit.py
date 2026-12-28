from reg import *
from scipy.optimize import least_squares
def skyline(p,W=900):
    im=np.array(Image.open(R+P[p][5]+'.jpg').convert('L').resize((W,W*9//16))).astype(float)
    out=[]
    for c in range(W):
        col=im[:,c]; y=0
        for y in range(30,len(col)-4):
            if col[y:y+4].mean()<.66*np.median(col[max(0,y-25):y-2]) or col[y:y+3].max()<95 and col[y-6:y-2].min()>130: break
        out.append(y)
    return np.array(out)
def sim(p,z,dy,dp,hf):
    sx,sy,r,W,Hh=edges(p,z,dy,dp,hf); return sy.min(0)
import sys
def run(p):
    s=skyline(p); ok=np.ones(900,bool); best=None
    for dy0 in range(-20,21,4):
        def res(v,full=False):
            e=(sim(p,v[0],v[1],v[2],v[3])-s); return np.r_[np.clip(e,-25,25)[::4], (v[0]-230)*.6,(v[3]-71.6)*4, v[2]*2]
        o=least_squares(res,[230,dy0,0,71.6],diff_step=[.01,.05,.05,.01],loss='soft_l1',f_scale=2,x_scale=[5,2,1,1],max_nfev=25)
        if best is None or o.cost<best.cost: best=o
    e=sim(p,*best.x)-s
    print(p,'z0 %.1f dyaw %.2f dpitch %.2f hfov %.1f'%tuple(best.x),'median err px %.2f'%np.median(abs(e)),flush=True)
    im=draw(p,best.x[0],'',dy=best.x[1],dp=best.x[2],hf=best.x[3]);d=ImageDraw.Draw(im)
    for x,y in enumerate(s): d.point((x,y),fill=(0,255,255))
    im.save(f'fit_{p}.png')
run(sys.argv[1])
