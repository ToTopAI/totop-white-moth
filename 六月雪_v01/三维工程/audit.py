"""Decode every presentation frame. Check pacing, single-frame luminance spikes and encode drift.
Use --compare with the development sequence still online to compare timed luma against the master.
"""
from delivery import HERE,OUT,QC,MASTER,TMP,SHOWS
import av,cv2,numpy as np,json,sys,argparse,math
cv2.setNumThreads(2)
def bench(image):
    return cv2.resize(image,(180,320),interpolation=cv2.INTER_AREA).astype('f')
def run(film,mode,compare=False):
    title,eng,_,duration,prefix,times=SHOWS[film]
    preview=mode=='preview'
    p=TMP/(prefix+'预演.mp4') if preview else MASTER/(title+'_1080p.mp4')
    frames=TMP/(prefix+('draft' if preview else 'print'))
    root=(QC if film=='A' else QC/title)/('预览' if preview else '成片')
    threshold=.015 if preview else .023
    measure=set([1,2,duration*24]+[round(float(t)*24)+1 for t in times.split(',')]+list(range(12,duration*24,12)))
    dec=av.open(str(p))
    s=dec.streams.video[0]
    s.thread_type='FRAME'
    s.thread_count=4
    stamps=[];means=[];maximum=[];ranks=[];diffs=[];events=[];values={}
    prev=prev2=None
    for f,fr in enumerate(dec.decode(s),1):
        stamps.append(float(fr.pts*fr.time_base))
        im=np.frombuffer(fr.planes[0],np.uint8).reshape((fr.height,fr.planes[0].line_size))[:,:fr.width]
        # Input is the Y plane in legal range, 16 black and 235 white.
        y=bench(im)
        if compare and f in measure:
            pr=frames/(('v' if preview else 'f')+'%04d.png'%f)
            src=cv2.imdecode(np.fromfile(pr,dtype='uint8'),cv2.IMREAD_COLOR)
            assert src.shape[:2]==im.shape
            original=cv2.resize(src,(180,320),interpolation=cv2.INTER_AREA).astype('f')
            expected=(.0722*original[:,:,0]+.7152*original[:,:,1]+.2126*original[:,:,2])*(219./255.)+16
            err=expected-y
            values[f]=[round(float(np.sqrt(np.mean(err**2))),4),round(float(np.mean(err)),4)]
        maximum.append(int(im.max()))
        means.append(float(y.mean()))
        ranks.append(float(np.percentile(y,99)))
        if prev is not None:
            diffs.append(float(np.mean(np.abs(y-prev))))
        if prev2 is not None:
            # Is the middle frame far from both neighbors while those two are nearly identical?
            a=min(diffs[-1],diffs[-2])
            b=float(np.mean(np.abs(prev2-y)))
            score=(a+.09)/(b+.09)
            events.append([f-1,round(score,3),round(a,3),round(b,3)])
        prev2=prev;prev=y
    dec.close()
    ts=np.asarray(stamps)
    mm=np.array(means)
    ds=np.array(diffs)
    full=duration*24
    assert len(ts)==full
    timing=float(abs(ts-np.arange(full)/24.).max())
    worst=sorted(events,key=lambda row:row[1],reverse=True)[:6]
    unstable=[x for x in events if x[1]>1.44 and x[2]>1.85]
    near_black=(np.flatnonzero((np.asarray(maximum)<26)&(mm<18.))+1).tolist()
    repeats=(np.flatnonzero(ds<=threshold)+2).tolist()
    dark=int(np.argmin(mm)+1)
    jumps=[(int(k+2),round(float(ds[k]),3)) for k in np.argsort(ds)[::-1][:6]]
    worst_rms=max([x[0] for x in values.values()]+[0])
    report={'filename':p.name,'frames':len(ts),'duration':duration,'clock_error_seconds':timing,
            'darkest_frame':dark,'legal_luma_mean':[float(mm.min()),float(mm.max())],
            'luma_P99_lowest':float(min(ranks)),'maximum_cut_deltas':jumps,'low_motion_frames':repeats,
            'black_frames':near_black,'possible_single_frame_pops':unstable,
            'worst_center_vs_neighbors':worst,'luma_rmse_and_bias':values,'max_luma_rmse':worst_rms}
    (root/'逐帧检查.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf8')
    print(title,mode,'count',len(ts),'max drift',round(timing,6),'mean range',mm.min(),mm.max(),'darkest',dark)
    print('near-black',len(near_black),near_black[:6],'very low motion',len(repeats),repeats[:6],'possible pops',unstable[:4])
    print('strongest transitions',jumps,'maximum luma RMSE',worst_rms,flush=True)
    assert timing<.0001 and worst_rms<3.3
    return report
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--film',choices=SHOWS,required=True)
    p.add_argument('--mode',default='final',choices=['preview','final'])
    p.add_argument('--compare',action='store_true')
    a=p.parse_args()
    run(a.film,a.mode,a.compare)

