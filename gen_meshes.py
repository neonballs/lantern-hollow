#!/usr/bin/env python3
"""
Lantern Hollow - mesh generator.  Writes obj/*.obj.
Every triangle is wound so its normal points away from the mesh centre.
Run:  python3 gen_meshes.py
"""
import math, os, random

HERE = os.path.dirname(os.path.abspath(__file__))
OBJ = os.path.join(HERE, "obj")
os.makedirs(OBJ, exist_ok=True)


class M:
    def __init__(self):
        self.v = []
        self.f = []

    def add(self, x, y, z):
        self.v.append((float(x), float(y), float(z)))
        return len(self.v) - 1

    def tri(self, a, b, c):
        self.f.append((a, b, c))

    def quad(self, a, b, c, d):
        self.tri(a, b, c)
        self.tri(a, c, d)

    def write(self, name, centre=(0.0, 0.0, 0.0)):
        cx, cy, cz = centre
        out = []
        for (a, b, c) in self.f:
            p0, p1, p2 = self.v[a], self.v[b], self.v[c]
            ax, ay, az = p1[0] - p0[0], p1[1] - p0[1], p1[2] - p0[2]
            bx, by, bz = p2[0] - p0[0], p2[1] - p0[1], p2[2] - p0[2]
            nx = ay * bz - az * by
            ny = az * bx - ax * bz
            nz = ax * by - ay * bx
            mx = (p0[0] + p1[0] + p2[0]) / 3.0 - cx
            my = (p0[1] + p1[1] + p2[1]) / 3.0 - cy
            mz = (p0[2] + p1[2] + p2[2]) / 3.0 - cz
            if nx * mx + ny * my + nz * mz < 0:
                out.append((a, c, b))
            else:
                out.append((a, b, c))
        with open(os.path.join(OBJ, name), "w") as fh:
            fh.write("# lantern hollow\n")
            fh.write("o %s\n" % name.replace(".obj", ""))
            for (x, y, z) in self.v:
                fh.write("v %.4f %.4f %.4f\n" % (x, y, z))
            for (a, b, c) in out:
                fh.write("f %d %d %d\n" % (a + 1, b + 1, c + 1))
        print("  obj  %-18s %4d verts %5d tris" % (name, len(self.v), len(out)))


def box(m, cx, cy, cz, w, h, d):
    hw, hh, hd = w / 2.0, h / 2.0, d / 2.0
    x0, x1 = cx - hw, cx + hw
    y0, y1 = cy - hh, cy + hh
    z0, z1 = cz - hd, cz + hd
    v = [m.add(x0, y0, z0), m.add(x1, y0, z0), m.add(x1, y0, z1), m.add(x0, y0, z1),
         m.add(x0, y1, z0), m.add(x1, y1, z0), m.add(x1, y1, z1), m.add(x0, y1, z1)]
    m.quad(v[4], v[5], v[6], v[7])
    m.quad(v[0], v[1], v[2], v[3])
    m.quad(v[0], v[4], v[7], v[3])
    m.quad(v[1], v[2], v[6], v[5])
    m.quad(v[0], v[1], v[5], v[4])
    m.quad(v[3], v[7], v[6], v[2])
    return v


def cylinder(m, cx, cy, cz, r, h, seg=14, r_top=None, cap=True):
    if r_top is None:
        r_top = r
    bottom, top = [], []
    for i in range(seg):
        a = 2 * math.pi * i / seg
        bottom.append(m.add(cx + math.cos(a) * r, cy, cz + math.sin(a) * r))
        top.append(m.add(cx + math.cos(a) * r_top, cy + h, cz + math.sin(a) * r_top))
    for i in range(seg):
        j = (i + 1) % seg
        m.quad(bottom[i], bottom[j], top[j], top[i])
    if cap:
        ct = m.add(cx, cy + h, cz)
        for i in range(seg):
            j = (i + 1) % seg
            m.tri(ct, top[i], top[j])
    return bottom, top


