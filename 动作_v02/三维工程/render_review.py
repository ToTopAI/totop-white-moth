"""Check a whole motion take against a screened cut, before discarding any passes.
The reference frames guide QC only and never feed the picture or audio.
"""
from pathlib import Path
import numpy as np
import cv2, json, sys, argparse
HERE=Path(__file__).resolve().parent
WORK=HERE.parent/'工作'
def gray(im,code=255.):
    # Convert the Rec.709 graded RGB values, in channel order, to display-referred luma.
    rgb=cv2.resize(im,(108,192),interpolation=cv2.INTER_AREA).astype(np.float32)
    return (.2126*rgb[...,0]+.7152*rgb[...,1]+.0722*rgb[...,2])*(255./code)
def score(y,reference):
    delta=y-reference.astype('f')
    pixel=np.abs(delta)
    moment=cv2.blur(pixel,(13,13))
    _,peak,_,(x,w)=cv2.minMaxLoc(moment)
    return [round(float(np.mean(pixel)),3),round(float(np.mean(pixel[:100])),3),
            round(float(peak),3),x,w,round(float(np.mean(pixel>19.)),6)]
def make():
    import av
    cv2.setNumThreads(1)
    paths=dict(A=HERE.parent/'成片'/'六月雪_1080p.mp4',B=WORK/'B_预演.mp4',C=WORK/'C_预演.mp4')
    for film,path in paths.items():
        images=[]
        with av.open(str(path)) as decoder:
            stream=decoder.streams.video[0]
            stream.thread_type='FRAME'
            stream.thread_count=2
            for f,frame in enumerate(decoder.decode(stream),1):
                assert abs(float(frame.pts*frame.time_base)-(f-1)/24)<.001
                im=np.frombuffer(frame.planes[0],np.uint8).reshape(frame.height,frame.planes[0].line_size)[:,:frame.width]
                corner=cv2.resize(im,(108,192),interpolation=cv2.INTER_AREA)
                luma=np.clip((corner.astype('f')-16.)*(255./219.),0.,255.)
                images.append(np.rint(luma).astype(np.uint8))
        assert len(images)==(432 if film=='B' else 576)
        np.save(WORK/'test'/('references'+film+'.npy'),np.stack(images))
        print('For review',film,len(images),flush=True)
def from_disk(directory,film,indices,label):
    cv2.setNumThreads(1)
    reference=np.load(WORK/'test'/('references'+film+'.npy'),mmap_mode='r')
    values={}
    for i in indices:
        file=WORK/directory/('f%04d.png'%i)
        if not file.exists():continue
        image=cv2.imdecode(np.fromfile(file,np.uint8),cv2.IMREAD_COLOR)
        values[i]=score(gray(image[...,::-1]),reference[i-1])
    (WORK/'test'/(label+'.json')).write_text(json.dumps(values))
    print(directory,len(values),'largest mean',sorted(values.items(),key=lambda x:x[1][0],reverse=True)[:3])
    print('largest local',sorted(values.items(),key=lambda x:x[1][2],reverse=True)[:3])
if __name__=='__main__':
    if '--make' in sys.argv:make()
    else:
        source,film,start,end,key=sys.argv[1:]
        from_disk(source,film,range(int(start),int(end)+1),key)

