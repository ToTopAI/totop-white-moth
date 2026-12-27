"""Composite only the second camera. First shot and sound will be remuxed from the approved prints."""
from flight import *
def render():
    r=Match('glide')
    release='--release' in sys.argv
    stem='release' if release else 'flight'
    tmp=W/(stem+'-partial.nut')
    tb=Fraction(1,24);tic=time.perf_counter();checks=[]
    with av.open(str(tmp),'w',format='nut') as dst:
        st=dst.add_stream('ffv1',rate=24,options={'level':'3','slicecrc':'0'})
        st.width=1080;st.height=1920;st.pix_fmt='bgr0';st.thread_count=4;st.time_base=tb
        idx=0
        for n,pix in night.source('C',range(303,327 if release else 483),1080):
            assert n==303+idx
            rgb=r.frame(n,pix,wait='--follow' in sys.argv)
            assert rgb.shape==(1920,1080,3) and rgb.dtype==np.uint8
            if n in (303,311,320,327,335,343,352,366,391,417,425,429,432,433,434,435,436,439,450,482):
                Image.fromarray(rgb).resize((450,800),Image.Resampling.LANCZOS).save(Q/f'proof-{n}.jpg',quality=96)
            frame=av.VideoFrame.from_ndarray(np.ascontiguousarray(rgb),format='rgb24');frame.pts=idx;frame.time_base=tb
            for packet in st.encode(frame):dst.mux(packet)
            if idx%10==0 or idx in (1,23,135,136,179):
                print(idx,n,'time',round(time.perf_counter()-tic,2),'edge',r.qc.get(n),flush=True)
            idx+=1
        assert idx==(24 if release else 180)
        for packet in st.encode(None):dst.mux(packet)
    tmp.replace(W/(stem+'.nut'))
    (Q/('color-release.json' if release else 'color-seam.json')).write_text(json.dumps(r.qc,indent=2),encoding='utf-8')
    print('Flight negative complete',round(time.perf_counter()-tic,2),flush=True)
if __name__=='__main__':render()

