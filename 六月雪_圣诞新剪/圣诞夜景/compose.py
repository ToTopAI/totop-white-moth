"""Full-resolution camera-matched additive lighting and Cycles pass.
Keeps first, last and every intermediate source exposure at 24 fps.
"""
from night import W,Night,source
from fractions import Fraction
from pathlib import Path
import av,sys,time,hashlib,json
import numpy as np
def generate():
    W.mkdir(exist_ok=True)
    name=W/'christmas.nut'
    temp=W/'christmas.partial.nut'
    tb=Fraction(1,24)
    with av.open(str(temp),mode='w',format='nut') as dst:
        st=dst.add_stream('ffv1',rate=24,options={'level':'3','slicecrc':'0'})
        st.width=1080;st.height=1920;st.pix_fmt='bgr0';st.thread_count=6
        st.time_base=tb
        tic=time.perf_counter()
        idx=0
        for film,start,end in [('A',468,576),('C',303,483)]:
            v=Night(film)
            for n,img in source(film,range(start,end),1080):
                assert n-start+(108 if film=='C' else 0)==idx
                img=v.frame(n,img)
                fr=av.VideoFrame.from_ndarray(np.ascontiguousarray(img),format='rgb24')
                fr.pts=idx;fr.time_base=tb
                for p in st.encode(fr):dst.mux(p)
                if idx%24==0 or idx in (107,108,287):
                    print(idx,film,n,round(time.perf_counter()-tic,2),'seconds',flush=True)
                idx+=1
            del v
        assert idx==288
        for p in st.encode(None):dst.mux(p)
    temp.replace(name)
    print('Done',name.name,name.stat().st_size,round(time.perf_counter()-tic,1),'seconds',flush=True)
if __name__=='__main__':generate()

