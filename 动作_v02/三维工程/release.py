"""Assemble the local QC manifest and confirm the packaged films, standalone character and comparisons.
Run after publishing only. This script never deletes footage or intermediary renders.
"""
import hashlib,subprocess,shutil,json,re,datetime
from pathlib import Path
from delivery import QC,MASTER,OUT,HERE,SHOWS,checksum
def fetch(file):return json.loads(Path(file).read_text(encoding='utf8'))
def checkhash(file,expected):
    data=checksum(file)
    assert data.lower()==expected.strip().split()[0].lower(),file
    return data
def sound(file):
    ff=shutil.which('ffmpeg')
    if not ff:raise FileNotFoundError('Add FFmpeg to PATH to verify the delivery')
    return hashlib.sha256(subprocess.check_output([ff,'-nostdin','-v','error','-i',str(file),'-map','0:a:0',
           '-ac','2','-ar','48000','-c:a','pcm_s16le','-f','s16le','-'])).hexdigest()
def check_christmas():
    import wave
    from christmas import SOURCE, DEST, vid_digest, MIX, SCORE, DOC
    rec=fetch(DOC/'导出记录.json')
    val=fetch(DOC/'validation.json')
    assert val['passed'] and all(val['checks'].values())
    assert checkhash(DEST,rec['mp4_sha256'])==val['sha256']
    assert rec['output_video_payload_sha256']==rec['original_video_payload_sha256']==vid_digest(SOURCE)==vid_digest(DEST)
    assert abs(float(val['loudness']['input_i'])+16)<.7 and float(val['loudness']['input_tp'])<=-1.3
    probe=json.loads((DOC/'ffprobe.json').read_text(encoding='utf-8-sig'))
    assert len(probe['streams'])==2
    v,a=probe['streams']
    assert (v['width'],v['height'],int(v['nb_read_frames']),v['color_space'])==(1080,1920,576,'bt709')
    assert a['codec_name']=='aac' and int(a['sample_rate'])==48000 and a['channels']==2
    assert all(abs(float(x['duration'])-24)<.001 and abs(float(x['start_time']))<.001 for x in (v,a))
    for wav in (MIX,SCORE):
        with wave.open(str(wav),'rb') as w:
            assert (w.getnchannels(),w.getsampwidth(),w.getframerate(),w.getnframes())==(2,3,48000,24*48000)
    assert sound(DEST)!=sound(SOURCE)
    print('Verified Christmas edition and both WAV files. Same video payload.')
    return dict(name=DEST.name,movie_sha256=rec['mp4_sha256'],duration_s=24,frame_count=576,
        source_score=rec['edition'],source_url=rec['facsimile'],identical_video_payload=True,
        video_payload_sha256=rec['output_video_payload_sha256'],loudness_lufs=val['loudness']['input_i'],
        audio_peak_dbtp=val['loudness']['input_tp'])
