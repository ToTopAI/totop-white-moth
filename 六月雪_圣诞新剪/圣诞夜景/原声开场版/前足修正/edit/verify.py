"""Independently verify finished MP4 picture and audio against the selected local masters."""
from pathlib import Path
import json,sys,av,hashlib,numpy as np,soundfile as sf,scipy.signal as sg,cv2
from PIL import Image
F=Path(__file__).resolve().parents[1];M=F.parent;L=M.parent;R=L.parent;Q=F/'review';W=M/'work';O=F/'成片'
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
def packet_id(p):
    h=hashlib.sha256()
    count=0
    with av.open(str(p)) as c:
        st=c.streams.audio[0]
        assert st.rate==48000 and st.duration==720000
        for pkt in c.demux(st):
            if not pkt.size:continue
            h.update(pkt.size.to_bytes(4,'little'));h.update(bytes(pkt));count+=1
    assert count>700
    return h.hexdigest()
def mp4(root,tag):
    return root/read(root/f'render-{tag}.json')['output']
def media(p):
    with av.open(str(p)) as c:
        s=c.streams.video[0]
        assert len(c.streams)==2 and len(c.streams.subtitles)==0
        assert (s.frames,s.width,s.height,s.average_rate,s.profile)==(360,1080,1920,24,'High')
        assert (s.codec_context.colorspace,s.codec_context.color_primaries,s.codec_context.color_trc)==(1,1,1)
        assert (c.duration/1.e6)==15. and s.start_time==0 and s.codec_context.format.name=='yuv420p'
def source_files():
    for item in read(F/'source/source-report.json')['inputs']:
        f=Path(__file__).resolve().parents[4]/item['path']
        assert item['sha256']==digest(f),f
    for t in ['text','reels']:
        assert read(M/'review'/t/'validation.json')['sha256']==digest(mp4(M,t))
    print('All source checksums match.')
def sound_sources():
    voice,sr=sf.read(M/'成片/六月雪_开场人声_降噪.wav')
    bed,r=sf.read(R/'work/bells_and_air.wav')
    mix,h=sf.read(W/'mix.wav')
    assert sr==r==h==48000 and len(voice)==144000 and len(bed)==576000 and mix.shape==(720000,2)
    assert np.array_equal(bed,mix[144000:]) and np.array_equal(mix[:144000,0],mix[:144000,1]) and np.array_equal(mix[:144000,0],voice)
    return voice,bed
def check_audio(p,ref):
    voice,bed=sound_sources()
    a=decoded(p)
    assert abs(len(a)-720000)<=1024 and np.array_equal(a,decoded(ref))
    pk=packet_id(p)
    assert pk==packet_id(ref)
    a=a[:720000];talk=a[:144000].mean(axis=1);song=a[144000:]
    c={'AAC_sha256_with_packet_lengths':pk,'identical_audio_to_original':True,'voice_corr':corr(talk,voice),'bed_corr':corr(song,bed),'dry_gap_peak_dbfs':db(a[137760:143280]),'pre_cue_lr_difference_dbfs':db(a[:143280,0]-a[:143280,1]),'voice_delay_samples':lag(talk,voice),'bed_delay_samples':lag(song[:,0],bed[:,0])}
    assert c['voice_delay_samples']==c['bed_delay_samples']==0
    assert c['voice_corr']>.99 and c['bed_corr']>.99 and c['dry_gap_peak_dbfs']< -62 and c['pre_cue_lr_difference_dbfs']< -60
    return c
def review():
    source_files()
    names=[mp4(F,'reels'),mp4(F,'text')];checks={}
    for tag,p in zip(['reels','text'],names):
        media(p)
        ref=mp4(M,tag)
        info=read(Q/tag/'validation.json')
        assert info['passed'] and all(info['checks'].values()) and info['sha256']==digest(p)
        a=check_audio(p,ref)
        a.update(name=p.name,sha256=digest(p),LUFS=float(info['loudness']['input_i']),dBTP=float(info['loudness']['input_tp']),frames=360,seconds=15,resolution='1080x1920',fps=24,subtitle_tracks=0)
        checks[tag]=a
    assert packet_id(names[0])==packet_id(names[1])
    # Compare corresponding frames on both sides of the cut. Also check the
    # independent visual field outside the affected foreleg and spill lighting.
    with av.open(str(names[0])) as c1,av.open(str(names[1])) as c2,av.open(str(mp4(M,'reels'))) as c3:
        diff=[];letters=[];bkg=[];tail=[];edits=[];edges=[]
        mask=np.asarray(Image.open(M/'edit/speech-alpha.png').resize((360,640)))>165
        assert mask.any()
        for i,(a,b,old) in enumerate(zip(src(c1),src(c2),src(c3),strict=True)):
            delta=cv2.absdiff(a,b)
            letters.append(float(np.mean(delta[mask])))
            err=cv2.absdiff(a,old)
            if i>=72:diff.append(float(np.mean(delta)))
            if i>=207:tail.append(float(np.mean(err)))
            elif i<180:
                bkg.append(np.mean(err[:175]))
                edits.append(np.mean(err[295:420,209:] if i<36 else err[238:338,200:]))
            if i:edges.append(float(np.mean(cv2.absdiff(a,prev))))
            prev=a
        assert i==359
        checks.update(title_delta_min_before_fade=short(min(letters[:67])),caption_delta_max_after_cue=short(max(letters[72:])),max_version_difference_after_cue_RGB8=short(np.max(diff)),max_unchanged_upper_area_difference_RGB8=short(max(bkg)),max_difference_after_rejoin_RGB8=short(max(tail)),foreleg_region_change_median_RGB8=short(np.median(edits)),no_frozen_frames=bool(min(edges)>.21),identical_sound_between_versions=True,audio_cue_seconds=3.0,previous_masters_unchanged=True,original_sources_unchanged=True)
        assert checks['no_frozen_frames'] and np.max(diff)<2 and min(letters[:67])>100 and max(letters[72:])<4
        assert max(bkg)<3 and max(tail)<3 and np.median(edits)>1.5
    rig=read(Q/'final-rig-check.json')
    assert rig['shutter_samples']==287 and max(rig['max_drift_all_frames_m'])==0
    checks['right_claw_world_space_drift_max_m']=max(rig['max_drift_all_frames_m'])
    checks['median_shin_slope_degrees']=round(rig['median_slope_degrees_from_vertical'],3)
    checks['contact_samples']=rig['shutter_samples']
    seam=read(Q/'seam-check.json')
    assert [len(v) for _,v in seam]==[72,108,27]
    checks['blend_overlap']={k:{'frames':len(v),'mean_absolute_before_blending':short(np.mean([x[0] for x in v.values()])),'worst_mean':short(max(x[0] for x in v.values()))} for k,v in seam}
    (Q/'delivery-sha256.txt').write_text(''.join(digest(f)+'  '+f.name+'\n' for f in names),encoding='utf-8')
    body=json.dumps(checks,ensure_ascii=False,indent=2)
    (Q/'final-check.json').write_text(body,encoding='utf-8')
    print(body)
if __name__=='__main__':review()

