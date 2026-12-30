"""Puts the rich place together from the present one and what the other scripts made, and prints what a phone and a computer download."""
import json,os,hashlib,shutil,struct,io,gzip,shapely,numpy as np; from PIL import Image; from data import P,S,SITE,WORK,heights; from squeeze import squeeze
old=P; src=S; R=SITE; W=WORK; KIND=open(W+'/kind.png','rb').read(); GONE=json.load(open(W+'/gone.json')); GONE,AREAS=GONE['near'],[shapely.Polygon(a).buffer(0) for a in GONE['areas']]
out={n:open(src+n,'rb').read() for n in os.listdir(src)}
RICH=json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'washington.json'))); lite=RICH['lite']; RICH['models']=json.load(open(W+'/models.json')); FLIGHTS=json.load(open(W+'/flights.json'))
def webp(im,q): b=io.BytesIO(); im.save(b,'webp',quality=q,method=6); return b.getvalue()
out['paths.webp']=open(W+'/paths-phone.webp','rb').read(); out['paths-hd.webp']=open(W+'/paths-hd.webp','rb').read()
out['kind.png']=KIND
for n in('sky.webp','sky-hd.webp'): out[n]=open(W+'/'+n,'rb').read() # from site/shared/scene/dev/skies.py
if RICH.get('ground_q'): out['ground.webp']=webp(Image.open(src+'ground-hd.webp').convert('RGB').resize((2048,2048),Image.LANCZOS),RICH['ground_q'])
out['ground-hd.webp']=webp(Image.open(src+'ground-hd.webp').convert('RGB'),23)
out['far.webp']=webp(Image.open(src+'far.webp').convert('RGB'),50) # ten kilometres off, in the haze
for name,size,q in(('near-hd.webp',2048,44),('near.webp',1024,54)): out[name]=webp(Image.open(src+'near-hd.webp').convert('RGB').resize((size,size),Image.LANCZOS),q) # under clean lawns and streets it only gives the color
tn=old['trees']['count']; b=heights(); b=b+out['place.bin'][len(b):]; body=len(b)-tn*10
# trees planted by hand come first, so that a phone has them too
PLANTS=json.load(open(W+'/plants.json')); ox,oy=old['trees']['origin']; T=[b[body+k*10:body+k*10+10] for k in range(tn)]; GARDEN=shapely.union_all([shapely.Polygon(q) for q in PLANTS['clear']]); clear=lambda r:(lambda x,y:not GARDEN.contains(shapely.Point(x,y)) and all(np.hypot(x-g[0],y-g[1])>5 for g in PLANTS['grove']))(*(np.frombuffer(r[:4],'<i2')/4+[ox,oy]))
# (the count stays as it was: where more were cleared than planted, the last few are listed twice)
T=[struct.pack('<hhHBBBB',round((x-ox)*4),round((y-oy)*4),round((z-old['trees']['z0'])*32),round(h*4),round(w*8),(k*7)&31,(2 if k%3 else 4)<<5|24) for k,(x,y,h,w,z) in enumerate(PLANTS['grove'])]+[r for r in T if clear(r)]; T=T[:tn]; T+=T[len(T)-tn:] if len(T)<tn else []; b=out['place.bin']=b[:body]+b''.join(T); tn=len(T)
out['place-lite.bin']=b[:body+lite['trees']*10]
# buildings: drop those replaced, keep order (most visible first)
B=out['buildings.bin']; recs=[]; o=0
for i in range(old['buildings']['count']): n=B[o]; l=16+n*4; recs.append(B[o:o+l]); o+=l
def keep(r):
    p=np.frombuffer(r[16:],'<i2').reshape(-1,2)/4; c=p.mean(0)
    if any(np.hypot(c[0]-x,c[1]-y)<far for x,y,far in GONE): return False
    if len(p)<3 or not -1100<c[0]<-200 or c[1]>-2400: return True
    q=shapely.Polygon(p).buffer(0); return not any(q.intersection(a).area>.5*q.area for a in AREAS)
def airport(r):  # terminals of glass, sheds and garages of concrete
    c=(np.frombuffer(r[16:],'<i2').reshape(-1,2)/4).mean(0); return bytes([*r[:3],4 if abs(c[1]+2729)<3 else 3,*r[4:]]) if -1000<c[0]<-300 and -4000<c[1]<-2450 else r
