"""One compositing pass, the original digital negative, new articulated foot renders, then atmospheric flurries and lighting."""
from pathlib import Path
import sys,time,json,av,numpy as np,cv2
from fractions import Fraction
from PIL import Image,ImageDraw
D=Path(__file__).resolve().parent;F=D.parent;W=F/'work';Q=F/'review';M=F.parent;L=M.parent;R=L.parent
sys.path.insert(0,str(M/'edit'));sys.path.insert(0,str(L))
import night,night_intro as intro
import flurry
from lead import closer
flurry.ROOT=R
cv2.setNumThreads(4)
def ease(x,a,b):
    x=np.clip((x-a)/(b-a),0.,1.)
    return x*x*(3-2*x)
def soften(module):
    fn=module.warmth
    def light(pixels,depth,perch):
        if not perch:return fn(pixels,depth,perch)
        initial=pixels[:117].copy()
        fn(pixels,depth,perch)
        u=ease(np.arange(117,dtype='f'),0,116)[:,None,None]
        pixels[:117]=np.rint(initial*(1-u)+pixels[:117]*u).astype('uint8')
    module.warmth=light
soften(intro);soften(night)
class Retake:
    def __init__(self,part):
        self.lead=part=='lead'
        self.film='A' if part!='river' else 'C'
        self.name='final' if self.film=='A' else 'flight'
        flurry.ROOT=M if self.lead else R
        self.scene=(intro if self.lead else night).Night(self.film)
        self.dep=self.scene.g.depth
        self.metrics={}
    def blend(self,f,pix):
        patch=W/'fixed'/f'{self.name}{f:04d}.npz'
        self.scene.g.depth=self.dep
        if self.film=='C' and f>329:return pix
        with np.load(patch) as data:
            x0,y0,x2,y2=data['box']
            assert data['frame']==f
            rgb=data['rgb'];z=data['z']
        src=pix[y0:y2,x0:x2]
        assert src.shape==rgb.shape
        y,x=np.ogrid[y0:y2,x0:x2]
        if self.film=='A':
            # Fully replace the previous two articulated limbs. A broad overlap in
            # the regions of unchanged atmosphere avoids a hairline at the crop.
            a=ease(x,511,571)*ease(y,571,652)*ease(y,1254,1189)
        else:
            a=ease(x,470,524)*ease(x,803,752)*ease(y,685,765)*ease(y,1221,1165)
            a*=1.-ease(f,325,330)
        a=a.astype('f')
        edge=(a>.08)&(a<.92)
        e=np.mean(cv2.absdiff(rgb,src),axis=2)
        self.metrics[int(f)]=[round(float(np.mean(e[edge])),3),round(float(np.percentile(e[edge],99.9)),3),round(float(e[a>.98].mean()),3) if np.any(a>.98) else 0.]
        src[:]=np.clip(src.astype('f')+a[:,:,None]*(rgb.astype('f')-src),0.,255.).round().astype('uint8')
        # Use actual ray depth for occlusion around the planted digits and the legs.
        # Keep the existing depth everywhere else, including buildings outside the shot.
        def combined(i):
            zb=self.dep(i)
            v,u=np.ogrid[:640,:360]
            mask=(v*3>=y0+18)&(v*3<=y2-21)&(u*3>=x0+19)&(u*3<=x2-2)
            if self.film=='A':mask&=(z>560)&(z<1100)&(u*3>559)&(v*3>680)&(v*3<1198)
            else:mask&=(z>800)&(z<4300)&(u*3>524)&(v*3>651)&(v*3<1175)
            zb[mask]=np.minimum(zb[mask],z[mask])
            return zb
        self.scene.g.depth=combined
        return pix
    def frame(self,f,pix,outid):
        pix=self.blend(f,pix)
        rgb=self.scene.frame(f,pix)
        if self.lead and outid<36:rgb=closer(rgb,outid/35.)
        return rgb
