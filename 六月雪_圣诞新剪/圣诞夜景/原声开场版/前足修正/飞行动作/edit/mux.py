"""Losslessly keep the first 180 H.264 pictures and every original AAC access unit.
Only splice between independently decodable pictures, retaining original timestamps."""
import io,av,hashlib,sys,os,json
from pathlib import Path
from fractions import Fraction
G=Path(__file__).resolve().parents[1];Q=G/'review';W=G/'work'
def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def path(p):return str(p) if isinstance(p,Path) else p
def media_packets(a,kind):
    with av.open(path(a)) as f:
        st=next(s for s in f.streams if s.type==kind)
        pts=[]
        for p in f.demux(st):
            if p.size>0:
                pts.append((int(p.pts),int(p.dts),int(p.duration),hashlib.sha256(bytes(p)).hexdigest(),bool(p.is_keyframe)))
        return pts
def same_pictures(x,y):
    return all(r==s for r,s in zip(x,y,strict=True))
def stitch(old,shot,out,keep_last=False,selftest=False):
    with av.open(path(old)) as a,av.open(path(shot)) as b:
        v=a.streams.video[0];audio=a.streams.audio[0];n=b.streams.video[0]
        assert v.time_base==n.time_base==Fraction(1,24000)
        assert v.average_rate==n.average_rate==24 and v.frames==360
        assert n.frames==(360 if selftest else 180)
        assert v.width==n.width and v.height==n.height
        assert v.codec_context.extradata==n.codec_context.extradata,(v.codec_context.extradata.hex(),n.codec_context.extradata.hex())
        other=(packet for packet in b.demux(n) if packet.size)
        if selftest:
            for _ in range(180):next(other)
        with av.open(path(out),mode='w',format='mp4',options={'video_track_timescale':'24000',**({} if selftest else {'movflags':'+faststart'})}) as dst:
            video=dst.add_stream_from_template(v)
            sound=dst.add_stream_from_template(audio)
            video.time_base=v.time_base;sound.time_base=audio.time_base
            i=0
            for packet in a.demux(v,audio):
                if not packet.size:continue
                if packet.stream.type=='audio':
                    packet.stream=sound
                else:
                    assert packet.dts==(i-2)*1000
                    if i>=180:
                        insert=next(other)
                        if not selftest:
                            insert.dts+=180000;insert.pts+=180000
                        if i==180 or (i==353 and keep_last):
                            assert insert.is_keyframe and packet.is_keyframe and packet.pts==i*1000 and insert.pts==i*1000
                        if i<353 or not keep_last:
                            assert insert.dts==packet.dts
                            packet=insert
                    packet.stream=video
                    i+=1
                dst.mux(packet)
            assert i==360 and next(other,None) is None
    if selftest:out.seek(0)
def write(tag,selftest=False):
    spec=read(G/f'render-{tag}.json')
    old=G/spec['source'];shot=G/spec['insert'];target=G/spec['output']
    keep=not tag.startswith('draft')
    if selftest:
        f=io.BytesIO();stitch(old,old,f,keep,True)
        assert same_pictures(media_packets(old,'video'),media_packets(f,'video'))
        f.seek(0)
        assert same_pictures(media_packets(old,'audio'),media_packets(f,'audio'))
        print(tag,'GOP-boundary round trip passed')
        return
    work=Q/tag
    candidate=work/'ready.mp4'
    stitch(old,shot,candidate,keep)
    a=media_packets(old,'video');d=media_packets(candidate,'video');b=media_packets(shot,'video')
    assert len(a)==len(d)==360 and len(b)==180
    assert same_pictures(a[:180],d[:180])
    assert same_pictures(media_packets(old,'audio'),media_packets(candidate,'audio'))
    if keep:assert same_pictures(a[353:],d[353:])
    assert sorted(x[0] for x in d)==list(range(0,360000,1000))
    assert all(d[180+i][3]==b[i][3] for i in range(173 if keep else 180))
    assert d[180][4] and d[180][0]==180000
    facts={'source':old.name,'replacement':shot.name,'output':target.name,'total_video_packets':360,'first_replaced_frame':180,'original_packets_preserved_at_start':180,'original_packets_preserved_at_end':7 if keep else 0,'unchanged_AAC_packets':len(media_packets(old,'audio')),'start_and_sound_bit_exact':True}
    (work/'splice.json').write_text(json.dumps(facts,ensure_ascii=False,indent=2),encoding='utf8')
    print(tag,'candidate ready for decode validation',candidate.name,facts)
def finish(tag):
    spec=read(G/f'render-{tag}.json');candidate=Q/tag/'ready.mp4';dest=G/spec['output']
    info=read(Q/tag/'validation.json')
    with candidate.open('rb') as f:digest=hashlib.file_digest(f,'sha256').hexdigest()
    assert info['passed'] and all(info['checks'].values()) and info['sha256']==digest
    dest.parent.mkdir(exist_ok=True,parents=True)
    if dest.is_file():
        saved=Q/tag/'archive';saved.mkdir(exist_ok=True)
        backup=saved/(dest.stem+'-'+str(dest.stat().st_mtime_ns)+'.mp4')
        dest.replace(backup)
    candidate.replace(dest)
    original=str(candidate)
    report=json.dumps(info,ensure_ascii=False,indent=2).replace(json.dumps(original,ensure_ascii=False),json.dumps(str(dest),ensure_ascii=False))
    (Q/tag/'validation.json').write_text(report,encoding='utf8')
    (Q/tag/'sha256.txt').write_text(digest+'  '+dest.name+'\n',encoding='utf8')
    print('Published locally',dest.name)
if __name__=='__main__':
    if '--finish' in sys.argv:finish(sys.argv[1])
    else:write(sys.argv[1],'--self-test' in sys.argv)

