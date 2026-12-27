"""Edit note with links to the camera negative, the rig change and the real delivery validation."""
from pathlib import Path
import json,re
G=Path(__file__).resolve().parents[1];Q=G/'review'
def read(p):return json.loads(p.read_text(encoding='utf8'))
r=read(Q/'final.json');a=r['reels'];b=r['text'];arm=r['blender']
doc=fr"""# 六月雪 · 离塔后的右前腿

[无字幕版](成片/{a['name']})　[开场字幕版](成片/{b['name']})　[动作对照](review/飞行右前腿_动态对照.mp4)　[对照图](review/飞行右前腿_动态对照.jpg)

## 画面

本次调整从第 180 帧、7.5 秒切到江面时开始。旧动作让画面右侧的前腿在离塔后折到两眼之间，随后贴住口器，仰视时又与身体重叠。新动作保留离塔时的爪尖位置，关节先向外抬起，腕部随身体上升向胸侧收回，四个趾钩稍后合拢。前腿一直检查到完全出画。

原摄影机、身体、翅膀和另外五条腿沿用前一版。分段调整右前腿骨节的三维旋转和趾钩开合，使用全分辨率 Cycles 渲染、原运动模糊与景深。根据深度重算遮挡和雪粒，保留同一套城市灯光和调色。全程在本机制作，未调用视频生成模型。

起飞时翅和足动作的先后关系参考了[蛾类起跳的高速摄影研究](https://pubmed.ncbi.nlm.nih.gov/25883381/)。具体的右前足轨迹按这只巨型白蛾的骨架、塔顶位置和镜头视角设计。

## 检查

| 整片 | 结果 |
| --- | --- |
| 格式 | 1080 × 1920，24 帧/秒，15 秒，360 帧，H.264 High，BT.709 |
| 开头 | 每版的前 180 帧分别与自己的上一版比对，视频包及解码像素逐帧一致 |
| 声音 | AAC 48 kHz 双声道，所有音频包和时间戳与上一版一致。原声在前，音乐于 3 秒进入 |
| 无字幕 | {a['LUFS']:.2f} LUFS，真峰值 {a['dBTP']:.2f} dBTP |
| 开场字幕 | {b['LUFS']:.2f} LUFS，真峰值 {b['dBTP']:.2f} dBTP |
| 关节 | 在 Blender 中检查了 {arm['frame_and_subframe_positions']} 个整帧及半帧位置，最大骨节长度变化小于 0.001 场景单位 |
| 遮挡 | 右前腿外侧转折点始终在右眼外侧，投影最小横向间隔约 {r['minimum_horizontal_offset_of_elbow_from_right_eye_px']:.0f} 像素。检查了离塔、正脸、仰视和前爪出画 |
| 版本 | [上一次修正的两条片](../成片)和原始场景均保留 |

- [原始素材报告](source/source-report.json) · [剪辑计划](editorial-plan.json) · [最终比对](review/final.json) · [SHA-256](review/delivery-sha256.txt)
- [无字幕小样](review/draft.mp4) · [开场字幕小样](review/draft-text.mp4) · [整片抽帧](review/reels/views/contact.jpg)
- [离塔切点](review/reels/views/river.jpg) · [抬腿](review/reels/views/release.jpg) · [正面姿态](review/reels/views/eyes.jpg) · [从镜头上方飞过](review/reels/views/passage.jpg)
- [三维测量](review/rig-validation.json) · [投影数据](review/poses-glide.json) · [离塔第一秒的合成边缘](review/color-release.json) · [后续合成边缘](review/color-seam.json)
- 无字幕版　[拼接设置](render-reels.json) · [原始数据比对](review/reels/splice.json) · [解码验证](review/reels/validation.json)
- 开场字幕版　[拼接设置](render-text.json) · [原始数据比对](review/text/splice.json) · [解码验证](review/text/validation.json)
- 飞行段　[编码方案](encode-print.json) · [FFmpeg 命令](review/print-flight/render-command.txt) · [验证](review/print-flight/validation.json)

## 三维文件

[离塔场景](../../../../../动作_v02/三维工程/离塔.blend)与[修正动作库](edit/离塔_右前腿与爪尖.blend)分开保存。[场景脚本](edit/scene.py)可在原场景中加载这次的动作，不会自动保存或覆盖。按剪辑的零起算帧号，整片第 180 帧对应原始离塔镜头第 303 帧，在 Blender 时间轴中为 304。

[动作求解](edit/kinetics.py) · [绑定和渲染](edit/motion.py) · [色彩与深度](edit/grade.py) · [合成](edit/flight.py) · [镜头生成](edit/combine.py) · [原片拼接](edit/mux.py) · [逐帧核验](edit/check-final.py)

工作目录为本说明所在目录。保留了调色后的局部画面与深度缓存，可以直接重建飞行段。第一秒单独保存在 release 目录，余下内容使用 fixed 目录。需要原有本机 Python 环境和上级工程。

```powershell
$wb = $env:VIDEO_WORKBENCH
# FFmpeg and FFprobe must be on PATH.
$env:PYTHONUTF8 = '1'
python edit\combine.py
python edit\combine.py --release
python edit\plan.py
python $wb render-ffmpeg encode-print.json
foreach ($item in @('reels','text')) {{
    python edit\mux.py $item
    python $wb validate "review\$item\ready.mp4" --report "review\$item\validation.json" --width 1080 --height 1920 --fps 24 --duration 15 --video-streams 1 --audio-streams 1 --audio-rate 48000 --codec h264 --pixel-format yuv420p --lufs -16 --true-peak -1.3
    if ($LASTEXITCODE) {{ throw '验证未通过' }}
    python edit\mux.py $item --finish
    python edit\check.py $item
}}
python edit\check-final.py
```
"""
for link in re.findall(r'\]\(([^)]+)\)',doc):
    if not link.startswith('https://'):assert (G/link).exists(),link
(G/'飞行修正与核验.md').write_text(doc,encoding='utf8')
print('Notes ready. Links checked.')