def frame_at(root,number):
    files=list((root/'成片').glob('*无字幕*mp4'))
    with av.open(str(files[0])) as old:
        stream=old.streams.video[0];stream.thread_type='AUTO'
        old.seek(max(0,int((number-.25)/24/stream.time_base)),stream=stream,any_frame=False)
        for fr in old.decode(video=0):
            if round(fr.time*24)==number:
                return fr.reformat(format='rgb24',src_colorspace='ITU709',dst_colorspace='ITU709').to_image()
    raise ValueError(number)
def keys():
    pairs=[(0,498),(9,507),(23,521),(36,432),(72,468),(179,575)]
    boards=Image.new('RGB',(1080,1080))
    comp=Image.new('RGB',(1060,4*386))
    for part in ['lead','city']:
        r=Retake(part)
        frames={src:i for i,src in pairs if (i<72)==(part=='lead')}
        for n,raw in night.source('A',sorted(frames),1080):
            i=frames[n]
            im=Image.fromarray(r.frame(n,raw,i))
            im.save(Q/f'key{i:03d}.jpg',quality=98,subsampling=0)
            b=im.resize((270,480),Image.Resampling.LANCZOS)
            j=[0,9,23,36,72,179].index(i)
            boards.paste(b,((j%4)*270,(j//4)*480))
            if i in (0,9,23,72):
                k=[0,9,23,72].index(i)
                prev=frame_at(M,i)
                area=(476,771,1080,1437) if i<36 else (533,567,1063,1153)
                for l,img in enumerate([prev,im]):
                    img=img.crop(area)
                    ih=round(img.height*530/img.width)
                    tile=img.resize((530,ih),Image.Resampling.LANCZOS)
                    comp.paste(tile.crop((0,146,530,532)),(l*530,k*386))
        print(part,r.metrics,flush=True)
    boards.crop((0,0,1080,960)).save(Q/'keys-board.jpg',quality=94)
    comp.save(Q/'timing-pairs.jpg',quality=95)
def render():
    follow='--follow' in sys.argv
    compare='--proof' in sys.argv
    if compare:
        import proof
        ab=[]
    tmp=W/'master.partial.nut'
    tb=Fraction(1,24);tic=time.perf_counter()
    metrics=[]
    with av.open(str(tmp),'w',format='nut') as dst:
        st=dst.add_stream('ffv1',rate=24,options={'level':'3','slicecrc':'0'})
        st.width=1080;st.height=1920;st.pix_fmt='bgr0';st.thread_count=6;st.time_base=tb
        idx=0
        for part,ranges in [('lead',[(498,534),(432,468)]),('city',[(468,576)]),('river',[(303,483)])]:
            r=Retake(part)
            for start,end in ranges:
                for n,pix in night.source(r.film,range(start,end),1080):
                    if follow and (part!='river' or n<=329):
                        path=W/'fixed'/f'{r.name}{n:04d}.npz'
                        deadline=time.perf_counter()+600.
                        while not path.is_file():
                            if time.perf_counter()>deadline:raise TimeoutError(str(path))
                            time.sleep(.55)
                    rgb=r.frame(n,pix,idx)
                    if compare and idx<36:
                        ab.append(proof.crop(rgb))
                        if idx==35:
                            try:proof.proof(ab)
                            except Exception:
                                import traceback
                                traceback.print_exc()
                            ab.clear()
                    fr=av.VideoFrame.from_ndarray(np.ascontiguousarray(rgb),format='rgb24');fr.pts=idx;fr.time_base=tb
                    for p in st.encode(fr):dst.mux(p)
                    if idx%20==0 or idx in (35,36,71,72,179,180,207,359):print(idx,part,n,round(time.perf_counter()-tic,2),flush=True)
                    idx+=1
            metrics.append([part,r.metrics]);del r
        assert idx==360
        for p in st.encode(None):dst.mux(p)
    tmp.replace(W/'master.nut')
    (Q/'seam-check.json').write_text(json.dumps(metrics,indent=1),encoding='utf-8')
    print('Finished',round(time.perf_counter()-tic,2),flush=True)
if __name__=='__main__':
    if 'keys' in sys.argv:keys()
    else:render()
