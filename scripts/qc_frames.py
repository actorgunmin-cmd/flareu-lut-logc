"""Compares the frames written by ae_roundtrip_frames.jsx.

  python qc_frames.py <folder with E01-original.png, E01-input.png, E01-returned.png ...>

original = plate LogC (both layers off), input = AI Input on, returned = both layers on.
Prints the difference original/returned per shot in 8-bit codes and writes <folder>/qc_sheet.jpg
(original | input | returned | difference x16). Exit code 1 if a shot is over the limit.
The sheet shows performers: keep it out of the repository.
"""
import os
import sys
import cv2
import numpy as np

LIMIT_MEAN, LIMIT_P99 = 1.0, 4.0


def read(path):
    if not os.path.exists(path):
        return None
    return cv2.imdecode(np.fromfile(path, np.uint8), cv2.IMREAD_COLOR)  # fromfile: paths may be Korean


def main():
    d = sys.argv[1]
    shots = sorted(f[:-len("-original.png")] for f in os.listdir(d) if f.endswith("-original.png"))
    if not shots:
        raise SystemExit("no *-original.png in " + d)
    bad, rows = False, []
    print("shot     mean    p95    p99     max")
    for s in shots:
        a, i, b = (read(os.path.join(d, f"{s}-{k}.png")) for k in ("original", "input", "returned"))
        if b is None or a.shape != b.shape:
            print(f"{s:6} missing or different size"); bad = True
            continue
        if np.array_equal(a, b):
            print(f"{s:6} identical files - were the layers really on?"); bad = True
        e = np.sqrt(((a.astype(float) - b.astype(float)) ** 2).mean(2))
        fail = e.mean() > LIMIT_MEAN or np.percentile(e, 99) > LIMIT_P99
        bad |= fail
        print(f"{s:6} {e.mean():6.2f} {np.percentile(e, 95):6.2f} {np.percentile(e, 99):6.2f} {e.max():7.1f}   {'CHECK' if fail else 'OK'}")
        diff = np.clip(np.abs(a.astype(int) - b.astype(int)) * 16, 0, 255).astype(np.uint8)
        tiles = [cv2.resize(x if x is not None else np.zeros_like(a), (480, round(480 * a.shape[0] / a.shape[1]))) for x in (a, i, b, diff)]
        cv2.putText(tiles[0], s, (8, 24), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
        rows.append(np.hstack(tiles))
    if rows:
        cv2.imencode(".jpg", np.vstack(rows))[1].tofile(os.path.join(d, "qc_sheet.jpg"))
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
