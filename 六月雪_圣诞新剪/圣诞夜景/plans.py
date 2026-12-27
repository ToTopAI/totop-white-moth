"""Keep all outputs of the prior one-sentence cut read-only."""
from pathlib import Path
import json
here=Path(__file__).resolve().parent
base=here.parent
def load(name):
    return json.loads((base/name).read_text(encoding='utf-8-sig'))
def write(name,obj):
    (here/name).write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
for sub in ('review','work','成片'):(here/sub).mkdir(exist_ok=True)
a=load('editorial-plan-oneline.json')
a['brief']['purpose']='在保留一句话版的基础上，明确圣诞夜的城市环境。开头让屋顶圣诞树和街灯托起白蛾，远景用暖色岸灯、渡轮和水中倒影延续节日气氛。'
a['brief']['mustKeep']+=['旧的一句话版文件和封面保持原样','相同字幕、时间轴、白蛾动作、降雪节奏和音频混音']
a['delivery']['editions']=['圣诞夜景 · 英文一句话']
a['sources']+=[dict(name='圣诞树_屋顶.blend',role='近景的星顶树、枝叶、挂球、微型灯和树座'),dict(name='work/quay.npz, work/terrace.npz, work/roofs[A,C].json',role='两机位的楼体和设备遮挡、渡轮位置与水面高度'),dict(name='../work/bells_and_air.wav',role='直接沿用一句话版的 12 秒立体声混音')]
a['sourceReport']='../source/source-report.json'
a['tracks'].insert(1,dict(name='V1.1',contents='跟随原始摄影机的灯饰、屋顶树、檐口和渡轮，湿屋面与水面受光后叠回飘雪。'))
a['selects'][0]['purpose']+='。树顶避开字幕，车流上方的灯沿街道延伸。'
a['selects'][1]['purpose']+='。船舷灯随船移动，江岸灯光在水中跟随原有波形。'
write('editorial-plan.json',a)
for t,k,dest in [('draft','oneline-draft','review/draft.mp4'),('reels','oneline','成片/六月雪_圣诞夜景_1080p.mp4')]:
    a=load(f'render-{k}.json')
    a['inputs']=['work/christmas.nut','../work/bells_and_air.wav','../edit/type/en-oneline.png']
    a['filtergraph']='../'+a['filtergraph']
    a['work_dir']=f'review/{t}'
    a['output']=dest
    write(f'render-{t}.json',a)

