# Extra hand-drawn zeros: narrow, slanted ovals, some with the pen-start tick inside.
import sys, random, math, numpy as np
from PIL import Image, ImageDraw
sys.argv = [sys.argv[0], 'dg', '0', sys.argv[1], sys.argv[2]]
exec(open('dgsrc/gen.py').read().split('X, Y = [], []')[0])
rng = random.Random(int(sys.argv[4])); X, Y = [], []
for _ in range(9000):
    im = Image.new('L', (100, 100), 0); d = ImageDraw.Draw(im)
    a = rng.uniform(14, 30); b = rng.uniform(30, 42); w = rng.randint(3, 8); t0 = rng.uniform(0, 2 * math.pi); sweep = rng.uniform(2 * math.pi * .93, 2 * math.pi * 1.08)
    pts = [(50 + a * math.cos(t0 + sweep * k / 60), 50 + b * math.sin(t0 + sweep * k / 60)) for k in range(61)]
    d.line(pts, fill=255, width=w, joint='curve')
    if rng.random() < .5:
        x, y = pts[0]; d.line([(x, y), (x + rng.uniform(-10, 10), y + rng.uniform(4, 12))], fill=255, width=max(2, w - 1))
    im = im.transform((100, 100), Image.AFFINE, (1, rng.uniform(-.45, .1), 0, 0, 1, 0), resample=Image.BILINEAR)
    g = degrade(im)
    if g is None: continue
    v = normalize(g)
    if v is not None: X.append(v); Y.append(0)
np.savez_compressed(sys.argv[3], x=np.stack(X), y=np.array(Y, np.int8)); print(len(X))
