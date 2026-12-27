"""Recover just the original score, scene stems and foley using the signed-off asset manifest."""
import io, zipfile, json, hashlib, sys, soundfile as sf
from pathlib import Path
root=Path(__file__).resolve().parents[1]
snap=root/'..'
index=json.loads((snap/'assets.json').read_text(encoding='utf-8-sig'))
p=next(v for v in index['assets'] if v['asset']=='Sound-Sources.zip')
src=root/'work'/p['asset']
assert hashlib.sha256(src.read_bytes()).hexdigest()==p['sha256']
wanted={'Jingle_Bells_1888','June_Snow_Mix','Liftoff_Mix','downdraft','draught','powder','flick','windwall','rooftop','drips'}
report=[]
with zipfile.ZipFile(src) as z:
 for n in z.namelist():
  path=Path(n)
  if ('动作_v02' not in n or path.suffix!='.wav' or path.stem not in wanted):continue
  b=z.read(n); digest=hashlib.sha256(b).hexdigest()
  assert digest==p['members'][n]['sha256']
  info=sf.info(io.BytesIO(b))
  out=(snap/n).resolve()
  assert out.is_relative_to(snap.resolve())
  out.parent.mkdir(parents=True,exist_ok=True)
  if not out.exists():out.write_bytes(b)
  assert hashlib.sha256(out.read_bytes()).hexdigest()==digest
  report.append(dict(path=n,sha256=digest,frames=info.frames,channels=info.channels,sampleRate=info.samplerate))
assert {Path(r["path"]).stem for r in report}==wanted
(root/'source/original-stems.json').write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding='utf-8')
print('Extracted and verified',len(report),'original audio sources.')

