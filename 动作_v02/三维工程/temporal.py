"""Local temporal QC, independent of the frame-average and decode checks.
Rank opening/closing highlights and other short transients that can be missed by whole-frame metrics.
Read-only on the movie. Review the ranked moments in motion. An occlusion, a lamp or a reflection can
produce high values naturally. Coordinates in the report refer to the actual encoded video.
"""
from delivery import TMP, MASTER, QC, SHOWS
import cv2, numpy as np, av, json, argparse
from collections import deque
cv2.setNumThreads(2)
cv2.ocl.setUseOpenCL(False)
def summary(movie, title, output, total, small):
    w,h=(270,480) if small else (432,768)
    # The 5x5 range prevents subpixel twinkle and single hairs from creating a large-area alert.
    kernels=np.ones((5,5),np.uint8)
    layer=cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_FAST)
    xx,yy=np.meshgrid(np.arange(w,dtype='f'),np.arange(h,dtype='f'))
    def neighbor(mid,part):
        v=layer.calc(mid,part,None)
        x,y=xx+v[:,:,0], yy+v[:,:,1]
        warped=cv2.remap(part,x,y,interpolation=cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
        valid=(x>2)&(y>2)&(x<w-3)&(y<h-3)
        return cv2.erode(warped,kernels),cv2.dilate(warped,kernels),valid
    rows=[]
    with av.open(str(movie)) as decoder:
        s=decoder.streams.video[0]
        s.thread_type='FRAME'
        s.thread_count=3
        frames=deque(maxlen=3)
        for i,frame in enumerate(decoder.decode(s),1):
            gray=np.frombuffer(frame.planes[0],np.uint8).reshape((frame.height,frame.planes[0].line_size))[:,:frame.width]
            frames.append(cv2.resize(gray,(w,h),interpolation=cv2.INTER_AREA))
            if i<3: continue
            previous,middle,nxt=frames
            p1,p2,m1=neighbor(middle,previous)
            n1,n2,m2=neighbor(middle,nxt)
            lo=np.minimum(p1,n1)
            hi=np.maximum(p2,n2)
            positive=cv2.subtract(middle,hi)
            negative=cv2.subtract(lo,middle)
            diff=np.maximum(positive,negative)
            diff[~(m1&m2)]=0
            # Ignore low-level film grain and video quantisation.
            e=cv2.subtract(diff,5)
            score=cv2.blur(e.astype('f'),(15,15))
            _,mag,_,(x,y)=cv2.minMaxLoc(score)
            roi=(slice(max(0,y-7),y+8),slice(max(0,x-7),x+8))
            rows.append(dict(frame=i-1,time_s=round((i-2)/24,4),excess_15px=round(mag,3),
                             area_over_15=round(float(np.mean(diff>15)),7),xy=[round((x+.5)*frame.width/w),round((y+.5)*frame.height/h)],
                             polarity='bright' if np.sum(positive[roi])>np.sum(negative[roi]) else 'dark'))
    assert i==total and len(rows)==i-2
    def separated(field,count):
        out=[]
        for a in sorted(rows,key=lambda item:item[field],reverse=True):
            if all(abs(a['frame']-b['frame'])>4 for b in out):
                out.append(a)
                if len(out)>=count:break
        return out
    peaks=separated('excess_15px',10)
    changes=separated('area_over_15',6)
    d={'movie':movie.name,'tested_triplets':len(rows),'working_resolution':[w,h],'peak_locations':peaks,'largest_areas':changes,
       'note':'Motion-compensated local transients for visual review. A passing object, water or a blinking light can score highly.'}
    output.parent.mkdir(exist_ok=True,parents=True)
    output.write_text(json.dumps(d,ensure_ascii=False,indent=2),encoding='utf8')
    print(title,len(rows),'local',[(r['frame'],r['excess_15px'],r['xy']) for r in peaks[:6]],'wide',[(r['frame'],r['area_over_15']) for r in changes[:4]],flush=True)
if __name__=='__main__':
    args=argparse.ArgumentParser()
    args.add_argument('films',nargs='?',default='ABC')
    args.add_argument('--preview',action='store_true')
    a=args.parse_args()
    for f in a.films:
        name,_,_,duration,prefix,_=SHOWS[f]
        movie=TMP/(prefix+'预演.mp4') if a.preview else MASTER/(name+'_1080p.mp4')
        root=(QC if f=='A' else QC/name)/('预览' if a.preview else '成片')
        summary(movie,name,root/'局部时序检查.json',24*duration,a.preview)

