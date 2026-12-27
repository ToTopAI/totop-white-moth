from flurry import *
import av,sys,json,time
from PIL import Image,ImageDraw
def recode(f,w):
    h=w*16//9
    return f.reformat(width=w,height=h,format='rgb24',src_colorspace='ITU709',dst_colorspace='ITU709',interpolation='LANCZOS').to_ndarray().copy()
def source(film,frames,w):
    data=json.loads((ROOT/'source/source-report.json').read_text(encoding='utf-8-sig'))
    path=data['inputs'][1 if film=='A' else 2]['path']
    with av.open(str(ROOT / path)) as container:
        stream=container.streams.video[0];stream.thread_type='AUTO'
        tb=float(stream.time_base);first=min(frames);last=max(frames)
        container.seek(max(0,int((first-1)/24/tb)),stream=stream,any_frame=False,backward=True)
        for fr in container.decode(video=0):
            n=round(fr.pts*tb*24.)
            if n>last:break
            if n in frames:yield n,recode(fr,w)
def test(w,d):
    st=time.perf_counter()
    path=ROOT/'review'/d;path.mkdir(exist_ok=True)
    for film,indices in [('A',[468,474,481,493,503,526,555,575]),('C',[303,319,341,368,400,417,447,481])]:
        v=Volume(film)
        sheet=Image.new('RGB',(1080,960))
        for f,pix in source(film,indices,w):
            frm=Image.fromarray(v.frame(f,pix,1))
            frm.save(path/f'{film}{f}.jpg',quality=95,subsampling=0)
            n=indices.index(f)
            sheet.paste(frm.resize((270,480),Image.Resampling.LANCZOS),((n%4)*270,n//4*480))
        sheet.save(path/f'sheet{film}.jpg',quality=94)
        print(film,'seconds',time.perf_counter()-st,flush=True)
if __name__=='__main__':test(int(sys.argv[1]),sys.argv[2])

