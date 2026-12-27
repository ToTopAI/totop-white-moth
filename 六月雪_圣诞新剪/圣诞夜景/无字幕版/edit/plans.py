from pathlib import Path
import json
B=Path(__file__).resolve().parents[1]
L=B.parent
def load(path):return json.loads(path.read_text(encoding='utf-8-sig'))
def write(name,x):(B/name).write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
def src():
    f='work/christmas.nut'
    if (B/f).is_file():return f
    return '../中文字幕版/'+f
proj=load(L/'editorial-plan.json')
proj['brief']=dict(audience='竖屏短视频',purpose='无字幕，原版夜景和同一条 12 秒原始混音，无旁白。')
proj['sourceReport']='../中文字幕版/source/source-report.json'
proj['sources']=[dict(name='edit/clean.py',role='从圣诞夜景的三维场景和无字合成图层生成 288 帧干净画面'),dict(name='../../work/bells_and_air.wav',role='原本的圣诞音乐、振翅和风雪声')]
proj['delivery']['editions']=['圣诞夜景 · 无字幕']
proj['tracks']=[x for x in proj['tracks'] if x['name'] in ('V1','V1.1','V2')]+[dict(name='A1',contents='片头至片尾直通原版混音')]
proj['outputBeats']=[x for x in proj['outputBeats'] if x['at'] not in (0,4)]
proj['synchronization']=['1080 × 1920，24 帧每秒，零起始第 108 帧切至江面，不叠加文字或标题。','原版立体声混音从源文件零点开始，时长 576000 个采样帧。']
write('editorial-plan.json',proj)
for tag in ['draft','reels']:
    a=load(L/f'render-{tag}.json')
    a['inputs']=[src(),'../../work/bells_and_air.wav']
    a['output']='成片/六月雪_圣诞夜景_无字幕_1080p.mp4' if tag=='reels' else 'review/draft.mp4'
    w=a['video']['width'];h=a['video']['height']
    a['filtergraph']=f'filtergraphs/{tag}.ffgraph'
    graph=f"""[0:v]settb=1/24,setpts=N,format=rgb24,scale={w}:{h}:flags=lanczos+accurate_rnd+full_chroma_int:in_range=full:out_range=tv:out_color_matrix=bt709,format=yuv420p,setsar=1,setparams=range=limited:colorspace=bt709:color_primaries=bt709:color_trc=bt709[vout];
[1:a]aresample=48000,atrim=start_sample=0:end_sample=576000,asetpts=PTS-STARTPTS[aout]
"""
    (B/a['filtergraph']).write_text(graph,encoding='utf-8')
    assert all((B/n).is_file() for n in a['inputs'])
    write(f'render-{tag}.json',a)
    print(a['output'])

