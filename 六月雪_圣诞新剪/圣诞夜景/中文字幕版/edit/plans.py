"""Prepare the edit plan for the Chinese caption. All paths resolve relative to this edition."""
from pathlib import Path
import json
M=Path(__file__).resolve().parents[1];L=M.parent;R=L.parent
def read(path):return json.loads(path.read_text(encoding='utf-8-sig'))
def save(path,data):path.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
title=read(M/'edit/zh.json')
caption=title['title']
assert caption=='原来圣诞节下的雪，都是它的头皮屑'
src=read(M/'source/source-report.json')
d=read(L/'editorial-plan.json')
d['brief']=dict(audience='中文社媒竖屏',purpose='首帧完整呈现中文配文，保留白蛾、节日夜景、落雪与原混音。',subtitle=caption,delivery='中文字幕与原有声音。此版本无新增旁白。')
d['delivery']['editions']=['圣诞夜景 · 中文字幕']
d['sourceReport']='source/source-report.json'
d['sources']=[dict(name=src['inputs'][0]['path'],role='英文参考版，只参考构图、节奏与响度'),dict(name='../compose.py',role='重建原始 288 帧未上字幕的圣诞夜景画面，保持与英文版相同场景和机位'),dict(name=src['inputs'][1]['path'],role='原版的音乐和振翅、风雪声，48 kHz 24 bit'),dict(name='edit/zh-open.png',role='中文标题及其透明度')]
d['outputBeats'][0]['action']='首帧显示完整一句“'+caption+'”'
d['tracks']=[q for q in d['tracks'] if not q['name'].startswith('A') and q['name']!='V3']
d['tracks']+=[dict(name='V3',contents='逗号后换行，两行同时出现，最后三个字用淡金色。第 96 帧开始淡出，第 104 帧消失。'),dict(name='A1',contents='直接沿用原版立体声混音的 576000 个采样帧。')]
d['synchronization']=['输出第 0 帧至第 287 帧，24 帧每秒，序号从零起算。','第 108 帧切至江面。字幕退场和切镜之间保留 4 帧无字画面。','两段音乐与音效已在原始 12 秒混音中完成，在全片时间轴零点开始放音。']
save(M/'editorial-plan.json',d)
for k in ('draft','reels'):
    a=read(L/f'render-{k}.json')
    a['inputs']=['work/christmas.nut','../../work/bells_and_air.wav','edit/zh-open.png']
    graph=(L/a['filtergraph']).resolve().read_text(encoding='utf-8-sig')
    a['filtergraph']=f'filtergraphs/{k}.ffgraph'
    (M/a['filtergraph']).write_text(graph,encoding='utf-8')
    a['output']='成片/六月雪_圣诞夜景_中文字幕_1080p.mp4' if k=='reels' else 'review/draft.mp4'
    save(M/f'render-{k}.json',a)
    print(a['output'])

