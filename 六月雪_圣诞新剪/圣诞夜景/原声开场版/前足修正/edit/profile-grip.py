from pathlib import Path
import json
import numpy as np
from scipy.spatial.distance import cdist
from stance import pr
F=Path(__file__).resolve().parents[1];M=F.parent;R=M.parents[1];w=F/'work';q=F/'review'
def profile(tag,f):
    geo=np.load(R/'work/volume_C.npz' if f else M/'work/volume_A.npz')
    frames=np.arange(303,331) if f else np.arange(432,576)
    base=np.load(w/('rig-C.npz' if f else 'rig.npz'));new=np.load(w/('take-'+tag+'.npz'))
    cams=geo['P'][frames-(285 if f else 386)]
    ix=frames-(277 if f else 378)
    assert np.array_equal(frames,base['frames'][ix])
    def points(d,k):return np.array([pr(d[k][i],c)[:,:2] for i,c in zip(ix,cams)])
    def slope(d):
        es=points(d,'E')
        return np.rad2deg(np.arctan2(*(es[:,-1]-es[:,2]).T))
    def dense(u):
        x=u[ix]
        return (x[:,:-1,None,:]+np.diff(x,axis=1)[:,:,None,:]*np.linspace(0.,1.,32)[None,None,:,None]).reshape(len(x),-1,3)
    record={'original_median_inclination':round(float(np.median(slope(base))),3),'new_median_inclination':round(float(np.median(slope(new))),3),'max_interframe_change_degrees':round(float(abs(np.diff(slope(new))).max()),3),'minimum_centerline_separation_m':{}}
    bones={k:dense(new[k] if k in ['R1','E'] else base[k]) for k in ['R1','R3','E','W']}
    for u,v in [('R1','E'),('R1','R3'),('E','R3'),('E','W')]:
        mm=np.array([cdist(a,b).min() for a,b in zip(bones[u],bones[v])])
        record['minimum_centerline_separation_m'][u+' vs '+v]=[round(float(mm.min()),3),int(frames[mm.argmin()])]
    if f:
        dif=max(float(abs(points(base,k)[-1]-points(new,k)[-1]).max()) for k in ('E','R1'))
        record['rejoin_difference_px']=dif
        assert dif<.01
    else:
        assert abs(np.median(slope(new)))<10.
    return record
if __name__=='__main__':
    d={k:profile(k,k=='flight') for k in ['final','flight']}
    (q/'pose-impact.json').write_text(json.dumps(d,indent=2),encoding='utf8')
    print(d)

