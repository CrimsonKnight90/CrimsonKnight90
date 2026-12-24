"""
Renderizador 3D por software — Python puro, sin dependencias.
Reino extendido con texturas procedurales triplanares (sillería, tejas, madera,
yeso, hierba, agua, metal y tela) horneadas para el README.
"""
import math
import random
import struct
import zlib
import time
from array import array


def norm(v):
    x, y, z = v
    l = math.sqrt(x * x + y * y + z * z)
    if l < 1e-12:
        return (0.0, 1.0, 0.0)
    return (x / l, y / l, z / l)


def sub(a, b):
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def add(a, b):
    return (a[0] + b[0], a[1] + b[1], a[2] + b[2])


def mul(a, s):
    return (a[0] * s, a[1] * s, a[2] * s)


def dot(a, b):
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def lin(h):
    h = h.lstrip('#')
    return ((int(h[0:2], 16) / 255.0) ** 2.2,
            (int(h[2:4], 16) / 255.0) ** 2.2,
            (int(h[4:6], 16) / 255.0) ** 2.2)


def basis(axis):
    a = norm(axis)
    h = (0.0, 1.0, 0.0) if abs(a[1]) < 0.9 else (1.0, 0.0, 0.0)
    u = norm(cross(a, h))
    return a, u, cross(a, u)


# ---------------------------------------------------------------- texturas
TEXSIZE = 256
TEXMASK = TEXSIZE - 1
TEXLIST = []
TEXINDEX = {}


def make_textures(progress=None):
    global TEXLIST, TEXINDEX
    if TEXLIST:
        return TEXLIST
    if progress:
        progress('texturas')
    TS = TEXSIZE
    rng = random.Random(20261224)
    G = 64
    grid = array('f', [rng.random() for _ in range(G * G)])

    def gv(x, y):
        return grid[(y % G) * G + (x % G)]

    def noise(x, y):
        xi = int(math.floor(x))
        yi = int(math.floor(y))
        xf = x - xi
        yf = y - yi
        u = xf * xf * (3 - 2 * xf)
        v = yf * yf * (3 - 2 * yf)
        a = gv(xi, yi)
        b = gv(xi + 1, yi)
        c = gv(xi, yi + 1)
        d = gv(xi + 1, yi + 1)
        return a * (1 - u) * (1 - v) + b * u * (1 - v) + c * (1 - u) * v + d * u * v

    def fbm(x, y, o=3):
        s = 0.0
        a = .5
        f = 1.0
        for _ in range(o):
            s += a * noise(x * f, y * f)
            f *= 2
            a *= .5
        return s

    def frac(v):
        return v - math.floor(v)

    def stone(u, v):
        rows = 5.0
        ry = v * rows
        row = int(math.floor(ry))
        fy = frac(ry)
        cx = u * 4.0 + (row % 2) * .5
        col = int(math.floor(cx))
        fx = frac(cx)
        mortar = 1 if (fy < .08 or fy > .94 or fx < .05 or fx > .96) else 0
        n = fbm(u * 26, v * 26, 3)
        tint = .86 + ((col * 7 + row * 13) % 5) * .05
        h = .16 + n * .1 if mortar else .62 + n * .3
        base = .5 + n * .12 if mortar else (.88 + n * .3) * tint
        return h, base * (0.94 if mortar else 1.02), base * .98, base * .94

    def plaster(u, v):
        n = fbm(u * 18, v * 18, 3)
        crack = 1 if abs(fbm(u * 7 + 3, v * 7, 2) - .5) < .016 else 0
        stain = max(0.0, fbm(u * 4 + 9, v * 4, 2) - .55) * 1.4
        h = .5 + n * .34 - (.4 if crack else 0)
        base = (.94 + n * .16 - stain * .22) * (.62 if crack else 1)
        return h, base, base * .985, base * .95

    def wood(u, v):
        warp = fbm(u * 5, v * 2.5, 2) * 2.2
        grain = math.sin((u * 13 + warp) * math.pi * 2) * .5 + .5
        fine = fbm(u * 90, v * 14, 2)
        knot = max(0.0, 1 - math.hypot((u - .32) * 3.2, (v - .6) * 1.4) * 4)
        h = .42 + grain * .4 + fine * .16 - knot * .3
        base = .78 + grain * .34 + fine * .12 - knot * .35
        return h, base * 1.05, base * .92, base * .78

    def tile(u, v):
        rows = 7.0
        ry = v * rows
        row = int(math.floor(ry))
        fy = frac(ry)
        cx = u * 6.0 + (row % 2) * .5
        fx = frac(cx)
        rnd_ = math.sin(fx * math.pi) ** .35
        lap = .35 if fy > .86 else 0.0
        n = fbm(u * 40, v * 40, 2)
        h = .35 + rnd_ * .5 + (1 - fy) * .18 - lap + n * .12
        base = (.82 + rnd_ * .3 - lap * .5 + n * .2) * (.9 + ((row * 5 + int(cx) * 3) % 4) * .05)
        return h, base * 1.06, base * .9, base * .9

    def slate(u, v):
        rows = 9.0
        ry = v * rows
        row = int(math.floor(ry))
        fy = frac(ry)
        cx = u * 7.0 + (row % 2) * .5
        fx = frac(cx)
        edge = .3 if (fy > .9 or fx < .04 or fx > .96) else 0.0
        n = fbm(u * 55, v * 55, 2)
        h = .5 + (1 - fy) * .22 - edge + n * .2
        base = .86 + n * .26 - edge * .6
        return h, base * .94, base * .98, base * 1.04

    def grass(u, v):
        n = fbm(u * 34, v * 34, 3)
        blade = fbm(u * 130, v * 66, 2)
        patch = fbm(u * 6 + 2, v * 6, 2)
        h = .4 + n * .36 + blade * .24
        g = .82 + n * .3 + blade * .2
        return h, g * (.86 + patch * .2), g * (.95 + patch * .12), g * .78

    def dirt(u, v):
        n = fbm(u * 24, v * 24, 3)
        peb = fbm(u * 100 + 7, v * 100, 2)
        rut = math.sin(u * math.pi * 4) * .06
        h = .45 + n * .34 + peb * .2 + rut
        base = .84 + n * .3 + peb * .18
        return h, base * 1.04, base * .95, base * .82

    def water(u, v):
        a = math.sin((u * 9 + fbm(u * 6, v * 6, 2) * 3) * math.pi * 2)
        b = math.sin((v * 11 + fbm(u * 5 + 4, v * 5, 2) * 3.4) * math.pi * 2)
        c = math.sin(((u + v) * 7 + fbm(u * 8, v * 8, 2) * 2) * math.pi * 2)
        rip = (a + b + c) / 3
        h = .5 + rip * .3
        base = .86 + max(0.0, rip) * .4
        return h, base * .86, base * .98, base * 1.08

    def metal(u, v):
        brush = fbm(u * 150, v * 8, 2)
        scr = 1 if abs(fbm(u * 9 + 1, v * 40, 2) - .5) < .012 else 0
        dent = fbm(u * 22, v * 22, 2)
        h = .5 + dent * .24 + brush * .1 - scr * .25
        base = .9 + brush * .18 + dent * .14 - scr * .3
        return h, base, base * .99, base * .96

    def fabric(u, v):
        weave = (math.sin(u * math.pi * 2 * 40) * .5 + .5) * (math.sin(v * math.pi * 2 * 40) * .5 + .5)
        n = fbm(u * 20, v * 20, 2)
        h = .35 + weave * .45 + n * .2
        base = .84 + weave * .26 + n * .16
        return h, base, base * .98, base * .96

    def leaf(u, v):
        n = fbm(u * 40, v * 40, 3)
        clump = fbm(u * 11 + 3, v * 11, 2)
        gap = .5 if clump < .34 else 1.0
        h = .35 + n * .45 + clump * .2
        base = (.78 + n * .42) * gap
        return h, base * .94, base * 1.04, base * .86

    def straw(u, v):
        stalk = math.sin(u * math.pi * 2 * 28 + fbm(u * 8, v * 3, 2) * 4) * .5 + .5
        n = fbm(u * 60, v * 20, 2)
        h = .4 + stalk * .4 + n * .2
        base = .82 + stalk * .3 + n * .16
        return h, base * 1.06, base * 1.02, base * .78

    def rock(u, v):
        n = fbm(u * 16, v * 16, 4)
        cr = 1 if abs(fbm(u * 5, v * 5, 2) - .5) < .022 else 0
        h = .45 + n * .44 - cr * .35
        base = .84 + n * .34 - cr * .3
        return h, base, base * .98, base * .95

    defs = [('stone', stone), ('plaster', plaster), ('wood', wood), ('tile', tile),
            ('slate', slate), ('grass', grass), ('dirt', dirt), ('water', water),
            ('metal', metal), ('fabric', fabric), ('leaf', leaf), ('straw', straw), ('rock', rock)]
    out = []
    for idx, (name, fn) in enumerate(defs):
        raw = array('f', [0.0]) * (TS * TS * 4)
        for y in range(TS):
            v = (y + .5) / TS
            for x in range(TS):
                u = (x + .5) / TS
                h, r, g, b = fn(u, v)
                i = (y * TS + x) * 4
                raw[i] = h
                raw[i + 1] = r
                raw[i + 2] = g
                raw[i + 3] = b
        tile_arr = array('f', [0.0]) * (TS * TS * 4)
        for y in range(TS):
            ym = ((y - 1) & TEXMASK) * TS
            yp = ((y + 1) & TEXMASK) * TS
            yc = y * TS
            for x in range(TS):
                xm = (x - 1) & TEXMASK
                xp = (x + 1) & TEXMASK
                gx = raw[(yc + xp) * 4] - raw[(yc + xm) * 4]
                gy = raw[(yp + x) * 4] - raw[(ym + x) * 4]
                emb = 1.0 + (gx * .62 - gy * .78) * 2.4
                if emb < .58:
                    emb = .58
                elif emb > 1.46:
                    emb = 1.46
                i = (yc + x) * 4
                j = i
                tile_arr[j] = raw[i + 1] * emb
                tile_arr[j + 1] = raw[i + 2] * emb
                tile_arr[j + 2] = raw[i + 3] * emb
                tile_arr[j + 3] = raw[i]
        TEXINDEX[name] = idx
        out.append(tile_arr)
    TEXLIST = out
    return out


