# Digit reader (vendor/digits.json)

A small CNN (28x28 glyph -> 0-9 or "not a digit") used by `vendor/digitnet.js` for fast live scanning.
Tesseract stays as the fallback.

Training data, made by `gen.py` / `gen1.py`:
- Khmer digits rendered from 24 Khmer fonts (Google Fonts, OFL) and Latin digits from about 40 fonts,
  degraded like a phone camera (blur, low resolution, rotation, shear, noise, uneven light);
- MNIST hand-written digits; extra hand-drawn style "1"s;
- non-digit marks (Khmer letters and clusters, ៛, Latin letters, symbols) as class 10.

    python3 gen.py <data dir with fonts/ lat/ mnist/> 30 p1.npz 1 8000   # run with seeds 1-4
    python3 gen1.py <data dir> ones.npz 7
    EPOCHS=12 python3 train.py p1.npz p2.npz p3.npz p4.npz ones.npz digits.json   # needs jax, optax

Validation accuracy on degraded glyphs: about 96%.

v17 adds the user's own hand-writing (cut from their photos with `cut.py`, augmented by `gen_user.py`)
and extra slanted hand-drawn zeros (`gen0.py`):

    EPOCHS=12 python3 train.py p1..p4.npz ones.npz user.npz zeros.npz digits.json
