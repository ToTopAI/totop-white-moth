"""Typeset transparent editorial titles at 3x, then downsample for the master."""
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from pathlib import Path
import numpy as np
R=Path(__file__).resolve().parents[1]
F=Path('C:/Windows/Fonts')
D=R/'edit/type';D.mkdir(exist_ok=True)
S=3
def overlay(k,kind=1):
    W=1080; H=366
    layer=Image.new('RGBA',(W*S,H*S))
    base=ImageDraw.Draw(layer)
    plain=(255,252,242,255)
    cream=(255,240,202,255)
    def row(s,font,pt,h,ink=plain,span=808):
        tt=ImageFont.truetype(str(F/font),int(pt*S))
        while base.textlength(s,font=tt)>span*S:
            pt-=1
            tt=ImageFont.truetype(str(F/font),int(pt*S))
        l,t,r,b=base.textbbox((0,0),s,font=tt)
        x=round(S*517-(r+l)*.5)
        y=round(S*h-(t+b)*.5)
        base.text((x,y),s,font=tt,fill=ink)
    row('All that Christmas snow','georgiab.ttf',70,124,plain,811)
    row('is just his dandruff.','georgiaz.ttf',83,214,plain,807)
    # The soft drop, plus a short keyline, holds text over either ripples or lit windows.
    reduced=layer.resize((W,H),Image.Resampling.LANCZOS)
    mask=reduced.getchannel('A')
    comp=Image.new('RGBA',(W,H))
    for dil,blur,offset,opacity in [(11,19,3,.74),(7,6,4,.96),(3,.83,1,.84)]:
        shadow=mask.filter(ImageFilter.MaxFilter(dil)).filter(ImageFilter.GaussianBlur(blur))
        dark=Image.new('RGBA',(W,H),(1,7,15,0))
        dark.putalpha(shadow.point(lambda x:round(opacity*x)))
        comp.alpha_composite(dark,(0,offset))
    comp.alpha_composite(reduced)
    # The title remains above the platform caption, clear of the right-hand reaction rail.
    final=Image.new('RGBA',(1080,1920))
    final.alpha_composite(comp,(0,1138 if k==0 else 1163))
    return final

if __name__=='__main__':
    import json
    caption=overlay(0)
    caption.save(D/'en-oneline.png')
    R=Path(__file__).resolve().parents[1]
    for tag,w in [('oneline-draft',540),('oneline',1080)]:
        h=w*16//9
        plan=json.loads((R/'render-reels.json').read_text(encoding='utf8'))
        plan['inputs']=['work/flight1080.nut','work/bells_and_air.wav','edit/type/en-oneline.png']
        plan['work_dir']='review/'+tag
        plan['filtergraph']='filtergraphs/'+tag+'.ffgraph'
        plan['output']='成片/六月雪_圣诞新剪_一句话版.mp4' if w==1080 else 'review/oneline-draft.mp4'
        plan['video'].update(width=w,height=h)
        if w==540:
            args=plan['video']['args']
            args[args.index('slow')]='veryfast'
            args[args.index('14.5')]='17'
        (R/('render-'+tag+'.json')).write_text(json.dumps(plan,ensure_ascii=False,indent=2),encoding='utf8')
        graph='''[0:v]settb=1/24,setpts=N,format=rgb24[base];
[2:v]format=rgba,loop=loop=287:size=1:start=0,settb=1/24,setpts=N,fade=t=out:s=96:n=8:alpha=1[words];
[base][words]overlay=x=0:y=0:format=rgb:alpha=straight:enable='between(n,0,103)':eof_action=pass:repeatlast=0[captioned];
[captioned]scale={}:{}:flags=lanczos+accurate_rnd+full_chroma_int:in_range=full:out_range=tv:out_color_matrix=bt709,format=yuv420p,setsar=1,setparams=range=limited:colorspace=bt709:color_primaries=bt709:color_trc=bt709[vout];
[1:a]aresample=48000,atrim=start_sample=0:end_sample=576000,asetpts=PTS-STARTPTS[aout]
'''.format(w,h)
        (R/plan['filtergraph']).write_text(graph,encoding='utf8')
    sample=Image.new('RGB',(1080,640))
    for i,n in enumerate([0,15,62]):
        f=Image.open(R/f'review/clean/views/{n:03d}.jpg').convert('RGBA')
        f.alpha_composite(caption)
        sample.paste(f.resize((360,640),Image.Resampling.LANCZOS),(i*360,0))
    sample.save(R/'review/oneline-typetest.jpg',quality=94)