def tex_id(name):
    return TEXINDEX.get(name, -1)


# ---------------------------------------------------------------- mallas
def smooth_normals(verts, faces):
    n = [[0.0, 0.0, 0.0] for _ in verts]
    for a, b, c in faces:
        p, q, r = verts[a], verts[b], verts[c]
        fx, fy, fz = cross(sub(q, p), sub(r, p))
        for i in (a, b, c):
            n[i][0] += fx
            n[i][1] += fy
            n[i][2] += fz
    return [norm(tuple(x)) for x in n]


def flat_mesh(verts, faces):
    V, N, F = [], [], []
    for a, b, c in faces:
        p, q, r = verts[a], verts[b], verts[c]
        nn = norm(cross(sub(q, p), sub(r, p)))
        i = len(V)
        V.extend([p, q, r])
        N.extend([nn, nn, nn])
        F.append((i, i + 1, i + 2))
    return V, N, F


def sphere(center, r, seg=9, rings=6):
    V, N, F = [], [], []
    for i in range(rings + 1):
        phi = math.pi * i / rings
        sp, cp = math.sin(phi), math.cos(phi)
        for j in range(seg):
            th = 2 * math.pi * j / seg
            n = (sp * math.cos(th), cp, sp * math.sin(th))
            V.append(add(center, mul(n, r)))
            N.append(n)
    for i in range(rings):
        for j in range(seg):
            a = i * seg + j
            b = i * seg + (j + 1) % seg
            c = (i + 1) * seg + j
            d = (i + 1) * seg + (j + 1) % seg
            F.append((a, c, d))
            F.append((a, d, b))
    return V, N, F


def capsule(a, b, r, seg=7, rings=2):
    ax, u, v = basis(sub(b, a))
    L = math.sqrt(sum((b[i] - a[i]) ** 2 for i in range(3)))
    prof = []
    for i in range(rings + 1):
        ang = -math.pi / 2 + (math.pi / 2) * i / rings
        prof.append((r * math.sin(ang), r * math.cos(ang)))
    prof.append((L, r))
    for i in range(1, rings + 1):
        ang = (math.pi / 2) * i / rings
        prof.append((L + r * math.sin(ang), r * math.cos(ang)))
    V, N, F = [], [], []
    for along, rad in prof:
        for j in range(seg):
            th = 2 * math.pi * j / seg
            radial = add(mul(u, math.cos(th)), mul(v, math.sin(th)))
            V.append(add(add(a, mul(ax, along)), mul(radial, rad)))
            if along < 0.0:
                N.append(norm(add(mul(radial, rad), mul(ax, along))))
            elif along > L:
                N.append(norm(add(mul(radial, rad), mul(ax, along - L))))
            else:
                N.append(radial)
    rows = len(prof)
    for i in range(rows - 1):
        for j in range(seg):
            p = i * seg + j
            q = i * seg + (j + 1) % seg
            r2 = (i + 1) * seg + j
            s = (i + 1) * seg + (j + 1) % seg
            F.append((p, r2, s))
            F.append((p, s, q))
    return V, N, F


def lathe(profile, center, seg=14, caps=True):
    V, N, F = [], [], []
    rows = len(profile)
    tang = []
    for i in range(rows):
        p0 = profile[max(0, i - 1)]
        p1 = profile[min(rows - 1, i + 1)]
        dr, dy = p1[0] - p0[0], p1[1] - p0[1]
        tang.append(norm((dy, -dr, 0.0)))
    for i, (rad, y) in enumerate(profile):
        tr, ty, _ = tang[i]
        for j in range(seg):
            th = 2 * math.pi * j / seg
            ct, st = math.cos(th), math.sin(th)
            V.append((center[0] + rad * ct, center[1] + y, center[2] + rad * st))
            N.append(norm((tr * ct, ty, tr * st)))
    for i in range(rows - 1):
        for j in range(seg):
            a = i * seg + j
            b = i * seg + (j + 1) % seg
            c = (i + 1) * seg + j
            d = (i + 1) * seg + (j + 1) % seg
            F.append((a, c, d))
            F.append((a, d, b))
    if caps:
        for idx, (rad, y) in ((0, profile[0]), (rows - 1, profile[-1])):
            if rad <= 0.001:
                continue
            base = len(V)
            nrm = (0.0, -1.0, 0.0) if idx == 0 else (0.0, 1.0, 0.0)
            V.append((center[0], center[1] + y, center[2]))
            N.append(nrm)
            for j in range(seg):
                th = 2 * math.pi * j / seg
                V.append((center[0] + rad * math.cos(th), center[1] + y, center[2] + rad * math.sin(th)))
                N.append(nrm)
            for j in range(seg):
                F.append((base, base + 1 + j, base + 1 + (j + 1) % seg))
    return V, N, F


def box(center, size, rot=0.0):
    w, h, d = size[0] / 2, size[1] / 2, size[2] / 2
    cy, sy = math.cos(rot), math.sin(rot)
    raw = [(-w, -h, -d), (w, -h, -d), (w, h, -d), (-w, h, -d),
           (-w, -h, d), (w, -h, d), (w, h, d), (-w, h, d)]
    V = [(center[0] + x * cy + z * sy, center[1] + y, center[2] - x * sy + z * cy) for x, y, z in raw]
    F = [(0, 3, 2), (0, 2, 1), (4, 5, 6), (4, 6, 7), (0, 4, 7), (0, 7, 3),
         (1, 2, 6), (1, 6, 5), (0, 1, 5), (0, 5, 4), (3, 7, 6), (3, 6, 2)]
    return flat_mesh(V, F)


def quad(p0, p1, p2, p3):
    return flat_mesh([p0, p1, p2, p3], [(0, 1, 2), (0, 2, 3)])


def octa(center, r):
    V = [(center[0], center[1] + r, center[2]), (center[0], center[1] - r, center[2]),
         (center[0] + r * .7, center[1], center[2]), (center[0] - r * .7, center[1], center[2]),
         (center[0], center[1], center[2] + r * .7), (center[0], center[1], center[2] - r * .7)]
    F = [(0, 2, 4), (0, 4, 3), (0, 3, 5), (0, 5, 2), (1, 4, 2), (1, 3, 4), (1, 5, 3), (1, 2, 5)]
    return flat_mesh(V, F)


def terrain(center, radius, seg=56, rings=10, height=None):
    height = height or (lambda x, z: 0.0)
    V, F = [], []
    V.append((center[0], center[1] + height(0, 0), center[2]))
    for i in range(1, rings + 1):
        rad = radius * i / rings
        for j in range(seg):
            th = 2 * math.pi * j / seg
            x, z = rad * math.cos(th), rad * math.sin(th)
            V.append((center[0] + x, center[1] + height(x, z), center[2] + z))
    for j in range(seg):
        F.append((0, 1 + j, 1 + (j + 1) % seg))
    for i in range(rings - 1):
        a0 = 1 + i * seg
        b0 = 1 + (i + 1) * seg
        for j in range(seg):
            k = (j + 1) % seg
            F.append((a0 + j, b0 + j, b0 + k))
            F.append((a0 + j, b0 + k, a0 + k))
    return V, smooth_normals(V, F), F


class Scene:
    def __init__(self):
        self.V, self.N, self.T, self.M = [], [], [], []

    def material(self, color, emissive=(0, 0, 0), spec=0.0, shin=26, tex=None, tscale=1.0):
        self.M.append((color, emissive, spec, shin, tex_id(tex) if tex else -1, tscale))
        return len(self.M) - 1

    def add(self, mesh, mat):
        verts, norms, faces = mesh
        base = len(self.V)
        self.V.extend(verts)
        self.N.extend(norms)
        for a, b, c in faces:
            self.T.append((base + a, base + b, base + c, mat))


SPUR = (0.0, -40.0)
LAKE = (36.0, 30.0, 13.0)
TOWN = (0.0, 14.0)
CAMP = (-46.0, -16.0)


def ground_h(x, z):
    h = (math.sin(x * .052) * math.cos(z * .045) * 2.1 +
         math.sin(x * .115 + z * .07) * .75 + math.cos(x * .021 - z * .031) * 1.3)
    dt = math.hypot(x - TOWN[0], z - TOWN[1])
    h *= max(0.0, min(1.0, (dt - 10) / 18)) * .8 + .2
    dl = math.hypot(x - LAKE[0], z - LAKE[1])
    if dl < LAKE[2] + 5:
        h = min(h, -1.4 + max(0.0, dl - LAKE[2]) * .55)
    dc = math.hypot(x - CAMP[0], z - CAMP[1])
    if dc < 10:
        h = max(h, 1.6 * (1 - dc / 10))
    return h


