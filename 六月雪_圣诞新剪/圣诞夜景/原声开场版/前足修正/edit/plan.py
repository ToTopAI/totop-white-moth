"""Recreate the two print specifications without modifying previous masters or soundtrack."""
from pathlib import Path
import json
D=Path(__file__).resolve().parent;F=D.parent;M=F.parent
def read(n):return json.loads(n.read_text(encoding='utf-8-sig'))
def save(p,j):p.write_text(json.dumps(j,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
for sub in ('filtergraphs','成片','review'):(F/sub).mkdir(exist_ok=True)
for tag in ('draft','draft-text','reels','text'):
    spec=read(M/f'render-{tag}.json')
    spec['inputs']=['work/master.nut','../work/mix.wav']
    if tag.endswith('text'):spec['inputs'].append('../edit/speech.png')
    spec['output']=spec['output'].replace('原声开场','前足修正')
    fp=spec['filtergraph']
    old=(M/fp).read_text(encoding='utf-8-sig')
    _,post=old.split('fps=fps=24:round=near[stack];\n')
    new='[0:v]settb=1/24,setpts=N,format=rgb24[stack];\n'+post.replace('[3:v]','[2:v]').replace('[2:a]','[1:a]')
    (F/fp).write_text(new,encoding='utf-8')
    save(F/f'render-{tag}.json',spec)
p=read(M/'editorial-plan.json')
p['brief'].update(purpose='修正画面右侧前足。保持原有塔顶落点，振翅时关节自然屈伸，中足和前足轮廓分开。保留原声、字幕选项、镜头节奏和整体色调。')
p['sources']=[
 {'id':'A','path':'source/source-report.json#inputs[3]','role':'《六月雪》原始画面和同一台相机。帧号从零开始。'},
 {'id':'R','path':'source/source-report.json#inputs[4]','role':'《离塔》远景。爪尖按原时机松开，前足随升空收起。'},
 {'id':'mic','path':'../work/mix.wav','role':'已完成降噪的用户原声。使用混音前 144000 个采样。'},
 {'id':'C','path':'../work/mix.wav','role':'原有音乐与环境声，使用混音后 576000 个采样。'},
 {'id':'3D','path':'../../../../动作_v02/三维工程','role':'保留原几何、摄影机与灯光，加载修正动作，重新渲染受影响区域。'},
 {'id':'title','path':'../edit/speech.png','role':'字幕版原两行开场字卡。'},
 {'id':'comparison','path':'../成片','role':'修正前原声版两条成片，用于比对画面和音频。'}
]
p['tracks'][0]['shots'][2:]=[
 {'ID':'03','start':72,'endExclusive':180,'src':'A','srcInterval':[468,576],'framing':'承重期间四个爪尖锁定在画面右侧带星星的楼顶。'},
 {'ID':'04','start':180,'endExclusive':360,'src':'R','srcInterval':[303,483],'framing':'江面远景。开头 27 帧重算离塔动作，然后回归原升空动作。'}]
p['retake']={'sourceIndices':'zero based inclusive','frames_A':[432,575],'frames_R':[303,329],'actions':['edit/前足动作.blend','edit/离塔前足动作.blend'],'driver':'edit/locked.py','solver':['edit/stance.py','edit/release.py','edit/resolve.py'],'look':['edit/plate.py','edit/picture.py'],'tests':['review/final-rig-check.json','review/flight-rig-check.json'],'shotNote':'开场 36 帧复用主镜头的另一段取景。3D 区域先匹配原片空气透视并合成，再叠加城市灯饰、屋顶冷暖反光与雪。'}
p['review'][:0]=['检查站立和下拍时前足剪影、四个钩爪落点、悬空中足的遮挡。','核对第 180 帧离塔切换和第 207 帧动作衔接，比较修正前后两版音轨。']
save(F/'editorial-plan.json',p)
print('plans and print specifications saved')
