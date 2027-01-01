"""Cleans the ground kinds with mapped parks and lawns. Writes WORK/kind.png."""
import os; from paths import *; from scipy.ndimage import median_filter
im=Image.open(S+'kind.png'); K=np.asarray(im).copy(); n=K.shape[0]; print(K.shape,[(v,int((K==v).sum())) for v in np.unique(K)])
L=load('land_use'); I=load('infrastructure'); q=P['near']; big=8192
G=[a['g'] for a in L if a.get('class') in('park','national_park','grass','garden','pitch','nature_reserve','recreation_ground') and a['g'].area>1]; air=[a['g'] for a in I if a.get('class')=='airport']; con=[a['g'] for a in L if a.get('class')=='construction']
small=lambda s:np.asarray(Image.fromarray((raster(s,q['x'],q['y'],(big,big),big/q['size_m'])*255).astype('u1')).resize((n,n),Image.BOX))>127
g=small(G)&~small(con); a=small(air); F=median_filter(K,7)
soft=F.copy(); soft[g&(F!=2)]=1; soft[a&(F!=1)&(F!=2)]=1
sand=small([a['g'] for a in load('land') if a.get('class') in('beach','sand') and a['g'].area>1]+[a['g'] for a in L if a.get('class')=='beach' and a['g'].area>1]); soft[sand&(K!=7)&(F!=6)]=3      # a park often holds its beach
soft[(K==0)]=np.where(sand[K==0],3,np.where(g[K==0],1,soft[K==0]))
Image.fromarray(soft).save(WORK+'/kind.png',optimize=True); print(os.path.getsize(WORK+'/kind.png'),[(v,int((soft==v).sum())) for v in np.unique(soft)])
