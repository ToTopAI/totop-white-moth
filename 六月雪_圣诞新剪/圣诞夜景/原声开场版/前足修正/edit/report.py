"""Link the scene amendment, the review images and the validated prints."""
from pathlib import Path
import json
F=Path(__file__).resolve().parents[1];Q=F/'review'
def load(f):return json.loads((Q/f).read_text(encoding='utf-8'))
d=load('final-check.json')
rig=load('pose-impact.json')
main=d['reels'];title=d['text']
doc=fr"""# 六月雪 · 右前足修正

[无字幕成片](成片/{main['name']})　[开场字幕成片](成片/{title['name']})  
[原速与半速对照](review/前足动态对比.mp4)　[开场同帧对照](review/前足对比.jpg)　[全景抓握](review/wide-motion.jpg)　[离塔对照](review/release-pairs.jpg)

## 这次改了什么

白蛾落在两座楼之间时，画面右侧的前足往外斜，后面的中足也和它重叠。现在前足从上方扣住星形灯饰上方的楼沿，中足向胸腹下方错开。身体仍然随翅膀起伏。切到江面远景后，前足沿原有升空轨迹收起。成片第 207 帧起沿用原有的远景动作。

- 在原 Blender 工程中解算关节旋转，保留骨节长度和原来四个爪尖的位置。近景下段相对竖直方向的倾角中位数从 {rig['final']['original_median_inclination']:.1f}° 调到 {rig['final']['new_median_inclination']:.1f}°。在 144 个整帧和 143 个半帧位置上，四个爪尖相对楼沿的位移均为零。
- 重渲 144 帧落爪动作和 27 帧离塔动作的受影响区域。按原镜头的景深、运动模糊、雾和光线合成，更新雪粒遮挡。保留原取景、剪辑点、雪景及灯饰。开头近景放大取自同一段振翅动作。
- 两个版本与各自原版的音频数据逐包相同。前 3 秒仅有用户录音，音乐从第 144000 个采样开始。开场字幕版沿用原来的字卡和淡出时间。按相机投影检查，右前爪四个爪尖与字幕实字的最近距离约为 22 像素。
- 两条原声旧版和原始场景均保留。仅做本地三维动画调整、渲染和剪辑。

## 成片核验

| 文件 | 分辨率 | 帧率 | 时长 | 音频 | 综合响度 | 真峰值 |
| --- | --- | --- | --- | --- | --- | --- |
| 无字幕 | 1080 × 1920 | 24 fps | 15 秒 | AAC 48 kHz 双声道 | {main['LUFS']:.1f} LUFS | {main['dBTP']:.1f} dBTP |
| 开场字幕 | 1080 × 1920 | 24 fps | 15 秒 | AAC 48 kHz 双声道 | {title['LUFS']:.1f} LUFS | {title['dBTP']:.1f} dBTP |

整片各 360 帧，H.264 High、BT.709。检查了完整解码、时间戳、音频边界、无意定帧、字幕范围、源文件校验值和镜头衔接。

- [素材报告](source/source-report.json) · [时间线](editorial-plan.json) · [逐帧核验](review/final-check.json) · [成片 SHA-256](review/delivery-sha256.txt)
- [落爪测量](review/final-rig-check.json) · [离塔测量](review/flight-rig-check.json) · [关节与相邻足间距](review/pose-impact.json) · [开场字卡与右前爪的间距](review/right-title-gap.json)
- [无字幕审片](review/draft.mp4) · [开场字幕审片](review/draft-text.mp4) · [全片抽帧](review/reels/views/contact.jpg)
- [首个切镜](review/reels/views/cut.jpg) · [开场字幕淡出与音乐切入](review/text/views/cue.jpg) · [转场](review/reels/views/river.jpg) · [收足](review/reels/views/release.jpg) · [回到原有飞行动作](review/reels/views/merge.jpg)
- 无字幕版　[输出设置](render-reels.json) · [编码命令](review/reels/render-command.txt) · [验证报告](review/reels/validation.json)
- 开场字幕版　[输出设置](render-text.json) · [编码命令](review/text/render-command.txt) · [验证报告](review/text/validation.json)

## 三维修改

[落爪动作](edit/前足动作.blend) 和 [离塔动作](edit/离塔前足动作.blend) 是动作库。完整几何和材质仍在[原场景](../../../../动作_v02/三维工程)。由 [场景加载脚本](edit/open-preview.py) 加入动作、爪部约束和局部补光，默认不保存原工程。仅预览对应镜头的时间范围。

[落爪求解](edit/stance.py) · [快门内插](edit/resolve.py) · [离塔求解](edit/release.py) · [渲染脚本](edit/locked.py) · [景深和雾](edit/plate.py) · [合成脚本](edit/picture.py)

下方是本地工程中用过的主要命令。帧号以成片和零起算的素材帧号记录，脚本会换算成 Blender 帧号。工作目录为本文所在目录，需要原场景、上级的原声混音和灯饰资产、Blender 5.2、Python 环境以及本机 FFmpeg。交付文件可直接播放。

已清理本次试渲、临时 EXR 和编码中间文件，共约 2.53 GB。171 帧已调色画面和深度缓存仍在 work/fixed。只重新编码时，先用 python edit/picture.py 重建 work/master.nut 即可，无需再次渲染。若改变动作，需另存新缓存，以免误用原先的调色结果。

```powershell
$bl = 'C:\Program Files\Blender Foundation\Blender 5.2\blender.exe'
$scenes = '..\..\..\..\动作_v02\三维工程'
$wb = $env:VIDEO_WORKBENCH
# FFmpeg and FFprobe must be on PATH.
$env:PYTHONUTF8 = '1'
$env:OPENCV_IO_ENABLE_OPENEXR = '1'
& $bl -b --factory-startup --offline-mode --disable-autoexec "$scenes\六月雪.blend" --python-exit-code 17 --python edit\locked.py -- --take final --frames 432:575 --samples 144 --region patch --out fixed --skip
python edit\plate.py final 432:575
& $bl -b --factory-startup --offline-mode --disable-autoexec "$scenes\离塔.blend" --python-exit-code 17 --python edit\locked.py -- --take flight --frames 303:329 --samples 144 --region patch --out fixed --skip
python edit\plate.py flight 303:329
python edit\picture.py --proof
python edit\plan.py
python $wb render-ffmpeg render-reels.json
python $wb render-ffmpeg render-text.json
python edit\check.py reels text
python edit\verify.py
```
"""
import re
for s in re.findall(r'\]\(([^)]+)\)',doc):
    assert (F/s).exists(),s
(F/'剪辑与核验.md').write_text(doc,encoding='utf-8')
print('Links verified',len(re.findall(r'\]\(([^)]+)\)',doc)))

