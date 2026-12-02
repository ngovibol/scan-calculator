# Extra hand-drawn style '1's (flag at the top, sometimes a foot), which MNIST lacks.
import sys, random, numpy as np
from PIL import Image, ImageDraw
sys.argv = [sys.argv[0], sys.argv[1], '0', sys.argv[2], sys.argv[3]]
exec(open('dgsrc/gen.py').read().split('X, Y = [], []')[0])
rng = random.Random(int(sys.argv[4])); X, Y = [], []
for _ in range(int(sys.argv[2]) if False else 9000):
    im = Image.new('L', (90, 90), 0); d = ImageDraw.Draw(im)
    w = rng.randint(3, 9); s = rng.uniform(-14, 14); cx = 45
    top = (cx + s / 2, rng.randint(6, 14)); bot = (cx - s / 2, rng.randint(76, 84))
    d.line([top, bot], fill=255, width=w)
    if rng.random() < .9:
        fl = (top[0] - rng.uniform(8, 24), top[1] + rng.uniform(6, 22)); d.line([fl, top], fill=255, width=max(2, w - rng.randint(0, 2)))
    if rng.random() < .35:
        L = rng.uniform(8, 18); d.line([(bot[0] - L, bot[1]), (bot[0] + L, bot[1])], fill=255, width=max(2, w - 1))
    g = degrade(im)
    if g is None: continue
    v = normalize(g)
    if v is not None: X.append(v); Y.append(1)
np.savez_compressed(sys.argv[3], x=np.stack(X), y=np.array(Y, np.int8)); print(len(X))
