"""Compare decoded frames and packets, all AAC access units and the 7.5-second join."""
from pathlib import Path
import json,hashlib,av,sys
import numpy as np
from mux import read,media_packets
D=Path(__file__).resolve().parent;G=D.parent;F=G.parent;Q=G/'review';W=G/'work'
sys.path.insert(0,str(F/'edit'))
from verify import digest,media,check_audio,packet_id
def frames(p):
    hashes=[]
    with av.open(str(p)) as c:
        s=c.streams.video[0];s.thread_count=4
        for n,z in enumerate(c.decode(video=0)):
            assert not z.is_corrupt
            assert z.format.name=='yuv420p' and abs(z.time-n/24)<.0001
            hashes.append(hashlib.sha256(z.to_ndarray()).hexdigest())
    return hashes
def verify():
    src=read(G/'source/source-report.json')
    for data in src['inputs']:
        assert digest(Path(__file__).resolve().parents[5]/data['path'])==data['sha256'],data['path']
    out={'sources_untouched':True,'duration_s':15,'fps':24,'size':[1080,1920],'frames':360,'original_MUSIC_cue_s':3.0,'change_begins_at':7.5}
    arm=read(Q/'rig-validation.json')
    assert arm['max_foreleg_segment_length_change_m']<.003 and arm['first_frame_finger_displacement_from_same_release_m']<.003
    poses=read(Q/'poses-glide.json')
    assert min(r['offset_from_eye_x'] for r in poses)>44.
    assert min(r['middle_world'] for r in poses)>24.
    seams=read(Q/'color-seam.json')
    seams.update(read(Q/'color-release.json'))
    seam=np.array(list(seams.values()))
    out.update(blender=arm,minimum_horizontal_offset_of_elbow_from_right_eye_px=float(min(r['offset_from_eye_x'] for r in poses)),color_overlap_error_median_8bit=float(np.median(seam[:,0])),worst_frame_mean_8bit=float(np.max(seam[:,0])),frames_with_effective_blend=len(seam))
    insert=frames(W/'print-flight.mp4')
    assert len(insert)==180
    files=[];sounds=[]
    for tag in ('reels','text'):
        info=read(G/f'render-{tag}.json')
        p=G/info['output'];ref=G/info['source']
        media(p);files.append(p)
        wb=read(Q/tag/'validation.json')
        assert wb['passed'] and all(wb['checks'].values()) and digest(p)==wb['sha256']
        sound=check_audio(p,ref);sounds.append(packet_id(p))
        before=frames(ref);after=frames(p)
        assert len(before)==len(after)==360
        assert before[:180]==after[:180] and before[353:]==after[353:]
        assert after[180:353]==insert[:173]
        assert all(before[i]!=after[i] for i in (196,204,213,221,231,246,263,286,302))
        assert all(x!=y for x,y in zip(after[:-1],after[1:]))
        packets_a=media_packets(ref,'video')
        packets_b=media_packets(p,'video')
        assert packets_a[:180]==packets_b[:180] and packets_a[353:]==packets_b[353:]
        assert media_packets(p,'audio')==media_packets(ref,'audio')
        sound.update(name=p.name,sha256=digest(p),duration_s=15,first_180_picture_bytes_identical=True,first_180_decoded_frames_identical=True,last_7_frames_identical=True,decoded_flight_matches_render=True,exact_AAC_timestamps_and_bytes=True,LUFS=float(wb['loudness']['input_i']),dBTP=float(wb['loudness']['input_tp']))
        out[tag]=sound
        print('Verified',tag,sound['name'],sound['LUFS'],sound['dBTP'],flush=True)
    assert sounds[0]==sounds[1]
    out['both_editions_have_identical_audio']=True
    (Q/'delivery-sha256.txt').write_text(''.join(digest(p)+'  '+p.name+'\n' for p in files),encoding='utf8')
    (Q/'final.json').write_text(json.dumps(out,ensure_ascii=False,indent=2),encoding='utf8')
    print('Verified retake',out['minimum_horizontal_offset_of_elbow_from_right_eye_px'],out['worst_frame_mean_8bit'])
if __name__=='__main__':verify()

