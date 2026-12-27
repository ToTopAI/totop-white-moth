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
    spans('contact',[0,7,14,26,37,50,63,74,86,99,107,108,114,135,154,169,180,198,215,224,241,256,267,287],168,6)
    spans('cut',range(102,114),180,6)
    spans('opening',range(0,24,2),162,6)
    spans('type',[77,78,79,80,81,82,83,84,174,175,176,177,178,179,180,182],144,8)
    spans('pulse',[i+j for i in (7,35,63,87,124,175,219,252) for j in (-3,0,3)],150,6)
    spans('tail',[228,236,244,251,254,257,262,269,276,281,285,287],144,6)
    spans('repeat',[283,285,287,0,2,4],162,6)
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
            if n%2==0:pass
            if n in (0,6,15,28,62,87,107,108,125,164,179,219,238,266,287):
                fr.reformat(format='rgb24',src_colorspace='ITU709',dst_colorspace='ITU709').to_image().save(t/f'{n:03d}.jpg',quality=93,subsampling=0)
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
    assert len(stats)==288
    for a,im in imgs.items():im.save(t/f'{a}.jpg',quality=94)
    seq=np.array(stats)
    print(name,'frames',len(seq),'luma',seq[:,2].min(),seq[:,2].max(),'difference outliers',np.argsort(-seq[:,4])[:6],'flat',np.where(seq[1:,4]<.23)[0])
    (folder/'motion.json').write_text(json.dumps(dict(fields=['frame','seconds','mean','p998','MAD'],stats=stats)))
if __name__=='__main__':
    for a in sys.argv[1:]:inspect(a)

