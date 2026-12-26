"""Join equal frames from two local generations of the same camera. Only the new mix is heard.
No interpolation, temporal cropping or re-rendering. The old films are opened read-only.
"""
from delivery import *
def compare(films='ABC',draft=False):
    ff=shutil.which('ffmpeg');fp=shutil.which('ffprobe')
    if not ff or not fp:raise FileNotFoundError('FFmpeg and FFprobe required on PATH')
    q=QC/'对照';q.mkdir(exist_ok=True,parents=True)
    single=len(films)==1
    main=(SHOWS[films[0]][0] if single else '白蛾')+('_预演' if draft else '')+'_同机位对照'
    file=(TMP if draft else OUT)/(main+'.mp4')
    w,h=(324,576) if draft else (720,1280)
    working=TMP/(main+'-encode.mp4')
    args=[ff,'-y','-nostdin','-hide_banner','-v','warning']
    tags=[];cmd=[];total=0
    for i,film in enumerate(films):
        title,_,wav,duration,prefix,times=SHOWS[film]
        total+=duration
        old=OUT.parent/'成片'/(title+'_1080p.mp4')
        new=TMP/(prefix+'预演.mp4') if draft else MASTER/(title+'_1080p.mp4')
        for j,src in enumerate([old,new]):
            if not src.is_file():raise FileNotFoundError(src)
            args+=['-threads','2','-i',str(src)]
            label=str(3*i+j)
            cmd.append(f'[{label}:v]trim=start_frame=0:end_frame={duration*24},setpts=N/(24*TB),scale={w}:{h}:flags=lanczos+accurate_rnd:in_range=tv:out_range=tv:in_color_matrix=bt709:out_color_matrix=bt709,setsar=1[v{label}]')
        args+=['-i',str(HERE/'声音'/wav)]
        cmd.append(f'[v{3*i}][v{3*i+1}]hstack=inputs=2:shortest=1[shot{i}]')
        cmd.append(f'[{3*i+2}:a]atrim=start=0:end={duration},asetpts=N/SR/TB[fx{i}]')
        tags.append(f'[shot{i}][fx{i}]')
    cmd.append(''.join(tags)+'concat=n='+str(len(films))+':v=1:a=1[pair][a];[pair]settb=expr=1/24,setpts=N[v]')
    args+=['-filter_complex_threads','4','-filter_complex',';'.join(cmd),'-map','[v]','-map','[a]','-t',str(total),'-r:v','24','-fps_mode:v','cfr','-level:v','4.2','-refs:v','4','-maxrate:v','45M','-bufsize:v','55M','-pix_fmt','yuv420p','-c:v','libx264','-threads','6','-preset','slow' if not draft else 'medium','-tune','film','-crf','14','-profile:v','high','-g','48','-video_track_timescale','24000','-colorspace','bt709','-color_range','tv','-color_trc','bt709','-color_primaries','bt709','-c:a','aac','-ar','48000','-ac','2','-b:a','288k','-metadata','title=白蛾 · 左侧原版  右侧新版','-movflags','+faststart+write_colr',str(working)]
    run(args,q/(main+'.log'))
    info=json.loads(run([fp,'-v','error','-count_frames','-show_format','-show_streams','-of','json',working],q/(main+'.json')))
    vs,aus=info['streams']
    assert (vs['width'],vs['height'],vs['r_frame_rate'],int(vs['nb_read_frames']))==(w*2,h,'24/1',total*24)
    assert vs['level']<=42 and vs['avg_frame_rate']=='24/1' and abs(float(vs['duration'])-total)<.0001
    assert abs(float(aus['duration'])-total)<.022
    assert aus['sample_rate']=='48000'
    run([ff,'-nostdin','-hide_banner','-v','error','-xerror','-threads','3','-i',working,'-map','0:v','-map','0:a','-f','null','-'],q/(main+'_decode.log'))
    working.replace(file)
    info['format']['filename']=str(file)
    (q/(main+'.json')).write_text(json.dumps(info,ensure_ascii=False,indent=2),encoding='utf8')
    (q/(main+'_SHA256.txt')).write_text(checksum(file)+'  '+file.name+'\n',encoding='utf8')
    print('Synchronized',total,'seconds',str(file),file.stat().st_size)
if __name__=='__main__':
    arg=argparse.ArgumentParser();arg.add_argument('films');arg.add_argument('--draft',action='store_true')
    v=arg.parse_args();compare(v.films,v.draft)
