"""Slate-free Simplified Chinese card for June Snow, full raster alpha."""
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont,ImageFilter
import numpy as np,sys,json
M=Path(__file__).resolve().parents[1]
W=M/'work';Q=M/'review';E=M/'edit'
fontdir=Path('C:/Windows/Fonts');S=3
TEXT='原来圣诞节下的雪，都是它的头皮屑'
LINE1,LINE2=TEXT.split('，')
assert LINE2.endswith('头皮屑')
BASE=1160
def typography(key):
    # Unified baseline for the punchline, optical centering ignores the blank half of the comma.
    specs=[
     ('NotoSerifSC-VF.ttf',845,84,90,98,(255,229,168),3),
     ('NotoSansSC-VF.ttf',885,81,88,94,(255,223,149),4),
     ('NotoSerifSC-VF.ttf',875,84,92,99,(255,252,241),3),
     ('msyhbd.ttc',0,82,87,94,(255,231,174),4)]
    face,weight,top,low,big,gilt,line=specs[key]
    paper=(255,253,244)
    layer=Image.new('RGBA',(1080*S,314*S));d=ImageDraw.Draw(layer)
    def pos(y,runs,center):
        allparts=[]
        for txt,pt,col in runs:
            f=ImageFont.truetype(str(fontdir/face),pt*S)
            if weight:f.set_variation_by_axes([weight])
            for letter in txt:
                bounds=d.textbbox((0,0),letter,font=f)
                allparts.append([letter,f,col,d.textlength(letter,font=f),bounds])
        half=(sum(i[3] for i in allparts)-(.61*allparts[-1][3] if allparts[-1][0]=='，' else 0))*.5
        at=center*S-half
        for index,(letter,f,col,adv,bounds) in enumerate(allparts):
            _,t,_,b=d.textbbox((0,0),'雪',font=f)
            yy=y*S-(t+b)/2
            if letter=='，':at-=.085*adv
            d.text((round(at),round(yy)),letter,font=f,fill=tuple(col)+(255,))
            at+=adv
    pos(91,[(LINE1+'，',top,paper)],518)
    pos(193,[(LINE2[:-3],low,paper),(LINE2[-3:],big,gilt)],519)
    small=layer.resize((1080,314),Image.Resampling.LANCZOS)
    a=small.getchannel('A')
    comp=Image.new('RGBA',small.size)
    for dil,blur,offset,opacity in [(15,19.5,4,.65),(11,7.,3,.92),(line*2-1,1.26,2,.89)]:
        g=a.filter(ImageFilter.MaxFilter(dil)).filter(ImageFilter.GaussianBlur(blur))
        sh=Image.new('RGBA',small.size,(2,8,16,0));sh.putalpha(g.point(lambda x:round(x*opacity)))
        comp.alpha_composite(sh,(0,offset))
    comp.alpha_composite(small)
    out=Image.new('RGBA',(1080,1920));out.alpha_composite(comp,(0,BASE))
    mask=Image.new('L',out.size);mask.paste(a,(0,BASE))
    return out,mask
def tests():
    import av
    cards=[typography(i)[0]for i in range(4)]
    sheet=Image.new('RGB',(2*522,2*415))
    full=Image.new('RGB',(4*288,512))
    with av.open(str(W/'christmas.nut')) as ac:
        ac.streams.video[0].thread_type='AUTO'
        for n,fr in enumerate(ac.decode(video=0)):
            if n==15:
                plate=Image.fromarray(fr.to_ndarray(format='rgb24')).convert('RGBA')
                for i,obj in enumerate(cards):
                    frm=Image.alpha_composite(plate,obj).convert('RGB')
                    sheet.paste(frm.crop((0,887,1080,1746)).resize((522,415),Image.Resampling.LANCZOS),((i%2)*522,(i//2)*415))
                    full.paste(frm.resize((288,512),Image.Resampling.LANCZOS),(i*288,0))
                break
    sheet.save(Q/'title-looks.jpg',quality=97,subsampling=0)
    full.save(Q/'phone-looks.jpg',quality=97,subsampling=0)
def publish(key):
    obj,fill=typography(key)
    obj.save(E/'zh-open.png',optimize=True)
    fill.save(E/'zh-mask.png',optimize=True)
    extent=fill.point(lambda x:255 if x>126 else 0).getbbox()
    assert extent[0]>=96 and extent[2]<=930 and extent[3]<1440
    (E/'zh.json').write_text(json.dumps(dict(title=TEXT,lines=[LINE1+'，',LINE2],type_index=key,center_ink=extent,first=0,fade=96,out=104),indent=2,ensure_ascii=False),encoding='utf-8')
    (M/'成片/六月雪_简体中文.srt').write_text('1\n00:00:00,000 --> 00:00:04,333\n'+LINE1+'，\n'+LINE2+'\n\n',encoding='utf-8-sig')
    print('title',TEXT,'ink edge',extent)
if __name__=='__main__':
    if sys.argv[1:] and sys.argv[1]=='test':tests()
    else:publish(int(sys.argv[1]) if sys.argv[1:] else 0)

