"""contact sheet: sheet.py out.png cols img..."""
import sys
from PIL import Image
o, c, f = sys.argv[1], int(sys.argv[2]), sys.argv[3:]
im = [Image.open(p).convert("RGB") for p in f]
w, h = im[0].size
r = -(-len(im) // c)
S = Image.new("RGB", (w * c, h * r))
for i, m in enumerate(im):
    S.paste(m.resize((w, h)), (i % c * w, i // c * h))
S.save(o)
