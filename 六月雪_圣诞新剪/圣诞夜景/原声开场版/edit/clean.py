"""Recompose losslessly using the camera, lighting, atmospheric and snow passes of the Christmas edition."""
from pathlib import Path
import sys
here=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(here.parent))
import compose
if __name__=='__main__':
    compose.W=here/'work'
    compose.generate()

