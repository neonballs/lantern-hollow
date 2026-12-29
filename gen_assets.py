#!/usr/bin/env python3
"""
Lantern Hollow - texture generator.  Writes tex/*.ppm (P6), 128..512 px.
Run:  python3 gen_assets.py
"""
import math, os
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
TEX = os.path.join(HERE, "tex")
os.makedirs(TEX, exist_ok=True)


def value_noise(w, h, cells, seed):
    r = np.random.default_rng(seed)
    g = r.random((cells, cells))
    ys = np.linspace(0, cells, h, endpoint=False)
    xs = np.linspace(0, cells, w, endpoint=False)
    y0 = np.floor(ys).astype(int); x0 = np.floor(xs).astype(int)
    fy = (ys - y0)[:, None]; fx = (xs - x0)[None, :]
    fy = fy * fy * (3 - 2 * fy); fx = fx * fx * (3 - 2 * fx)
    y1 = (y0 + 1) % cells; x1 = (x0 + 1) % cells
    a = g[np.ix_(y0, x0)]; b = g[np.ix_(y0, x1)]
    c = g[np.ix_(y1, x0)]; d = g[np.ix_(y1, x1)]
    return (a * (1 - fx) + b * fx) * (1 - fy) + (c * (1 - fx) + d * fx) * fy


def fbm(w, h, cells, octaves, seed, gain=0.5):
    out = np.zeros((h, w)); amp = 1.0; tot = 0.0; c = cells
    for o in range(octaves):
        out += amp * value_noise(w, h, max(2, c), seed + o * 97)
        tot += amp; amp *= gain; c *= 2
    return out / tot


def save_ppm(name, img):
    img = np.clip(img, 0, 255).astype(np.uint8)
    h, w, _ = img.shape
    with open(os.path.join(TEX, name), "wb") as f:
        f.write(b"P6\n%d %d\n255\n" % (w, h))
        f.write(img.tobytes())
    print("  tex  %-14s %dx%d" % (name, w, h))


def tint(base, shade):
    return base[None, None, :] * shade[:, :, None]


def voronoi(w, h, count, seed):
    pts = np.random.default_rng(seed).random((count, 2)) * w
    ys, xs = np.mgrid[0:h, 0:w]
    d1 = np.full((h, w), 1e9); d2 = np.full((h, w), 1e9)
    idx = np.zeros((h, w), dtype=int)
    for i, (px, py) in enumerate(pts):
        dx = np.abs(xs - px); dx = np.minimum(dx, w - dx)
        dy = np.abs(ys - py); dy = np.minimum(dy, h - dy)
        d = np.sqrt(dx * dx + dy * dy)
        closer = d < d1
        d2 = np.where(closer, d1, np.minimum(d2, d))
        idx = np.where(closer, i, idx)
        d1 = np.where(closer, d, d1)
    return d1, d2, idx


def tex_grass():
    w = h = 512
    n = fbm(w, h, 8, 5, 11); n2 = fbm(w, h, 64, 3, 41)
    shade = 0.72 + 0.55 * n + 0.18 * (n2 - 0.5)
    img = tint(np.array([74.0, 104.0, 56.0]), shade)
    clump = fbm(w, h, 16, 3, 77)
    img -= (np.clip(clump - 0.55, 0, 1) * 90)[:, :, None] * np.array([0.6, 0.7, 0.5])
    r = np.random.default_rng(5)
    img += ((r.random((h, w)) > 0.992).astype(float) * 22)[:, :, None]
    img[r.random((h, w)) > 0.9997] = np.array([228.0, 216.0, 150.0])
    save_ppm("grass.ppm", img)


def tex_cobble():
    w = h = 512
    d1, d2, idx = voronoi(w, h, 110, 7)
    edge = d2 - d1
    stone = np.clip(edge / 7.0, 0, 1)
    per = np.random.default_rng(3).random(110)[idx]
    n = fbm(w, h, 32, 4, 303)
    shade = 0.55 + 0.5 * per + 0.22 * (n - 0.5)
    shade *= 0.45 + 0.55 * stone
    shade += 0.18 * np.clip(1.0 - np.abs(edge - 9.0) / 4.0, 0, 1)
    img = tint(np.array([150.0, 143.0, 131.0]), shade)
    mortar = (stone < 0.06)
    img[mortar] = np.array([62.0, 58.0, 50.0]) * (0.8 + 0.4 * n[mortar])[:, None]
    save_ppm("cobble.ppm", img)


