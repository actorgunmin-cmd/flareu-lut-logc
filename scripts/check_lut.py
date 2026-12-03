"""Round-trip check of the LUT files, no After Effects needed.

  python check_lut.py <forward.cube> [lut dir]

LogC -> Rec.709 -> shot gamma -> undo -> LogC, for the two-layer path and for the per-shot LUTs.
Judged: colours whose Rec.709 and matched values stay within 0.02-0.95 on every channel.
"white" is the neutral ramp above that (up to LogC 0.90): shown for information, it is where precision runs out.
Errors are RGB RMS in 8-bit codes. Exit code 1 if a judged value is over the limit.
"""
import os
import sys
import numpy as np
from cube import load_cube, load_gamma, sample

LIMIT_MEAN, LIMIT_P99 = 1.0, 3.0


def main():
    forward = load_cube(sys.argv[1])
    base = sys.argv[2] if len(sys.argv) > 2 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "lut")
    common = load_cube(next(os.path.join(base, f) for f in sorted(os.listdir(base)) if f.endswith("_Rec709_to_LogC.cube")))
    gammas = load_gamma(next(os.path.join(base, f) for f in sorted(os.listdir(base)) if f.endswith("shot-gamma.csv")))
    rng = np.random.default_rng(1)
    log = np.clip(rng.uniform(0.10, 0.85, (60000, 1)) + rng.uniform(-0.12, 0.12, (60000, 3)), 0, 1)
    ramp = np.repeat(np.linspace(0.10, 0.90, 161)[:, None], 3, 1)
    bad = False
    print("shot   path     mean    p99   white max")
    for shot, g in gammas.items():
        for path in ("layers", "cube"):
            f = os.path.join(base, "by_shot", f"{shot}_AI_Rec709_to_LogC.cube")
            if path == "cube" and not os.path.exists(f):
                print(f"{shot:6} no per-shot LUT")
                continue
            cube = None if path == "layers" else load_cube(f)

            def error(points):
                r = sample(forward, points)
                m = r ** (1 / g)
                back = sample(common, m ** g) if cube is None else sample(cube, m)
                lo, hi = np.minimum(r, m).min(1), np.maximum(r, m).max(1)
                return np.sqrt(((back - points) ** 2).mean(1)) * 255, (lo > 0.02) & (hi < 0.95), hi >= 0.95

            e, main_range, _ = error(log)
            e = e[main_range]
            w, _, white = error(ramp)
            fail = e.mean() > LIMIT_MEAN or np.percentile(e, 99) > LIMIT_P99
            bad |= fail
            print(f"{shot:6} {path:6} {e.mean():6.2f} {np.percentile(e, 99):6.2f} {w[white].max():10.1f}   {'CHECK' if fail else 'OK'}")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