def human(sc, pos, face, pal, pose, scale=1.0):
    s = scale
    cf, sf = math.cos(face), math.sin(face)

    def rel(x, y, z):
        return ((x * cf + z * sf) * s, y * s, (-x * sf + z * cf) * s)

    def loc(x, y, z):
        return (pos[0] + (x * cf + z * sf) * s, pos[1] + y * s, pos[2] + (-x * sf + z * cf) * s)

    hip_y = 0.92 + pose.get('hip', 0.0)
    lean = pose.get('lean', 0.0)
    hips = loc(0, hip_y, 0)
    chest = loc(0, hip_y + 0.55, lean * 0.35)
    head = loc(0, hip_y + 0.92, lean * 0.5)
    m_arm, m_trim, m_cloth = pal['armor'], pal['trim'], pal['cloth']
    m_skin, m_dark = pal['skin'], pal['dark']

    sc.add(capsule(hips, chest, 0.25 * s, 8, 2), m_arm)
    sc.add(sphere(loc(0, hip_y + 0.16, lean * 0.1), 0.26 * s, 8, 5), m_arm)
    sc.add(capsule(loc(-0.30, hip_y + 0.60, 0), loc(0.30, hip_y + 0.60, 0), 0.13 * s, 7, 1), m_arm)
    if pal['helm']:
        sc.add(sphere(head, 0.21 * s, 9, 6), m_arm)
        sc.add(box(loc(0, hip_y + 0.92, 0.19), (0.26 * s, 0.06 * s, 0.06 * s), face), pal['glow'])
        sc.add(lathe([(0.10, 0.0), (0.0, 0.30)], loc(0, hip_y + 1.05, -0.02), 7), m_cloth)
    else:
        sc.add(sphere(head, 0.19 * s, 9, 6), m_skin)
        sc.add(lathe([(0.26, 0.0), (0.0, 0.20)], loc(0, hip_y + 1.02, 0), 8), m_cloth)

    def arm(side, ang, bend):
        sh = loc(0.30 * side, hip_y + 0.60, 0)
        d = (math.sin(ang), -math.cos(ang), 0.0)
        el = loc(0.30 * side + d[0] * 0.34, hip_y + 0.60 + d[1] * 0.34, lean * 0.2)
        a2 = ang + bend
        hd = loc(0.30 * side + d[0] * 0.34 + math.sin(a2) * 0.32,
                 hip_y + 0.60 + d[1] * 0.34 - math.cos(a2) * 0.32,
                 math.sin(a2) * 0.12 + lean * 0.3)
        sc.add(sphere(sh, 0.15 * s, 7, 4), m_arm)
        sc.add(capsule(sh, el, 0.085 * s, 7, 1), m_arm)
        sc.add(capsule(el, hd, 0.075 * s, 7, 1), m_arm if pal['helm'] else m_skin)
        sc.add(sphere(hd, 0.085 * s, 7, 4), m_arm if pal['helm'] else m_skin)
        return hd

    hand_r = arm(1, pose.get('armR', 0.15), pose.get('elbowR', -0.2))
    hand_l = arm(-1, pose.get('armL', -0.15), pose.get('elbowL', -0.2))

    def leg(side, ang, knee):
        hp = loc(0.14 * side, hip_y - 0.05, 0)
        kn = loc(0.14 * side + math.sin(ang) * 0.42, hip_y - 0.05 - math.cos(ang) * 0.42, 0)
        a2 = ang - knee
        ft = loc(0.14 * side + math.sin(ang) * 0.42 + math.sin(a2) * 0.40,
                 hip_y - 0.05 - math.cos(ang) * 0.42 - math.cos(a2) * 0.40, 0.02)
        sc.add(capsule(hp, kn, 0.11 * s, 7, 1), m_arm if pal['helm'] else m_cloth)
        sc.add(capsule(kn, ft, 0.095 * s, 7, 1), m_dark)
        sc.add(sphere(add(ft, rel(0, 0, 0.05)), 0.11 * s, 7, 4), m_dark)

    leg(1, pose.get('legL', 0.0), pose.get('kneeL', 0.0))
    leg(-1, pose.get('legR', 0.0), pose.get('kneeR', 0.0))

    if pal['cape']:
        sc.add(quad(loc(-0.26, hip_y + 0.66, -0.16), loc(0.26, hip_y + 0.66, -0.16),
                    loc(0.36, hip_y - 0.30, -0.34), loc(-0.36, hip_y - 0.30, -0.34)), pal['cape'])
    if pal.get('sword'):
        tipdir = norm(sub(loc(0.55, hip_y + 1.35, 0.55), hand_r)) if pose.get('sword_up') else norm(rel(0, -1, 0.12))
        sc.add(capsule(add(hand_r, mul(tipdir, -0.10 * s)), add(hand_r, mul(tipdir, 0.12 * s)), 0.035 * s, 5, 1), m_dark)
        sc.add(box(add(hand_r, mul(tipdir, 0.14 * s)), (0.26 * s, 0.05 * s, 0.05 * s), face), m_trim)
        tip = add(hand_r, mul(tipdir, 0.95 * s))
        sc.add(capsule(add(hand_r, mul(tipdir, 0.16 * s)), tip, 0.035 * s, 5, 1), pal['steel'])
    if pal.get('shield'):
        c = add(hand_l, rel(-0.10, -0.05, 0.06))
        sc.add(lathe([(0.0, -0.05), (0.28, -0.02), (0.30, 0.02), (0.0, 0.05)], c, 10), pal['cape'] or m_cloth)
        sc.add(sphere(add(c, rel(-0.05, 0, 0)), 0.07 * s, 7, 4), m_trim)
    tool = pal.get('tool')
    if tool == 'hammer':
        end = add(hand_r, rel(0.30, -0.30, 0.25))
        sc.add(capsule(hand_r, end, 0.03 * s, 5, 1), m_dark)
        sc.add(box(end, (0.22 * s, 0.14 * s, 0.14 * s), face), pal['steel'])
    elif tool == 'lute':
        c = add(hand_r, rel(-0.18, 0.05, 0.22))
        sc.add(sphere(c, 0.20 * s, 8, 5), m_cloth)
        sc.add(capsule(c, add(c, rel(0.05, 0.35, -0.1)), 0.035 * s, 5, 1), m_dark)
    elif tool == 'basket':
        c = add(hand_r, rel(-0.16, -0.02, 0.20))
        sc.add(lathe([(0.14, 0.0), (0.20, 0.16)], c, 8), m_cloth)
    elif tool == 'spear':
        sc.add(capsule(add(hand_r, rel(0, -0.7, 0)), add(hand_r, rel(0, 0.9, 0)), 0.03 * s, 5, 1), m_dark)
        sc.add(lathe([(0.07, 0.0), (0.0, 0.24)], add(hand_r, rel(0, 0.9, 0)), 6), pal['steel'])
    elif tool == 'book':
        sc.add(box(add(hand_r, rel(-0.18, 0.02, 0.24)), (0.30 * s, 0.05 * s, 0.22 * s), face), m_cloth)
    elif tool == 'broom':
        end = add(hand_r, rel(0.18, -0.75, 0.30))
        sc.add(capsule(hand_r, end, 0.03 * s, 5, 1), m_dark)
        sc.add(lathe([(0.02, 0.0), (0.16, -0.22)], end, 6), m_cloth)
    elif tool == 'rod':
        sc.add(capsule(hand_r, add(hand_r, rel(0.55, 0.55, 0.75)), 0.022 * s, 5, 1), m_dark)
    return add(head, (0, 0.35 * s, 0))


