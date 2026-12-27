"""The editable timeline uses the previous master as a lossless source for the intro and audio."""
from pathlib import Path
import json
G=Path(__file__).resolve().parents[1];F=G.parent
def read(p):return json.loads(p.read_text('utf-8-sig'))
def write(p,v):p.write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
p=read(F/'editorial-plan.json')
p['brief'].update(purpose='只修 7.5 秒之后画面右前腿。松爪后不横扫眼睛或口器，前足从胸侧弯曲回收，爪尖稍后蜷起。保持前 180 帧和两条原版的全程音轨。')
p['sources']=[dict(id=k,path=f'source/source-report.json#inputs[{i}]',role=text) for i,(k,text) in enumerate([('base','前足修正版，无字幕。'),('baseTitle','前足修正版，开场两行白字。'),('river','离塔原始摄影机与 1080p 原片。'),('audio','原声开场及音乐混音，检查入点用。')])]
p['sources'].append(dict(id='scene',path='../../../../../动作_v02/三维工程/离塔.blend',role='本地原始三维场景、灯光、镜头、雪和其余五条腿。'))
p['tracks']=[
 dict(name='V1',start=0,endExclusive=180,source=['base','baseTitle'],contents='每版原样保留 7.5 秒前的画面。'),
 dict(name='V2',start=180,endExclusive=360,source='river',srcInterval=[303,483],contents='重算右前腿和四个爪尖的关节旋转。头部、胸部、翅膀、其余腿的动作与上一版一致。'),
 dict(name='A1',start=0,endExclusive=720000,source=['base','baseTitle'],contents='AAC 整段复制。保留原录音，音乐从第三秒开始。')]
p['retake']=dict(source='离塔.blend',frame_offset=123,positions='work/rig-C.npz',solver='edit/kinetics.py',rig='edit/motion.py',color='edit/grade.py',composite='edit/flight.py',cache='work/fixed',screen_direction='画面右侧，原始前足代号 E')
p['review']=['首尾、7.5 秒离塔切镜、8.5 至 10.5 秒正面振翅、12 秒腹下仰视和前爪离画时检查。','对照中足与前足、眼睛与前足投影，检查接头和爪尖，不穿过口器。','核验头 180 帧逐包一致，音轨逐包一致，成片各 360 帧，15 秒，两版使用同一段飞行。']
write(G/'editorial-plan.json',p)
for mode,base in [('draft','draft'),('print','reels')]:
    spec=read(F/f'render-{base}.json')
    spec.pop('audio',None);spec.pop('audio_map',None)
    spec['inputs']=['work/release.nut','work/flight.nut']
    spec['output']=f'work/{mode}-flight.mp4';spec['work_dir']=f'review/{mode}-flight'
    spec['filtergraph']=f'filtergraphs/{mode}-flight.ffgraph'
    args=spec['video']['args']
    args[args.index('-force_key_frames')+1]='0,1.9583333333,3.2916666667,5.25,7.2083333333'
    spec['validation']={k:v for k,v in spec['validation'].items() if k not in ['lufs','true_peak','loudness_range']}
    spec['validation']['duration']=7.5
    graph=(F/f'filtergraphs/{base}.ffgraph').read_text('utf-8-sig')
    graph=graph.split('[1:a]')[0].strip().rstrip(';')+'\n'
    head='[0:v]settb=1/24,setpts=N,format=rgb24[v0];\n[1:v]trim=start_frame=24,settb=1/24,setpts=N,format=rgb24[v1];\n[v0][v1]concat=n=2:v=1:a=0,settb=1/24,setpts=N[stack];\n'
    graph=head+graph.split('[stack];\n',1)[1]
    (G/spec['filtergraph']).write_text(graph,encoding='utf8')
    write(G/f'encode-{mode}.json',spec)
for tag,txt in [('draft',False),('draft-text',True),('reels',False),('text',True)]:
    base=read(F/f'render-{tag}.json')
    filename=base['output'].replace('前足修正','飞行修正')
    plan={'version':1,'source':'../'+base['output'],'insert':'work/'+('draft' if tag.startswith('draft') else 'print')+'-flight.mp4','start':180,'endExclusive':360,'output':filename,'method':'edit/mux.py','video':base['video'],'validation':base['validation'],'audio':'copy'}
    write(G/f'render-{tag}.json',plan)
    (G/'review'/tag).mkdir(exist_ok=True,parents=True)
print('Two inputs, two full-length drafts, two deliverables')