def inspect():
    info={'generated_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'movies':[]}
    for title,entry in fetch(QC/'工程检查.json').items():
        path=HERE/entry['file']
        assert path.stat().st_size==entry['bytes']
        assert entry['constant_length_links']==28
        assert len(entry['wings'])==4 and entry['fps']==24
    for film,(title,eng,wav,duration,prefix,times) in SHOWS.items():
        movie=MASTER/(title+'_1080p.mp4')
        orig=OUT.parent/'成片'/movie.name
        root=(QC if film=='A' else QC/title)/'成片'
        audio=HERE/'声音'/wav
        count=duration*24
        diagnosis=fetch(root/'逐帧检查.json')
        local=fetch(root/'局部时序检查.json')
        assert local['tested_triplets']==count-2 and local['movie']==movie.name
        valid=fetch(root/'validation.json')
        assert valid['passed'] and all(valid['checks'].values())
        assert diagnosis['frames']==count and not diagnosis['black_frames'] and not diagnosis['possible_single_frame_pops']
        assert not diagnosis['low_motion_frames'] and diagnosis['clock_error_seconds']<.0001
        assert diagnosis['max_luma_rmse']<3.3
        digest=checkhash(movie,(root/'sha256.txt').read_text(encoding='utf8'))
        assert digest==valid['sha256'].lower()
        # MP4 playback should start before the entire file has been downloaded.
        with movie.open('rb') as f:header=f.read(1024*1024)
        assert 0<header.find(b'moov')<header.find(b'mdat')
        limbs=fetch(QC/(title+'_关节检查.json'))
        site=fetch(QC/(title+'_地块检查.json'))
        wings=fetch(QC/(title+'_翅膜检查.json'))
        assert limbs['frame_range']==[1,count,1] and limbs['segment_count']==28
        assert limbs['worst_segment_error_m']<.002 and not limbs['intersections']
        assert max(limbs['west_pin_drift_m'],limbs['east_pin_drift_m'])<.002
        assert wings['frames']==[1,count,1] and not wings['hits'] and not site['overlaps']
        assert wings['evaluations']==count*4
        fold=fetch(QC/(title+'_合翅检查.json'))
        hooks=fetch(QC/(title+'_钩尖检查.json'))
        assert fold['range']==[1,count,1] and not fold['hits']
        if film=='A':
            ratio={row['frame']:row['closure_ratio'] for row in hooks['touch']}
            assert max(ratio[176])<.13 and min(ratio[179])>.92
            assert max(hooks['west']['max_tip_drift_m'])<.002
            assert limbs['contact_west'][0] in (177,178) and limbs['contact_west'][1]==count
            assert len([key for key in fold['peaks'] if key>=455])>=4
        if film=='C':
            assert min(limbs['flight_edge_margins'])>.01
            assert min(limbs['contact_west'])==1 and min(limbs['contact_east'])==1
            assert limbs['contact_west'][1]<limbs['contact_east'][1]
            assert max(hooks['west']['max_tip_drift_m']+hooks['east']['max_tip_drift_m'])<.002
        assert (root/'contact.jpg').is_file() and len(list(root.glob('??-*.jpg')))==8
        video=fetch(root/'ffprobe.json')['streams'][0]
        assert (video['width'],video['height'],video['r_frame_rate'])==(1080,1920,'24/1')
        assert video['pix_fmt']=='yuv420p' and video['color_space']=='bt709'
        assert int(video['nb_read_frames'])==count
        same_wav=checksum(audio)==checksum(OUT.parent/'六月雪_v01'/'三维工程'/'声音'/wav)
        report={'name':movie.name,'duration_s':duration,'frame_count':count,'movie_sha256':digest,'size':movie.stat().st_size,
                'rate':video['r_frame_rate'],'master_format':'AVC 1080 x 1920, Rec.709, AAC 48 kHz stereo',
                'sampled_luma_RMSE':diagnosis['max_luma_rmse'],'audio_reuse':same_wav,
                'same_decoded_audio':sound(movie)==sound(orig),'loudness_lufs':valid['loudness']['input_i'],
                'audio_peak_dbtp':valid['loudness']['input_tp'],'ground_footprints':site['ground_buildings'],
                'max_segment_error_m':limbs['worst_segment_error_m'],'contact_frames':[limbs['contact_west'],limbs['contact_east']]}
        report['local_sequence_scan']=local['tested_triplets']
        report['wing_elevation_range']=fold['front_elevation_range']
        report['full_tip_pose_check']={k:hooks[k] for k in ('west','east')}
        layout=fetch(QC/(title+'_窗位检查.json'))
        assert not layout['adjacent_repeats'] and layout['west']['feeder_offices']==21
        assert layout['west']['near_bays']==71 and layout['west']['fixture_solids']>200
        stamp=info.setdefault('west_offices_signature',layout['west']['layout_hash'])
        assert stamp==layout['west']['layout_hash']
        report['office_windows']=layout['occupied_bays']
        report['west_fixtures']=layout['west']['fixture_solids']
        land=fetch(QC/(title+'_支点检查.json'))
        assert len(land['supports'])==8
        report['bearing_gap_limit_m']=max(v['maximum_distance_to_metal'] for v in land['supports'])
        report['settled_motion_m']=max(v['maximum_motion'] for v in land['supports'])
        assert report['bearing_gap_limit_m']<.01 and report['settled_motion_m']<.002
        assert max(hooks['west']['max_tip_drift_m']+hooks['east']['max_tip_drift_m'])<.002
        if film=='C':
            river=fetch(QC/(title+'_吃水检查.json'))
            assert river['frames']==count and min(river['minimum_draught_m'],river['minimum_freeboard_m'])>.5
            assert river['wave_onset_hull_s']<river['wave_onset_bank_s']
            report['river']=river
        if film=='A':
            lighting=fetch(QC/'六月雪_翅面复核.json')
            assert lighting['master_png_verified']==97 and lighting['rechecked']==list(range(243,340))
            report['retake_lighting']=lighting
            report['hook_closure_at_frame_179']=ratio[179]
            assert not same_wav
            cues=fetch(QC/'音效时间表.json')
            originals={row['source']+'.wav' for row in cues}
            assert {'downdraft.wav','powder.wav','fascia.wav','buckling.wav'}.issubset(originals)
            roots=OUT.parent/'六月雪_v01'/'三维工程'/'声音'
            for name in originals:assert checksum(HERE/'声音'/name)==checksum(roots/name)
            report['existing_sfx_retimed']=sorted(originals)
        else:assert same_wav
        info['movies'].append(report)
        print(title,count,'frames, matched WAV',same_wav,'identical playback audio',report['same_decoded_audio'])
    info['christmas_edition']=check_christmas()
    cmp='白蛾_同机位对照'
    data=fetch(QC/'对照'/(cmp+'.json'))
    video=data['streams'][0]
    info['comparison_sha256']=checkhash(OUT/(cmp+'.mp4'),(QC/'对照'/(cmp+'_SHA256.txt')).read_text(encoding='utf8'))
    assert (video['width'],video['height'],int(video['nb_read_frames']))==(1440,1280,1584)
    assert video['avg_frame_rate']=='24/1' and video['level']<=42 and abs(float(video['duration'])-66)<.0001
    side=fetch(QC/'对照'/'逐帧声画核对.json')
    assert side['sha256']==info['comparison_sha256'] and side['matched_pairs']==1584
    assert side['sample_count']==66*48000 and min([side['audio_vs_v2']]+side['cut_audio_correlations'])>.97
    info['comparison_verified_frames']=side['matched_pairs']
    assert (OUT/'白蛾_新旧对照.html').exists()
    assert (QC/'对照'/(cmp+'_decode.log')).stat().st_size==0
    page=fetch(QC/'放映页检查.json')
    assert not page['errors'] and not page['proof'] and len(page['files'])==3 and page['gripLoop']
    assert page['music']['mixSwitch'] and page['music']['file']==info['christmas_edition']['name']
    info['approved_browser_files']=[x['name'] for x in page['files']]
    info['files']={}
    parts=[*MASTER.glob('*.mp4'),*(OUT/'动作片段').glob('*.mp4'),*OUT.glob('*.html'),OUT/(cmp+'.mp4'),*HERE.glob('*.blend'),
           *HERE.glob('*.py'),*HERE.glob('*.frag'),*HERE.glob('*.md'),*HERE.glob('*.cjs'),*HERE.glob('*.html'),*HERE.glob('*.txt'),
           *(HERE/'声音').glob('*.wav'),*(HERE/'材质').glob('*.png'),*(QC/'高清样帧').glob('*.png')]
    assert len(list(HERE.glob('*.blend')))==4
    for path in sorted(parts):
        if path.name=='试片放映.html':continue
        info['files'][str(path.relative_to(OUT)).replace('\\','/')]=checksum(path)
    (QC/'交付核验.json').write_text(json.dumps(info,ensure_ascii=False,indent=2),encoding='utf8')
    (QC/'SHA256SUMS.txt').write_text(''.join(f'{digest}  {name}\n' for name,digest in info['files'].items()),encoding='utf8')
    print('All checks passed. Total checksums',len(info['files']))
if __name__=='__main__':inspect()