def tex_brick():
    w = h = 512
    rows, cols = 16, 8
    bh, bw = h // rows, w // cols
    ys, xs = np.mgrid[0:h, 0:w]
    row = (ys // bh) % rows
    x = (xs + (row % 2) * (bw // 2)) % w
    col = (x // bw) % cols; bx = x % bw; by = ys % bh
    mortar = (bx < 3) | (by < 3)
    bt = np.random.default_rng(9).random((rows, cols))[row, col]
    n = fbm(w, h, 48, 4, 515)
    shade = 0.72 + 0.4 * bt + 0.2 * (n - 0.5)
    shade += 0.16 * (by < 7) - 0.14 * (by > bh - 6)
    img = tint(np.array([168.0, 96.0, 74.0]), shade)
    img[mortar] = np.array([176.0, 170.0, 158.0]) * (0.85 + 0.3 * n[mortar])[:, None]
    st = fbm(w, h, 8, 3, 88)
    img -= (np.clip(st - 0.62, 0, 1) * 150)[:, :, None] * np.array([0.5, 0.8, 0.4])
    save_ppm("brick.ppm", img)


def tex_roof():
    w = h = 512
    rows, cols = 14, 12
    bh, bw = h // rows, w // cols
    ys, xs = np.mgrid[0:h, 0:w]
    row = (ys // bh) % rows
    x = (xs + (row % 2) * (bw // 2)) % w
    col = (x // bw) % cols; bx = x % bw; by = ys % bh
    tt = np.random.default_rng(21).random((rows, cols))[row, col]
    n = fbm(w, h, 40, 4, 707)
    shade = 0.70 + 0.45 * tt + 0.18 * (n - 0.5)
    shade += 0.20 * (by < 6) - 0.30 * (by > bh - 5) - 0.16 * (bx < 3)
    img = tint(np.array([136.0, 78.0, 62.0]), shade)
    img[by > bh - 5] *= 0.55
    save_ppm("roof.ppm", img)


def tex_wood():
    w = h = 512
    planks = 6
    pw = w // planks
    ys, xs = np.mgrid[0:h, 0:w]
    pi = (xs // pw) % planks; px = xs % pw
    r2 = np.random.default_rng(33)
    pt = r2.random(planks)[pi]
    grain = fbm(w, h, 24, 4, 121)
    fine = value_noise(w, h, 128, 909)
    shade = 0.68 + 0.34 * pt + 0.30 * (grain - 0.5) + 0.10 * (fine - 0.5)
    shade += 0.10 * np.sin(xs * 0.35 + grain * 9.0)
    img = tint(np.array([150.0, 108.0, 68.0]), shade)
    img[(px < 3) | (px > pw - 3)] *= 0.42
    for k in range(4):
        cx, cy = r2.integers(0, w), r2.integers(0, h)
        d = np.hypot(xs - cx, ys - cy)
        m = np.clip(1.0 - d / 18.0, 0, 1) ** 2
        img *= (1.0 - 0.55 * m)[:, :, None]
    save_ppm("wood.ppm", img)


def tex_stone():
    w = h = 512
    d1, d2, idx = voronoi(w, h, 48, 17)
    edge = d2 - d1
    n = fbm(w, h, 24, 5, 404)
    per = np.random.default_rng(19).random(48)[idx]
    shade = 0.60 + 0.45 * per + 0.35 * (n - 0.5)
    shade *= 0.55 + 0.45 * np.clip(edge / 6.0, 0, 1)
    img = tint(np.array([146.0, 142.0, 134.0]), shade)
    img[edge < 3] *= 0.45
    save_ppm("stone.ppm", img)


def tex_bark():
    w = h = 256
    n = fbm(w, h, 6, 4, 55)
    ys, xs = np.mgrid[0:h, 0:w]
    ridge = np.sin(xs * 0.55 + n * 6.0) * 0.5 + 0.5
    n2 = value_noise(w, h, 96, 77)
    shade = 0.55 + 0.35 * ridge + 0.30 * (n - 0.5) + 0.12 * (n2 - 0.5)
    save_ppm("bark.ppm", tint(np.array([118.0, 88.0, 62.0]), shade))


def tex_leaf():
    w = h = 256
    n = fbm(w, h, 10, 4, 66); n2 = fbm(w, h, 48, 3, 606)
    img = tint(np.array([74.0, 124.0, 66.0]), 0.55 + 0.6 * n + 0.3 * (n2 - 0.5))
    img[fbm(w, h, 20, 3, 606) < 0.30] *= 0.45
    img[n2 > 0.78] += np.array([26.0, 46.0, 18.0])
    save_ppm("leaf.ppm", img)


def tex_water():
    w = h = 256
    ys, xs = np.mgrid[0:h, 0:w]
    n = fbm(w, h, 12, 4, 88)
    rip = np.sin(xs * 0.11 + ys * 0.07 + n * 8.0) * 0.5 + 0.5
    rip2 = np.sin(xs * 0.05 - ys * 0.13 + n * 5.0) * 0.5 + 0.5
    img = tint(np.array([40.0, 86.0, 108.0]), 0.55 + 0.35 * rip + 0.22 * rip2 + 0.2 * (n - 0.5))
    img[(rip * rip2) > 0.70] += np.array([52.0, 60.0, 52.0])
    save_ppm("water.ppm", img)


def tex_plaster():
    w = h = 512
    n = fbm(w, h, 6, 5, 222); n2 = fbm(w, h, 96, 2, 224)
    img = tint(np.array([236.0, 226.0, 208.0]), 0.90 + 0.18 * (n - 0.5) + 0.06 * (n2 - 0.5))
    stain = np.clip(fbm(w, h, 5, 3, 999) - 0.60, 0, 1)
    img -= (stain * 170)[:, :, None] * np.array([0.7, 0.8, 0.9])
    save_ppm("plaster.ppm", img)


def tex_window():
    w = h = 128
    ys, xs = np.mgrid[0:h, 0:w]
    d = np.hypot((xs - w / 2) / (w / 2), (ys - h / 2) / (h / 2))
    glow = np.clip(1.15 - 0.55 * d, 0, 1)
    img = np.zeros((h, w, 3))
    img[:, :, 0] = 250 * glow + 20
    img[:, :, 1] = 200 * glow + 10
    img[:, :, 2] = 120 * glow + 30
    frame = (xs < 9) | (xs > w - 10) | (ys < 9) | (ys > h - 10)
    bar = (np.abs(xs - w // 2) < 4) | (np.abs(ys - h // 2) < 4)
    img[frame] = np.array([46.0, 34.0, 26.0])
    img[bar] = np.array([52.0, 38.0, 28.0])
    save_ppm("window.ppm", img)


def tex_cloth():
    w = h = 128
    ys, xs = np.mgrid[0:h, 0:w]
    band = ((xs + ys) // 16) % 2
    img = np.zeros((h, w, 3))
    img[:, :, 0] = np.where(band == 0, 196.0, 226.0)
    img[:, :, 1] = np.where(band == 0, 74.0, 214.0)
    img[:, :, 2] = np.where(band == 0, 78.0, 200.0)
    img *= (0.85 + 0.3 * fbm(w, h, 32, 3, 313))[:, :, None]
    save_ppm("cloth.ppm", img)


def tex_sky():
    w, h = 256, 512
    ys, xs = np.mgrid[0:h, 0:w]
    t = ys / (h - 1.0)
    top = np.array([84.0, 122.0, 196.0])
    mid = np.array([168.0, 198.0, 226.0])
    bot = np.array([248.0, 226.0, 196.0])
    img = np.zeros((h, w, 3))
    for c in range(3):
        img[:, :, c] = np.where(t < 0.55,
                                top[c] + (mid[c] - top[c]) * (t / 0.55),
                                mid[c] + (bot[c] - mid[c]) * ((t - 0.55) / 0.45))
    cl = fbm(w, h, 4, 5, 1234) * 0.7 + fbm(w, h, 12, 3, 4321) * 0.3
    mask = np.clip((cl - 0.52) * 4.0, 0, 1) * np.clip(1.0 - t * 1.15, 0, 1)
    img = img * (1 - mask[:, :, None] * 0.85) + 255.0 * mask[:, :, None] * 0.85
    save_ppm("sky.ppm", img)


def main():
    print("textures:")
    tex_grass(); tex_cobble(); tex_brick(); tex_roof(); tex_wood()
    tex_stone(); tex_bark(); tex_leaf(); tex_water(); tex_plaster()
    tex_window(); tex_cloth(); tex_sky()


if __name__ == "__main__":
    main()
