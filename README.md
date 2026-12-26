# 白蛾 · The White Moth

一只白蛾落在雨后的双塔上。街口的白点像雪，沿江的列车从一颗巨大的眼斑前驶过。等它飞过江面，渡轮先动，岸上的人稍晚才听见风。

三条独立的 9∶16 短片，另有《六月雪》圣诞配乐版。四个成片均为 1080 × 1920、24 fps、H.264、48 kHz 立体声。无旁白、无字幕。

| 影片 | 机位 | 时长 | 1080P 成片 |
| --- | --- | ---: | --- |
| 六月雪 · Summer Snow | 雨后设备层露台 | 24 秒 | [原声版](https://github.com/ToTopAI/totop-white-moth/releases/download/v2.0.0/Summer-Snow-1080p.mp4) |
| 六月雪 · Jingle Bells | 同一画面，保留水滴、扣爪与扑翅声 | 24 秒 | [圣诞版](https://github.com/ToTopAI/totop-white-moth/releases/download/v2.0.0/Summer-Snow-Christmas-1080p.mp4) |
| 对视 · The False Eye | 临江高架列车 | 18 秒 | [原声版](https://github.com/ToTopAI/totop-white-moth/releases/download/v2.0.0/The-False-Eye-1080p.mp4) |
| 离塔 · Liftoff | 对岸江堤 | 24 秒 | [原声版](https://github.com/ToTopAI/totop-white-moth/releases/download/v2.0.0/Liftoff-1080p.mp4) |

[新旧同机位并排对照 · 66 秒](https://github.com/ToTopAI/totop-white-moth/releases/download/v2.0.0/White-Moth-Comparison.mp4)　·　[全部附件](https://github.com/ToTopAI/totop-white-moth/releases/tag/v2.0.0)

## 复用模型

[白蛾绑定模型](https://github.com/ToTopAI/totop-white-moth/releases/download/v2.0.0/v02-White-Moth-Rig.blend) 和三份场景可以用 Blender 5.2 LTS 直接打开。模型的贴图已内嵌。只需要角色时，使用「文件 → 追加 → Collection」，选择名称含 Arctia nivis 的顶层集合。

- [六月雪场景](https://github.com/ToTopAI/totop-white-moth/releases/download/v2.0.0/v02-Summer-Snow.blend)
- [对视场景](https://github.com/ToTopAI/totop-white-moth/releases/download/v2.0.0/v02-The-False-Eye.blend)
- [离塔场景](https://github.com/ToTopAI/totop-white-moth/releases/download/v2.0.0/v02-Liftoff.blend)

## 还原工程

仓库保存两代源码、着色器、剧本、概念图、贴图和制作说明。Blender 文件、影片和素材包放在同一版本的 GitHub Release 中。以下命令在仓库根目录运行，需要 Python 3.12。脚本只下载缺失的附件，并校验 SHA-256，已有文件若内容不同，会停止并提示。

~~~sh
python tools/restore.py
~~~

可以只运行 `python tools/restore.py --list` 查看清单。手动下载附件后，使用 `python tools/restore.py --from-dir /path/to/assets` 离线还原。已还原的工程可以用 `python tools/restore.py --check` 核对。逐帧缓存、第三方运行环境、登录信息及重复的临时副本未打包。

| 位置 | 内容 |
| --- | --- |
| [策划](策划) | 概念图、三个剧本、修订稿、场景设计与发布文案 |
| [动作_v02](动作_v02) | 当前三部曲和圣诞版，场景脚本、混音与核验程序 |
| [六月雪_v01](六月雪_v01) | 早期版本和从头构建场景所需的基础素材 |
| [制作说明](动作_v02/三维工程/再制作.md) | 绑定、灯光、运动、渲染与调色流程 |
| [版本文件表](assets.json) | 附件到原始相对路径的对应关系及校验值 |

完成还原后，打开「动作_v02 / 白蛾_新旧对照.html」，可以拖动分界线、逐帧查看、切换圣诞配乐。第一代场景和成片单独保留。文件名以 study 开头的三份场景是室内布景修订前的阶段记录。

### 附件索引

完整素材约 5.34 GiB。单独看成片时，直接点上面的 MP4 即可。只需要模型时，下载对应的单个 .blend 文件即可。两代文件的制作记录分别存放，便于从早期场景继续制作。

| 附件 | 包含的文件 |
| --- | --- |
| [声音](https://github.com/ToTopAI/totop-white-moth/releases/download/v2.0.0/Sound-Sources.zip) | 18 个原始音效与描述、混音、圣诞器乐和配乐混音 |
| [早期成片](https://github.com/ToTopAI/totop-white-moth/releases/download/v2.0.0/v01-Original-Films.zip) | 第一版三条完整影片 |
| [动作试片](https://github.com/ToTopAI/totop-white-moth/releases/download/v2.0.0/Motion-Studies.zip) | 扣爪和扑翅片段、机位测试、动作推敲过程 |
| [初版制作记录](https://github.com/ToTopAI/totop-white-moth/releases/download/v2.0.0/Production-Records-v01.zip) | 原始概念图、样帧和检查报告 |
| [新版制作记录](https://github.com/ToTopAI/totop-white-moth/releases/download/v2.0.0/Production-Records-v02.zip) | 高清样帧、声画核对、运动与几何检查 |
| [校验清单](SHA256SUMS.txt) | 21 个发布附件的 SHA-256 |

工程中记录的用户目录与纹理绝对路径已改为相对路径。直接使用单个 Blender 文件时，内嵌纹理会随场景载入。完整还原后，如果需要更新贴图，可在工程各自的材质目录中找到对应的图片。两代 production.py 都从 PATH 或环境变量读取 FFmpeg 和 FFprobe 的位置。

## 制作说明

画面由 Blender Cycles、程序动画与本地合成完成，部分静态纹理由 ImageGen 制作。巨型生物、楼顶受力与江面响应按镜头尺度设计。项目未使用视频生成模型。

圣诞版按 [J. Pierpont 作曲、G. W. Bemis 编配的 1888 年印本第 109 页](https://files.hawaii.gov/dags/archives/M93/M93-17-135_o.pdf#page=112) 演奏《铃儿响叮当》的副歌。器乐与原有环境音分别保留。制作所用参考论文与历史乐谱以出处链接提供。

---

Three vertical shorts and a Christmas sound edit. The Git repository holds the scripts, shaders, design material and production notes. Packed Blender files and the four finished films can be downloaded individually from the [release](https://github.com/ToTopAI/totop-white-moth/releases/tag/v2.0.0). Run `python tools/restore.py` from this repository for the complete local project. No video generation model was used.

