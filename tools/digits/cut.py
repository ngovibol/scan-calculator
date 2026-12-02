# Cut hand-written glyphs from a photo row by row (connected marks, merged when they overlap side by side).
import sys, numpy as np
from PIL import Image, ImageOps, ImageFilter
from scipy import ndimage
def glyphs(img, box, label, minh=.45):
    g = np.asarray(ImageOps.exif_transpose(Image.open(img)).convert('L').crop(box), np.float32)
    bg = ndimage.maximum_filter(g, 61); ink = (bg - g) > 40
    lab, n = ndimage.label(ink); objs = ndimage.find_objects(lab)
    bs = [[s[1].start, s[0].start, s[1].stop, s[0].stop] for s in objs]
    bs = [b for b in bs if (b[3] - b[1]) * (b[2] - b[0]) > 60]
    H = np.median([b[3] - b[1] for b in bs if b[3] - b[1] > 10])
    big = sorted([b for b in bs if b[3] - b[1] >= H * minh], key=lambda b: b[0])
    m = []
    for b in big:
        if m and min(m[-1][2], b[2]) - max(m[-1][0], b[0]) > .5 * min(m[-1][2] - m[-1][0], b[2] - b[0]):
            l = m[-1]; m[-1] = [min(l[0], b[0]), min(l[1], b[1]), max(l[2], b[2]), max(l[3], b[3])]
        else: m.append(list(b))
    out = []
    for b, ch in zip(m, label):
        p = 6; out.append((ch, g[max(0, b[1] - p):b[3] + p, max(0, b[0] - p):b[2] + p]))
    return out, len(m)
if __name__ == '__main__':
    from scipy import ndimage
    rows = [('samples/sheet.jpg', (200, 450, 2000, 820), '1200000F'), ('samples/sheet.jpg', (100, 1050, 1800, 1380), '2000000F'),
            ('samples/sheet.jpg', (380, 1600, 1900, 1950), '900000F'), ('samples/sheet.jpg', (300, 2130, 1900, 2500), '600000F'),
            ('samples/sheet.jpg', (300, 2600, 1950, 3000), '500000F')]
    tiles = []
    for f, b, lab in rows:
        gl, n = glyphs(f, b, lab); print(lab, 'found', n)
        for ch, a in gl:
            t = Image.fromarray(a.astype(np.uint8)).resize((60, 60)); tiles.append(np.asarray(t))
    Image.fromarray(np.concatenate([np.concatenate(tiles[i:i + 8] + [np.full((60, 60), 255, np.uint8)] * (8 - len(tiles[i:i + 8])), 1) for i in range(0, len(tiles), 8)], 0)).save('cuts.png')
