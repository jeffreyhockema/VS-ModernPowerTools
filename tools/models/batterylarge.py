"""The tall 18 V 5 Ah slide-on pack (ten cells in two layers), 32 px = 1 m. Same case as the slim pack, see batterysmall.py."""
from models.batterysmall import build_pack


def build():
    return build_pack("batterylarge", 4.4, 3.4, 3.0, "5.0AH", split=1.92)
