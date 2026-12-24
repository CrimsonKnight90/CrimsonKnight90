"""
Renderizador 3D por software — Python puro, sin dependencias.
Z-buffer, sombras PCF, tres luces, bloom, niebla, supersampling y PNG propio.
"""
import math
import random
import struct
import zlib
import time
from array import array


# ---------------------------------------------------------------- vectores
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


def lin(hexcol):
    h = hexcol.lstrip('#')
    return ((int(h[0:2], 16) / 255.0) ** 2.2,
            (int(h[2:4], 16) / 255.0) ** 2.2,
            (int(h[4:6], 16) / 255.0) ** 2.2)


def basis(axis):
    a = norm(axis)
    h = (0.0, 1.0, 0.0) if abs(a[1]) < 0.9 else (1.0, 0.0, 0.0)
    u = norm(cross(a, h))
    v = cross(a, u)
    return a, u, v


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


def sphere(center, r, seg=10, rings=7):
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


def capsule(a, b, r, seg=8, rings=2):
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
            p = add(add(a, mul(ax, along)), mul(radial, rad))
            V.append(p)
            if along < 0.0:
                n = norm(add(mul(radial, rad), mul(ax, along)))
            elif along > L:
                n = norm(add(mul(radial, rad), mul(ax, along - L)))
            else:
                n = radial
            N.append(n)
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
    V = []
    for x, y, z in raw:
        V.append((center[0] + x * cy + z * sy, center[1] + y, center[2] - x * sy + z * cy))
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


def terrain(center, radius, seg=48, rings=8, height=None):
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


# ---------------------------------------------------------------- escena
class Scene:
    def __init__(self):
        self.V = []
        self.N = []
        self.T = []
        self.M = []

    def material(self, color, emissive=(0, 0, 0), spec=0.0, shin=26):
        self.M.append((color, emissive, spec, shin))
        return len(self.M) - 1

    def add(self, mesh, mat):
        verts, norms, faces = mesh
        base = len(self.V)
        self.V.extend(verts)
        self.N.extend(norms)
        for a, b, c in faces:
            self.T.append((base + a, base + b, base + c, mat))


# ---------------------------------------------------------------- personajes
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

    m_arm = pal['armor']
    m_trim = pal['trim']
    m_cloth = pal['cloth']
    m_skin = pal['skin']
    m_dark = pal['dark']

    sc.add(capsule(hips, chest, 0.25 * s, 10, 3), m_arm)
    sc.add(sphere(loc(0, hip_y + 0.16, lean * 0.1), 0.26 * s, 9, 6), m_arm)
    sc.add(capsule(loc(-0.30, hip_y + 0.60, 0), loc(0.30, hip_y + 0.60, 0), 0.13 * s, 8, 2), m_arm)

    if pal['helm']:
        sc.add(sphere(head, 0.21 * s, 10, 7), m_arm)
        sc.add(box(loc(0, hip_y + 0.92, 0.19), (0.26 * s, 0.06 * s, 0.06 * s), face), pal['glow'])
        sc.add(lathe([(0.10, 0.0), (0.06, 0.16), (0.0, 0.30)], loc(0, hip_y + 1.05, -0.02), 8), m_cloth)
        sc.add(sphere(loc(0, hip_y + 1.32, -0.05), 0.035 * s, 6, 4), m_trim)
    else:
        sc.add(sphere(head, 0.19 * s, 10, 7), m_skin)
        sc.add(lathe([(0.26, 0.0), (0.18, 0.10), (0.0, 0.20)], loc(0, hip_y + 1.02, 0), 10), m_cloth)

    def arm(side, ang, bend):
        sh = loc(0.30 * side, hip_y + 0.60, 0)
        d = (math.sin(ang), -math.cos(ang), 0.0)
        el = loc(0.30 * side + d[0] * 0.34, hip_y + 0.60 + d[1] * 0.34, d[2] * 0.34 + lean * 0.2)
        a2 = ang + bend
        hd = loc(0.30 * side + d[0] * 0.34 + math.sin(a2) * 0.32,
                 hip_y + 0.60 + d[1] * 0.34 - math.cos(a2) * 0.32,
                 d[2] * 0.34 + math.sin(a2) * 0.12 + lean * 0.3)
        sc.add(sphere(sh, 0.15 * s, 8, 5), m_arm)
        sc.add(capsule(sh, el, 0.085 * s, 8, 2), m_arm)
        sc.add(capsule(el, hd, 0.075 * s, 8, 2), m_arm if pal['helm'] else m_skin)
        sc.add(sphere(hd, 0.085 * s, 8, 5), m_arm if pal['helm'] else m_skin)
        return hd

    hand_r = arm(1, pose.get('armR', 0.15), pose.get('elbowR', -0.2))
    hand_l = arm(-1, pose.get('armL', -0.15), pose.get('elbowL', -0.2))

    def leg(side, ang, knee):
        hp = loc(0.14 * side, hip_y - 0.05, 0)
        kn = loc(0.14 * side + math.sin(ang) * 0.42, hip_y - 0.05 - math.cos(ang) * 0.42, 0)
        a2 = ang - knee
        ft = loc(0.14 * side + math.sin(ang) * 0.42 + math.sin(a2) * 0.40,
                 hip_y - 0.05 - math.cos(ang) * 0.42 - math.cos(a2) * 0.40, 0.02)
        sc.add(capsule(hp, kn, 0.11 * s, 8, 2), m_arm if pal['helm'] else m_cloth)
        sc.add(capsule(kn, ft, 0.095 * s, 8, 2), m_dark)
        sc.add(sphere(add(ft, rel(0, 0, 0.05)), 0.11 * s, 8, 5), m_dark)

    leg(1, pose.get('legL', 0.0), pose.get('kneeL', 0.0))
    leg(-1, pose.get('legR', 0.0), pose.get('kneeR', 0.0))

    if pal['cape']:
        sc.add(quad(loc(-0.26, hip_y + 0.66, -0.16), loc(0.26, hip_y + 0.66, -0.16),
                    loc(0.36, hip_y - 0.30, -0.34), loc(-0.36, hip_y - 0.30, -0.34)), pal['cape'])

    if pal.get('sword'):
        tipdir = norm(sub(loc(0.55, hip_y + 1.35, 0.55), hand_r)) if pose.get('sword_up') else norm(rel(0, -1, 0.12))
        sc.add(capsule(add(hand_r, mul(tipdir, -0.10 * s)), add(hand_r, mul(tipdir, 0.12 * s)), 0.035 * s, 6, 2), m_dark)
        sc.add(box(add(hand_r, mul(tipdir, 0.14 * s)), (0.26 * s, 0.05 * s, 0.05 * s), face), m_trim)
        tip = add(hand_r, mul(tipdir, 0.95 * s))
        sc.add(capsule(add(hand_r, mul(tipdir, 0.16 * s)), tip, 0.035 * s, 6, 2), pal['steel'])
        sc.add(lathe([(0.035, 0.0), (0.0, 0.12)], tip, 6), pal['steel'])
    if pal.get('shield'):
        c = add(hand_l, rel(-0.10, -0.05, 0.06))
        sc.add(lathe([(0.0, -0.05), (0.28, -0.02), (0.30, 0.02), (0.0, 0.05)], c, 12), pal['cape'] or m_cloth)
        sc.add(sphere(add(c, rel(-0.05, 0, 0)), 0.07 * s, 8, 5), m_trim)

    tool = pal.get('tool')
    if tool == 'hammer':
        end = add(hand_r, rel(0.30, -0.30, 0.25))
        sc.add(capsule(hand_r, end, 0.03 * s, 6, 2), m_dark)
        sc.add(box(end, (0.22 * s, 0.14 * s, 0.14 * s), face), pal['steel'])
    elif tool == 'lute':
        c = add(hand_r, rel(-0.18, 0.05, 0.22))
        sc.add(sphere(c, 0.20 * s, 9, 6), m_cloth)
        sc.add(capsule(c, add(c, rel(0.05, 0.35, -0.1)), 0.035 * s, 6, 2), m_dark)
    elif tool == 'basket':
        c = add(hand_r, rel(-0.16, -0.02, 0.20))
        sc.add(lathe([(0.14, 0.0), (0.20, 0.16)], c, 10), m_cloth)
        sc.add(sphere(add(c, (0, 0.18 * s, 0)), 0.07 * s, 8, 5), pal['glow'])
    elif tool == 'spear':
        sc.add(capsule(add(hand_r, rel(0, -0.7, 0)), add(hand_r, rel(0, 0.9, 0)), 0.03 * s, 6, 2), m_dark)
        sc.add(lathe([(0.07, 0.0), (0.0, 0.24)], add(hand_r, rel(0, 0.9, 0)), 8), pal['steel'])
    elif tool == 'book':
        sc.add(box(add(hand_r, rel(-0.18, 0.02, 0.24)), (0.30 * s, 0.05 * s, 0.22 * s), face), m_cloth)
    elif tool == 'broom':
        end = add(hand_r, rel(0.18, -0.75, 0.30))
        sc.add(capsule(hand_r, end, 0.03 * s, 6, 2), m_dark)
        sc.add(lathe([(0.02, 0.0), (0.16, -0.22)], end, 8), m_cloth)
    elif tool == 'rod':
        sc.add(capsule(hand_r, add(hand_r, rel(0.55, 0.55, 0.75)), 0.022 * s, 6, 2), m_dark)
    return add(head, (0, 0.35 * s, 0))