recs=[airport(r) for r in recs if keep(r)]
out['buildings.bin']=b''.join(recs); 
SPOTS=old['spots']
def worth(r):
    n=r[0]; p=np.frombuffer(r[16:],'<i2').reshape(-1,2)/4; c=p.mean(0); h=struct.unpack('<H',r[10:12])[0]/10; return h/(120+min(np.hypot(c[0]-s['x'],c[1]-s['y']) for s in SPOTS))
L=sorted(range(len(recs)),key=lambda i:-worth(recs[i]))[:lite['buildings']]; L.sort(); out['buildings-lite.bin']=b''.join(recs[i] for i in L); lite['buildings']=len(L)
h=hashlib.sha256()
for n in sorted(out): h.update(out[n])
f=f"/w/dc/{h.hexdigest()[:8]}/"
os.makedirs(R+f,exist_ok=True)
for n,v in out.items(): open(R+f+n,'wb').write(v)
# every new model in one folder, named after what is in it
OLD={m['file'] for m in old['models']}; fresh={m[k] for m in RICH['models']+FLIGHTS for k in('file','lite') if k in m and m[k] not in OLD}; mh=hashlib.sha256(b'squeezed 1')
for x in sorted(fresh,key=lambda x:x.split('/')[-1]): mh.update(open(R+x,'rb').read())
mh.update(open(W+'/f35-skin.webp','rb').read())
box=f"/w/dc-models/{mh.hexdigest()[:8]}/"; os.makedirs(R+box,exist_ok=True)
for m in RICH['models']:
    for k in('file','lite'):
        if m.get(k) in fresh: to=box+m[k].split('/')[-1]; open(R+to,'wb').write(squeeze(open(R+m[k],'rb').read())); m[k]=to
shutil.copyfile(W+'/f35-skin.webp',R+box+'f35-skin.webp')
for m in FLIGHTS:
    if 'skin' in m: m['skin']=box+m['skin']
    for k in('file','lite'):
        if m[k] in fresh: to=box+m[k].split('/')[-1]; os.path.exists(R+to) or open(R+to,'wb').write(squeeze(open(R+m[k],'rb').read())); m[k]=to
new=json.loads(json.dumps(old)); stand=json.load(open(W+'/stand.json'))
for s in new['spots']: s.update(stand.get(s['id'],{}))
new['files']=f; mute=lambda c:[round(sum(c)/3+(v-sum(c)/3)*min(1,.16/(max(c)-min(c)+1e-6)),3) if max(c)-min(c)>.16 and not c[0]>c[1]>c[2]*.9 else v for v in c]      # paint that no real roof has, such as the pink one on the Mall
new['buildings']={**old['buildings'],'palette':[mute(c) for c in old['buildings']['palette']],'count':len(recs),'bytes':len(out['buildings.bin'])}
new['models']=RICH.get('models') or old['models']; new['credit']=old['credit']+RICH.get('credit',[])
new['pools']=old['pools']+PLANTS['pools']; new['rich']={'lite':lite,'mural':PLANTS['mural'],'sky':RICH['sky'],'beds':PLANTS['beds'],'dome':True,'flights':FLIGHTS,'sharp':json.load(open(W+'/sharp.json')),**{k:RICH[k] for k in('ways','runways','airfield')}}; new['light']={**old['light'],**RICH['light']}; new['trees']['count']=tn
json.dump(new,open(R+'/loc/dc/place.json','w'),separators=(',',':'))
gz=lambda n:len(gzip.compress(out[n],9)) if n.endswith('.bin') else len(out[n])
m=lambda k:sum(len(gzip.compress(open(R+x,'rb').read(),9)) for x in {(q.get('lite') or q['file']) if k else q['file'] for q in new['models']+FLIGHTS if not(k and q.get('hd'))})
ph=[n for n in out if n in('place-lite.bin','buildings-lite.bin','ground.webp','near.webp','kind.png','far.webp','water.png','paths.webp','sky.webp')]; hd=[n for n in out if n in('place.bin','buildings.bin','ground-hd.webp','near-hd.webp','kind.png','far.webp','water.png','paths-hd.webp','sky-hd.webp')]
print('phone %.2f MB'%((sum(map(gz,ph))+m(1))/1e6),'computer %.2f MB'%((sum(map(gz,hd))+m(0))/1e6), {n:gz(n)//1000 for n in ph})
