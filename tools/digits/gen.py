# Builds training glyphs (28x28) for the digit reader: printed Khmer + Latin digits, MNIST handwriting, and non-digit marks.
import glob, gzip, random, sys, numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
D = sys.argv[1]; N_PER = int(sys.argv[2]); OUT = sys.argv[3]
rng = random.Random(int(sys.argv[4]) if len(sys.argv) > 4 else 1)
kh = sorted(glob.glob(D + '/fonts/*.ttf'))
lat = sorted(glob.glob(D + '/lat/*.ttf')) + [f for f in glob.glob('/usr/share/fonts/truetype/**/*.ttf', recursive=True)
       if any(k in f for k in ('Liberation', 'DejaVu', 'Free', 'Caladea', 'Carlito'))] + sorted(glob.glob('/usr/share/fonts/opentype/inter/Inter-*.otf'))[:6]
KD = '០១២៣៤៥៦៧៨៩'; LD = '0123456789'
cons = 'កខគឃងចឆជឈញដឋឌឍណតថទធនបផពភមយរលវសហឡអ'
indep = 'ឥឦឧឩឪឫឬឭឮឯឱឲឳ'
vow = ['ា', 'ិ', 'ី', 'ឹ', 'ឺ', 'ុ', 'ូ', 'ួ', 'ើ', 'ឿ', 'ៀ', 'េ', 'ែ', 'ៃ', 'ោ', 'ៅ', 'ំ', 'ះ', 'ាំ']
kneg = list(cons) + list(indep) + [c + v for c in cons for v in vow][::7] + [c + '្' + d for c in cons[::3] for d in cons[::4]] + ['៛', '។', 'ៗ', '៖', '៕']
lneg = list('ACEFHJKLMNPQRTUVWXYacdefhjkmnprtuvwxy') + ['%', '#', '&', '@', '?', '+', '=', '៛', '$', '€']

def ink_of(fontpath, text, size):
    try: f = ImageFont.truetype(fontpath, size)
    except Exception: return None
    im = Image.new('L', (size * 4, size * 3), 0)
    ImageDraw.Draw(im).text((size // 2, size // 2), text, font=f, fill=255)
    a = np.asarray(im)
    if a.max() < 128: return None
    return im

def degrade(im):
    # im: white ink on black, high resolution. Simulate a phone camera glyph.
    a = im
    if rng.random() < .5:
        k = rng.choice([3, 5]);  a = a.filter(ImageFilter.MaxFilter(k) if rng.random() < .6 else ImageFilter.MinFilter(3))
    ang = rng.uniform(-8, 8); sh = rng.uniform(-.25, .25)
    a = a.rotate(ang, resample=Image.BILINEAR, expand=True)
    w, h = a.size; a = a.transform((w, h), Image.AFFINE, (1, sh, -sh * h / 2, 0, 1, 0), resample=Image.BILINEAR)
    arr = np.asarray(a); ys, xs = np.nonzero(arr > 60)
    if len(xs) == 0: return None
    a = a.crop((xs.min(), ys.min(), xs.max() + 1, ys.max() + 1))
    # sample at a low camera resolution
    th = rng.choice([10, 12, 14, 16, 20, 24, 30, 40]); w, h = a.size; s = th / max(1, h)
    small = a.resize((max(1, round(w * s * rng.uniform(.85, 1.15))), max(1, round(h * s))), Image.BILINEAR)
    pad = 3; c = Image.new('L', (small.size[0] + 2 * pad, small.size[1] + 2 * pad), 0); c.paste(small, (pad, pad))
    if rng.random() < .7: c = c.filter(ImageFilter.GaussianBlur(rng.uniform(.2, 1.1)))
    g = np.asarray(c, np.float32) / 255.
    # paper + ink colour, noise, uneven light
    paper = rng.uniform(.55, 1.); ink = rng.uniform(.0, paper - .25)
    img = paper - g * (paper - ink)
    yy, xx = np.mgrid[0:img.shape[0], 0:img.shape[1]]
    img = img + rng.uniform(-.08, .08) * xx / img.shape[1] + rng.uniform(-.08, .08) * yy / img.shape[0]
    img = img + np.random.normal(0, rng.uniform(0, .05), img.shape)
    return np.clip(img, 0, 1)

def normalize(gray):
    """Same steps as the page: ink = background - gray, scaled to 0..1, tight box, longest side 20, centred in 28x28."""
    bg = np.percentile(gray, 95); ink = np.clip(bg - gray, 0, None)
    m = ink.max()
    if m < 1e-3: return None
    ink = ink / m
    ys, xs = np.nonzero(ink > .35)
    if len(xs) == 0: return None
    y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
    # a loose box, like a box found at lower resolution
    jy = lambda v: int(round(v * rng.uniform(0, .12)))
    h, w = y1 - y0, x1 - x0
    y0 = max(0, y0 - jy(h)); y1 = min(ink.shape[0], y1 + jy(h)); x0 = max(0, x0 - jy(w)); x1 = min(ink.shape[1], x1 + jy(w))
    return fit(ink[y0:y1, x0:x1])

def fit(ink):
    h, w = ink.shape; s = 20. / max(h, w)
    nw, nh = max(1, round(w * s)), max(1, round(h * s))
    im = Image.fromarray((ink * 255).astype(np.uint8)).resize((nw, nh), Image.BILINEAR)
    out = np.zeros((28, 28), np.uint8); out[(28 - nh) // 2:(28 - nh) // 2 + nh, (28 - nw) // 2:(28 - nw) // 2 + nw] = np.asarray(im)
    return out

X, Y = [], []
def add(fontpath, text, label, n):
    for _ in range(n):
        im = ink_of(fontpath, text, rng.choice([48, 64, 80]))
        if im is None: return
        g = degrade(im)
        if g is None: continue
        v = normalize(g)
        if v is not None: X.append(v); Y.append(label)

for f in kh:
    for d in range(10): add(f, KD[d], d, N_PER)
    for t in rng.sample(kneg, min(len(kneg), 60)): add(f, t, 10, max(1, N_PER // 4))
for f in lat:
    for d in range(10): add(f, LD[d], d, N_PER // 2)
    for t in lneg: add(f, t, 10, max(1, N_PER // 8))
# hand-written Latin digits
def idx(p):
    b = gzip.open(p).read()
    return np.frombuffer(b, np.uint8, offset=16 if b[3] == 3 else 8)
mi = idx(D + '/mnist/train-images-idx3-ubyte.gz').reshape(-1, 28, 28); ml = idx(D + '/mnist/train-labels-idx1-ubyte.gz')
take = rng.sample(range(len(mi)), min(len(mi), int(sys.argv[5]) if len(sys.argv) > 5 else 30000))
for i in take:
    a = Image.fromarray(mi[i]).resize((84, 84), Image.BILINEAR)
    g = degrade(a)
    if g is None: continue
    v = normalize(g)
    if v is not None: X.append(v); Y.append(int(ml[i]))
X = np.stack(X); Y = np.array(Y, np.int8)
print(X.shape, np.bincount(Y))
np.savez_compressed(OUT, x=X, y=Y)
