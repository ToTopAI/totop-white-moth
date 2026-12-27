"""Project the four real hook tips through the animated camera and editorial punch-in."""
from pathlib import Path
import numpy as np, json, cv2
from PIL import Image
from stance import pr
F=Path(__file__).resolve().parents[1];Q=F/'review';M=F.parent
def scan():
    a=np.array(Image.open(M/'edit/speech-alpha.png'))
    z=np.load(Q/'final-check.npz');v=np.load(M/'work/volume_A.npz')
    mask=(a>42).astype('uint8')
    dist=cv2.distanceTransform(1-mask,cv2.DIST_L2,cv2.DIST_MASK_PRECISE)
    marks=[]
    for k,t in enumerate(list(range(498,534))+list(range(432,468))):
        i=(t-432)*2
        x=pr(z['corrected'][i],v['P'][t-386])[:,:2]
        if k<36:
            cx=619.-10*k/35.;cy=793.+13*k/35.
            x=(x-[cx,cy])*(1.335-.054*k/35.)+[540,960]
        u=np.rint(x).astype('i')
        gap=float(dist[u[:,1],u[:,0]].min())
        marks.append((k,round(gap,2),x.round(1).tolist()))
    obj=dict(minimum_distance_pixels=min(r[1] for r in marks),nearest_frame=min(marks,key=lambda r:r[1])[0],samples=marks)
    print('Closest visible title to right tip',obj['minimum_distance_pixels'],'pixels','at',obj['nearest_frame'])
    (Q/'right-title-gap.json').write_text(json.dumps(obj,indent=1),encoding='utf8')
    assert obj['minimum_distance_pixels']>0.
if __name__=='__main__':scan()