def blob(m, cx, cy, cz, r, seed=1, squash=1.0, seg=14, rings=8):
    rnd = random.Random(seed)
    grid = []
    for j in range(rings + 1):
        lat = math.pi * j / rings
        row = []
        for i in range(seg):
            lon = 2 * math.pi * i / seg
            rr = r * (0.82 + 0.36 * rnd.random())
            row.append(m.add(cx + math.sin(lat) * math.cos(lon) * rr,
                             cy + math.cos(lat) * rr * squash,
                             cz + math.sin(lat) * math.sin(lon) * rr))
        grid.append(row)
    for j in range(rings):
        for i in range(seg):
            k = (i + 1) % seg
            a, b = grid[j][i], grid[j][k]
            c, d = grid[j + 1][k], grid[j + 1][i]
            m.tri(a, b, c)
            m.tri(a, c, d)


# --------------------------------------------------------------------------

def ground():
    m = M()
    half, n = 170.0, 30
    step = 2 * half / n
    for iz in range(n + 1):
        for ix in range(n + 1):
            m.add(-half + ix * step, 0.0, -half + iz * step)

    def vid(ix, iz):
        return iz * (n + 1) + ix
    for iz in range(n):
        for ix in range(n):
            a = vid(ix, iz); b = vid(ix + 1, iz)
            c = vid(ix + 1, iz + 1); d = vid(ix, iz + 1)
            m.quad(a, d, c, b)
    m.write("ground.obj", centre=(0.0, -60.0, 0.0))


def path():
    """Cobble strip following the same curve the camera walk uses."""
    m = M()
    n = 60
    hw = 1.55
    pts = []
    for i in range(n + 1):
        t = i / n
        z = -30.0 + t * 60.0
        x = math.sin(t * 3.1) * 4.0 + math.sin(t * 7.7) * 0.8
        pts.append((x, z))
    for i in range(n):
        x0, z0 = pts[i]; x1, z1 = pts[i + 1]
        dx, dz = x1 - x0, z1 - z0
        L = math.hypot(dx, dz)
        nx, nz = -dz / L, dx / L
        y = 0.03
        a = m.add(x0 + nx * hw, y, z0 + nz * hw)
        b = m.add(x0 - nx * hw, y, z0 - nz * hw)
        c = m.add(x1 - nx * hw, y, z1 - nz * hw)
        d = m.add(x1 + nx * hw, y, z1 + nz * hw)
        m.quad(a, b, c, d)
    m.write("path.obj", centre=(0.0, -50.0, 0.0))


