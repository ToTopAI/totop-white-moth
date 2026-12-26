"""Verify all left/right frames, cut points and the selected stereo mix of the side-by-side comparison."""
from pathlib import Path
from delivery import MASTER,OUT,HERE,QC,SHOWS,checksum
import av,numpy as np,cv2,json,subprocess,shutil
from contextlib import ExitStack
import soundfile as sf

def luma(frame):
    data=frame.to_ndarray(format='yuv420p')
    return data[:frame.height,:frame.width]

def check():
    cv2.setNumThreads(2)
    f=OUT/'白蛾_同机位对照.mp4'
    ff=shutil.which('ffmpeg')
    info={'sha256':checksum(f),'reels':[]}
    with av.open(str(f)) as cmp:
        v=cmp.streams.video[0]
        v.thread_count=2
        assert v.average_rate==24 and v.frames==1584 and float(v.duration*v.time_base)==66.
        combined=cmp.decode(video=0)
        n=0
        track=[]
        for film,(title,eng,wav,duration,prefix,times) in SHOWS.items():
            last=duration*24
            lpaths=[OUT.parent/'成片'/(title+'_1080p.mp4'),MASTER/(title+'_1080p.mp4')]
            errors=[]
            with ExitStack() as stack:
                ins=[stack.enter_context(av.open(str(p))) for p in lpaths]
                for x in ins:x.streams.video[0].thread_count=2
                gens=[x.decode(video=0) for x in ins]
                for tag in range(last):
                    frame=next(combined)
                    assert abs(float(frame.time)-n/24)<.00001 and (frame.width,frame.height)==(1440,1280)
                    full=luma(frame)
                    entry=[]
                    for k,gen in enumerate(gens):
                        pic=next(gen)
                        assert abs(float(pic.time)-tag/24)<.00001
                        rebuilt=cv2.resize(luma(pic),(720,1280),interpolation=cv2.INTER_AREA)
                        residual=cv2.absdiff(full[:,720*k:720*(k+1)],rebuilt)
                        entry.append(cv2.mean(residual)[0])
                    errors.append(entry)
                    n+=1
                assert all(next(x,None) is None for x in gens)
            errors=np.array(errors)
            side={'clip':title,'frames':last,'start':n-last,'end':n-1,'mean_absolute_error':np.mean(errors,axis=0).round(3).tolist(),
                  'max_absolute_frame_error':np.max(errors,axis=0).round(3).tolist(),'worst_frames_1based':(np.argmax(errors,axis=0)+1).tolist()}
            print(side,flush=True)
            assert np.max(errors)<4.0
            info['reels'].append(side)
            a,sr=sf.read(HERE/'声音'/wav,dtype='float32',always_2d=True)
            assert sr==48000 and a.shape==(duration*48000,2)
            track.append(a)
        assert n==1584 and next(combined,None) is None
    original=np.concatenate(track,axis=0)
    audio=np.frombuffer(subprocess.check_output([ff,'-nostdin','-v','error','-i',str(f),'-map','0:a:0','-t','66','-ar','48000','-ac','2','-f','f32le','-']),dtype='<f4').reshape(-1,2)
    assert audio.shape==original.shape
    info['sample_count']=len(audio)
    def correlation(a,b):
        return round(float(np.corrcoef(a.ravel(),b.ravel())[0,1]),6)
    info['audio_vs_v2']=correlation(original,audio)
    info['cut_audio_correlations']=[correlation(original[i*48000-12000:i*48000+12000],audio[i*48000-12000:i*48000+12000]) for i in (24,42)]
    assert min([info['audio_vs_v2']]+info['cut_audio_correlations'])>.97
    info['matched_pairs']=n
    print('Synchronized pairs',n,'sound',info['audio_vs_v2'],info['cut_audio_correlations'])
    (QC/'对照'/'逐帧声画核对.json').write_text(json.dumps(info,ensure_ascii=False,indent=2),encoding='utf8')

if __name__=='__main__':check()

