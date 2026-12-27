"""Open the flight scene with the approved foreleg take loaded in memory only."""
from pathlib import Path
import sys
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D))
from motion import s,newpose
assert s.get('film')=='C'
if s.get('east_foreleg_version')!='glide':newpose('glide')
s.use_preview_range=True
s.frame_preview_start=304;s.frame_preview_end=483
s.frame_set(344)
print('Flight action loaded at editorial frame 220. Original scene remains on disk.')