def house():
    """Cottage at the origin: brick walls, gable roof, chimney."""
    m = M()
    w, h, d = 9.0, 4.2, 7.0
    box(m, 0.0, h / 2.0, 0.0, w, h, d)
    m.write("house_wall.obj", centre=(0.0, h / 2.0, 0.0))

    # roof: ridge along z, overhang all round
    r = M()
    hw, hd = w / 2.0 + 0.7, d / 2.0 + 0.6
    base_y = h - 0.05
    ridge_y = base_y + 2.6
    x0, x1 = -hw, hw
    z0, z1 = -hd, hd
    a = r.add(x0, base_y, z0); b = r.add(x0, base_y, z1)
    c = r.add(x1, base_y, z0); dd = r.add(x1, base_y, z1)
    r0 = r.add(0.0, ridge_y, z0); r1 = r.add(0.0, ridge_y, z1)
    r.quad(a, b, r1, r0)      # -x slope
    r.quad(c, r0, r1, dd)     # +x slope
    r.quad(a, c, dd, b)       # soffit
    # gable end triangles (plaster) are part of the wall mesh
    r.write("house_roof.obj", centre=(0.0, base_y - 1.0, 0.0))

    # gable ends as separate plaster mesh
    g = M()
    for zz, flip in ((z0 + 0.6, 1), (z1 - 0.6, 1)):
        t0 = g.add(-w / 2.0, h, zz)
        t1 = g.add(w / 2.0, h, zz)
        t2 = g.add(0.0, ridge_y - 0.1, zz)
        g.tri(t0, t1, t2)
    g.write("house_gable.obj", centre=(0.0, h, 0.0))

    # chimney
    ch = M()
    box(ch, -2.6, h + 1.6, 1.4, 1.1, 3.4, 1.1)
    ch.write("house_chimney.obj", centre=(-2.6, h + 1.6, 1.4))

    # door: a quad standing just proud of the -z wall
    dm = M()
    dw, dh = 1.5, 2.6
    zf = -d / 2.0 - 0.06
    p0 = dm.add(-dw / 2, 0.0, zf); p1 = dm.add(dw / 2, 0.0, zf)
    p2 = dm.add(dw / 2, dh, zf); p3 = dm.add(-dw / 2, dh, zf)
    dm.quad(p0, p1, p2, p3)
    dm.write("door.obj", centre=(0.0, dh / 2.0, zf + 3.0))

    # windows: two lit panes on the -z wall, one on each side wall
    wm = M()
    ww, wh = 1.35, 1.5
    for wx in (-3.0, 3.0):
        zz = -d / 2.0 - 0.05
        p0 = wm.add(wx - ww / 2, 1.9, zz); p1 = wm.add(wx + ww / 2, 1.9, zz)
        p2 = wm.add(wx + ww / 2, 1.9 + wh, zz); p3 = wm.add(wx - ww / 2, 1.9 + wh, zz)
        wm.quad(p0, p1, p2, p3)
    for sx in (-w / 2.0 - 0.05, w / 2.0 + 0.05):
        for wz in (-1.6, 1.6):
            p0 = wm.add(sx, 1.9, wz - ww / 2); p1 = wm.add(sx, 1.9, wz + ww / 2)
            p2 = wm.add(sx, 1.9 + wh, wz + ww / 2); p3 = wm.add(sx, 1.9 + wh, wz - ww / 2)
            wm.quad(p0, p1, p2, p3)
    wm.write("windows.obj", centre=(0.0, 2.6, 0.0))


def well():
    m = M()
    cylinder(m, 0.0, 0.0, 0.0, 1.35, 1.0, seg=16, cap=True)
    m.write("well_stone.obj", centre=(0.0, 0.5, 0.0))

    w = M()
    box(w, -1.35, 1.2, 0.0, 0.22, 2.4, 0.22)
    box(w, 1.35, 1.2, 0.0, 0.22, 2.4, 0.22)
    box(w, 0.0, 2.45, 0.0, 3.2, 0.18, 0.18)     # cross beam
    # little roof
    hw, hd = 1.9, 1.0
    a = w.add(-hw, 2.6, -hd); b = w.add(-hw, 2.6, hd)
    c = w.add(hw, 2.6, -hd); d = w.add(hw, 2.6, hd)
    r0 = w.add(0.0, 3.5, -hd); r1 = w.add(0.0, 3.5, hd)
    w.quad(a, b, r1, r0)
    w.quad(c, r0, r1, d)
    w.quad(a, c, d, b)
    w.write("well_wood.obj", centre=(0.0, 1.6, 0.0))


def trees():
    """One trunk mesh + one canopy mesh, both centred on the origin so the
    caller can place them with an entity transform."""
    t = M()
    cylinder(t, 0.0, 0.0, 0.0, 0.42, 3.2, seg=10, r_top=0.28, cap=False)
    t.write("trunk.obj", centre=(0.0, 1.6, 0.0))

    c = M()
    blob(c, 0.0, 3.4, 0.0, 1.5, seed=3, squash=0.85)
    blob(c, 1.0, 4.2, 0.5, 1.2, seed=8, squash=0.9)
    blob(c, -1.0, 4.1, -0.5, 1.15, seed=12, squash=0.9)
    blob(c, 0.2, 5.2, 0.2, 1.0, seed=17, squash=0.95)
    blob(c, -0.6, 4.7, 1.0, 0.95, seed=23, squash=0.9)
    blob(c, 0.8, 4.8, -1.0, 0.9, seed=29, squash=0.9)
    c.write("canopy.obj", centre=(0.0, 4.2, 0.0))


