"""Builds the return LUTs (Rec.709 -> LogC) by inverting the forward LUT channel by channel.

  python make_return_lut.py <forward.cube> <gamma.csv> <out dir> [--name FlareU] [--black 0.092809]

Writes <name>_Rec709_to_LogC.cube (65, technical transform only) and
by_shot/<shot>_AI_Rec709_to_LogC.cube (33, shot gamma undone + technical transform).
--black is the camera log code of scene black (ARRI LogC3 EI 800: 0.092809).
"""
import argparse
import os
import numpy as np
from cube import grid, load_cube, load_gamma, sample, save_cube


def neutral(forward, black):
    n = forward.shape[0]
    diag = forward[np.arange(n), np.arange(n), np.arange(n), 0]

    def f(t):
        i = np.clip(np.searchsorted(diag, t, "left"), 1, n - 1)
        span = diag[i] - diag[i - 1]
        v = (i - 1 + (t - diag[i - 1]) / np.where(span > 0, span, 1)) / (n - 1)
        v = np.where(t > diag[-1], 1.0, v)
        return np.where(t <= 0, black, v)
    return f


def invert(forward, target, black):
    """Cyclic per-channel bisection: each output channel rises with its own input channel, so this has no
    local minima and gives smooth values where the target is outside what the forward LUT can produce."""
    nf = neutral(forward, black)
    n = forward.shape[0] - 1
    x = np.stack([nf(target[:, c]) for c in range(3)], 1)
    grey = (target[:, 0] == target[:, 1]) & (target[:, 1] == target[:, 2])
    live = np.flatnonzero(~grey)
    for _ in range(14):
        if not len(live):
            break
        p, t = x[live].copy(), target[live]
        move = np.zeros(len(live))
        for axis in (1, 2, 0):
            want = np.clip(t[:, axis], 0.00055, 0.99945)
            before = p[:, axis].copy()
            q = p.copy()
            q[:, axis] = 0
            lo_v = sample(forward, q)[:, axis]
            q[:, axis] = 1
            hi_v = sample(forward, q)[:, axis]
            under, over = want <= lo_v, want >= hi_v
            lo, hi = np.zeros(len(live), int), np.full(len(live), n)
            while (hi - lo > 1).any():
                todo = hi - lo > 1
                mid = (hi + lo) // 2
                q[:, axis] = mid / n
                v = sample(forward, q)[:, axis]
                down = todo & (want < v)
                up = todo & ~(want < v)
                hi_v, hi = np.where(down, v, hi_v), np.where(down, mid, hi)
                lo_v, lo = np.where(up, v, lo_v), np.where(up, mid, lo)
            d = hi_v - lo_v
            val = (lo + (want - lo_v) / np.where(d != 0, d, 1)) / n
            p[:, axis] = np.where(under, 0.0, np.where(over, 1.0, val))
            move = np.maximum(move, np.abs(p[:, axis] - before))
        x[live] = p
        live = live[move >= 0.00007]
    return x


def main():
    a = argparse.ArgumentParser()
    a.add_argument("forward")
    a.add_argument("gamma")
    a.add_argument("out")
    a.add_argument("--name", default="FlareU")
    a.add_argument("--black", type=float, default=0.092809)
    o = a.parse_args()
    forward = load_cube(o.forward)
    os.makedirs(os.path.join(o.out, "by_shot"), exist_ok=True)
    note = "Full-range RGB. Input and output coded values, 0 to 1."
    common = invert(forward, grid(65), o.black).reshape(65, 65, 65, 3)
    save_cube(os.path.join(o.out, f"{o.name}_Rec709_to_LogC.cube"), f"{o.name} Rec709 to LogC",
              [f"Approximate inverse of the {o.name} ALEXA LogC technical transform only.", note], common)
    for shot, g in load_gamma(o.gamma).items():
        # AE Levels gamma g raises to 1/g, so undoing it is x ** g
        cube = sample(common, grid(33) ** g).reshape(33, 33, 33, 3)
        save_cube(os.path.join(o.out, "by_shot", f"{shot}_AI_Rec709_to_LogC.cube"), f"{o.name} {shot} AI Rec709 to LogC",
                  [f"Approximate inverse of the {shot} RGB grade and ALEXA LogC technical transform.", note], cube)
        print("wrote", shot)


if __name__ == "__main__":
    main()
