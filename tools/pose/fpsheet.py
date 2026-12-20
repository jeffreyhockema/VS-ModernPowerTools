"""Crops the first-person column of the pose previews into one sheet: python tools/pose/fpsheet.py out.png"""
import sys, os
from PIL import Image
d = os.path.join(os.path.dirname(__file__), 'out')
ims = [Image.open(os.path.join(d, n + '.png')).convert('RGB').crop((1440, 0, 1980, 960)) for n in ('chainsaw', 'trimmer', 'brushcutter', 'polesaw')]
s = Image.new('RGB', (540 * 4, 960))
for i, m in enumerate(ims): s.paste(m, (540 * i, 0))
s.save(sys.argv[1])