def build_scene(repos, biome, weather, seed=90210):
    rng = random.Random(seed)
    sc = Scene()
    meta = {'towers': [], 'chars': [], 'anchors': {}}

    stone = sc.material(lin('#6E6A62'), spec=0.05, tex='stone', tscale=.55)
    darkstone = sc.material(lin('#3A3436'), tex='stone', tscale=.8)
    white = sc.material(lin('#DDD7C7'), spec=0.08, tex='plaster', tscale=.5)
    plaster = sc.material(lin('#D8C7A8'), tex='plaster', tscale=.42)
    timber = sc.material(lin('#4A3222'), tex='wood', tscale=.85)
    tile = sc.material(lin('#8E2438'), lin('#2A0208'), 0.1, tex='tile', tscale=.85)
    slate = sc.material(lin('#44566A'), spec=0.15, tex='slate', tscale=1.05)
    gold = sc.material(lin('#B8912A'), lin('#FFD700'), 0.85, 60, tex='metal', tscale=1.6)
    win = sc.material(lin('#120A06'), lin('#FFC966'))
    ember = sc.material(lin('#1A0A06'), lin('#FF6B3D'))
    ground = sc.material(lin('#33402C'), tex='grass', tscale=1.5)
    sand = sc.material(lin('#6B5A3A'), tex='dirt', tscale=.7)
    water = sc.material(lin('#0E2E42'), lin('#0E3A52'), 0.7, 90, tex='water', tscale=.35)
    leafR = sc.material(lin('#8E1A38'), lin('#2A0210'), tex='leaf', tscale=1.1)
    leafG = sc.material(lin('#27492F'), tex='leaf', tscale=1.3)
    trunk = sc.material(lin('#4A3222'), tex='wood', tscale=1.0)
    rock = sc.material(lin('#4A4640'), tex='rock', tscale=.7)
    mountain = sc.material(lin('#2E2A32'), tex='rock', tscale=.09)
    snowm = sc.material(lin('#C9C4D0'), spec=0.2, tex='rock', tscale=.16)
    crop = sc.material(lin('#8A9B44'), tex='straw', tscale=1.4)
    canvasm = sc.material(lin('#B01030'), tex='fabric', tscale=1.5)
    steel = sc.material(lin('#C9D2E0'), spec=0.9, shin=80, tex='metal', tscale=1.4)
    arcane = sc.material(lin('#1C0F28'), lin('#A78BFA'), tex='fabric', tscale=1.2)
    ice = sc.material(lin('#12222E'), lin('#38BDF8'), tex='fabric', tscale=1.2)
    dirt = sc.material(lin('#5A4632'), tex='dirt', tscale=.5)

    sc.add(terrain((0, 0, 0), 96, 60, 11, ground_h), ground)
    sc.add(terrain((LAKE[0], -0.55, LAKE[1]), LAKE[2] + 1.5, 30, 3), water)
    sc.add(terrain((LAKE[0], -0.6, LAKE[1]), LAKE[2] + 4, 26, 2), sand)

    for i in range(18):
        a = i / 18 * math.pi * 2 + rng.uniform(-.1, .1)
        r = 96 + rng.random() * 26
        x, z = math.cos(a) * r, math.sin(a) * r
        h = 26 + rng.random() * 40
        w = 17 + rng.random() * 12
        sc.add(lathe([(w, 0), (w * .35, h * .7), (0.02, h)], (x, -4, z), 9), mountain)
        sc.add(lathe([(w * .3, 0), (0.02, h * .28)], (x, -4 + h * .72, z), 9), snowm)

    def road(pts, w):
        for i in range(len(pts) - 1):
            a, b = pts[i], pts[i + 1]
            mx, mz = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
            ln = math.hypot(b[0] - a[0], b[1] - a[1])
            ang = math.atan2(b[1] - a[1], b[0] - a[0])
            sc.add(box((mx, ground_h(mx, mz) + .06, mz), (ln, .12, w), -ang), dirt)

    road([(0, 44), (0, 30), (0, 15), (0, 2), (0, -8)], 4.2)
    road([(0, 15), (10, 17), (18, 12), (21, 7), (27, 16), (24, 28)], 3.2)
    road([(0, 15), (-10, 14), (-20, 18), (-25, 28)], 3)
    road([(0, 15), (-12, 10), (-24, 4), (-38, -6), (-46, -14)], 2.8)

    gaps = [(math.pi / 2, .13), (0.0, .11), (math.pi, .11)]

    def in_gap(a):
        for g, w in gaps:
            if abs((a - g + math.pi) % (2 * math.pi) - math.pi) < w:
                return True
        return False

    WR = 38.0
    for i in range(52):
        a = (i + .5) / 52 * math.pi * 2
        if in_gap(a):
            continue
        x, z = math.cos(a) * WR, 6 + math.sin(a) * WR
        y = ground_h(x, z)
        sc.add(box((x, y + 2.3, z), (4.7, 5, 1.6), -a + math.pi / 2), stone)
        for k in (-1.5, 0, 1.5):
            sc.add(box((x + math.cos(a + math.pi / 2) * k, y + 5.1, z + math.sin(a + math.pi / 2) * k),
                       (.7, .7, 1.7), -a + math.pi / 2), stone)
    for i in range(12):
        a = i / 12 * math.pi * 2
        if in_gap(a):
            continue
        x, z = math.cos(a) * WR, 6 + math.sin(a) * WR
        y = ground_h(x, z)
        sc.add(lathe([(2.1, 0), (1.9, 7.4)], (x, y, z), 12), stone)
        sc.add(lathe([(2.9, 0), (0.02, 2.2)], (x, y + 7.4, z), 12), slate)
        sc.add(sphere((x, y + 9.8, z), .22, 7, 4), gold)
    for ga, _ in gaps:
        for s in (-1, 1):
            a = ga + s * .15
            x, z = math.cos(a) * WR, 6 + math.sin(a) * WR
            y = ground_h(x, z)
            sc.add(lathe([(2.6, 0), (2.3, 9.4)], (x, y, z), 12), stone)
            sc.add(lathe([(3.4, 0), (0.02, 2.8)], (x, y + 9.4, z), 12), tile)
            sc.add(sphere((x, y + 12.4, z), .28, 7, 4), gold)

    spur_prof = [(26, 0), (25, 2), (24, 4), (21, 4.6), (21, 8), (18, 8.6), (18, 12), (15, 12.6),
                 (15, 16), (12, 16.6), (12, 20), (9, 20.6), (9, 24), (6.5, 24.6), (6.5, 28), (0.02, 28.2)]
    sc.add(lathe(spur_prof, (SPUR[0], 0, SPUR[1]), 40), rock)
    tiers = [(4, 24), (8, 21), (12, 18), (16, 15), (20, 12), (24, 9)]
    for ti, (ty, tr) in enumerate(tiers):
        for i in range(26):
            a = math.pi * .86 + i / 25 * math.pi * 1.28
            if abs(a - math.pi * 1.5) < .1:
                continue
            x = SPUR[0] + math.cos(a) * (tr - .7)
            z = SPUR[1] - math.sin(a) * (tr - .7)
            sc.add(box((x, ty + 1.3, z), (2.2, 2.6, .9), -a + math.pi / 2), white)
            if i % 3 == 0:
                sc.add(box((x, ty + 2.85, z), (.5, .5, 1), -a + math.pi / 2), white)
        for a in (math.pi * .86, math.pi * 2.14, math.pi * 1.4, math.pi * 1.6):
            x = SPUR[0] + math.cos(a) * (tr - .7)
            z = SPUR[1] - math.sin(a) * (tr - .7)
            sc.add(lathe([(1.15, 0), (1.0, 4.4)], (x, ty, z), 10), white)
            sc.add(lathe([(1.6, 0), (0.02, 1.7)], (x, ty + 4.4, z), 10), slate)
            sc.add(sphere((x, ty + 6.2, z), .16, 6, 4), gold)
        for k in range(3 + ti % 2):
            a = math.pi * (1.05 + k * .32)
            rr = tr * .55
            x = SPUR[0] + math.cos(a) * rr
            z = SPUR[1] - math.sin(a) * rr
            sc.add(box((x, ty + .85, z), (2.2, 1.7, 2), -a), white)
            sc.add(lathe([(1.6, 0), (0.02, 1.1)], (x, ty + 1.7, z), 4), slate)
            sc.add(box((x, ty + .9, z + 1.02), (.4, .45, .08), -a), win)
    for i in range(18):
        t = i / 18
        sc.add(box((0, t * 4 + .2, -8 - t * 8.4), (7.2, .42, .8), 0), white)
    sc.add(lathe([(2.5, 0), (2.3, 12)], (0, 28, SPUR[1]), 16), white)
    sc.add(lathe([(3.2, 0), (0.02, 6.4)], (0, 40.4, SPUR[1]), 16), slate)
    sc.add(sphere((0, 47.2, SPUR[1]), .34, 8, 5), gold)
    sc.add(capsule((0, 47.4, SPUR[1]), (0, 50.4, SPUR[1]), .07, 5, 1), gold)
    sc.add(quad((0, 50.4, SPUR[1]), (0, 48.6, SPUR[1]), (2.4, 49, SPUR[1] + .2), (2.4, 50.2, SPUR[1] + .2)), canvasm)
    for i in range(4):
        a = i / 4 * math.pi * 2 + math.pi / 4
        x, z = math.cos(a) * 3.4, SPUR[1] + math.sin(a) * 3.4
        sc.add(lathe([(.85, 0), (.75, 6.8)], (x, 28, z), 9), white)
        sc.add(lathe([(1.2, 0), (0.02, 1.9)], (x, 34.8, z), 9), slate)
    for i in range(6):
        x = (i - 2.5) * 4.2
        sc.add(lathe([(1.1, 0), (.7, 14)], (x, 0, SPUR[1] + 22.5), 8), white)
    sc.add(box((0, 5.7, SPUR[1] + 23.4), (9, 3.4, 3), 0), white)
    sc.add(box((0, 5.6, SPUR[1] + 25), (4.6, 3.2, .3), 0), darkstone)
    sc.add(sphere((-3.2, 5.6, SPUR[1] + 25.4), .3, 7, 4), ember)
    sc.add(sphere((3.2, 5.6, SPUR[1] + 25.4), .3, 7, 4), ember)

    def house(x, z, ry, s, big=False):
        y = ground_h(x, z)
        w, h, d = 3.4 * s, 2.2 * s, 3 * s
        sc.add(box((x, y + h / 2, z), (w, h, d), ry), plaster)
        top = y + h
        if big:
            sc.add(box((x, y + h + h * .41, z), (w * 1.1, h * .82, d * 1.1), ry), plaster)
            sc.add(box((x, y + h + .04, z), (w * 1.14, .14, d * 1.14), ry), timber)
            top = y + h + h * .82
        for sx in (-1, 1):
            for sz in (-1, 1):
                lx, lz = sx * w / 2, sz * d / 2
                px = x + lx * math.cos(ry) + lz * math.sin(ry)
                pz = z - lx * math.sin(ry) + lz * math.cos(ry)
                sc.add(capsule((px, y, pz), (px, top, pz), .1 * s, 5, 1), timber)
        sc.add(lathe([(w * .78, 0), (0.02, 1.5 * s)], (x, top, z), 4), tile)
        sc.add(box((x, y + h * .55, z), (w * 1.02, .12, d * 1.02), ry), timber)
        dx = x + math.sin(ry) * (d / 2 + .03)
        dz = z + math.cos(ry) * (d / 2 + .03)
        sc.add(box((dx, y + .75, dz), (.85, 1.5, .12), ry), timber)
        for sx in (-1, 1):
            lx = sx * w * .3
            wx = x + lx * math.cos(ry) + math.sin(ry) * (d / 2 + .03)
            wz = z - lx * math.sin(ry) + math.cos(ry) * (d / 2 + .03)
            sc.add(box((wx, y + 1.45, wz), (.55, .6, .1), ry), win)
            if big:
                sc.add(box((wx, y + h + h * .45, wz), (.5, .55, .1), ry), win)
        cx = x + math.cos(ry) * w * .3 - math.sin(ry) * d * .25
        cz = z - math.sin(ry) * w * .3 - math.cos(ry) * d * .25
        sc.add(capsule((cx, top, cz), (cx, top + 1.8, cz), .24, 6, 1), darkstone)
        meta['anchors'].setdefault('chimneys', []).append((cx, top + 2, cz))

    for x, z, ry, s in [(-9, 8, .4, 1), (-14, 15, 1.1, 1.1), (-6, 24, -.3, .95), (8, 25, 2.4, 1.05),
                        (14, 12, -1.2, 1), (16, 22, .7, .9), (-18, 26, .2, 1.1), (6, 6, 2.9, 1),
                        (-12, 3, 1.7, 1.05), (18, 4, -.7, .95), (-20, 10, .9, 1), (12, 32, 2.1, 1.05),
                        (-4, 33, .1, .9), (-22, 20, 1.4, 1), (22, 16, -2.2, .95), (-27, 12, .6, 1.05),
                        (24, 26, 1.9, .9), (-16, 34, -.9, 1), (4, 36, 3, .95), (-24, 34, .4, 1)]:
        house(x, z, ry, s, True)
    house(-13, 24, .5, 1.5, True)

    fy = ground_h(0, 15)
    sc.add(lathe([(3.2, 0), (3.2, .7)], (0, fy, 15), 18), stone)
    sc.add(terrain((0, fy + .72, 15), 2.7, 18, 2), water)
    sc.add(capsule((0, fy, 15), (0, fy + 2.3, 15), .35, 8, 1), stone)
    sc.add(sphere((0, fy + 2.6, 15), .5, 9, 6), gold)
    for sx, sz, i in [(7.5, 12, 0), (10, 16, 1), (5, 19, 2), (-8, 17, 3)]:
        y = ground_h(sx, sz)
        for dx, dz in ((-.8, -.6), (.8, -.6), (-.8, .6), (.8, .6)):
            sc.add(capsule((sx + dx, y, sz + dz), (sx + dx, y + 1.6, sz + dz), .08, 5, 1), timber)
        sc.add(box((sx, y + 1.66, sz), (2.2, .12, 1.8), i * .3), canvasm)
        sc.add(box((sx, y + .95, sz), (2, .16, 1.4), i * .3), timber)
    fyy = ground_h(0, 22)
    sc.add(lathe([(.5, 0), (.2, .6), (0.02, 1.1)], (0, fyy, 22), 9), ember)
    for bx, bz, br in [(-3.4, 22, .3), (3.4, 22, -.3), (0, 26, 0)]:
        y = ground_h(bx, bz)
        sc.add(box((bx, y + .45, bz), (1.8, .14, .55), br), timber)
    ay = ground_h(-10, 11)
    sc.add(box((-10, ay + .28, 11), (1, .55, .55), 0), darkstone)
    sc.add(sphere((-11.4, ay + .5, 11), .34, 8, 5), ember)
    cy2 = ground_h(-6.5, 19)
    sc.add(lathe([(1.1, 0), (1.1, .8)], (-6.5, cy2, 19), 12), darkstone)
    wy = ground_h(12, 19)
    sc.add(lathe([(1.2, 0), (1.2, .9)], (12, wy, 19), 12), stone)
    sc.add(lathe([(1.7, 0), (0.02, .7)], (12, wy + 2.1, 19), 10), tile)
    ty2 = ground_h(-15, 4)
    sc.add(box((-15, ty2 + 1.7, 4), (5, 3.4, 4), 0), white)
    sc.add(lathe([(3.4, 0), (0.02, 2)], (-15, ty2 + 3.4, 4), 4), slate)
    sc.add(lathe([(1, 0), (.9, 5)], (-15, ty2 + 3.4, 2.6), 10), white)
    sc.add(lathe([(1.5, 0), (0.02, 2.4)], (-15, ty2 + 8.4, 2.6), 10), slate)
    my = ground_h(-33, 25)
    sc.add(lathe([(2.2, 0), (1.9, 6.8)], (-33, my, 25), 12), stone)
    sc.add(lathe([(2.8, 0), (0.02, 2)], (-33, my + 6.8, 25), 12), tile)
    for i in range(4):
        a = i / 4 * math.pi * 2 + .4
        sc.add(box((-33 + math.cos(a) * 2.4, my + 6.2 + math.sin(a) * 2.4, 27.4),
                   (.35, 5.2, .12), 0), timber)

    for i in range(9):
        sc.add(box((19.6 + i * .95, .3, 29.5), (.9, .16, 3.4), 0), timber)
    by = ground_h(21, 7)
    sc.add(box((21, by + 2.6, 7), (8, .4, 3.6), 0), stone)
    for s in (-1, 1):
        sc.add(box((21, by + 3, 7 + s * 1.7), (8, .6, .3), 0), stone)
    for i in range(9):
        t = i / 8
        sc.add(box((21, by - .4 + math.sin(t * math.pi) * 2.4, 7), (.9, .5, 3.4), 0), stone)

    cyp = ground_h(CAMP[0], CAMP[1])
    for dx, dz, m in ((-2.4, -1.6, arcane), (2.6, -.6, ice), (.4, 2.6, arcane)):
        sc.add(lathe([(2.4, 0), (0.02, 2.6)], (CAMP[0] + dx, cyp, CAMP[1] + dz), 10), m)
    for i in range(14):
        a = i / 14 * math.pi * 2
        sc.add(capsule((CAMP[0] + math.cos(a) * 7, cyp, CAMP[1] + math.sin(a) * 7),
                       (CAMP[0] + math.cos(a) * 7, cyp + 2.2, CAMP[1] + math.sin(a) * 7), .14, 5, 1), timber)
    sc.add(lathe([(.45, 0), (0.02, .9)], (CAMP[0] + 3.4, cyp, CAMP[1] + 2), 8), arcane)

    for r in range(8):
        for c in range(14):
            x, z = -30 + c * .7, 25 + r * .8
            sc.add(lathe([(.13, 0), (0.02, .7)], (x, ground_h(x, z), z), 5), crop)

    def tree(x, z, s, pine=False):
        y = ground_h(x, z)
        sc.add(capsule((x, y, z), (x, y + 2.3 * s, z), .2 * s, 6, 1), trunk)
        if pine:
            for i in range(3):
                sc.add(lathe([(1.5 * s - i * .34 * s, 0), (0.02, 2 * s)],
                             (x, y + 2 * s + i * 1.1 * s, z), 8), leafG)
        else:
            for i in range(2):
                sc.add(sphere((x + (i - .5) * .5 * s, y + 2.7 * s + i * .7 * s, z + (i % 2 - .5) * .4 * s),
                              (1.15 - i * .25) * s, 8, 5), leafR)

    clusters = [(-42, 4, 20), (-30, -14, 16), (30, -18, 18), (46, 10, 16), (-52, 30, 14),
                (12, 44, 12), (-14, 46, 12), (52, 42, 14), (-56, -24, 16), (24, -34, 14)]
    placed = 0
    guard = 0
    while placed < 96 and guard < 4000:
        guard += 1
        cl = clusters[rng.randrange(len(clusters))]
        a = rng.random() * math.pi * 2
        r = math.sqrt(rng.random()) * cl[2]
        x, z = cl[0] + math.cos(a) * r, cl[1] + math.sin(a) * r
        if math.hypot(x, z) > 88:
            continue
        if math.hypot(x - TOWN[0], z - TOWN[1]) < 22:
            continue
        if math.hypot(x - LAKE[0], z - LAKE[1]) < LAKE[2] + 3:
            continue
        if math.hypot(x - SPUR[0], z - SPUR[1]) < 28:
            continue
        if math.hypot(x + 25, z - 29) < 10:
            continue
        tree(x, z, .8 + rng.random() * .8, pine=rng.random() < .35)
        placed += 1
    for i in range(40):
        a = rng.random() * math.pi * 2
        r = 26 + rng.random() * 56
        x, z = math.cos(a) * r, math.sin(a) * r
        sc.add(octa((x, ground_h(x, z), z), .4 + rng.random() * 1.1), rock)

    lang_col = {'Python': '#DC143C', 'JavaScript': '#F59E0B', 'TypeScript': '#6366F1',
                'C++': '#B91C1C', 'C': '#9F1239', 'HTML': '#FF6B3D', 'CSS': '#38BDF8',
                'Shell': '#34D399', 'PowerShell': '#60A5FA'}
    active = [r for r in repos if not r.get('fork')][:7]
    for i, repo in enumerate(active):
        a = i / max(1, len(active)) * math.pi * 2 + .4
        rad = 25 + (i % 2) * 3
        x, z = TOWN[0] + math.cos(a) * rad, TOWN[1] + math.sin(a) * rad
        y = ground_h(x, z)
        stars = repo.get('stargazers_count', repo.get('stars', 0)) or 0
        size = repo.get('size', 0) or 0
        h = 5 + min(7, size / 600.0) + stars * .55
        rr = 1.5 + (i % 3) * .16
        sc.add(lathe([(rr, 0), (rr * .9, h)], (x, y, z), 16), stone)
        sc.add(lathe([(rr * 1.12, 0), (rr * 1.12, .5)], (x, y + h, z), 16), stone)
        rm = sc.material(lin(lang_col.get(repo.get('language') or '', biome['roof_mid'])),
                         lin(biome['roof_dark']), 0.14, tex='tile', tscale=.85)
        sc.add(lathe([(rr * 1.35, 0), (0.02, 3.4)], (x, y + h + .5, z), 16), rm)
        sc.add(sphere((x, y + h + 4.1, z), .3, 8, 5), gold)
        for k in range(3):
            ang = a + math.pi
            sc.add(box((x + math.cos(ang) * rr * .95, y + h * (.3 + k * .22), z + math.sin(ang) * rr * .95),
                       (.44, .8, .1), -ang + math.pi / 2), win)
        for s in range(min(stars, 4)):
            aa = s * 1.7 + i
            sc.add(octa((x + math.cos(aa) * 1.6, y + h + 3.2 + s * .2, z + math.sin(aa) * 1.6), .16), gold)
        meta['towers'].append({'name': repo['name'], 'pos': (x, y + h + 5.4, z), 'stars': stars})

    for i in range(16):
        a = i / 16 * math.pi * 2
        r = 13 + (i % 3) * 4
        x, z = TOWN[0] + math.cos(a) * r, TOWN[1] + math.sin(a) * r
        y = ground_h(x, z)
        sc.add(capsule((x, y, z), (x, y + 2.4, z), .07, 5, 1), darkstone)
        sc.add(octa((x, y + 2.6, z), .24), win)

    def palette(armor, cloth, glow, helm=True, cape=None, **kw):
        d = {'armor': sc.material(lin(armor), spec=0.55, shin=48, tex='metal' if helm else 'fabric',
                                tscale=.9 if helm else 1.5),
             'trim': gold,
             'cloth': sc.material(lin(cloth), tex='fabric', tscale=1.4),
             'skin': sc.material(lin('#D9A87C')),
             'dark': sc.material(lin('#1A1016'), tex='fabric', tscale=1.8),
             'glow': sc.material(lin('#100804'), lin(glow)),
             'steel': steel,
             'cape': sc.material(lin(cape), tex='fabric', tscale=1.3) if cape else None,
             'helm': helm}
        d.update(kw)
        return d

    hp_pos = (0.0, ground_h(0, 20), 20.0)
    hp = human(sc, hp_pos, math.pi * .92,
               palette('#8B1024', '#B01030', '#FFD700', True, '#7A061D', sword=True, shield=True),
               {'armR': -2.0, 'elbowR': -0.35, 'armL': -0.55, 'elbowL': -0.7,
                'legL': 0.45, 'kneeL': 0.25, 'legR': -0.35, 'kneeR': 0.5,
                'lean': 0.05, 'sword_up': True}, 1.05)
    meta['chars'].append({'name': 'Caballero Carmesí', 'role': 'HÉROE', 'kind': 'hero',
                          'head': hp, 'line': '¡Por el main y por el reino!'})

    folk = [
        ((-10, 11), 0.9, '#8B5A2B', '#4A5D3A', 'hammer', 'Baldric', 'HERRERO',
         {'armR': -1.9, 'elbowR': -0.5, 'armL': -0.8, 'lean': 0.15}, 'El acero canta cuando compila.'),
        ((-2.6, 22), -0.6, '#A8642A', '#DC143C', 'lute', 'Lysandra', 'BARDO',
         {'armR': -1.0, 'elbowR': -0.6, 'armL': -1.1, 'elbowL': -0.7}, '♪ Balada para tu último merge.'),
        ((24, 29), 2.4, '#2F4858', '#38BDF8', 'rod', 'Nerea', 'PESCADORA',
         {'armR': -1.2, 'elbowR': -0.4, 'armL': -1.0}, 'Hoy pican los bugs, no los peces.'),
        ((7.5, 12), 3.0, '#4A5D3A', '#8B6914', 'basket', 'Tobal', 'MERCADER',
         {'armR': -1.2, 'elbowR': -0.5, 'armL': -1.2, 'elbowL': -0.5, 'legL': .3, 'legR': -.3},
         '¡Librerías frescas!'),
        ((0, 40), 1.4, '#334155', '#94A3B8', 'spear', 'Sena', 'GUARDIA',
         {'armR': -0.2, 'legL': .4, 'legR': -.4, 'kneeR': .3}, 'Ningún push sospechoso.'),
        ((-15, 7), .4, '#4C1D95', '#6D28D9', 'book', 'Orin', 'ERUDITO',
         {'armR': -1.15, 'elbowR': -.6, 'armL': -1.15, 'elbowL': -.6, 'lean': .12}, 'La documentación es un mapa.'),
        ((3, 17), -2.6, '#B01030', '#FFD700', None, 'Pip', 'APRENDIZ',
         {'armR': -2.2, 'armL': -2.0, 'legL': .7, 'kneeL': .5, 'legR': -.6}, '¡Quiero ser caballero del main!'),
        ((-6, 15), 2.0, '#6B4A2A', '#F59E0B', 'broom', 'Nima', 'BARRENDERA',
         {'armR': -.8, 'elbowR': -.3, 'armL': -.6, 'lean': .2}, 'Barro código muerto cada mañana.'),
        ((-25, 27), 1.2, '#5C6B32', '#C9D26B', 'basket', 'Ida', 'GRANJERA',
         {'armR': -.9, 'armL': -.7, 'lean': .35}, 'Cada semilla es un commit.'),
    ]
    for (x, z), face, tunic, hat, tool, name, role, pose, line in folk:
        pal = palette(tunic, hat, hat, False, None, tool=tool)
        head = human(sc, (x, ground_h(x, z), z), face, pal, pose, .62 if role == 'APRENDIZ' else .86)
        meta['chars'].append({'name': name, 'role': role, 'kind': 'folk', 'head': head, 'line': line})

    for (x, z, base), face, armor, glow, cape, name in [
            ((CAMP[0] - 1, CAMP[1] + 1.2, 0), -1.2, '#2A2438', '#A78BFA', '#2E1065', 'Sir Obsidiana'),
            ((CAMP[0] + 1.8, CAMP[1] + .6, 0), -1.9, '#28323F', '#38BDF8', '#0C4A6E', 'Caballero de Hielo'),
            ((21, 10, 0), 1.9, '#2F3A2C', '#34D399', '#14532D', 'Dama Espina')]:
        y = base if base else ground_h(x, z)
        pal = palette(armor, cape, glow, True, cape, sword=True, shield=True)
        head = human(sc, (x, y, z), face, pal,
                     {'armR': -1.7, 'elbowR': -.2, 'armL': -.4, 'legL': .25, 'legR': -.25, 'sword_up': True}, 1.0)
        meta['chars'].append({'name': name, 'role': 'RIVAL', 'kind': 'rival', 'head': head,
                              'line': 'Tu main caerá ante mi refactor.'})

    dp = (2.4, ground_h(2.4, 21.5), 21.5)
    dogp = palette('#6B4A2A', '#8B5A2B', '#FFD700', False)
    sc.add(capsule((dp[0], dp[1] + .42, dp[2] - .25), (dp[0], dp[1] + .45, dp[2] + .3), .17, 7, 2), dogp['cloth'])
    sc.add(sphere((dp[0], dp[1] + .58, dp[2] + .42), .15, 8, 5), dogp['cloth'])
    for dx, dz in ((-.12, -.2), (.12, -.2), (-.12, .22), (.12, .22)):
        sc.add(capsule((dp[0] + dx, dp[1] + .38, dp[2] + dz), (dp[0] + dx, dp[1] + .02, dp[2] + dz), .05, 5, 1), dogp['dark'])
    meta['chars'].append({'name': 'Sabueso Píxel', 'role': 'COMPAÑERO', 'kind': 'pet',
                          'head': (dp[0], dp[1] + .95, dp[2]), 'line': '¡Guau! (tests en verde)'})
    hen = sc.material(lin('#EDE4D3'), tex='fabric', tscale=3)
    for cx, cz in ((-24, 26), (-27, 30), (-22, 32), (-29, 27)):
        y = ground_h(cx, cz)
        sc.add(sphere((cx, y + .22, cz), .16, 7, 4), hen)
        sc.add(sphere((cx + .1, y + .36, cz + .06), .09, 7, 4), hen)
    return sc, meta


