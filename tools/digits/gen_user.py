# Augmented copies of the user's own hand-written glyphs (cut from their photos) for training.
import sys, random, numpy as np
from PIL import Image
sys.argv = [sys.argv[0], 'dg', '0', sys.argv[1], '3']
exec(open('dgsrc/gen.py').read().split('X, Y = [], []')[0])
sys.path.insert(0, 'dgsrc'); from cut import glyphs
rows = [('samples/sheet.jpg', (200, 450, 2000, 820), '1200000F'), ('samples/sheet.jpg', (100, 1050, 1800, 1380), '2000000F'),
        ('samples/sheet.jpg', (380, 1600, 1900, 1950), '900000F'), ('samples/sheet.jpg', (300, 2130, 1900, 2500), '600000F'),
        ('samples/sheet.jpg', (300, 2600, 1950, 3000), '500000F')]
per = {'0': 25, 'F': 240}
X, Y = [], []
for f, b, lab in rows:
    gl, n = glyphs(f, b, lab)
    if lab.startswith('1'): gl = gl[:8]
    for ch, a in gl:
        bg = np.percentile(a, 95); ink = np.clip(bg - a, 0, None); ink = ink / ink.max()
        im = Image.fromarray((ink * 255).astype(np.uint8))
        im = im.resize((max(8, im.size[0] * 80 // im.size[1]), 80))
        for _ in range(per.get(ch, 500)):
            g = degrade(im)
            if g is None: continue
            v = normalize(g)
            if v is not None: X.append(v); Y.append(10 if ch == 'F' else int(ch))
X = np.stack(X); Y = np.array(Y, np.int8); print(X.shape, np.bincount(Y))
np.savez_compressed(sys.argv[3], x=X, y=Y)
