from pathlib import Path
import json,numpy as np,scipy.signal as sg,soundfile as sf
from PIL import Image,ImageDraw,ImageFilter,ImageFont
import sys
M=Path(__file__).resolve().parents[1];L=M.parent; R=L.parent
E=M/'edit';W=M/'work';Q=M/'review'; O=M/'成片'
def write(name,o):(M/name).write_text(json.dumps(o,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
def caption():
    # White two-line treatment follows the phone reference. No black plate.
    s=3
    ink=Image.new('L',(1080*s,300*s));d=ImageDraw.Draw(ink)
    typeface=ImageFont.truetype('C:/Windows/Fonts/NotoSansSC-VF.ttf',s*92);typeface.set_variation_by_axes([567])
    for line,y in [('原来圣诞节下的雪',100),('都是它的头皮屑',202)]:
        l,t,r,b=d.textbbox((0,0),line,font=typeface)
        d.text((round(540*s-(l+r)/2.),round(y*s-(b+t)/2.)),line,fill=255,font=typeface)
    ink=ink.resize((1080,300),Image.Resampling.LANCZOS)
    plate=Image.new('RGBA',(1080,300))
    for n,sd,ofs,opacity in [(9,14.0,4,.55),(5,4.2,3,.78),(3,1.5,2,.78)]:
        a=ink.filter(ImageFilter.MaxFilter(n)).filter(ImageFilter.GaussianBlur(sd))
        sh=Image.new('RGBA',ink.size,(2,6,12,0));sh.putalpha(a.point(lambda x:round(x*opacity)))
        plate.alpha_composite(sh,(0,ofs))
    fill=Image.new('RGBA',ink.size,(255,255,255,0));fill.putalpha(ink);plate.alpha_composite(fill)
    full=Image.new('RGBA',(1080,1920));full.alpha_composite(plate,(0,1178))
    full.save(E/'speech.png',optimize=True)
    mask=Image.new('L',(1080,1920));mask.paste(ink,(0,1178));mask.save(E/'speech-alpha.png',optimize=True)
    print('title bounds',mask.getbbox())
def audio():
    sr=48000
    voice,fs=sf.read(W/'adjust0.wav')
    alt,fs2=sf.read(W/'adjust1.wav')
    music,rate=sf.read(R/'work/bells_and_air.wav')
    assert fs==fs2==rate==sr and music.shape==(576000,2) and voice.shape==(144000,)
    # Both takes are sample-aligned DSP versions from the same microphone channel.
    voice=.42*voice+.58*alt
    assert np.max(abs(voice))<.83
    voice=np.round(voice*(2.**23))/(2.**23)
    sf.write(O/'六月雪_开场人声_降噪.wav',voice,sr,subtype='PCM_24')
    master=np.concatenate([np.repeat(voice[:,None],2,axis=1),music])
    assert len(master)==720000
    sf.write(W/'mix.wav',master,sr,subtype='PCM_24')
    back,fs=sf.read(W/'mix.wav')
    assert np.array_equal(back[144000:],music) and np.array_equal(back[:144000,0],voice)
    pk=20*np.log10(np.max(np.abs(sg.resample_poly(voice,4,1))))
    print('voice TP',round(float(pk),2),'master length',len(back),'samples',flush=True)
def plan():
    project=dict(brief={'purpose':'圣诞夜景版开场先播放用户录音，白蛾持续振翅。说完才开始播放整条 12 秒圣诞夜景原片。保留无字主版和仅开场显示两行白字的备选版。','audience':'竖屏社媒短片','speech':'原来圣诞节下的雪，都是它的头皮屑'},sourceReport='source/source-report.json',
      sources=[dict(id='mic',path='source/recording.m4a',role='用户提供的唯一旁白，截取原录音的 1.467 至 4.467 秒，保留原句完整时间和音高，仅处理底噪、轻碰和电平。'),
      dict(id='A',role='原始《六月雪》24 fps，使用原相机、灯饰、屋顶云杉和雪粒深度。帧号零起算。'),dict(id='B',role='圣诞夜景版正片，原始合成前 108 帧来自 A 468 到 575，后 180 帧来自《离塔》303 到 482。'),dict(id='C',path='../../work/bells_and_air.wav',role='原版 12 秒完整的音乐、振翅和气氛声')],
      tracks=[dict(name='V1',shots=[dict(ID='01',start=0,endExclusive=36,src='A',srcInterval=[498,534],framing='白蛾振翅近景，留住下拍和回弹。'),dict(ID='02',start=36,endExclusive=72,src='A',srcInterval=[432,468],framing='语句间的停顿切到全景，随翼根提起接正片。'),dict(ID='03',start=72,endExclusive=360,src='B',srcInterval=[0,288],framing='原节奏和构图，全长保留。第 180 帧切江面。')]),
         dict(name='V2',contents='主版关闭。字幕版仅前 3 秒两行白字，避免遮住两侧塔顶与蛾爪，最后四帧淡出。'),
         dict(name='A1',start=0,endExclusive=144000,source='mic',notes='只保留降噪人声，居中。首字约 0.03 秒。'),
         dict(name='A2',start=144000,endExclusive=720000,source='C',notes='第 3.000 秒从源混音第 0 个采样开始，绝不提前加入底乐。')],
      delivery=dict(fps=24,totalFrames=360,duration=15,resolution=[1080,1920],codec='H.264 High BT.709',sound='AAC 48 kHz stereo',targetLUFS=-16,maxTruePeak=-1.3),
      review=['全片小样，安全区与字卡对照。','第 36 帧近远景切换，第 71 至 72 帧的连续性，音乐切入和最后一字完整性，第 180 帧江面切换。','核对整片帧数、时间戳、音频边界、原文件不变、完整解码和响度。'])
    write('editorial-plan.json',project)
    for tag in ['draft','draft-text','reels','text']:
        draft=tag.startswith('draft'); sub=tag.endswith('text')
        a=json.loads((L/('render-draft.json' if draft else 'render-reels.json')).read_text('utf-8-sig'))
        a['inputs']=['work/lead.nut','work/christmas.nut','work/mix.wav']+(['edit/speech.png'] if sub else [])
        a['output']=f'review/{tag}.mp4' if draft else '成片/六月雪_原声开场_'+('开场字幕' if sub else '无字幕')+'_1080p.mp4'
        a['work_dir']='review/'+tag
        args=a['video']['args'];args[args.index('-force_key_frames')+1]='1.5,3.0,7.5'
        w=a['video']['width'];h=a['video']['height']
        a['validation']['duration']=15
        a['filtergraph']='filtergraphs/'+tag+'.ffgraph'
        graph="""[0:v]settb=1/24,setpts=N,format=rgb24[a];
[1:v]settb=1/24,setpts=N,format=rgb24[b];
[a][b]concat=n=2:v=1:a=0,settb=1/24,setpts=N,fps=fps=24:round=near[stack];
"""
        name='stack'
        if sub:
            graph+="""[3:v]format=rgba,loop=loop=71:size=1:start=0,settb=1/24,setpts=N,fade=t=out:s=67:n=4:alpha=1[words];
[stack][words]overlay=x=0:y=0:format=rgb:alpha=straight:enable='between(n,0,71)':eof_action=pass:repeatlast=0[title];
"""
            name='title'
        graph+=f"""[{name}]scale={w}:{h}:flags=lanczos+accurate_rnd+full_chroma_int:in_range=full:out_range=tv:out_color_matrix=bt709,format=yuv420p,setsar=1,setparams=range=limited:colorspace=bt709:color_primaries=bt709:color_trc=bt709[vout];
[2:a]aresample=48000,atrim=start_sample=0:end_sample=720000,asetpts=PTS-STARTPTS[aout]
"""
        (M/a['filtergraph']).write_text(graph,encoding='utf-8')
        assert all((M/n).is_file() for n in a['inputs'])
        write('render-'+tag+'.json',a)
        print(a['output'])
if __name__=='__main__':caption();audio();plan()
