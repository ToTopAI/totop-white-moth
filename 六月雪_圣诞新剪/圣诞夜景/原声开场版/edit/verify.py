"""Independently verify finished MP4 picture and audio against the selected local masters."""
from pathlib import Path
import json,sys,av,hashlib,numpy as np,soundfile as sf,scipy.signal as sg,cv2
from PIL import Image
M=Path(__file__).resolve().parents[1];L=M.parent;R=L.parent;Q=M/'review';W=M/'work';O=M/'成片'
def read(p):return json.loads(p.read_text('utf-8-sig'))
def digest(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def short(f):return round(float(f),5)
def corr(x,y):
    x=x.astype(np.float64).ravel(); y=y.astype(np.float64).ravel()
    return short((x*y).sum()/np.sqrt(np.sum(x*x)*np.sum(y*y)))
def db(x):return round(float(20*np.log10(max(np.max(np.abs(x)),1.e-10))),2)
def decoded(p):
    with av.open(str(p)) as c:
        assert c.streams.audio[0].rate==48000 and c.streams.audio[0].layout.name=='stereo'
        a=list(c.decode(audio=0))
        assert a[0].pts==0
        for i,f in enumerate(a):assert abs(f.time-i*1024/48000.)<.0002
        return np.column_stack([f.to_ndarray() for f in a]).T
def lag(x,y):
    a=x.ravel()[:96000];b=y.ravel()[:96000]
    z=sg.correlate(a,b,mode='full',method='fft')
    return int(np.argmax(z)-len(b)+1)
def src(c):
    st=c.streams.video[0];st.thread_type='AUTO'
    for fr in c.decode(video=0):
        yield fr.reformat(width=360,height=640,format='rgb24',src_colorspace='ITU709',dst_colorspace='ITU709',interpolation='AREA').to_ndarray()
def run():
    wav=O/'六月雪_开场人声_降噪.wav';voice,sr=sf.read(wav)
    assert sr==48000 and len(voice)==144000
    bed,r=sf.read(R/'work/bells_and_air.wav')
    mix,h=sf.read(W/'mix.wav')
    assert r==h==sr and np.array_equal(bed,mix[144000:]) and np.array_equal(mix[:144000,0],mix[:144000,1]) and np.array_equal(mix[:144000,0],voice)
    nz=np.nonzero(abs(voice)>.004)[0]
    files=[wav];out={'voice_first_last_above_minus_48dB':[short(nz.min()/sr),short(nz.max()/sr)],'music_first_sample':144000,'bed_unmodified_PCM':True,'dry_voice_only_before_cue':True}
    ref=L/'无字幕版/成片/六月雪_圣诞夜景_无字幕_1080p.mp4'
    assert read(L/'无字幕版/review/reels/validation.json')['sha256']==digest(ref)
    out['previous_master_unchanged']=True
    for tag in ['reels','text']:
        p=M/read(M/f'render-{tag}.json')['output'];files.append(p)
        info=read(Q/tag/'validation.json')
        assert info['passed'] and info['sha256']==digest(p)
        a=decoded(p)
        assert abs(len(a)-720000)<=1024
        a=a[:720000]
        assert len(a)==720000
        if tag=='reels':sound=a
        else:assert np.array_equal(sound,a)
        talk=a[:144000].mean(axis=1);song=a[144000:]
        check={'name':p.name,'sha256':digest(p),'LUFS':float(info['loudness']['input_i']),'dBTP':float(info['loudness']['input_tp']),'voice_corr':corr(talk,voice),'bed_corr':corr(song,bed),'dry_gap_peak_dbfs':db(a[137760:143280]),'pre_cue_lr_difference_dbfs':db(a[:143280,0]-a[:143280,1]),'voice_delay_samples':lag(talk,voice),'bed_delay_samples':lag(song[:,0],bed[:,0])}
        assert check['voice_delay_samples']==check['bed_delay_samples']==0
        assert check['voice_corr']>.99 and check['bed_corr']>.99
        assert check['dry_gap_peak_dbfs']< -62
        assert check['pre_cue_lr_difference_dbfs'] < -60
        with av.open(str(p)) as c:
            s=c.streams.video[0];s.thread_type='AUTO'
            assert len(c.streams)==2 and len(c.streams.subtitles)==0
            assert (s.frames,s.width,s.height,s.average_rate,s.profile)==(360,1080,1920,24,'High')
            assert (s.codec_context.colorspace,s.codec_context.color_primaries,s.codec_context.color_trc)==(1,1,1)
            assert (c.duration/1.e6)==15.
            check.update(frames=360,seconds=15,resolution='1080x1920',fps=24,subtitle_tracks=0)
        out[tag]=check
    with av.open(str(files[1])) as c1,av.open(str(files[2])) as c2,av.open(str(ref)) as c3:
        orig=src(c3); err=[];diff=[];letters=[]; edges=[]
        mask=np.asarray(Image.open(M/'edit/speech-alpha.png').resize((360,640)))>165
        for i,(a,b) in enumerate(zip(src(c1),src(c2))):
            if i>=72:
                base=next(orig)
                err.append(cv2.mean(cv2.absdiff(a,base))[:3])
                diff.append(cv2.mean(cv2.absdiff(a,b))[:3])
            letters.append(float(np.mean(cv2.absdiff(a,b)[mask])))
            if i:edges.append(float(np.mean(cv2.absdiff(a,prev))))
            prev=a
        assert next(orig,None) is None and i==359
        out['first_67_title_mean_delta_min']=short(min(letters[:67]));out['caption_delta_max_after_cue']=short(max(letters[72:]))
        out['max_difference_from_previous_288_frames_RGB8']=short(np.max(err));out['max_version_difference_after_cue_RGB8']=short(np.max(diff))
        out['no_frozen_frames']=bool(min(edges)>.21)
        out['identical_decoded_sound_between_versions']=True
        out['audio_cue_seconds']=3.0
        assert out['no_frozen_frames']
        assert np.max(err)<3. and np.max(diff)<2. and min(letters[:67])>100 and max(letters[72:])<4.
    allsum=''.join(digest(f)+'  '+f.name+'\n' for f in files)
    (Q/'delivery-sha256.txt').write_text(allsum,encoding='utf-8')
    body=json.dumps(out,ensure_ascii=False,indent=2)
    (Q/'final-check.json').write_text(body,encoding='utf-8')
    print(body)
if __name__=='__main__':run()
