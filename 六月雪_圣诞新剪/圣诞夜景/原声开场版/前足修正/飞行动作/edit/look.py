from pathlib import Path
import av, numpy as np, json, sys
from PIL import Image,ImageDraw,ImageFont
G=Path(__file__).resolve().parents[1];F=G.parent;gq=G/'review';gw=G/'work';gd=G/'edit'
M=F.parent;R=M.parents[1]
def clips(a=F):
    src=next((a/'成片').glob('*无字幕*mp4'))
    with av.open(str(src)) as c:
        st=c.streams.video[0];st.thread_type='AUTO'
        for i,fr in enumerate(c.decode(video=0)):
            yield i,fr
def rect(i):
    if i<36:return (150,750,1050,1450)
    if i<180:return (100,590,1020,1210)
    if i<196:return (290,760,790,1180)
    if i<207:return (285,700,785,1120)
    if i<242:return (250,580,830,1030)
    if i<260:return (195,520,885,1030)
    if i<277:return (130,394,950,1024)
    if i<286:return (85,280,995,990)
    if i<295:return (32,130,1048,961)
    return (0,0,1080,908)
def image(fr):return fr.reformat(format='rgb24',src_colorspace='ITU709',dst_colorspace='ITU709').to_image()
def make(root=F,ident='before'):
    dirs=[[0,9,36,72,118,179],[180,188,196,204,213,222,231,240,249],[252,259,265,270,276,281,285,289,293],[296,300,304,308,311,314,317,320,323]]
    font=ImageFont.truetype('C:/Windows/Fonts/consola.ttf',15)
    pages=[Image.new('RGB',(3*402,339*((len(z)+2)//3)),(16,22,27)) for z in dirs]
    for i,fr in clips(root):
        for d,ls in enumerate(dirs):
            if i not in ls:continue
            a=image(fr).crop(rect(i))
            b=pages[d];a.thumbnail((400,313),Image.Resampling.LANCZOS)
            k=ls.index(i);x=k%3*402;y=k//3*339
            b.paste(a,(x+(402-a.width)//2,y+22))
            ImageDraw.Draw(b).text((x+5,y),f'{i:03d}  {i/24:.2f}s    '+('C'+str(i+123) if i>=180 else ''),fill=(211,238,244),font=font)
    for j,doc in enumerate(pages):doc.save(gq/(ident+str(j)+'.jpg'),quality=96,subsampling=0)
if __name__=='__main__':make()

