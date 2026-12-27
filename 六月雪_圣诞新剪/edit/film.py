"""Build lossless 4:4:4 intermediates. Never retime a filmed frame or the moth."""
from plates import ROOT, source, Volume
from pathlib import Path
import av,sys,time,hashlib,json
from fractions import Fraction
from PIL import Image
import numpy as np
def generate(width):
    h=width*16//9
    assert width in (540,1080)
    name=ROOT/f'work/flight{width}.nut'
    tb=Fraction(1,24)
    with av.open(str(name),mode='w',format='nut') as dst:
        st=dst.add_stream('ffv1',rate=24,options={'level':'3','slicecrc':'0'})
        st.width=width;st.height=h;st.pix_fmt='bgr0';st.thread_count=6
        st.time_base=tb
        tic=time.perf_counter()
        idx=0
        for film,start,end in [('A',468,576),('C',303,483)]:
            v=Volume(film)
            for n,img in source(film,range(start,end),width):
                assert n-start+(108 if film=='C' else 0)==idx
                img=v.frame(n,img)
                fr=av.VideoFrame.from_ndarray(np.ascontiguousarray(img),format='rgb24')
                fr.pts=idx;fr.time_base=tb
                for p in st.encode(fr):dst.mux(p)
                if (idx%48==0 or idx in (107,108,287)):
                    print(idx,film,n,round(time.perf_counter()-tic,2),'seconds',flush=True)
                idx+=1
            del v
        assert idx==288
        for p in st.encode(None):dst.mux(p)
    print('Done',width,name.stat().st_size,round(time.perf_counter()-tic,1),'seconds',flush=True)
if __name__=='__main__':
    generate(int(sys.argv[1]))

