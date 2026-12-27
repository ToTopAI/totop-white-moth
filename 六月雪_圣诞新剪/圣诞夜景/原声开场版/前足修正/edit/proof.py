"""Private A/B proof. Use the actual exposures, followed by a half-speed replay."""
from pathlib import Path
from fractions import Fraction
import av, numpy as np
from PIL import Image,ImageDraw,ImageFont
F=Path(__file__).resolve().parents[1];M=F.parent;Q=F/'review'
box=(368,560,1072,1384)
def crop(a):
    x,y,X,Y=box
    return np.ascontiguousarray(a[y:Y,x:X,:3])
def proof(fixed):
    assert len(fixed)==36
    old=next((M/'成片').glob('*无字幕*mp4'))
    before=[]
    with av.open(str(old)) as ins:
        for f in ins.decode(video=0):
            a=f.reformat(format='rgb24',src_colorspace='ITU709',dst_colorspace='ITU709').to_ndarray()
            before.append(crop(a))
            if len(before)==36:break
    path=Q/'前足动态对比.mp4'
    part=Q/'comparison.part.mp4'
    font=ImageFont.truetype('C:/Windows/Fonts/msyhbd.ttc',25)
    small=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',20)
    tb=Fraction(1,24)
    with av.open(str(part),'w',format='mp4',options={'movflags':'+faststart'}) as dst:
        s=dst.add_stream('libx264',rate=24,options={'preset':'fast','crf':'14','threads':'4','g':'36'})
        s.width=1416;s.height=880;s.pix_fmt='yuv420p';s.time_base=tb
        s.codec_context.color_primaries=1;s.codec_context.colorspace=1;s.codec_context.color_trc=1;s.codec_context.color_range=1
        for r in range(2):
            head=Image.new('RGB',(1416,880),(8,17,26));d=ImageDraw.Draw(head)
            for x,l in [(0,'原版'),(712,'前足修正')]:
                d.text((x+19,9),l,font=font,fill=(243,246,247))
                d.text((x+680,26),('原速','半速回放')[r],font=small,anchor='rm',fill=(173,201,219))
            rgb=np.array(head)
            for i in range(36):
                rgb[56:,:704]=before[i];rgb[56:,712:]=fixed[i]
                for cp in range(r+1):
                    f=av.VideoFrame.from_ndarray(rgb,format='rgb24')
                    f=f.reformat(format='yuv420p',dst_colorspace='ITU709')
                    f.pts=36*r+(r+1)*i+cp;f.time_base=tb
                    for p in s.encode(f):dst.mux(p)
        for p in s.encode():dst.mux(p)
    with av.open(str(part)) as finished:assert sum(1 for _ in finished.decode(video=0))==108
    part.replace(path)
    print('A/B proof OK',path.name,flush=True)
def still():
    from picture import frame_at
    doc=Image.new('RGB',(1288,824),(13,22,30))
    dr=ImageDraw.Draw(doc);font=ImageFont.truetype('C:/Windows/Fonts/msyhbd.ttc',24)
    for j,img in enumerate([frame_at(M,0),frame_at(F,0)]):
        doc.paste(img.crop((71,285,1080,1503)).resize((640,772),Image.Resampling.LANCZOS),(648*j,52))
        dr.text((648*j+18,8),['原版','前足修正'][j],font=font,fill='white')
    doc.save(Q/'前足对比.jpg',quality=97,subsampling=0)
if __name__=='__main__':still()