def fence():
    m = M()
    seg = 2.2
    for i in range(6):
        x = -seg * 2.5 + i * seg
        box(m, x, 0.55, 0.0, 0.14, 1.1, 0.14)
    box(m, 0.0, 0.80, 0.0, seg * 5.0, 0.11, 0.08)
    box(m, 0.0, 0.42, 0.0, seg * 5.0, 0.11, 0.08)
    m.write("fence.obj", centre=(0.0, 0.55, 0.0))


def lamp():
    m = M()
    cylinder(m, 0.0, 0.0, 0.0, 0.11, 2.9, seg=8, cap=False)
    box(m, 0.0, 2.95, 0.0, 0.36, 0.10, 0.36)
    m.write("lamp_post.obj", centre=(0.0, 1.5, 0.0))

    g = M()
    box(g, 0.0, 3.22, 0.0, 0.30, 0.44, 0.30)
    g.write("lamp_glass.obj", centre=(0.0, 3.22, 0.0))


def pond():
    m = M()
    cx, cz, rx, rz = 0.0, 0.0, 6.5, 5.0
    n = 26
    ring = []
    for i in range(n):
        a = 2 * math.pi * i / n
        rr = 1.0 + 0.12 * math.sin(a * 3.0) + 0.08 * math.sin(a * 5.0)
        ring.append(m.add(cx + math.cos(a) * rx * rr, 0.0, cz + math.sin(a) * rz * rr))
    ctr = m.add(cx, 0.0, cz)
    for i in range(n):
        j = (i + 1) % n
        m.tri(ctr, ring[i], ring[j])
    m.write("pond.obj", centre=(0.0, -20.0, 0.0))


def props():
    c = M()
    box(c, 0.0, 0.35, 0.0, 0.7, 0.7, 0.7)
    c.write("crate.obj", centre=(0.0, 0.35, 0.0))

    b = M()
    cylinder(b, 0.0, 0.0, 0.0, 0.36, 0.95, seg=12, cap=True)
    b.write("barrel.obj", centre=(0.0, 0.47, 0.0))

    r = M()
    blob(r, 0.0, 0.35, 0.0, 0.6, seed=5, squash=0.6, seg=8, rings=4)
    r.write("rock.obj", centre=(0.0, 0.35, 0.0))

    # sign board on two posts
    s = M()
    box(s, -0.45, 0.8, 0.0, 0.10, 1.6, 0.10)
    box(s, 0.45, 0.8, 0.0, 0.10, 1.6, 0.10)
    box(s, 0.0, 1.45, 0.0, 1.25, 0.55, 0.08)
    s.write("sign.obj", centre=(0.0, 1.1, 0.0))


def hills():
    """Ring of low mounds on the horizon - depth cue under the fog."""
    m = M()
    rnd = random.Random(4242)
    for i in range(11):
        a = 2 * math.pi * i / 11 + 0.21
        rad = 62.0 + rnd.random() * 16.0
        cx = math.cos(a) * rad
        cz = math.sin(a) * rad
        r = 13.0 + rnd.random() * 9.0
        h = 5.0 + rnd.random() * 9.0
        blob(m, cx, -2.0, cz, r, seed=100 + i, squash=h / r, seg=12, rings=5)
    m.write("hills.obj", centre=(0.0, -90.0, 0.0))


def main():
    print("meshes:")
    ground(); path(); house(); well(); trees(); fence(); lamp(); pond(); props(); hills()


if __name__ == "__main__":
    main()
