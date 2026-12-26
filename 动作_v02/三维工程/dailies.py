"""Proof sheets for frames rendered by the digital camera. Never used to generate frames."""
import argparse, os, sys
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
a=argparse.ArgumentParser()
a.add_argument('folder');a.add_argument('prefix')
a.add_argument('frames')
a.add_argument('-w',type=int,default=269)
a.add_argument('-n',type=int,default=5)
a.add_argument('-o',default='contact')
a.add_argument('-crop',type=float,nargs=4)
p=a.parse_args()
w=Path(__file__).resolve().parent.parent/'工作';d=w/p.folder
if p.frames=='all':paths=sorted(d.glob(p.prefix+'*png'))
else:
    paths=[]
    for q in p.frames.split(','):
        z=list(map(int,q.split(':')))
        if len(z)==1:z=[z[0],z[0],1]
        elif len(z)==2:z+=[1]
        for k in range(z[0],z[1]+1,z[2]):paths.append(d/(p.prefix+'%04d.png'%k))
ims=[]
for path in paths:
    im=Image.open(path).convert('RGB')
    if p.crop:im=im.crop([round(r*v) for r,v in zip(p.crop,im.size*2)])
    im=im.resize((p.w,round(im.height*p.w/im.width)),Image.Resampling.LANCZOS)
    ims.append(im)
dx=p.w+3;dy=ims[0].height+19
sheet=Image.new('RGB',(dx*min(p.n,len(ims)),dy*((len(ims)+p.n-1)//p.n)),(16,20,24))
font=ImageFont.truetype('C:/Windows/Fonts/consola.ttf',13)
r=ImageDraw.Draw(sheet)
for i,im in enumerate(ims):
    x=i%p.n*dx;y=i//p.n*dy
    sheet.paste(im,(x,y))
    r.text((x+4,y+dy-17),paths[i].stem,fill='white',font=font)
sheet.save(w/(p.o+'.jpg'),quality=96,subsampling=0)

