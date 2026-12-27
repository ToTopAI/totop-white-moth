"""Phone-size shot checks plus timing, title, cut and continuity strips."""
from pathlib import Path
import json,sys,numpy as np,av
from PIL import Image,ImageDraw,ImageFont
R=Path(__file__).resolve().parents[1]
def inspect(tag):
    name=json.loads((R/f'render-{tag}.json').read_text(encoding='utf-8-sig'))['output']
    folder=R/'review'/tag
    t=folder/'views';t.mkdir(exist_ok=True)
    passes={}
    def spans(label,indices,w,cols):
        passes[label]=(list(indices),cols,w)
    spans('contact',[0,9,19,30,35,36,45,61,71,72,80,97,116,145,165,179,180,188,206,226,246,276,301,319,340,359],162,7)
    spans('cut',range(30,42),180,6)
    spans('opening',range(0,36,3),162,6)
    spans('cue',range(66,78),180,6)
    spans('river',range(174,186),162,6)
    spans('release',range(180,210,2),180,5)
    spans('merge',range(201,213),180,6)
    spans('eyes',[200,205,210,215,220,225,230,235,240,245,250,255],180,6)
    spans('passage',[260,266,272,278,284,290,296,302,308,314,320,326],180,6)
    spans('tail',[300,308,316,323,326,329,334,341,348,353,357,359],144,6)
    spans('repeat',[355,357,359,0,2,4],162,6)
    imgs={}
    for a,(ix,n,w) in passes.items():
        imgs[a]=Image.new('RGB',(n*w,((len(ix)+n-1)//n)*(w*16//9+18)),(3,9,15))
    font=ImageFont.truetype('C:/Windows/Fonts/consola.ttf',12)
    stats=[]; prev=None
    with av.open(R/name) as c:
        st=c.streams.video[0];st.thread_type='AUTO'
        assert st.profile=='High' and len(c.streams)==2 and c.streams.audio[0].profile=='LC'
        assert st.average_rate==24
        for n,fr in enumerate(c.decode(video=0)):
            assert abs(n/24.-float(fr.time))<.00015
            if n in (0,9,22,35,36,62,70,71,72,86,179,180,186,192,198,206,207,290,359):
                fr.reformat(format='rgb24',src_colorspace='ITU709',dst_colorspace='ITU709').to_image().save(t/f'{n:03d}.jpg',quality=97,subsampling=0)
            rgb=fr.reformat(width=288,height=512,format='rgb24',src_colorspace='ITU709',dst_colorspace='ITU709',interpolation='LANCZOS').to_ndarray()
            x=rgb.astype(np.float32)
            mean=x.mean(); mx=np.quantile(x,.998)
            delta=0. if prev is None else np.abs(x-prev).mean()
            stats.append([n,round(float(fr.time),6),round(float(mean),3),round(float(mx),3),round(float(delta),4)])
            prev=x
            for a,(ix,cols,w) in passes.items():
                if n not in ix:continue
                h=w*16//9
                k=ix.index(n);xx=k%cols*w;yy=k//cols*(h+18)
                tile=Image.fromarray(rgb).resize((w,h),Image.Resampling.LANCZOS)
                imgs[a].paste(tile,(xx,yy))
                dr=ImageDraw.Draw(imgs[a]);dr.text((xx+4,yy+h+1),f'{n:03d}   {n/24:05.2f}s',font=font,fill=(213,233,250))
    assert len(stats)==360
    assert min(s[-1] for s in stats[1:])>.23
    for a,im in imgs.items():im.save(t/f'{a}.jpg',quality=94)
    seq=np.array(stats)
    print(name,'frames',len(seq),'luma',seq[:,2].min(),seq[:,2].max(),'difference outliers',np.argsort(-seq[:,4])[:6],'flat',np.where(seq[1:,4]<.23)[0])
    (folder/'motion.json').write_text(json.dumps(dict(fields=['frame','seconds','mean','p998','MAD'],stats=stats)))
if __name__=='__main__':
    for a in sys.argv[1:]:inspect(a)

