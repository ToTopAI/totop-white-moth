"""Preview corrected movement in the current, unmodified production scene. No file is saved."""
from pathlib import Path
import sys
import bpy
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D))
from locked import newpose,bounce,groups
s=bpy.context.scene
film=s.get('film','A' if Path(bpy.data.filepath).stem=='六月雪' else '')
if film not in ('A','C') or not all(s.objects.get(name) for group in groups.values() for name in group):
    raise RuntimeError('只用于《六月雪》或《离塔》原始动画工程。')
air=film=='C'
if not s.get('east_foreleg_version'):
    newpose('flight' if air else 'final')
    if not air:bounce()
s.use_preview_range=True;s.frame_preview_start=304 if air else 433;s.frame_preview_end=483 if air else 576
s.frame_set(304 if air else 499)
bpy.context.view_layer.update()
print('Preview only. No scene saved.',s.name,s.frame_current,s.frame_preview_start,s.frame_preview_end)

