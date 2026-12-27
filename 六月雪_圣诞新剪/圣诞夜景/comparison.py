"""Matched-time A/B contact sheet from the two decoded videos. Read-only with respect to the masters."""
from pathlib import Path
import av
from PIL import Image,ImageDraw,ImageFont
here=Path(__file__).resolve().parent
paths=[here.parent/'成片/六月雪_圣诞新剪_一句话版.mp4',here/'成片/六月雪_圣诞夜景_1080p.mp4']
views=[(15,(0,0,1080,1920)),(108,(0,792,1080,1536))]
def make(width):
    pad=width//30
    sep=width//54
    th=width//7
    heights=[round((box[3]-box[1])*width/1080) for n,box in views]
    sheet=Image.new('RGB',(2*pad+2*width+sep,th+sum(heights)+sep+pad),(11,17,26))
    d=ImageDraw.Draw(sheet)
    f=ImageFont.truetype('C:/Windows/Fonts/msyhbd.ttc',width//18)
    for j,p in enumerate(paths):
        x=pad+j*(width+sep);y=th
        d.text((x+3,th*.485),['原版','圣诞夜景版'][j],font=f,fill=[(217,225,235),(255,214,155)][j],anchor='lm')
        with av.open(p) as c:
            c.streams.video[0].thread_type='AUTO'
            k=0
            for idx,fr in enumerate(c.decode(video=0)):
                if idx!=views[k][0]:continue
                img=fr.reformat(format='rgb24',src_colorspace='ITU709',dst_colorspace='ITU709').to_image()
                tile=img.crop(views[k][1]).resize((width,heights[k]),Image.Resampling.LANCZOS)
                sheet.paste(tile,(x,y));y+=heights[k]+sep
                k+=1
                if k==len(views):break
            assert k==len(views)
    sheet.save(here/'review/新旧对照.jpg',quality=96,subsampling=0,optimize=True)
if __name__=='__main__':make(540)

