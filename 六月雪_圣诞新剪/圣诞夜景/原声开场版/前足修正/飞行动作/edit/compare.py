"""Synchronized, silent close comparison of the two real cuts. A tracking crop is used for review only."""
from pathlib import Path
import av,sys,numpy as np,json
from fractions import Fraction
from PIL import Image,ImageDraw,ImageFont
G=Path(__file__).resolve().parents[1];F=G.parent;Q=G/'review';W=G/'work';R=F.parents[2]
def open_main(folder):return next((folder/'成片').glob('*无字幕*mp4'))
def curve():
    a=np.load(R/'work/volume_C.npz')
    p=a['P'];co=.72*a['shell'][:,8]+.28*a['shell'][:,11]
    uv=np.einsum('ijk,ik->ij',p[:,:,:3],co)+p[:,:,3]
    xy=uv[:,:2]/uv[:,2:]
    window=np.hanning(9);window/=window.sum()
    centers=np.column_stack([np.convolve(xy[:,i],window,mode='same') for i in (0,1)])
    return centers
def frames(m,nut=False):
    with av.open(str(m)) as a:
        v=a.streams.video[0];v.thread_count=2
        if not nut:a.seek(int(Fraction(15,2)/v.time_base),stream=v,any_frame=False)
        for x in a.decode(video=0):
            j=round(x.time*24.)-(0 if nut else 180)
            if j<0:continue
            im=x.to_image() if nut else x.reformat(format='rgb24',src_colorspace='ITU709',dst_colorspace='ITU709').to_image()
            yield j,im
def header():
    b=Image.new('RGB',(1128,58),(10,19,29));d=ImageDraw.Draw(b)
    fn=ImageFont.truetype('C:/Windows/Fonts/msyhbd.ttc',24)
    d.text((20,10),'修正前',font=fn,fill=(230,237,243))
    d.text((588,10),'修正后',font=fn,fill=(230,237,243))
    return b
def write(proof=False):
    tb=Fraction(1,24)
    raw=W/'flight-partial.nut'
    if proof and not raw.exists():raw=W/'flight.nut'
    nut=proof and not any((G/'成片').glob('*无字幕*mp4'))
    current=raw if nut else open_main(G)
    name=Q/('离塔短对照.mp4' if proof else '飞行右前腿_动态对照.mp4')
    partial=Q/'comparison-candidate.mp4';z=curve()
    N=48 if proof else 136
    t=ImageFont.truetype('C:/Windows/Fonts/consola.ttf',21)
    top=header();idx=0
    board=Image.new('RGB',(1128,(464+58)*4),(10,19,29))
    selects=[0,15,27,42] if proof else [24,40,64,107]
    ids=[6,24,40,62,90,110]
    samples=Image.new('RGB',(770,341*6),(8,19,27));sb=ImageDraw.Draw(samples)
    stxt=ImageFont.truetype('C:/Windows/Fonts/msyhbd.ttc',16)
    with av.open(str(partial),mode='w',format='mp4',options={'movflags':'+faststart'}) as dst:
        s=dst.add_stream('libx264',rate=24,options={'preset':'veryfast' if proof else 'medium','crf':'14.0','threads':'3','g':'48'})
        s.width=1128;s.height=522;s.time_base=tb;s.pix_fmt='yuv420p'
        s.codec_context.color_primaries=s.codec_context.colorspace=s.codec_context.color_trc=1;s.codec_context.color_range=1
        for (k,a),(j,b) in zip(frames(open_main(F)),frames(current,nut)):
            assert j==k==idx
            x,y=z[303+k-285]
            x0=int(np.clip(round(x+21-280),0,520));y0=int(np.clip(round(y-151),0,1456))
            im=Image.new('RGB',(1128,522),(10,19,29));im.paste(top)
            for xx,obj in [(0,a),(568,b)]:
                im.paste(obj.crop((x0,y0,x0+560,y0+464)),(xx,58))
                ImageDraw.Draw(im).text((xx+539,30),f'{7.5+k/24:05.2f} s',font=t,fill=(174,201,219),anchor='rm')
            if k in ids and not proof:
                row=ids.index(k)
                h=max(158,round(y+55));c=round(x)+38
                for col,orig in enumerate([a,b]):
                    sb.text((385*col+9,341*row),f'{7.5+k/24:.2f}s    '+['原版','修正后'][col],font=stxt,fill=(217,229,241))
                    samples.paste(orig.crop((c-192,h-158,c+193,h+158)),(385*col,341*row+25))
            if k in selects:board.paste(im,(0,selects.index(k)*522))
            f=av.VideoFrame.from_image(im).reformat(format='yuv420p',dst_colorspace='ITU709')
            f.time_base=tb;f.pts=idx
            for p in s.encode(f):dst.mux(p)
            idx+=1
            if idx>=N:break
        for p in s.encode(None):dst.mux(p)
    assert idx==N,(idx,N)
    with av.open(str(partial)) as a:assert sum(1 for _ in a.decode(video=0))==N
    partial.replace(name)
    board.save(name.with_suffix('.jpg'),quality=95,subsampling=0)
    if not proof:samples.save(Q/'飞行右前腿对比.jpg',quality=97,subsampling=0)
    print('Proof decoded',idx,name.name)
if __name__=='__main__':write('--early' in sys.argv)

