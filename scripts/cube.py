"""Shared helpers: read/write .cube, trilinear lookup (same maths as After Effects' trilinear), gamma table."""
import csv
import numpy as np


def load_cube(path):
    size, rows = None, []
    with open(path, encoding="utf-8", errors="ignore") as f:
        for line in f:
            s = line.strip()
            if s.startswith("LUT_3D_SIZE"):
                size = int(s.split()[-1])
            elif s and (s[0].isdigit() or s[0] in "-."):
                rows.append([float(v) for v in s.split()[:3]])
    a = np.asarray(rows, np.float64)
    if size is None or len(a) != size ** 3:
        raise SystemExit(f"{path}: not a 3D .cube ({len(a)} rows, size {size})")
    return a.reshape(size, size, size, 3)  # index order [b][g][r]


def save_cube(path, title, comments, cube):
    if not np.isfinite(cube).all() or cube.min() < 0 or cube.max() > 1:
        raise SystemExit(f"{path}: values outside 0-1")
    n = cube.shape[0]
    head = [f'TITLE "{title}"'] + [f"# {c}" for c in comments]
    head += [f"LUT_3D_SIZE {n}", "DOMAIN_MIN 0.0 0.0 0.0", "DOMAIN_MAX 1.0 1.0 1.0"]
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(head) + "\n")
        np.savetxt(f, cube.reshape(-1, 3), fmt="%.7f", newline="\n")


def sample(cube, x):
    """Trilinear lookup. x: (N,3) RGB 0-1."""
    n = cube.shape[0] - 1
    u = np.clip(x, 0, 1) * n
    i = np.minimum(np.floor(u).astype(np.int64), n - 1)
    f = u - i
    r, g, b = i[:, 0], i[:, 1], i[:, 2]
    fr, fg, fb = f[:, 0:1], f[:, 1:2], f[:, 2:3]
    c00 = cube[b, g, r] * (1 - fr) + cube[b, g, r + 1] * fr
    c10 = cube[b, g + 1, r] * (1 - fr) + cube[b, g + 1, r + 1] * fr
    c01 = cube[b + 1, g, r] * (1 - fr) + cube[b + 1, g, r + 1] * fr
    c11 = cube[b + 1, g + 1, r] * (1 - fr) + cube[b + 1, g + 1, r + 1] * fr
    return (c00 * (1 - fg) + c10 * fg) * (1 - fb) + (c01 * (1 - fg) + c11 * fg) * fb


def grid(n):
    v = np.arange(n) / (n - 1)
    b, g, r = np.meshgrid(v, v, v, indexing="ij")
    return np.stack([r, g, b], -1).reshape(-1, 3)


def load_gamma(path):
    with open(path, encoding="utf-8-sig") as f:
        return {row["shot"]: np.array([float(row["red"]), float(row["green"]), float(row["blue"])])
                for row in csv.DictReader(f) if row.get("shot")}
