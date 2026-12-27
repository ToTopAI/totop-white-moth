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
    if kind==1:
        row(('All that','It’s his')[k],'georgia.ttf',63,115)
        row(('Christmas snow?','dandruff.')[k],'georgiai.ttf',(101,115)[k],212,plain)
    elif kind==2:
        row(('All that','It’s his')[k],'segoeuib.ttf',79,110)
        row(('Christmas snow?','dandruff.')[k],'segoeuib.ttf',(103,111)[k],203,plain)
    elif kind==3:
        row(('All that Christmas snow?','It’s his dandruff.')[k],'georgiab.ttf',(80,82)[k],174,plain)
    elif kind==4:
        row(('All that','It’s his')[k],'segoeuisl.ttf' if (F/'segoeuisl.ttf').exists() else 'seguisb.ttf',61,115)
        row(('Christmas snow?','dandruff.')[k],'georgiaz.ttf',(98,109)[k],213,cream)
    elif kind==5:
        row(('All that','It’s his')[k],'georgiab.ttf',61,118)
        row(('Christmas snow?','dandruff.')[k],'georgiaz.ttf',(91,103)[k],212,plain)
    elif kind==6:
        row(('圣诞节下的雪？','全是他的头皮屑。')[k],'msyhbd.ttc',84,179,plain)
    elif kind==7:
        row(('All that Christmas snow?','It’s his dandruff.')[k],'segoeuib.ttf',(77,86)[k],177,plain)
    else:raise ValueError(kind)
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
def contact():
    test=Image.new('RGB',(800,6*200))
    for row,kind in enumerate([1,2,3,4,5,7]):
        for k,src in enumerate(['A493','C319']):
            plate=Image.open(R/('review/look2/'+src+'.jpg')).convert('RGBA')
            plate.alpha_composite(overlay(k,kind))
            tile=plate.crop((0,1075,1080,1615)).resize((400,200),Image.Resampling.LANCZOS)
            test.paste(tile,(k*400,row*200))
    test.save(R/'review/lettering.jpg',quality=94)
if __name__=='__main__':
    import sys
    if '--sheet' in sys.argv:contact()
    else:
        for k in range(2):
            overlay(k,int(sys.argv[1])).save(D/f'en-{k}.png')

