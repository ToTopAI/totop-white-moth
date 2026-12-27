"""Editorial pre-roll: a punch-in on a full downstroke, then a 36-frame natural pre-lift."""
from pathlib import Path
import sys,time,av,cv2
from fractions import Fraction
import numpy as np
M=Path(__file__).resolve().parents[1]; L=M.parent; W=M/'work'; Q=M/'review'
sys.path.insert(0,str(L))
import night_intro as ny
import flurry
flurry.ROOT=M
def closer(img,t):
    # Zoom stays appreciably different from the wide angle at the cut.
    # Single reframing of real moving exposures, not pose interpolation.
    s=1.335-.054*t
    cx=619.-10*t;cy=793.+13*t
    a=np.array([[s,0.,540.-cx*s],[0.,s,960.-cy*s]],dtype='f')
    out=cv2.warpAffine(img,a,(1080,1920),flags=cv2.INTER_LANCZOS4,borderMode=cv2.BORDER_REFLECT101)
    return out
def render():
    tb=Fraction(1,24)
    name=W/'lead.nut';temp=W/'lead.partial.nut'
    with av.open(str(temp),mode='w',format='nut') as dst:
        st=dst.add_stream('ffv1',rate=24,options={'level':'3','slicecrc':'0'})
        st.width=1080; st.height=1920; st.pix_fmt='bgr0'; st.thread_count=6; st.time_base=tb
        a=ny.Night('A'); tic=time.perf_counter()
        idx=0
        for start,end in [(498,534),(432,468)]:
            for n,img in ny.source('A',range(start,end),1080):
                assert n-start+(0 if start>468 else 36)==idx
                pic=a.frame(n,img)
                if idx<36: pic=closer(pic,idx/35)
                fr=av.VideoFrame.from_ndarray(np.ascontiguousarray(pic),format='rgb24')
                fr.pts=idx;fr.time_base=tb
                for p in st.encode(fr): dst.mux(p)
                if idx%5==0 or idx in (35,36,71):
                    print(idx,n,round(time.perf_counter()-tic,2),'seconds',flush=True)
                    thumb=cv2.resize(pic,(360,640),interpolation=cv2.INTER_AREA)
                    cv2.imencode('.jpg',thumb[:,:,::-1],[1,95])[1].tofile(Q/f'lead{idx:02d}.jpg')
                idx+=1
        assert idx==72
        for p in st.encode(None): dst.mux(p)
    temp.replace(name)
    print('Done',name.name,name.stat().st_size,round(time.perf_counter()-tic,1),'seconds',flush=True)
if __name__=='__main__':render()
