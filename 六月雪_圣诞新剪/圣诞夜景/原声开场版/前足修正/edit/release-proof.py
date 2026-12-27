"""Cut review for the transition from the star-topped tower into the release."""
from picture import Retake,night,frame_at,M,Q,W,Image,ImageDraw
import sys
from PIL import ImageFont
def strips(steps):
    c=Retake('river')
    box=(385,758,813,1170)
    size=(378,364)
    board=Image.new('RGB',(size[0]*2,(size[1]+24)*len(steps)),(10,18,24))
    pen=ImageDraw.Draw(board)
    font=ImageFont.truetype('C:/Windows/Fonts/msyhbd.ttc',15)
    for i,(f,pix) in enumerate(night.source('C',steps,1080)):
        frame=180+f-303
        old=frame_at(M,frame)
        changed=Image.fromarray(c.frame(f,pix,frame))
        for k,(im,txt) in enumerate([(old,'原版'),(changed,'前足修正')]):
            x=k*size[0];y=i*(size[1]+24)
            pen.text((x+8,y+1),txt+f'    {frame/24.:.2f} s',font=font,fill=(209,230,247))
            board.paste(im.crop(box).resize(size,Image.Resampling.LANCZOS),(x,y+24))
        if i==0:changed.resize((432,768),Image.Resampling.LANCZOS).save(Q/'river-recheck.jpg',quality=96)
    board.save(Q/'release-pairs.jpg',quality=97,subsampling=0)
    print('Flight seam MAD, p99.9, center',c.metrics,flush=True)
if __name__=='__main__':
    indices=[303,309,316,323,329] if len(sys.argv)==1 else [int(k) for k in sys.argv[1:]]
    assert all((W/f'fixed/flight{f:04d}.npz').is_file() for f in indices)
    strips(indices)

