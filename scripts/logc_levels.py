# A darkening (or any per-channel multiply in linear light) as a Levels effect that works in LogC, under the "AI Input" layer.
#
# Why: everything under "AI Input | LogC to Rec.709 + Shot Match" is LogC. A shadow that should take a plate to 60 % of its linear light is
# not "60 % opacity of black" there; it is a curve on the LogC code values. This script measures that curve through the shot's return LUT
# (Rec.709 -> LogC with the shot gamma undone) and fits one Levels effect per channel (output black, output white, gamma), which After Effects
# applies on an adjustment layer with a luma matte (white = full effect, opacity = strength).
#
#   python scripts/logc_levels.py <shot return LUT .cube> <r> <g> <b> [plate.png [matte.png]]
#     r g b      what the full effect leaves of the light, linear Rec.709 (FlareU shadows: pink floor .615 .645 .685, block .60 .61 .64,
#                town .50 .49 .52, terrace .38 .36 .42 - measured on the shadows the 3D sets throw themselves)
#     plate.png  the Rec.709 picture under the effect (8 or 16 bit): the fit is weighted to its colours; without it a colour cube is used
#     matte.png  where the effect will be (white): weights the plate pixels that matter
#   -> per channel R, G, B: Levels "Output Black", "Output White", "Gamma" (0..1 scale, as in the ADBE Pro Levels2 channel controls)
#
# Used for the performers' shadows in the FlareU comps (flareu-bg3d: full3d/tools/shadow_finish.py writes the same numbers to levels.json).
import sys
import numpy as np


def cube(p):
    n, rows = None, []
    for line in open(p, encoding='utf-8', errors='replace'):
        q = line.split()
        if not q or q[0].startswith('#'):
            continue
        if q[0] == 'LUT_3D_SIZE':
            n = int(q[1])
        elif q[0][0].isdigit() or q[0][0] in '-.':
            rows.append([float(v) for v in q[:3]])
    return np.array(rows, np.float32).reshape(n, n, n, 3)          # [b, g, r]


def ap(c, x):                                                       # trilinear, x N,3 (R, G, B) in 0..1
    n = c.shape[0]
    g = np.clip(x, 0, 1) * (n - 1)
    i0 = np.clip(np.floor(g).astype(int), 0, n - 2)
    w = g - i0
    o = 0
    for d in range(8):
        b = [(d >> q) & 1 for q in range(3)]
        ww = np.prod([np.where(b[q], w[:, q], 1 - w[:, q]) for q in range(3)], 0)
        o = o + ww[:, None] * c[i0[:, 2] + b[2], i0[:, 1] + b[1], i0[:, 0] + b[0]]
    return o


def fit(lut, mult, x, w):
    """x N,3 Rec.709 (0..1) under the effect, w N weights -> [[ob, ow, gamma] per channel], mean LogC offset, rms per channel"""
    l = np.where(x <= .04045, x / 12.92, ((x + .055) / 1.055) ** 2.4) * np.array(mult, np.float32)
    y = np.where(l <= .0031308, l * 12.92, 1.055 * np.power(np.maximum(l, 1e-8), 1 / 2.4) - .055)
    X, Y = ap(lut, x.astype(np.float32)), ap(lut, y.astype(np.float32))       # LogC before / after
    off = ((Y - X) * w[:, None]).sum(0) / w.sum()
    lev, rms = [], []
    for q in range(3):
        best = None
        for g in np.arange(.5, 2.01, .02):
            A = np.stack([np.ones(len(x)), np.clip(X[:, q], 0, 1) ** (1 / g)], 1)
            sol = np.linalg.lstsq(A * np.sqrt(w)[:, None], Y[:, q] * np.sqrt(w), rcond=None)[0]
            ob = float(np.clip(sol[0], 0, .5))
            ow = float(np.clip(sol[0] + sol[1], .2, 1))
            e = float((w * (ob + (ow - ob) * A[:, 1] - Y[:, q]) ** 2).sum() / w.sum())
            if best is None or e < best[0]:
                best = (e, ob, ow, float(g))
        lev.append([round(best[1], 5), round(best[2], 5), round(best[3], 2)])
        rms.append(best[0] ** .5)
    return lev, off, rms


if __name__ == '__main__':
    a = sys.argv[1:]
    if len(a) < 4:
        sys.exit(__doc__ or 'usage: logc_levels.py <lut.cube> r g b [plate.png [matte.png]]')
    lut, mult = cube(a[0]), [float(v) for v in a[1:4]]
    if len(a) > 4:
        import cv2
        rd = lambda p: cv2.imdecode(np.fromfile(p, np.uint8), cv2.IMREAD_UNCHANGED)
        im = rd(a[4])[..., :3][..., ::-1]
        im = im.astype(np.float32) / (65535 if im.dtype == np.uint16 else 255)
        x = cv2.resize(im, (480, 270), interpolation=cv2.INTER_AREA)
        cov = np.ones((270, 480), np.float32)
        if len(a) > 5:
            m = rd(a[5])
            m = (m if m.ndim == 2 else m[..., 0]).astype(np.float32) / (65535 if m.dtype == np.uint16 else 255)
            cov = cv2.resize(m, (480, 270), interpolation=cv2.INTER_AREA)
        x, w = x.reshape(-1, 3), cov.reshape(-1)
        k = (x.min(1) > .04) & (x.max(1) < .995)                    # leave out clipped and near-black pixels
        x, w = x[k], w[k] + .004
    else:
        g = np.linspace(.05, .95, 19, dtype=np.float32)
        x = np.stack(np.meshgrid(g, g, g, indexing='ij'), -1).reshape(-1, 3)
        w = np.ones(len(x), np.float32)
    lev, off, rms = fit(lut, mult, x, w)
    for name, v, r in zip('RGB', lev, rms):
        print('%s  output black %.5f  output white %.5f  gamma %.2f   (rms %.4f)' % (name, v[0], v[1], v[2], r))
    print('mean LogC offset', [round(float(v), 5) for v in off])
