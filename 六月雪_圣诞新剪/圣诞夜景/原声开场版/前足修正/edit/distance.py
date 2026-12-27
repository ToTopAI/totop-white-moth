import numpy as np
from scipy.spatial.distance import cdist
import stance as a,sys
T=a.T
def dense(p):return (p[:,:-1,None,:]+np.diff(p,axis=1)[:,:,None,:]*np.linspace(.0,1,16)[None,None,:,None]).reshape(len(p),-1,3)
def checks(v):
 x=np.load(a.W/f'take-{v}.npz')
 m=dense(x['R1'][54:198]);h=dense(T['R3'][54:198]);f=dense(x['E'][54:198])
 for k,l,key in [(m,h,'mid-rear'),(m,f,'mid-front'),(h,f,'rear-front')]:
  mm=np.stack([cdist(a,b) for a,b in zip(k,l)])
  idx=np.unravel_index(mm.argmin(),mm.shape)
  print(v,key,round(mm.min(),1),idx[0]+432,tuple(round(int(i)/16.,2) for i in idx[1:]))
 for jj in [521,507]:
  P=a.V['P'][jj-386];i=jj-378
  print('R1',(a.pr(x['R1'][i],P)).round().astype(int).tolist())
  print('R3',(a.pr(T['R3'][i],P)).round().astype(int).tolist())
if __name__=='__main__':
 for v in sys.argv[1:]:checks(v)
