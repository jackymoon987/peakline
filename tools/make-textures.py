#!/usr/bin/env python3
"""Pack Poly Haven (CC0) sources into the game's lighting and material files.

Usage: python3 tools/make-textures.py SRC_DIR tex/
SRC_DIR holds stierberg_sunrise.hdr (1k) and <asset>_{nor_gl,Rough,Displacement}.jpg (1k).
  env.hdr       512x256 light probe, sun removed (the game's directional light is the sun), mean sky luminance 1
  rock_nr.jpg   rock normal XY in RG, roughness in B
  snow_nr.jpg   snow normal XY in RG, roughness in B
  detail_h.jpg  heights:   R wool weave, G leather grain, B pine bark
  detail_r.jpg  roughness: same channels
"""
import sys, pathlib
import numpy as np
from PIL import Image
src, dst = map(pathlib.Path, sys.argv[1:3])

def read_hdr(p):
    b = p.read_bytes(); i = b.index(b'\n\n') + 2; j = b.index(b'\n', i); d = b[i:j].split()
    h, w, p = int(d[1]), int(d[3]), j + 1; out = np.zeros((h, w, 4), np.uint8)
    for y in range(h):
        p += 4
        for c in range(4):
            x = 0
            while x < w:
                n = b[p]; p += 1
                if n > 128: out[y, x:x + n - 128, c] = b[p]; p += 1; x += n - 128
                else: out[y, x:x + n, c] = np.frombuffer(b, np.uint8, n, p); p += n; x += n
    e = out[..., 3].astype(float)
    return out[..., :3] * np.where(e > 0, 2.0 ** (e - 136), 0)[..., None]

def write_hdr(p, a):
    h, w, _ = a.shape; m, e = np.frexp(a.max(2)); s = np.where(a.max(2) > 1e-9, m * 256 / np.maximum(a.max(2), 1e-9), 0)
    o = np.dstack([np.clip(a * s[..., None], 0, 255), np.where(s > 0, e + 128, 0)]).astype(np.uint8)
    b = bytearray(b'#?RADIANCE\nFORMAT=32-bit_rle_rgbe\n\n' + f'-Y {h} +X {w}\n'.encode())
    for row in o:
        b += bytes([2, 2, w >> 8, w & 255])
        for c in range(4):
            r = row[:, c]
            for x in range(0, w, 128): seg = r[x:x + 128].tobytes(); b += bytes([len(seg)]) + seg
    p.write_bytes(b)

a = read_hdr(src / 'stierberg_sunrise.hdr')
lum = a @ [.2126, .7152, .0722]; cap = np.median(lum) * 14
a *= np.minimum(1, cap / np.maximum(lum, 1e-9))[..., None]
a = a.reshape(256, 2, 512, 2, 3).mean((1, 3)); a /= (a[:128] @ [.2126, .7152, .0722]).mean()
write_hdr(dst / 'env.hdr', a); print('env mean sky', a[:128].mean((0, 1)).round(2), 'ground', a[128:].mean((0, 1)).round(2))

def im(n, size, mode='L'): return np.asarray(Image.open(src / f'{n}.jpg').convert(mode).resize((size, size), Image.LANCZOS))
def save(n, chans): Image.fromarray(np.dstack(chans)).save(dst / n, quality=86, subsampling=0)
def stretch(x): lo, hi = np.percentile(x, [1, 99]); return np.clip((x - lo) / (hi - lo) * 255, 0, 255).astype(np.uint8)
for name, asset, size in (('rock_nr.jpg', 'rock_face_03', 1024), ('snow_nr.jpg', 'snow_02', 512)):
    n = im(asset + '_nor_gl', size, 'RGB'); save(name, [n[..., 0], n[..., 1], im(asset + '_Rough', size)])
D = ['poly_wool_herringbone', 'brown_leather', 'pine_bark']
save('detail_h.jpg', [stretch(im(d + '_Displacement', 512)) for d in D])
save('detail_r.jpg', [stretch(im(d + '_Rough', 512)) for d in D])