# ---------------------------------------------------------------- reino
def build_scene(repos, biome, weather, seed=90210):
    rng = random.Random(seed)
    sc = Scene()
    meta = {'towers': [], 'chars': [], 'anchors': {}}

    stone = sc.material(lin('#4A3242'), spec=0.06)
    stone_d = sc.material(lin('#2A1A24'))
    roof = sc.material(lin(biome['roof_mid']), lin(biome['roof_dark']), 0.12)
    roof_l = sc.material(lin(biome['roof_light']), lin('#3A0512'), 0.15)
    gold = sc.material(lin('#B8912A'), lin('#FFD700'), 0.85, 60)
    wood = sc.material(lin('#5A3A22'))
    wood_d = sc.material(lin('#3A2416'))
    ground = sc.material(lin('#3A1424'))
    rock = sc.material(lin('#241019'))
    leaf = sc.material(lin('#8B1030'), lin('#2A0210'))
    win = sc.material(lin('#12080C'), lin('#FFC966'))
    ember = sc.material(lin('#1A0A06'), lin('#FF6B3D'))
    water = sc.material(lin('#10202E'), lin('#0E3A52'), 0.6, 90)
    crop = sc.material(lin('#7A8B3A'))
    canvas_m = sc.material(lin('#B01030'))
    steel = sc.material(lin('#C9D2E0'), spec=0.9, shin=80)
    arcane = sc.material(lin('#1C0F28'), lin('#A78BFA'))
    ice = sc.material(lin('#12222E'), lin('#38BDF8'))

    R = 13.0

    def hills(x, z):
        d = math.sqrt(x * x + z * z) / R
        return (math.sin(x * 0.42) * math.cos(z * 0.37) * 0.22 +
                math.sin(x * 0.9 + z * 0.6) * 0.08) * max(0.0, 1.0 - d * 0.55)

    sc.add(terrain((0, 0, 0), R, 54, 9, hills), ground)
    prof = [(R, -0.15), (R * .94, -1.1), (R * .82, -2.0), (R * .70, -3.1), (R * .55, -4.0),
            (R * .40, -5.1), (R * .26, -5.9), (R * .13, -6.8), (0.02, -7.6)]
    prof = [(r * (0.94 + rng.random() * 0.12), y) for r, y in prof]
    sc.add(lathe(prof, (0, 0, 0), 28, caps=False), rock)
    sc.add(lathe([(R + .06, 0.0), (R + .12, 0.10), (R + .06, 0.2)], (0, 0, 0), 54, caps=False), gold)

    gate_dir = math.atan2(-4.0, 11.5)
    for i in range(26):
        a = i / 26 * math.pi * 2
        if abs((a - gate_dir + math.pi) % (2 * math.pi) - math.pi) < 0.30:
            continue
        x, z = math.cos(a) * 12.3, math.sin(a) * 12.3
        sc.add(box((x, 0.75, z), (2.0, 1.5, 0.55), -a + math.pi / 2), stone_d)
        for k in (-0.6, 0.0, 0.6):
            sc.add(box((x + math.cos(a + math.pi / 2) * k, 1.65, z + math.sin(a + math.pi / 2) * k),
                       (0.42, 0.4, 0.6), -a + math.pi / 2), stone)
    for a in (gate_dir - 0.34, gate_dir + 0.34):
        x, z = math.cos(a) * 12.3, math.sin(a) * 12.3
        sc.add(lathe([(0.85, 0), (0.8, 2.6), (0.95, 2.8)], (x, 0, z), 12), stone)
        sc.add(lathe([(1.15, 0), (0.0, 1.5)], (x, 2.8, z), 12), roof)
        sc.add(sphere((x, 4.4, z), 0.14, 8, 5), gold)

    sc.add(lathe([(3.0, 0), (2.9, 0.4), (2.75, 4.6), (3.05, 4.9)], (0, 0, 0), 20), stone)
    for i in range(12):
        a = i / 12 * math.pi * 2
        sc.add(box((math.cos(a) * 2.85, 5.15, math.sin(a) * 2.85), (0.5, 0.55, 0.5), -a), stone)
    sc.add(lathe([(1.7, 0), (1.6, 3.2), (1.85, 3.45)], (0, 4.9, 0), 16), stone)
    sc.add(lathe([(2.25, 0), (0.9, 1.7), (0.0, 2.7)], (0, 8.3, 0), 16), roof)
    sc.add(sphere((0, 11.15, 0), 0.20, 10, 7), gold)
    sc.add(capsule((0, 11.3, 0), (0, 12.5, 0), 0.05, 6, 2), gold)
    sc.add(quad((0, 12.5, 0), (0, 11.85, 0), (1.15, 12.05, 0.15), (1.15, 12.4, 0.15)), canvas_m)
    for i in range(6):
        a = i / 6 * math.pi * 2 + 0.4
        sc.add(box((math.cos(a) * 2.78, 3.0, math.sin(a) * 2.78), (0.55, 1.1, 0.12), -a + math.pi / 2), win)
    for i in range(4):
        a = i / 4 * math.pi * 2 + math.pi / 4
        x, z = math.cos(a) * 3.6, math.sin(a) * 3.6
        sc.add(lathe([(0.85, 0), (0.8, 3.6), (0.95, 3.8)], (x, 0, z), 12), stone)
        sc.add(lathe([(1.2, 0), (0.0, 1.5)], (x, 3.8, z), 12), roof_l)
        sc.add(sphere((x, 5.35, z), 0.12, 8, 5), gold)
        sc.add(box((x * 1.06, 2.2, z * 1.06), (0.36, 0.7, 0.1), -a + math.pi / 2), win)
    sc.add(box((0, 1.15, 2.95), (1.5, 2.3, 0.2), 0), stone_d)
    for sx in (-1.35, 1.35):
        sc.add(capsule((sx, 0, 3.1), (sx, 1.7, 3.1), 0.06, 6, 2), wood_d)
        sc.add(sphere((sx, 1.85, 3.1), 0.16, 8, 5), ember)

    lang_col = {'Python': '#DC143C', 'JavaScript': '#F59E0B', 'TypeScript': '#6366F1',
                'C++': '#B91C1C', 'C': '#9F1239', 'HTML': '#FF6B3D', 'CSS': '#38BDF8',
                'Shell': '#34D399', 'PowerShell': '#60A5FA'}
    active = [r for r in repos if not r.get('fork')][:7]
    for i, repo in enumerate(active):
        a = i / max(1, len(active)) * math.pi * 2 + 0.55
        rad = 8.0 + (i % 2) * 1.1
        x, z = math.cos(a) * rad, math.sin(a) * rad
        stars = repo.get('stargazers_count', repo.get('stars', 0)) or 0
        size = repo.get('size', 0) or 0
        h = 2.6 + min(4.0, size / 900.0) + stars * 0.32
        rr = 0.85 + (i % 3) * 0.08
        sc.add(lathe([(rr, 0), (rr * .94, h * .5), (rr * .88, h), (rr * 1.06, h + .18)], (x, 0, z), 14), stone)
        rm = sc.material(lin(lang_col.get(repo.get('language') or '', biome['roof_mid'])),
                         lin(biome['roof_dark']), 0.14)
        sc.add(lathe([(rr * 1.45, 0), (rr * .5, 1.0), (0.0, 1.6)], (x, h + .18, z), 14), rm)
        sc.add(sphere((x, h + 1.9, z), 0.13, 8, 5), gold)
        for k in range(2):
            ang = a + math.pi + (k - .5) * 0.7
            sc.add(box((x + math.cos(ang) * rr * .95, h * (0.45 + k * 0.28), z + math.sin(ang) * rr * .95),
                       (0.34, 0.6, 0.08), -ang + math.pi / 2), win)
        for s in range(min(stars, 4)):
            aa = s * 1.7 + i
            sc.add(octa((x + math.cos(aa) * 1.15, h + 1.5 + s * 0.12, z + math.sin(aa) * 1.15), 0.13), gold)
        meta['towers'].append({'name': repo['name'], 'pos': (x, h + 2.5, z), 'stars': stars})

    chimneys = []
    for hx, hz, rot in [(-9.5, 4.2, 0.5), (-7.2, 8.0, -0.4), (-10.4, -1.5, 1.2),
                        (9.6, 3.0, -0.9), (6.4, 9.0, 0.3), (-4.0, -9.6, 2.1)]:
        sc.add(box((hx, 0.85, hz), (2.3, 1.7, 1.9), rot), stone_d)
        sc.add(lathe([(1.85, 0), (0.9, 0.9), (0.0, 1.5)], (hx, 1.7, hz), 4), roof)
        sc.add(box((hx + math.sin(rot) * 1.0, 0.7, hz + math.cos(rot) * 1.0), (0.5, 1.2, 0.1), rot), wood_d)
        sc.add(box((hx - math.sin(rot) * 0.9, 1.1, hz - math.cos(rot) * 0.9), (0.45, 0.45, 0.1), rot), win)
        sc.add(capsule((hx + 0.7, 1.9, hz), (hx + 0.7, 2.9, hz), 0.16, 6, 2), stone_d)
        chimneys.append((hx + 0.7, 3.0, hz))
    meta['anchors']['chimneys'] = chimneys

    for i, (sx, sz) in enumerate([(-6.0, 5.4), (-4.2, 6.6), (-7.6, 6.9)]):
        for dx, dz in ((-.7, -.5), (.7, -.5), (-.7, .5), (.7, .5)):
            sc.add(capsule((sx + dx, 0, sz + dz), (sx + dx, 1.5, sz + dz), 0.06, 6, 1), wood)
        sc.add(box((sx, 1.58, sz), (1.9, 0.12, 1.5), 0.2 * i), canvas_m)
        sc.add(box((sx, 0.9, sz), (1.7, 0.14, 1.2), 0.2 * i), wood)
        sc.add(sphere((sx + .3, 1.05, sz), 0.12, 8, 5), gold)
        sc.add(sphere((sx - .3, 1.05, sz + .2), 0.11, 8, 5), roof_l)

    for r in range(4):
        for c in range(6):
            sc.add(lathe([(0.09, 0), (0.0, 0.45)], (6.6 + c * 0.42, 0.05, 5.4 + r * 0.5), 5), crop)
    sc.add(capsule((9.4, 0, 6.2), (9.4, 1.7, 6.2), 0.07, 6, 1), wood_d)
    sc.add(box((9.4, 1.35, 6.2), (1.0, 0.08, 0.08), 0), wood_d)
    sc.add(sphere((9.4, 1.95, 6.2), 0.18, 8, 5), canvas_m)

    for tx, tz in [(-9.8, -6.2), (-8.0, -8.0), (-10.6, -4.0), (-6.2, -6.8), (-11.2, -7.6)]:
        h = 1.6 + rng.random() * 0.8
        sc.add(capsule((tx, 0, tz), (tx, h, tz), 0.16, 6, 2), wood_d)
        for k in range(3):
            sc.add(sphere((tx + rng.uniform(-.3, .3), h + 0.35 + k * 0.42, tz + rng.uniform(-.3, .3)),
                          0.75 - k * 0.16, 8, 6), leaf)

    sc.add(terrain((8.2, 0.03, -6.0), 2.5, 22, 3), water)
    for i in range(6):
        sc.add(box((6.0 + i * 0.42, 0.16, -4.4), (0.38, 0.1, 1.5), 0), wood)
    sc.add(capsule((6.0, 0, -3.8), (6.0, 0.6, -3.8), 0.07, 6, 1), wood_d)
    sc.add(capsule((8.2, 0, -3.8), (8.2, 0.6, -3.8), 0.07, 6, 1), wood_d)

    fire = (0.0, 0.0, 7.6)
    for i in range(5):
        a = i / 5 * math.pi * 2
        sc.add(capsule((fire[0] + math.cos(a) * .5, 0.1, fire[2] + math.sin(a) * .5),
                       (fire[0], 0.5, fire[2]), 0.08, 6, 1), wood_d)
    sc.add(lathe([(0.45, 0), (0.22, 0.5), (0.0, 0.95)], (fire[0], 0.25, fire[2]), 10), ember)
    meta['anchors']['fire'] = (fire[0], 1.0, fire[2])
    for bx, bz, br in [(-2.6, 7.4, 0.3), (2.6, 7.4, -0.3), (0, 10.0, 0)]:
        sc.add(box((bx, 0.42, bz), (1.6, 0.12, 0.5), br), wood)
        sc.add(box((bx - .6, 0.2, bz), (0.14, 0.4, 0.4), br), wood_d)
        sc.add(box((bx + .6, 0.2, bz), (0.14, 0.4, 0.4), br), wood_d)

    for i in range(8):
        a = i / 8 * math.pi * 2 + 0.35
        x, z = math.cos(a) * 5.6, math.sin(a) * 5.6
        sc.add(capsule((x, 0, z), (x, 2.1, z), 0.06, 6, 1), stone_d)
        sc.add(octa((x, 2.25, z), 0.20), win)

    camp = (20.5, -0.7, -7.5)
    a0 = (11.4, 0.05, -4.2)
    a1 = (camp[0] - 3.6, camp[1] + 0.05, camp[2] + 1.6)
    steps = 16
    ang = math.atan2(a1[2] - a0[2], a1[0] - a0[0])
    for i in range(steps):
        t0 = i / steps
        p0 = tuple(a0[k] + (a1[k] - a0[k]) * t0 for k in range(3))
        p1 = tuple(a0[k] + (a1[k] - a0[k]) * ((i + 1) / steps) for k in range(3))
        mid = tuple((p0[k] + p1[k]) / 2 for k in range(3))
        sag = -math.sin(t0 * math.pi) * 0.35
        sc.add(box((mid[0], mid[1] + sag, mid[2]), (1.1, 0.12, 1.5), ang), wood)
    for side in (-0.7, 0.7):
        prev = None
        for i in range(steps + 1):
            t = i / steps
            p = tuple(a0[k] + (a1[k] - a0[k]) * t for k in range(3))
            sag = -math.sin(t * math.pi) * 0.35
            q = (p[0] + math.sin(ang) * side, p[1] + sag + 0.75, p[2] + math.cos(ang) * side)
            if prev:
                sc.add(capsule(prev, q, 0.035, 5, 1), wood_d)
            prev = q
    sc.add(terrain(camp, 5.0, 26, 5, lambda x, z: math.sin(x * .6) * .12), rock)
    sc.add(lathe([(5.0, -0.1), (4.2, -1.2), (2.6, -2.6), (0.02, -4.2)], camp, 20, caps=False), rock)
    for i, (tx, tz) in enumerate([(camp[0] - 1.6, camp[2] - 1.2), (camp[0] + 1.8, camp[2] - 0.4),
                                  (camp[0] + .2, camp[2] + 2.0)]):
        sc.add(lathe([(1.15, 0), (0.0, 1.7)], (tx, camp[1], tz), 10), arcane if i % 2 == 0 else ice)
    sc.add(capsule((camp[0], camp[1], camp[2] - 2.6), (camp[0], camp[1] + 3.2, camp[2] - 2.6), 0.07, 6, 1), wood_d)
    sc.add(quad((camp[0], camp[1] + 3.2, camp[2] - 2.6), (camp[0], camp[1] + 2.4, camp[2] - 2.6),
                (camp[0] + 1.1, camp[1] + 2.6, camp[2] - 2.4), (camp[0] + 1.1, camp[1] + 3.1, camp[2] - 2.4)), arcane)
    sc.add(lathe([(0.4, 0), (0.2, 0.4), (0.0, 0.7)], (camp[0] + 2.4, camp[1], camp[2] + 1.4), 8), arcane)

    for i in range(7):
        a = rng.random() * math.pi * 2
        rad = 3 + rng.random() * 7
        sc.add(octa((math.cos(a) * rad, -2 - rng.random() * 4, math.sin(a) * rad), 0.4 + rng.random() * 0.5),
               gold if i % 2 else roof_l)
    for i in range(6):
        a = rng.random() * math.pi * 2
        rad = 15 + rng.random() * 5
        cx, cy, cz = math.cos(a) * rad, -1 - rng.random() * 4, math.sin(a) * rad
        sc.add(octa((cx, cy, cz), 0.6 + rng.random() * 0.6), rock)
        sc.add(octa((cx, cy + 0.5, cz), 0.18), gold)
    for i in range(40):
        a = i / 40 * math.pi * 2
        sc.add(octa((math.cos(a) * 5.4, 6.6 + math.sin(a * 3) * 0.2, math.sin(a) * 5.4), 0.09), gold)

    def palette(armor, cloth, glow, helm=True, cape=None, **kw):
        d = {'armor': sc.material(lin(armor), spec=0.55, shin=48),
             'trim': gold,
             'cloth': sc.material(lin(cloth)),
             'skin': sc.material(lin('#D9A87C')),
             'dark': sc.material(lin('#1A1016')),
             'glow': sc.material(lin('#100804'), lin(glow)),
             'steel': steel,
             'cape': sc.material(lin(cape)) if cape else None,
             'helm': helm}
        d.update(kw)
        return d

    hero_pal = palette('#8B1024', '#B01030', '#FFD700', True, '#7A061D', sword=True, shield=True)
    hp = human(sc, (2.2, 0.0, 8.6), math.pi * 0.92, hero_pal,
               {'armR': -2.0, 'elbowR': -0.35, 'armL': -0.55, 'elbowL': -0.7,
                'legL': 0.45, 'kneeL': 0.25, 'legR': -0.35, 'kneeR': 0.5,
                'lean': 0.05, 'sword_up': True}, 1.05)
    meta['chars'].append({'name': 'Caballero Carmesí', 'role': 'HÉROE', 'kind': 'hero',
                          'head': hp, 'line': '¡Por el main y por el reino!'})

    folk = [
        ((-5.4, 0, 4.4), 0.9, '#8B5A2B', '#4A5D3A', 'hammer', 'Baldric el Yunque', 'HERRERO',
         {'armR': -1.9, 'elbowR': -0.5, 'armL': -0.8, 'lean': 0.15}, 'El acero canta cuando compila.'),
        ((-3.4, 0, 7.6), -0.6, '#A8642A', '#DC143C', 'lute', 'Lysandra', 'BARDO',
         {'armR': -1.0, 'elbowR': -0.6, 'armL': -1.1, 'elbowL': -0.7}, '♪ Balada para tu último merge.'),
        ((6.9, 0, -3.6), 2.4, '#2F4858', '#38BDF8', 'rod', 'Nerea Anzuelo', 'PESCADORA',
         {'armR': -1.2, 'elbowR': -0.4, 'armL': -1.0}, 'Hoy pican los bugs, no los peces.'),
        ((7.6, 0, 6.6), 3.0, '#4A5D3A', '#8B6914', 'basket', 'Tobal Cesta', 'MERCADER',
         {'armR': -1.2, 'elbowR': -0.5, 'armL': -1.2, 'elbowL': -0.5, 'legL': 0.3, 'legR': -0.3},
         '¡Librerías frescas, recién publicadas!'),
        ((-8.6, 0, -4.6), 1.4, '#334155', '#94A3B8', 'spear', 'Sena la Vigía', 'GUARDIA',
         {'armR': -0.2, 'legL': 0.4, 'legR': -0.4, 'kneeR': 0.3}, 'Ningún push sospechoso a la vista.'),
        ((-6.6, 0, 8.6), 0.4, '#4C1D95', '#6D28D9', 'book', 'Orin el Códice', 'ERUDITO',
         {'armR': -1.15, 'elbowR': -0.6, 'armL': -1.15, 'elbowL': -0.6, 'lean': 0.12},
         'La documentación es un mapa.'),
        ((1.4, 0, 9.4), -2.6, '#B01030', '#FFD700', None, 'Pip', 'APRENDIZ',
         {'armR': -2.2, 'armL': -2.0, 'legL': 0.7, 'kneeL': 0.5, 'legR': -0.6}, '¡Quiero ser caballero del main!'),
        ((-1.8, 0, 6.4), 2.0, '#6B4A2A', '#F59E0B', 'broom', 'Nima Escoba', 'BARRENDERA',
         {'armR': -0.8, 'elbowR': -0.3, 'armL': -0.6, 'lean': 0.2}, 'Barro código muerto cada mañana.'),
    ]
    for pos, face, tunic, hat, tool, name, role, pose, line in folk:
        pal = palette(tunic, hat, hat, False, None, tool=tool)
        head = human(sc, pos, face, pal, pose, 0.62 if role == 'APRENDIZ' else 0.84)
        meta['chars'].append({'name': name, 'role': role, 'kind': 'folk', 'head': head, 'line': line})

    for pos, face, armor, glow, cape, name in [
            ((camp[0] - 1.0, camp[1], camp[2] + 1.2), -1.2, '#2A2438', '#A78BFA', '#2E1065', 'Sir Obsidiana'),
            ((camp[0] + 1.6, camp[1], camp[2] + 0.6), -1.9, '#28323F', '#38BDF8', '#0C4A6E', 'Caballero de Hielo'),
            ((10.6, 0, -1.4), 1.9, '#2F3A2C', '#34D399', '#14532D', 'Dama Espina')]:
        pal = palette(armor, cape, glow, True, cape, sword=True, shield=True)
        head = human(sc, pos, face, pal,
                     {'armR': -1.7, 'elbowR': -0.2, 'armL': -0.4, 'legL': 0.25, 'legR': -0.25, 'sword_up': True}, 0.98)
        meta['chars'].append({'name': name, 'role': 'RIVAL', 'kind': 'rival', 'head': head,
                              'line': 'Tu main caerá ante mi refactor.'})

    dog_pal = palette('#6B4A2A', '#8B5A2B', '#FFD700', False)
    dp = (3.9, 0.0, 9.6)
    sc.add(capsule((dp[0], 0.42, dp[2] - .25), (dp[0], 0.45, dp[2] + .3), 0.17, 8, 2), dog_pal['cloth'])
    sc.add(sphere((dp[0], 0.58, dp[2] + .42), 0.15, 8, 6), dog_pal['cloth'])
    sc.add(lathe([(0.07, 0), (0.0, 0.14)], (dp[0] - .08, 0.68, dp[2] + .42), 6), dog_pal['cloth'])
    sc.add(lathe([(0.07, 0), (0.0, 0.14)], (dp[0] + .08, 0.68, dp[2] + .42), 6), dog_pal['cloth'])
    for dx, dz in ((-.12, -.2), (.12, -.2), (-.12, .22), (.12, .22)):
        sc.add(capsule((dp[0] + dx, 0.38, dp[2] + dz), (dp[0] + dx, 0.02, dp[2] + dz), 0.05, 6, 1), dog_pal['dark'])
    sc.add(capsule((dp[0], 0.5, dp[2] - .28), (dp[0] + .1, 0.78, dp[2] - .5), 0.04, 6, 1), dog_pal['cloth'])
    meta['chars'].append({'name': 'Sabueso Píxel', 'role': 'COMPAÑERO', 'kind': 'pet',
                          'head': (dp[0], 0.95, dp[2]), 'line': '¡Guau! (tests en verde)'})

    hen = sc.material(lin('#EDE4D3'))
    for cx, cz in ((7.2, 5.0), (7.9, 5.6), (6.6, 6.2), (8.4, 4.8)):
        sc.add(sphere((cx, 0.22, cz), 0.16, 8, 6), hen)
        sc.add(sphere((cx + .1, 0.36, cz + .06), 0.09, 8, 5), hen)
        sc.add(lathe([(0.05, 0), (0.0, 0.09)], (cx + .16, 0.36, cz + .06), 5), roof_l)

    meta['anchors']['birds'] = [(math.cos(rng.random() * 6.28) * (9 + rng.random() * 8),
                                 9 + rng.random() * 5,
                                 math.sin(rng.random() * 6.28) * (9 + rng.random() * 8)) for _ in range(7)]
    return sc, meta