class Frame:
    def __init__(self, w, h):
        self.w, self.h = w, h
        self.c = array('f', [0.0]) * (w * h * 3)
        self.z = array('f', [1e9]) * (w * h)


def shadow_pass(sc, L, size=1024, extent=62.0, center=(0.0, 8.0, -6.0)):
    fl = mul(L, -1.0)
    rl = norm(cross(fl, (0, 1, 0)))
    ul = cross(rl, fl)
    buf = array('f', [1e9]) * (size * size)
    proj = []
    for p in sc.V:
        d = sub(p, center)
        proj.append(((dot(d, rl) / extent * .5 + .5) * size,
                     (.5 - dot(d, ul) / extent * .5) * size, dot(d, fl)))
    for i0, i1, i2, _ in sc.T:
        ax, ay, az = proj[i0]
        bx, by, bz = proj[i1]
        cx, cy, cz = proj[i2]
        area = (bx - ax) * (cy - ay) - (by - ay) * (cx - ax)
        if abs(area) < 1e-7:
            continue
        if area < 0:
            bx, by, bz, cx, cy, cz = cx, cy, cz, bx, by, bz
            area = -area
        x0 = max(0, int(min(ax, bx, cx)))
        x1 = min(size - 1, int(max(ax, bx, cx)) + 1)
        y0 = max(0, int(min(ay, by, cy)))
        y1 = min(size - 1, int(max(ay, by, cy)) + 1)
        if x1 < x0 or y1 < y0:
            continue
        inv = 1.0 / area
        A0, B0 = by - cy, cx - bx
        A1, B1 = cy - ay, ax - cx
        A2, B2 = ay - by, bx - ax
        C0, C1, C2 = bx * cy - cx * by, cx * ay - ax * cy, ax * by - bx * ay
        for y in range(y0, y1 + 1):
            fy, fx = y + .5, x0 + .5
            w0 = A0 * fx + B0 * fy + C0
            w1 = A1 * fx + B1 * fy + C1
            w2 = A2 * fx + B2 * fy + C2
            row = y * size
            for x in range(x0, x1 + 1):
                if w0 >= 0 and w1 >= 0 and w2 >= 0:
                    zz = (w0 * az + w1 * bz + w2 * cz) * inv
                    idx = row + x
                    if zz < buf[idx]:
                        buf[idx] = zz
                w0 += A0
                w1 += A1
                w2 += A2
    return buf, size, extent, center, rl, ul, fl


