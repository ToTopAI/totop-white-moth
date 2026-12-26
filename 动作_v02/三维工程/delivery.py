"""Assemble and fully decode the 24 fps film. Use --mode preview for the 324px camera rehearsal."""
import argparse,hashlib,shutil,subprocess,sys,os,json,time
from pathlib import Path
HERE=Path(__file__).resolve().parent
OUT=HERE.parent
TMP=OUT/'工作'
QC=OUT/'制作记录'
MASTER=OUT/'成片'
SHOWS={
'A':('六月雪','Summer Snow','June_Snow_Mix.wav',24,'','0.19,0.9,4.88,8.93,12.76,16.93,22.98'),
'B':('对视','The False Eye','False_Eye_Mix.wav',18,'B_','0.83,2.93,5.34,9.58,11.71,14.79,16.67,17.69'),
'C':('离塔','Liftoff','Liftoff_Mix.wav',24,'C_','0.66,4.45,6.92,10.5,12.48,13.71,15.92,18.33,23.22')}
RANGES={
'A':[('01-drop',.777,.75),('02-sill',2.88,1.55),('03-rack',4.056,1.11),('04-touch',7.525,1.66),('05-clasp',8.54,.91),('06-step',11.31,1.69),('07-wide',14.63,2.31),('08-release',21.56,3.78)],
'B':[('01-exit',.49,.94),('02-pass1',2.846,2.61),('03-pass2',7.031,2.43),('04-vein',9.56,2.37),('05-pan',11.5,2.5),('06-turn',14.101,2.69),('07-girder',16.319,.93),('08-final',17.56,.813)],
'C':[('01-boat',1.61,2.62),('02-unclasp',4.71,2.71),('03-open',7.33,2.51),('04-moment',11.26,2.4),('05-thrust',13.27,1.751),('06-clear',15.51,2.7),('07-exit',18.2,2.6),('08-wake',21.9,3.66)]}
def run(cmd,log):
    log.parent.mkdir(exist_ok=True,parents=True)
    p=subprocess.run([str(k) for k in cmd],stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
    report=p.stdout.decode('utf-8',errors='replace')
    log.write_text(report,encoding='utf-8')
    if p.returncode:
        print(report[-2000:]);raise RuntimeError(log)
    return report
def checksum(path):
    with path.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def edit(mode,workbench,review=True,film='A'):
    title,eng,audio,duration,prefix,times=SHOWS[film]
    nframes=duration*24
    preview=mode=='preview'
    MASTER.mkdir(parents=True,exist_ok=True)
    width=324 if preview else 1080
    height=576 if preview else 1920
    root=(QC if film=='A' else QC/title)/('预览' if preview else '成片')
    root.mkdir(exist_ok=True,parents=True)
    seq=TMP/(prefix+('draft' if preview else 'print'))
    pic='v%04d.png' if preview else 'f%04d.png'
    track=HERE/'声音'/audio
    target=TMP/(prefix+'预演.mp4') if preview else MASTER/(title+'_1080p.mp4')
    trial=TMP/(prefix+'screening_'+mode+'.mp4')
    for f in range(1,nframes+1):
        p=seq/(pic%f)
        if not p.is_file() or p.stat().st_size<1024:
            raise RuntimeError('Missing frame %s'%p)
        with p.open('rb') as g:
            g.seek(16)
            if (int.from_bytes(g.read(4),'big'),int.from_bytes(g.read(4),'big'))!=(width,height):raise ValueError(p)
    ff=shutil.which('ffmpeg') or os.environ.get('FFMPEG')
    fp=shutil.which('ffprobe') or os.environ.get('FFPROBE')
    if not ff or not fp:raise EnvironmentError('Add FFmpeg and FFprobe to PATH')
    cmd=[ff,'-v','warning','-nostdin','-hide_banner','-y','-framerate','24','-start_number','1','-threads','4','-i',str(seq/pic),'-i',str(track),
         '-map','0:v:0','-map','1:a:0','-t',str(duration),'-vf','scale=in_range=pc:out_range=tv:out_color_matrix=bt709:flags=accurate_rnd+full_chroma_int+full_chroma_inp,format=yuv420p,setsar=1',
         '-c:v','libx264','-crf','15' if preview else '14','-preset','medium' if preview else 'slow','-tune','film','-threads','10','-profile:v','high','-level:v','4.2',
         '-g','48','-keyint_min','12','-x264-params','aq-mode=3:aq-strength=0.85:deblock=-1,-1:rc-lookahead=45:bframes=4:ref=4',
         '-pix_fmt','yuv420p','-video_track_timescale','24000','-color_range','tv','-colorspace','bt709','-color_trc','bt709','-color_primaries','bt709',
         '-maxrate','36M','-bufsize','68M','-c:a','aac','-ar','48000','-ac','2','-b:a','288k',
         '-metadata','title='+title+' | '+eng+' • 02','-movflags','+faststart+write_colr',str(trial)]
    (root/'ffmpeg-command.json').write_text(json.dumps(cmd,indent=2,ensure_ascii=False),encoding='utf-8')
    run(cmd,root/'encode.log')
    raw=run([fp,'-v','error','-count_frames','-show_format','-show_streams','-of','json',trial],root/'ffprobe.json')
    info=json.loads(raw)
    v=next(s for s in info['streams'] if s['codec_type']=='video')
    au=next(s for s in info['streams'] if s['codec_type']=='audio')
    assert int(v['nb_read_frames'])==nframes and v['width']==width and v['height']==height
    assert v['r_frame_rate']=='24/1' and v['pix_fmt']=='yuv420p' and v['color_space']=='bt709'
    assert int(au['sample_rate'])==48000 and au['channels']==2 and abs(float(au['duration'])-duration)<.024
    if workbench:
        args=[sys.executable,workbench,'validate',trial,'--report',root/'validation.json','--width',str(width),'--height',str(height),'--duration',str(duration),'--duration-tolerance','0.05',
              '--fps','24','--audio-rate','48000','--lufs','-16','--true-peak','-1.3','--codec','h264','--pixel-format','yuv420p','--video-streams','1','--audio-streams','1','--subtitle-streams','0']
        run(args,root/'validation.log')
        validation=json.loads((root/'validation.json').read_text(encoding='utf-8'))
        if validation.get('passed',True) is False:raise ValueError('Did not pass validation')
    else:
        run([ff,'-nostdin','-v','error','-xerror','-i',trial,'-map','0:v','-map','0:a','-f','null','-'],root/'decode.log')
    if target.exists():
        previous=TMP/(prefix+mode+'-old-'+checksum(target)[:9]+'.mp4')
        if not previous.exists():shutil.copyfile(target,previous)
    os.replace(trial,target)
    if workbench:
        rp=root/'validation.json'
        rp.write_text(rp.read_text(encoding='utf-8').replace(str(trial).replace('\\','\\\\'),str(target).replace('\\','\\\\')),encoding='utf-8')
    (root/'SHA256.txt').write_text(checksum(target)+'  '+target.name+'\n',encoding='utf-8')
    print('Verified',target,width,height,'frames',v['nb_read_frames'],'bytes',target.stat().st_size,flush=True)
    if not review:return
    if workbench:
        for label,t,dur in RANGES[film]:
            run([sys.executable,workbench,'strip',target,root/(label+'.jpg'),'--center',str(t),'--window',str(dur),'--frames','6','--columns','6'],TMP/'logs'/('strip-'+label+'.log'))
        run([sys.executable,workbench,'sheet',target,root/'contact.jpg','--frames','24','--columns','6'],TMP/'logs'/'contact.log')
        run([sys.executable,workbench,'inspect','--work-dir',root/'source',target],TMP/'logs'/('inspect-assembly-'+film+'-'+mode+'.log'))
        if not preview:
            run([sys.executable,workbench,'stills',target,root/'stills','--times',times],TMP/'logs'/'stills.log')
if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--film',choices=['A','B','C'],default='A')
    parser.add_argument('--mode',choices=['preview','final'],default='preview')
    parser.add_argument('--workbench',default=os.environ.get('VIDEO_WORKBENCH'))
    parser.add_argument('--no-review',action='store_true')
    a=parser.parse_args()
    edit(a.mode,a.workbench,not a.no_review,a.film)
