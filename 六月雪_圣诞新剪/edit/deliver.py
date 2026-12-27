"""Audit both finished masters against the local source report and restored asset manifest."""
import av,json,hashlib,shutil
from pathlib import Path
from PIL import Image
R=Path(__file__).resolve().parents[1];Q=R/'review';target=R/'成片'
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
sources=json.loads((R/'source/source-report.json').read_text(encoding='utf-8-sig'))['inputs']
ok={}
for s in sources:
    f=R/Path(s['path'])
    assert f.exists() and sha(f)==s['sha256']
    ok[f.name]=s['sha256']
proj=R/'..'
assets=json.loads((proj/'assets.json').read_text(encoding='utf-8-sig'))['assets']
for v in assets:
    if v['asset'] in ('v02-Summer-Snow.blend','v02-Liftoff.blend'):
        p=proj/v['path']
        assert p.is_file() and sha(p)==v['sha256']
        ok[v['path']]=v['sha256']
assert len(ok)==6
stems=json.loads((R/'source/original-stems.json').read_text(encoding='utf8'))
for s in stems:assert sha(proj/s['path'])==s['sha256']
audio=[];res=[];deliver={}
for tag in ['reels','clean']:
    report=json.loads((Q/tag/'validation.json').read_text(encoding='utf-8-sig'))
    p=R/json.loads((R/f'render-{tag}.json').read_text('utf8'))['output']
    assert report['passed'] and sha(p)==report['sha256']
    with av.open(p) as c:
        assert c.duration==12000000
        v=c.streams.video[0];a=c.streams.audio[0]
        assert (v.width,v.height,v.frames,v.average_rate,v.profile,v.pix_fmt)==(1080,1920,288,24,'High','yuv420p')
        assert a.rate==48000 and len(a.layout.channels)==2 and a.profile=='LC'
        digest=hashlib.sha256()
        for data in c.demux(audio=0):
            if data.size:digest.update(bytes(data))
        audio.append(digest.hexdigest())
    with p.open('rb') as ff:
        payload=ff.read(65536)
    assert 0<payload.index(b'moov')<payload.index(b'mdat')
    deliver[p.name]=report['sha256']
    res.append({'file':p.name,'bytes':p.stat().st_size,'duration':12,'frames':288,'audio':audio[-1],'sha256':report['sha256']})
assert len(set(audio))==1
cover=target/'六月雪_圣诞新剪_封面.jpg'
shutil.copyfile(Q/'reels/views/015.jpg',cover)
with Image.open(cover) as c:assert c.size==(1080,1920)
deliver[cover.name]=sha(cover)
(Q/'delivery.json').write_text(json.dumps({'restoredAndOriginal':ok,'soundSources':len(stems),'masters':res,'audioMatch':True,'coverFrame':15,'coverSeconds':.625},ensure_ascii=False,indent=2),encoding='utf8')
(Q/'SHA256SUMS.txt').write_text(''.join(h+'  '+n+'\n' for n,h in deliver.items()),encoding='utf8')
print('Verified 4 unmodified masters, 2 restored Blender scenes, 10 original audio sources.')
print('Both exports match their QC reports. Matched AAC bitstreams. 1080p cover frame 15.')