def rnd_u(rng, a, b):
    return a + rng.random() * (b - a)


def render(sc, W=1000, H=420, ss=2, eye=(46.0, 27.0, 60.0), target=(0.0, 11.0, -10.0),
           fov=36.0, weather='STARLIGHT', seed=90210, progress=None, tex=None):
    rng = random.Random(seed + 7)
    w, h = W * ss, H * ss
    fr = Frame(w, h)
    col, zbuf = fr.c, fr.z
    sky_top, sky_mid, sky_bot = lin('#04050A'), lin('#150714'), lin('#4A1024')
    fog_c = lin('#2A1220')
    key_c, rim_c = lin('#FFD9A0'), lin('#FF2A55')
    hemi_s, hemi_g = lin('#3A2030'), lin('#160E12')
    L = norm((.52, .62, .42))
    RIM = norm((-.6, .25, -.7))
    L0, L1, L2 = L
    e0, e1, e2 = eye
    TEXTS = tex or []
    TSZ = TEXSIZE
    TM = TEXMASK

    if progress:
        progress('cielo')
    aur_x = [max(0.0, math.sin(x * .0075) + .55 * math.sin(x * .021 + 1.3)) for x in range(w)]
    aur_col = [(0.9 + .1 * math.sin(x * .004),
                .18 + .55 * (.5 + .5 * math.sin(x * .0032)),
                .28 * (.5 + .5 * math.cos(x * .0032))) for x in range(w)]
    horizon = int(h * .58)
    for y in range(h):
        t = y / (h - 1)
        if t < .55:
            k = t / .55
            r = sky_top[0] + (sky_mid[0] - sky_top[0]) * k
            g = sky_top[1] + (sky_mid[1] - sky_top[1]) * k
            b = sky_top[2] + (sky_mid[2] - sky_top[2]) * k
        else:
            k = (t - .55) / .45
            r = sky_mid[0] + (sky_bot[0] - sky_mid[0]) * k
            g = sky_mid[1] + (sky_bot[1] - sky_mid[1]) * k
            b = sky_mid[2] + (sky_bot[2] - sky_mid[2]) * k
        row = array('f', (r, g, b)) * w
        if y < horizon:
            env = math.sin(math.pi * (y / horizon)) ** 1.6 * .16
            for x in range(w):
                a = aur_x[x] * env
                if a > .004:
                    aa = a * a
                    cr, cg, cb = aur_col[x]
                    i = x * 3
                    row[i] += cr * aa
                    row[i + 1] += cg * aa
                    row[i + 2] += cb * aa
        col[y * w * 3:(y + 1) * w * 3] = row
    for _ in range(320):
        sx, sy = rng.randrange(w), rng.randrange(int(h * .6))
        br = rng.uniform(.25, 1.5)
        rad = 1 if ss == 1 else 2
        for dy in range(-rad, rad + 1):
            yy = sy + dy
            if 0 <= yy < h:
                for dx in range(-rad, rad + 1):
                    xx = sx + dx
                    if 0 <= xx < w:
                        f = br * max(0.0, 1.0 - (dx * dx + dy * dy) / (rad * rad + 1))
                        i = (yy * w + xx) * 3
                        col[i] += f
                        col[i + 1] += f * .95
                        col[i + 2] += f * .85
    mx, my = int(w * .82), int(h * .18)
    mr = max(4, int(h * .075))
    for y in range(max(0, my - mr * 3), min(h, my + mr * 3)):
        for x in range(max(0, mx - mr * 3), min(w, mx + mr * 3)):
            d = math.sqrt((x - mx) ** 2 + (y - my) ** 2) / mr
            i = (y * w + x) * 3
            if d < .94:
                col[i], col[i + 1], col[i + 2] = .012, .004, .010
            elif d < 1.06:
                f = 1.6 * (1.0 - abs(d - 1.0) / .06)
                col[i] += f
                col[i + 1] += f * .22
                col[i + 2] += f * .30
            if d > 1.0:
                halo = max(0.0, 1.0 - (d - 1.0) / 2.0) ** 3 * .30
                col[i] += halo * .9
                col[i + 1] += halo * .12
                col[i + 2] += halo * .22

    if progress:
        progress('sombras')
    smap, SM, EXT, SC_, srl, sul, sfl = shadow_pass(sc, L)

    if progress:
        progress('geometría')
    f = norm(sub(target, eye))
    r = norm(cross(f, (0, 1, 0)))
    u = cross(r, f)
    focal = (h * .5) / math.tan(math.radians(fov) * .5)
    cxp, cyp = w * .5, h * .5
    SV = []
    for p in sc.V:
        d = sub(p, eye)
        zz = dot(d, f)
        if zz <= .15:
            SV.append(None)
        else:
            SV.append((cxp + dot(d, r) * focal / zz, cyp - dot(d, u) * focal / zz, zz, 1.0 / zz))
    mats, V, N = sc.M, sc.V, sc.N
    fog_d = .0072
    for i0, i1, i2, mi in sc.T:
        s0, s1, s2 = SV[i0], SV[i1], SV[i2]
        if s0 is None or s1 is None or s2 is None:
            continue
        ax, ay, az, aw = s0
        bx, by, bz, bw = s1
        cx2, cy2, cz, cw = s2
        area = (bx - ax) * (cy2 - ay) - (by - ay) * (cx2 - ax)
        if abs(area) < 1e-6:
            continue
        if area < 0:
            bx, by, bz, bw, cx2, cy2, cz, cw = cx2, cy2, cz, cw, bx, by, bz, bw
            i1, i2 = i2, i1
            area = -area
        x0 = max(0, int(min(ax, bx, cx2)))
        x1 = min(w - 1, int(max(ax, bx, cx2)) + 1)
        y0 = max(0, int(min(ay, by, cy2)))
        y1 = min(h - 1, int(max(ay, by, cy2)) + 1)
        if x1 < x0 or y1 < y0:
            continue
        inv = 1.0 / area
        p0, p1, p2 = V[i0], V[i1], V[i2]
        n0, n1, n2 = N[i0], N[i1], N[i2]
        albedo, emis, spec, shin, txid, txsc = mats[mi]
        ar, ag, ab = albedo
        er, eg, eb = emis
        TILE = TEXTS[txid] if (txid >= 0 and txid < len(TEXTS)) else None
        A0, B0 = by - cy2, cx2 - bx
        A1, B1 = cy2 - ay, ax - cx2
        A2, B2 = ay - by, bx - ax
        C0, C1, C2 = bx * cy2 - cx2 * by, cx2 * ay - ax * cy2, ax * by - bx * ay
        for y in range(y0, y1 + 1):
            fy, fx = y + .5, x0 + .5
            w0 = A0 * fx + B0 * fy + C0
            w1 = A1 * fx + B1 * fy + C1
            w2 = A2 * fx + B2 * fy + C2
            row = y * w
            for x in range(x0, x1 + 1):
                if w0 >= 0.0 and w1 >= 0.0 and w2 >= 0.0:
                    a0, a1, a2 = w0 * aw, w1 * bw, w2 * cw
                    den = a0 + a1 + a2
                    if den > 0.0:
                        depth = 1.0 / den
                        idx = row + x
                        if depth < zbuf[idx]:
                            idn = 1.0 / den
                            k0, k1, k2 = a0 * idn, a1 * idn, a2 * idn
                            px = p0[0] * k0 + p1[0] * k1 + p2[0] * k2
                            py = p0[1] * k0 + p1[1] * k1 + p2[1] * k2
                            pz = p0[2] * k0 + p1[2] * k1 + p2[2] * k2
                            nx = n0[0] * k0 + n1[0] * k1 + n2[0] * k2
                            ny = n0[1] * k0 + n1[1] * k1 + n2[1] * k2
                            nz = n0[2] * k0 + n1[2] * k1 + n2[2] * k2
                            nl = math.sqrt(nx * nx + ny * ny + nz * nz)
                            if nl < 1e-9:
                                nx, ny, nz, nl = 0.0, 1.0, 0.0, 1.0
                            nx /= nl
                            ny /= nl
                            nz /= nl
                            vx, vy, vz = e0 - px, e1 - py, e2 - pz
                            if nx * vx + ny * vy + nz * vz < 0.0:
                                nx, ny, nz = -nx, -ny, -nz
                            tr = tg = tb = 1.0
                            if TILE is not None and depth < 110.0:
                                wx = abs(nx) ** 4
                                wy = abs(ny) ** 4
                                wz = abs(nz) ** 4
                                ws = wx + wy + wz
                                if ws < 1e-6:
                                    wy = 1.0
                                    ws = 1.0
                                wx /= ws
                                wy /= ws
                                wz /= ws
                                ux = px * txsc
                                uy = py * txsc
                                uz = pz * txsc
                                tr = tg = tb = 0.0
                                if wx > .02:
                                    i4 = (((int(uy * TSZ) & TM) * TSZ) + (int(uz * TSZ) & TM)) * 4
                                    tr += TILE[i4] * wx
                                    tg += TILE[i4 + 1] * wx
                                    tb += TILE[i4 + 2] * wx
                                if wy > .02:
                                    i4 = (((int(uz * TSZ) & TM) * TSZ) + (int(ux * TSZ) & TM)) * 4
                                    tr += TILE[i4] * wy
                                    tg += TILE[i4 + 1] * wy
                                    tb += TILE[i4 + 2] * wy
                                if wz > .02:
                                    i4 = (((int(uy * TSZ) & TM) * TSZ) + (int(ux * TSZ) & TM)) * 4
                                    tr += TILE[i4] * wz
                                    tg += TILE[i4 + 1] * wz
                                    tb += TILE[i4 + 2] * wz
                                macro = .93 + .14 * math.sin(px * .21 + pz * .17) * math.cos(py * .3 - pz * .11)
                                tr *= macro
                                tg *= macro
                                tb *= macro
                            ndl = nx * L0 + ny * L1 + nz * L2
                            sh = 1.0
                            if ndl > 0.0:
                                dv = (px - SC_[0], py - SC_[1], pz - SC_[2])
                                su = (dot(dv, srl) / EXT * .5 + .5) * SM
                                sv = (.5 - dot(dv, sul) / EXT * .5) * SM
                                lz = dot(dv, sfl)
                                bias = .10 + .18 * (1.0 - ndl)
                                acc = 0.0
                                for ox, oy in ((-.7, -.7), (.7, -.7), (-.7, .7), (.7, .7)):
                                    tx, ty = int(su + ox), int(sv + oy)
                                    if 0 <= tx < SM and 0 <= ty < SM:
                                        acc += 1.0 if smap[ty * SM + tx] >= lz - bias else 0.0
                                    else:
                                        acc += 1.0
                                sh = .32 + .68 * (acc * .25)
                                ndl *= sh
                            else:
                                ndl = 0.0
                            up = ny * .5 + .5
                            ambr = hemi_g[0] + (hemi_s[0] - hemi_g[0]) * up
                            ambg = hemi_g[1] + (hemi_s[1] - hemi_g[1]) * up
                            ambb = hemi_g[2] + (hemi_s[2] - hemi_g[2]) * up
                            rim = nx * RIM[0] + ny * RIM[1] + nz * RIM[2]
                            rim = rim * rim * .55 if rim > 0.0 else 0.0
                            rr = ar * tr * (ambr * 1.3 + key_c[0] * ndl * 1.6) + rim_c[0] * rim * (.25 + ar)
                            gg = ag * tg * (ambg * 1.3 + key_c[1] * ndl * 1.6) + rim_c[1] * rim * (.25 + ag)
                            bb = ab * tb * (ambb * 1.3 + key_c[2] * ndl * 1.6) + rim_c[2] * rim * (.25 + ab)
                            if spec > 0.0 and ndl > 0.0:
                                vl = math.sqrt(vx * vx + vy * vy + vz * vz) or 1.0
                                hx, hy, hz = L0 + vx / vl, L1 + vy / vl, L2 + vz / vl
                                hl = math.sqrt(hx * hx + hy * hy + hz * hz) or 1.0
                                sp = (nx * hx + ny * hy + nz * hz) / hl
                                if sp > 0.0:
                                    sp = sp ** shin * spec * sh * (0.6 + tb * 0.5)
                                    rr += key_c[0] * sp
                                    gg += key_c[1] * sp
                                    bb += key_c[2] * sp
                            if txid == 7:
                                er2 = er * (.6 + tb * .8)
                                eg2 = eg * (.6 + tb * .8)
                                eb2 = eb * (.6 + tb * .8)
                            else:
                                er2, eg2, eb2 = er, eg, eb
                            fgv = min(.9, 1.0 - math.exp(-(depth * fog_d) ** 2.0))
                            i3 = idx * 3
                            col[i3] = rr + er2 + (fog_c[0] - rr - er2) * fgv
                            col[i3 + 1] = gg + eg2 + (fog_c[1] - gg - eg2) * fgv
                            col[i3 + 2] = bb + eb2 + (fog_c[2] - bb - eb2) * fgv
                            zbuf[idx] = depth
                w0 += A0
                w1 += A1
                w2 += A2

    if progress:
        progress('atmósfera')

    def splat(px, py, pz, radius, color, power=1.0):
        d = sub((px, py, pz), eye)
        zz = dot(d, f)
        if zz <= .2:
            return
        sx = cxp + dot(d, r) * focal / zz
        sy = cyp - dot(d, u) * focal / zz
        rad = max(1.0, radius * focal / zz)
        ix, iy, rr = int(sx), int(sy), int(rad) + 1
        for y in range(max(0, iy - rr), min(h, iy + rr + 1)):
            for x in range(max(0, ix - rr), min(w, ix + rr + 1)):
                idx = y * w + x
                if zz < zbuf[idx] + .4:
                    dd = math.sqrt((x - sx) ** 2 + (y - sy) ** 2) / (rad + .001)
                    if dd < 1.6:
                        fall = max(0.0, 1.0 - dd / 1.6) ** 2 * power
                        i3 = idx * 3
                        col[i3] += color[0] * fall
                        col[i3 + 1] += color[1] * fall
                        col[i3 + 2] += color[2] * fall

    for _ in range(150):
        a = rng.random() * math.pi * 2
        rad = 3 + rng.random() * 34
        x, z = TOWN[0] + math.cos(a) * rad, TOWN[1] + math.sin(a) * rad
        splat(x, ground_h(x, z) + .5 + rng.random() * 6, z, .07,
              (1.0, .78, .15) if rng.random() > .3 else (1.0, .22, .35), 1.5)
    for _ in range(46):
        splat(rnd_u(rng, -.5, .5), ground_h(0, 22) + 1 + rng.random() * 3, 22 + rnd_u(rng, -.5, .5),
              .09, (1.0, .42, .12), 1.8)
    for _ in range(30):
        splat(-9 + rnd_u(rng, -.4, .4), ground_h(-9, 8) + 4.4 + rng.random() * 2.4, 8 + rnd_u(rng, -.4, .4),
              .22, (.28, .24, .28), .5)
    for _ in range(20):
        splat(-2.6 + rnd_u(rng, -.5, .5), ground_h(-2.6, 22) + 1.9 + rng.random() * 1.4,
              22 + rnd_u(rng, -.4, .4), .06, (1.0, .85, .35), 1.4)
    for k in range(28):
        a = k / 28 * math.pi * 2 + .2
        length = h * (.22 + .20 * ((k * 7) % 5) / 5)
        for t in range(10, int(length), 3):
            x, y = int(mx + math.cos(a) * t), int(my + math.sin(a) * t)
            if 0 <= x < w and 0 <= y < h:
                idx = y * w + x
                if zbuf[idx] > 1e8:
                    fall = (1.0 - t / length) ** 2 * .05
                    i3 = idx * 3
                    col[i3] += fall
                    col[i3 + 1] += fall * .30
                    col[i3 + 2] += fall * .38
    if weather == 'SNOW':
        for _ in range(500):
            i3 = (rng.randrange(h) * w + rng.randrange(w)) * 3
            v = rng.uniform(.25, .9)
            col[i3] += v
            col[i3 + 1] += v
            col[i3 + 2] += v * 1.05
    elif weather == 'RAIN':
        for _ in range(340):
            x, y = rng.randrange(w), rng.randrange(h - 12)
            for k in range(10):
                i3 = ((y + k) * w + x) * 3
                col[i3] += .16
                col[i3 + 1] += .07
                col[i3 + 2] += .12

    if progress:
        progress('post-proceso')
    out = array('f', [0.0]) * (W * H * 3)
    inv_ss = 1.0 / (ss * ss)
    for y in range(H):
        for x in range(W):
            rsum = gsum = bsum = 0.0
            for dy in range(ss):
                base = ((y * ss + dy) * w + x * ss) * 3
                for dx in range(ss):
                    i = base + dx * 3
                    rsum += col[i]
                    gsum += col[i + 1]
                    bsum += col[i + 2]
            o = (y * W + x) * 3
            out[o] = rsum * inv_ss
            out[o + 1] = gsum * inv_ss
            out[o + 2] = bsum * inv_ss
    bw, bh = max(1, W // 2), max(1, H // 2)
    bright = array('f', [0.0]) * (bw * bh * 3)
    for y in range(bh):
        for x in range(bw):
            o = ((y * 2) * W + x * 2) * 3
            cr, cg, cb = out[o], out[o + 1], out[o + 2]
            lum = cr * .299 + cg * .587 + cb * .114
            if lum > .55:
                k = (lum - .55) / lum
                i = (y * bw + x) * 3
                bright[i] = cr * k
                bright[i + 1] = cg * k
                bright[i + 2] = cb * k
    for _ in range(3):
        tmp = array('f', bright)
        for y in range(bh):
            row = y * bw
            for x in range(bw):
                for c in range(3):
                    bright[(row + x) * 3 + c] = (tmp[(row + max(0, x - 2)) * 3 + c]
                                                 + tmp[(row + x) * 3 + c] * 2
                                                 + tmp[(row + min(bw - 1, x + 2)) * 3 + c]) * .25
        tmp = array('f', bright)
        for y in range(bh):
            for x in range(bw):
                for c in range(3):
                    bright[(y * bw + x) * 3 + c] = (tmp[(max(0, y - 2) * bw + x) * 3 + c]
                                                    + tmp[(y * bw + x) * 3 + c] * 2
                                                    + tmp[(min(bh - 1, y + 2) * bw + x) * 3 + c]) * .25
    for y in range(H):
        by = min(bh - 1, y // 2)
        for x in range(W):
            i = (y * W + x) * 3
            j = (by * bw + min(bw - 1, x // 2)) * 3
            out[i] += bright[j] * .85
            out[i + 1] += bright[j + 1] * .85
            out[i + 2] += bright[j + 2] * .85
    lut = array('B', [0]) * 2049
    for i in range(2049):
        x = i / 512.0
        v = (x * (2.51 * x + .03)) / (x * (2.43 * x + .59) + .14)
        lut[i] = int(max(0.0, min(1.0, v)) ** (1.0 / 2.2) * 255 + .5)
    px = bytearray(W * H * 3)
    cxc, cyc = W * .5, H * .52
    maxd = math.sqrt(cxc * cxc + cyc * cyc)
    for y in range(H):
        for x in range(W):
            i = (y * W + x) * 3
            dx, dy = (x - cxc) / maxd, (y - cyc) / maxd
            vig = 1.0 - .55 * (dx * dx + dy * dy) ** 1.35
            grain = 1.0 + (((x * 73856093 ^ y * 19349663) % 97) / 97.0 - .5) * .022
            m = vig * grain * 512
            px[i] = lut[min(2048, int(out[i] * m))]
            px[i + 1] = lut[min(2048, int(out[i + 1] * m))]
            px[i + 2] = lut[min(2048, int(out[i + 2] * m))]

    def project(p):
        d = sub(p, eye)
        zz = dot(d, f)
        if zz <= .2:
            return None
        return ((cxp + dot(d, r) * focal / zz) / ss, (cyp - dot(d, u) * focal / zz) / ss)

    return px, project


def write_png(px, W, H):
    raw = bytearray()
    stride = W * 3
    for y in range(H):
        row = px[y * stride:(y + 1) * stride]
        raw.append(1)
        sub_row = bytearray(stride)
        sub_row[0:3] = row[0:3]
        for i in range(3, stride):
            sub_row[i] = (row[i] - row[i - 3]) & 0xFF
        raw.extend(sub_row)

    def chunk(tag, data):
        return struct.pack('>I', len(data)) + tag + data + struct.pack('>I', zlib.crc32(tag + data) & 0xFFFFFFFF)

    return (b'\x89PNG\r\n\x1a\n'
            + chunk(b'IHDR', struct.pack('>IIBBBBB', W, H, 8, 2, 0, 0, 0))
            + chunk(b'IDAT', zlib.compress(bytes(raw), 9))
            + chunk(b'IEND', b''))


def render_kingdom(repos, biome, weather='STARLIGHT', W=1000, H=420, ss=2, seed=90210, progress=None):
    t0 = time.time()
    textures = make_textures(progress)
    sc, meta = build_scene(repos, biome, weather, seed)
    px, project = render(sc, W, H, ss, weather=weather, seed=seed, progress=progress, tex=textures)
    for t in meta['towers']:
        p = project(t['pos'])
        if p:
            t['screen'] = (round(p[0], 1), round(p[1], 1))
    for c in meta['chars']:
        p = project(c['head'])
        if p:
            c['screen'] = (round(p[0], 1), round(p[1], 1))
    png = write_png(px, W, H)
    meta['seconds'] = round(time.time() - t0, 1)
    meta['triangles'] = len(sc.T)
    return png, meta