# ---------------------------------------------------------------- rasterizador
class Frame:
    def __init__(self, w, h):
        self.w, self.h = w, h
        self.c = array('f', [0.0]) * (w * h * 3)
        self.z = array('f', [1e9]) * (w * h)


def shadow_pass(sc, L, size=720, extent=26.0, center=(2.0, 2.0, -1.0)):
    fl = mul(L, -1.0)
    rl = norm(cross(fl, (0, 1, 0)))
    ul = cross(rl, fl)
    buf = array('f', [1e9]) * (size * size)
    proj = []
    for p in sc.V:
        d = sub(p, center)
        proj.append(((dot(d, rl) / extent * 0.5 + 0.5) * size,
                     (0.5 - dot(d, ul) / extent * 0.5) * size, dot(d, fl)))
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
        C0 = bx * cy - cx * by
        C1 = cx * ay - ax * cy
        C2 = ax * by - bx * ay
        for y in range(y0, y1 + 1):
            fy = y + 0.5
            fx = x0 + 0.5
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


def render(sc, W=1000, H=420, ss=2, eye=(29.0, 17.5, 35.0), target=(2.0, 3.6, -1.0),
           fov=34.0, weather='STARLIGHT', seed=90210, progress=None):
    rng = random.Random(seed + 7)
    w, h = W * ss, H * ss
    fr = Frame(w, h)
    col, zbuf = fr.c, fr.z

    sky_top, sky_mid, sky_bot = lin('#05060B'), lin('#160714'), lin('#4A1024')
    fog_c = lin('#2A0A18')
    key_c = lin('#FFD9A0')
    rim_c = lin('#FF2A55')
    hemi_s, hemi_g = lin('#3A1A2A'), lin('#140A10')
    L = norm((0.52, 0.62, 0.42))
    RIM = norm((-0.6, 0.25, -0.7))
    L0, L1, L2 = L
    e0, e1, e2 = eye

    if progress:
        progress('cielo')
    aur_x = [max(0.0, math.sin(x * 0.0075) + 0.55 * math.sin(x * 0.021 + 1.3)) for x in range(w)]
    aur_col = [(0.9 + 0.1 * math.sin(x * 0.004),
                0.18 + 0.55 * (0.5 + 0.5 * math.sin(x * 0.0032)),
                0.28 * (0.5 + 0.5 * math.cos(x * 0.0032))) for x in range(w)]
    horizon = int(h * 0.62)
    for y in range(h):
        t = y / (h - 1)
        if t < 0.55:
            k = t / 0.55
            r = sky_top[0] + (sky_mid[0] - sky_top[0]) * k
            g = sky_top[1] + (sky_mid[1] - sky_top[1]) * k
            b = sky_top[2] + (sky_mid[2] - sky_top[2]) * k
        else:
            k = (t - 0.55) / 0.45
            r = sky_mid[0] + (sky_bot[0] - sky_mid[0]) * k
            g = sky_mid[1] + (sky_bot[1] - sky_mid[1]) * k
            b = sky_mid[2] + (sky_bot[2] - sky_mid[2]) * k
        row = array('f', (r, g, b)) * w
        if y < horizon:
            env = math.sin(math.pi * (y / horizon)) ** 1.6 * 0.16
            for x in range(w):
                a = aur_x[x] * env
                if a > 0.004:
                    aa = a * a
                    cr, cg, cb = aur_col[x]
                    i = x * 3
                    row[i] += cr * aa
                    row[i + 1] += cg * aa
                    row[i + 2] += cb * aa
        col[y * w * 3:(y + 1) * w * 3] = row

    for _ in range(300):
        sx, sy = rng.randrange(w), rng.randrange(int(h * 0.66))
        br = rng.uniform(0.25, 1.5)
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
                        col[i + 1] += f * 0.95
                        col[i + 2] += f * 0.85

    mx, my = int(w * 0.80), int(h * 0.20)
    mr = max(4, int(h * 0.085))
    for y in range(max(0, my - mr * 3), min(h, my + mr * 3)):
        for x in range(max(0, mx - mr * 3), min(w, mx + mr * 3)):
            d = math.sqrt((x - mx) ** 2 + (y - my) ** 2) / mr
            i = (y * w + x) * 3
            if d < 0.94:
                col[i], col[i + 1], col[i + 2] = 0.012, 0.004, 0.010
            elif d < 1.06:
                f = 1.6 * (1.0 - abs(d - 1.0) / 0.06)
                col[i] += f
                col[i + 1] += f * 0.22
                col[i + 2] += f * 0.30
            if d > 1.0:
                halo = max(0.0, 1.0 - (d - 1.0) / 2.0) ** 3 * 0.30
                col[i] += halo * 0.9
                col[i + 1] += halo * 0.12
                col[i + 2] += halo * 0.22

    if progress:
        progress('sombras')
    smap, SM, EXT, SC_, srl, sul, sfl = shadow_pass(sc, L)

    if progress:
        progress('geometría')
    f = norm(sub(target, eye))
    r = norm(cross(f, (0, 1, 0)))
    u = cross(r, f)
    focal = (h * 0.5) / math.tan(math.radians(fov) * 0.5)
    cxp, cyp = w * 0.5, h * 0.5
    SV = []
    for p in sc.V:
        d = sub(p, eye)
        zz = dot(d, f)
        if zz <= 0.15:
            SV.append(None)
        else:
            SV.append((cxp + dot(d, r) * focal / zz, cyp - dot(d, u) * focal / zz, zz, 1.0 / zz))

    mats, V, N = sc.M, sc.V, sc.N
    fog_d = 0.0125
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
        albedo, emis, spec, shin = mats[mi]
        ar, ag, ab = albedo
        er, eg, eb = emis
        A0, B0 = by - cy2, cx2 - bx
        A1, B1 = cy2 - ay, ax - cx2
        A2, B2 = ay - by, bx - ax
        C0 = bx * cy2 - cx2 * by
        C1 = cx2 * ay - ax * cy2
        C2 = ax * by - bx * ay
        for y in range(y0, y1 + 1):
            fy = y + 0.5
            fx = x0 + 0.5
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
                            ndl = nx * L0 + ny * L1 + nz * L2
                            sh = 1.0
                            if ndl > 0.0:
                                dx, dy, dz = px - SC_[0], py - SC_[1], pz - SC_[2]
                                su = (dot((dx, dy, dz), srl) / EXT * 0.5 + 0.5) * SM
                                sv = (0.5 - dot((dx, dy, dz), sul) / EXT * 0.5) * SM
                                lz = dot((dx, dy, dz), sfl)
                                bias = 0.06 + 0.12 * (1.0 - ndl)
                                acc = 0.0
                                for ox, oy in ((-0.7, -0.7), (0.7, -0.7), (-0.7, 0.7), (0.7, 0.7)):
                                    tx, ty = int(su + ox), int(sv + oy)
                                    if 0 <= tx < SM and 0 <= ty < SM:
                                        acc += 1.0 if smap[ty * SM + tx] >= lz - bias else 0.0
                                    else:
                                        acc += 1.0
                                sh = 0.30 + 0.70 * (acc * 0.25)
                                ndl *= sh
                            else:
                                ndl = 0.0
                            up = ny * 0.5 + 0.5
                            ambr = hemi_g[0] + (hemi_s[0] - hemi_g[0]) * up
                            ambg = hemi_g[1] + (hemi_s[1] - hemi_g[1]) * up
                            ambb = hemi_g[2] + (hemi_s[2] - hemi_g[2]) * up
                            rim = nx * RIM[0] + ny * RIM[1] + nz * RIM[2]
                            rim = rim * rim * 0.55 if rim > 0.0 else 0.0
                            rr = ar * (ambr * 1.25 + key_c[0] * ndl * 1.55) + rim_c[0] * rim * (0.25 + ar)
                            gg = ag * (ambg * 1.25 + key_c[1] * ndl * 1.55) + rim_c[1] * rim * (0.25 + ag)
                            bb = ab * (ambb * 1.25 + key_c[2] * ndl * 1.55) + rim_c[2] * rim * (0.25 + ab)
                            if spec > 0.0 and ndl > 0.0:
                                vl = math.sqrt(vx * vx + vy * vy + vz * vz) or 1.0
                                hx, hy, hz = L0 + vx / vl, L1 + vy / vl, L2 + vz / vl
                                hl = math.sqrt(hx * hx + hy * hy + hz * hz) or 1.0
                                sp = (nx * hx + ny * hy + nz * hz) / hl
                                if sp > 0.0:
                                    sp = sp ** shin * spec * sh
                                    rr += key_c[0] * sp
                                    gg += key_c[1] * sp
                                    bb += key_c[2] * sp
                            fgv = min(0.82, 1.0 - math.exp(-(depth * fog_d) ** 2.2))
                            i3 = idx * 3
                            col[i3] = rr + er + (fog_c[0] - rr - er) * fgv
                            col[i3 + 1] = gg + eg + (fog_c[1] - gg - eg) * fgv
                            col[i3 + 2] = bb + eb + (fog_c[2] - bb - eb) * fgv
                            zbuf[idx] = depth
                w0 += A0
                w1 += A1
                w2 += A2

    if progress:
        progress('atmósfera')

    def splat(px, py, pz, radius, color, power=1.0):
        d = sub((px, py, pz), eye)
        zz = dot(d, f)
        if zz <= 0.2:
            return
        sx = cxp + dot(d, r) * focal / zz
        sy = cyp - dot(d, u) * focal / zz
        rad = max(1.0, radius * focal / zz)
        ix, iy, rr = int(sx), int(sy), int(rad) + 1
        for y in range(max(0, iy - rr), min(h, iy + rr + 1)):
            for x in range(max(0, ix - rr), min(w, ix + rr + 1)):
                idx = y * w + x
                if zz < zbuf[idx] + 0.35:
                    dd = math.sqrt((x - sx) ** 2 + (y - sy) ** 2) / (rad + 0.001)
                    if dd < 1.6:
                        fall = max(0.0, 1.0 - dd / 1.6) ** 2 * power
                        i3 = idx * 3
                        col[i3] += color[0] * fall
                        col[i3 + 1] += color[1] * fall
                        col[i3 + 2] += color[2] * fall

    for _ in range(110):
        a = rng.random() * math.pi * 2
        rad = 2 + rng.random() * 12
        splat(math.cos(a) * rad, 0.4 + rng.random() * 6.5, math.sin(a) * rad, 0.055,
              (1.0, 0.78, 0.15) if rng.random() > 0.3 else (1.0, 0.22, 0.35), 1.5)
    for _ in range(40):
        splat(rnd_u(rng, -.5, .5), 1.0 + rng.random() * 2.4, 7.6 + rnd_u(rng, -.5, .5), 0.07, (1.0, 0.42, 0.12), 1.8)
    for _ in range(26):
        splat(-9.5 + rnd_u(rng, -.4, .4), 3.0 + rng.random() * 2.2, 4.2 + rnd_u(rng, -.4, .4),
              0.16, (0.28, 0.24, 0.28), 0.55)
    for _ in range(18):
        splat(-3.4 + rnd_u(rng, -.5, .5), 1.9 + rng.random() * 1.4, 7.6 + rnd_u(rng, -.4, .4),
              0.05, (1.0, 0.85, 0.35), 1.4)

    for k in range(26):
        a = k / 26 * math.pi * 2 + 0.2
        length = h * (0.22 + 0.20 * ((k * 7) % 5) / 5)
        for t in range(10, int(length), 3):
            x, y = int(mx + math.cos(a) * t), int(my + math.sin(a) * t)
            if 0 <= x < w and 0 <= y < h:
                idx = y * w + x
                if zbuf[idx] > 1e8:
                    fall = (1.0 - t / length) ** 2 * 0.05
                    i3 = idx * 3
                    col[i3] += fall
                    col[i3 + 1] += fall * 0.30
                    col[i3 + 2] += fall * 0.38

    if weather == 'SNOW':
        for _ in range(420):
            i3 = (rng.randrange(h) * w + rng.randrange(w)) * 3
            v = rng.uniform(0.25, 0.9)
            col[i3] += v
            col[i3 + 1] += v
            col[i3 + 2] += v * 1.05
    elif weather == 'RAIN':
        for _ in range(300):
            x, y = rng.randrange(w), rng.randrange(h - 12)
            for k in range(10):
                i3 = ((y + k) * w + x) * 3
                col[i3] += 0.16
                col[i3 + 1] += 0.07
                col[i3 + 2] += 0.12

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
            lum = cr * 0.299 + cg * 0.587 + cb * 0.114
            if lum > 0.55:
                k = (lum - 0.55) / lum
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
                                                 + tmp[(row + min(bw - 1, x + 2)) * 3 + c]) * 0.25
        tmp = array('f', bright)
        for y in range(bh):
            for x in range(bw):
                for c in range(3):
                    bright[(y * bw + x) * 3 + c] = (tmp[(max(0, y - 2) * bw + x) * 3 + c]
                                                    + tmp[(y * bw + x) * 3 + c] * 2
                                                    + tmp[(min(bh - 1, y + 2) * bw + x) * 3 + c]) * 0.25
    for y in range(H):
        by = min(bh - 1, y // 2)
        for x in range(W):
            i = (y * W + x) * 3
            j = (by * bw + min(bw - 1, x // 2)) * 3
            out[i] += bright[j] * 0.85
            out[i + 1] += bright[j + 1] * 0.85
            out[i + 2] += bright[j + 2] * 0.85

    lut = array('B', [0]) * 2049
    for i in range(2049):
        x = i / 512.0
        v = (x * (2.51 * x + 0.03)) / (x * (2.43 * x + 0.59) + 0.14)
        lut[i] = int(max(0.0, min(1.0, v)) ** (1.0 / 2.2) * 255 + 0.5)
    px = bytearray(W * H * 3)
    cxc, cyc = W * 0.5, H * 0.52
    maxd = math.sqrt(cxc * cxc + cyc * cyc)
    for y in range(H):
        for x in range(W):
            i = (y * W + x) * 3
            dx, dy = (x - cxc) / maxd, (y - cyc) / maxd
            vig = 1.0 - 0.55 * (dx * dx + dy * dy) ** 1.35
            grain = 1.0 + (((x * 73856093 ^ y * 19349663) % 97) / 97.0 - 0.5) * 0.022
            m = vig * grain * 512
            px[i] = lut[min(2048, int(out[i] * m))]
            px[i + 1] = lut[min(2048, int(out[i + 1] * m))]
            px[i + 2] = lut[min(2048, int(out[i + 2] * m))]

    def project(p):
        d = sub(p, eye)
        zz = dot(d, f)
        if zz <= 0.2:
            return None
        return ((cxp + dot(d, r) * focal / zz) / ss, (cyp - dot(d, u) * focal / zz) / ss)

    return px, project


def rnd_u(rng, a, b):
    return a + rng.random() * (b - a)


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
    sc, meta = build_scene(repos, biome, weather, seed)
    px, project = render(sc, W, H, ss, weather=weather, seed=seed, progress=progress)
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