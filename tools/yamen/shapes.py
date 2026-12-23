"""벽, 지붕, 문처럼 관아와 天后廟가 함께 쓰는 모양. setup()으로 원점과 동쪽 방향을 먼저 정한다.

좌표는 (u, v, z). u는 앞면을 따라 동쪽, v는 안쪽, z는 해발이다.
"""
import json
import math

import numpy as np
import shapely
from shapely.geometry import box

rng = np.random.default_rng(1847)
parts, solid, props = {}, [], []
RED, SOOT = (0.36, 0.035, 0.025), (0.13, 0.11, 0.10)
GOLD = (0.62, 0.40, 0.09)
WHITE = (1, 1, 1)
WOOD, IRON, GREEN = (0.085, 0.040, 0.026), (0.055, 0.045, 0.04), (0.045, 0.095, 0.07)
TRASH = [(0.50, 0.48, 0.43), (0.34, 0.27, 0.20), (0.24, 0.07, 0.05), (0.28, 0.31, 0.34), (0.14, 0.12, 0.10), (0.42, 0.34, 0.23)]
OX, OY, EX, EY = 0.0, 0.0, 1.0, 0.0


def setup(conf):
    global OX, OY, EX, EY
    (OX, OY), (EX, EY) = conf["원점"], conf["동쪽_방향"]


def world(p):
    x, y = OX + EX * p[0] - EY * p[1], OY + EY * p[0] + EX * p[1]
    return x - 90, p[2], -(y - 150)


def turn(n):
    return EX * n[0] - EY * n[1], n[2], -(EY * n[0] + EX * n[1])


def tri(kind, pts, uvs, color=WHITE, hard=False, normal=None):
    """세 점. 법선 쪽에서 볼 때 시계 방향이 되게 돌려 넣는다."""
    a, b, c = (np.array(p, float) for p in pts)
    n = np.cross(b - a, c - a)
    if np.linalg.norm(n) < 1e-9:
        return
    n /= np.linalg.norm(n)
    if normal is not None and np.dot(n, normal) < 0:
        n, pts, uvs = -n, (pts[0], pts[2], pts[1]), (uvs[0], uvs[2], uvs[1])
    m = turn(n)
    for i in (0, 2, 1):
        parts.setdefault(kind, []).append((*world(pts[i]), *m, *uvs[i], *color))
    if hard:
        for p in pts:
            solid.extend(world(p))


def quad(kind, pts, uvs, color=WHITE, hard=False, normal=None):
    tri(kind, [pts[i] for i in (0, 1, 2)], [uvs[i] for i in (0, 1, 2)], color, hard, normal)
    tri(kind, [pts[i] for i in (0, 2, 3)], [uvs[i] for i in (0, 2, 3)], color, hard, normal)


def block(kind, u0, u1, v0, v1, z0, z1, color=WHITE, hard=True, inner=None):
    """네모 덩어리. inner는 {방향: 밝기}로 방 안을 향한 면을 어둡게 한다."""
    inner = inner or {}
    for name, n, c in (("S", (0, -1, 0), [(u0, v0), (u1, v0)]), ("N", (0, 1, 0), [(u0, v1), (u1, v1)]), ("W", (-1, 0, 0), [(u0, v0), (u0, v1)]), ("E", (1, 0, 0), [(u1, v0), (u1, v1)])):
        (a, b), k = c, inner.get(name, 1)
        s = [p[0] if n[1] else p[1] for p in c]
        quad(kind, [(*a, z0), (*b, z0), (*b, z1), (*a, z1)], [(s[0], z0), (s[1], z0), (s[1], z1), (s[0], z1)], [q * k for q in color], hard, n)
    for z, n in ((z1, 1), (z0, -1)):
        k = inner.get("T" if n > 0 else "B", 1)
        quad(kind, [(u0, v0, z), (u1, v0, z), (u1, v1, z), (u0, v1, z)], [(u0, v0), (u1, v0), (u1, v1), (u0, v1)], [q * k for q in color], hard, (0, 0, n))


def wall(kind, axis, at, s0, s1, z0, z1, holes=(), thick=0.32, color=WHITE, inner=None):
    """axis가 'u'면 u를 따라 뻗고 v=at가 가운데. holes는 (시작, 끝, 아래, 위)"""
    put = (lambda a, b, lo, hi: block(kind, a, b, at - thick / 2, at + thick / 2, lo, hi, color, inner=inner)) if axis == "u" else (lambda a, b, lo, hi: block(kind, at - thick / 2, at + thick / 2, a, b, lo, hi, color, inner=inner))
    here = s0
    for a, b, lo, hi in sorted(holes):
        if a > here:
            put(here, a, z0, z1)
        if lo > z0 + 0.01:
            put(a, b, z0, lo)
        if hi < z1 - 0.01:
            put(a, b, hi, z1)
        here = b
    if here < s1:
        put(here, s1, z0, z1)


def gable(kind, axis, at, s0, s1, z0, z1, thick=0.32, color=WHITE, rise=0.12):
    """박공벽의 세모 부분과 그 위의 두둑"""
    mid = (s0 + s1) / 2
    p = (lambda s, o, z: (s, at + o, z)) if axis == "u" else (lambda s, o, z: (at + o, s, z))
    for o in (-thick / 2, thick / 2):
        n = (0, o, 0) if axis == "u" else (o, 0, 0)
        tri(kind, [p(s0, o, z0), p(s1, o, z0), p(mid, o, z1)], [(s0, z0), (s1, z0), (mid, z1)], color, normal=n)
    for s in (s0, s1):  # 지붕보다 조금 올라온 턱
        a, b, o = thick / 2 + 0.03, rise, thick / 2 + 0.03
        slope = math.dist((s, z0), (mid, z1))
        quad("render", [p(s, -o, z0 + b), p(mid, -o, z1 + b), p(mid, o, z1 + b), p(s, o, z0 + b)], [(0, 0), (slope, 0), (slope, 2 * o), (0, 2 * o)], [c * 0.8 for c in color], normal=(0, 0, 1))
        for e in (-1, 1):
            n = (0, e, 0) if axis == "u" else (e, 0, 0)
            quad("render", [p(s, e * o, z0 - 0.06), p(mid, e * o, z1 - 0.06), p(mid, e * o, z1 + b), p(s, e * o, z0 + b)], [(0, 0), (slope, 0), (slope, 0.2), (0, 0.2)], [c * 0.8 for c in color], normal=n)


def roof(kind, axis, s0, s1, t0, t1, eave, ridge, over=0.45, color=WHITE, under=0.35):
    """맞배지붕. axis는 용마루 방향, s는 용마루를 따라, t는 가로질러. 처마는 벽보다 over만큼 나온다."""
    mid = (t0 + t1) / 2
    pitch = (ridge - eave) / (mid - t0)
    p = (lambda s, t, z: (s, t, z)) if axis == "u" else (lambda s, t, z: (t, s, z))
    for e in (-1, 1):
        t = (t0 if e < 0 else t1) + e * over
        low = eave - pitch * over
        length = math.dist((t, low), (mid, ridge))
        lift = np.array(p(0, e * pitch, 1.0)) / math.hypot(1, pitch)
        for k in range(max(1, round((s1 - s0) / 3))):  # 조명을 고르게 받게 3m씩 나눈다
            n = max(1, round((s1 - s0) / 3))
            a, b = s0 + (s1 - s0) * k / n, s0 + (s1 - s0) * (k + 1) / n
            quad(kind, [p(a, t, low + 0.09), p(b, t, low + 0.09), p(b, mid, ridge + 0.09), p(a, mid, ridge + 0.09)], [(a, 0), (b, 0), (b, length), (a, length)], color, True, lift)
            quad("boards", [p(a, t, low), p(b, t, low), p(b, mid, ridge), p(a, mid, ridge)], [(a, 0), (b, 0), (b, length), (a, length)], (under,) * 3, normal=-lift)
            quad("wood", [p(a, t, low - 0.03), p(b, t, low - 0.03), p(b, t, low + 0.09), p(a, t, low + 0.09)], [(a, 0), (b, 0), (b, 0.12), (a, 0.12)], WOOD, normal=p(0, e, 0))
        if kind == "tile":  # 반원 기와 줄
            for s in np.arange(s0 + 0.12, s1, 0.235):
                j = float(rng.uniform(-0.012, 0.012))
                shade = [float(rng.uniform(0.75, 1.1))] * 3
                ring = [(0.062 * math.cos(q), 0.075 * math.sin(q)) for q in np.linspace(0, math.pi, 6)]
                for (x0, y0), (x1, y1) in zip(ring, ring[1:]):
                    f = lambda x, y, g: tuple(np.array(p(s + j + x, t + (mid - t) * g, low + 0.08 + (ridge - low) * g)) + lift * y)
                    m = np.array(p((x0 + x1) / 2, 0, 0)) + lift * (y0 + y1) / 2
                    quad("tile_row", [f(x0, y0, 0), f(x1, y1, 0), f(x1, y1, 1), f(x0, y0, 1)], [(s + x0, 0), (s + x1, 0), (s + x1, length), (s + x0, length)], shade, normal=m)
        for s in np.arange(s0 + 0.3, s1, 0.8) if kind != "tile" else ():  # 처마 밑 서까래
            q = [np.array(p(s, t, low - 0.07)), np.array(p(s, mid, ridge - 0.07))]
            for w, n in ((-0.04, p(-1, 0, 0)), (0.04, p(1, 0, 0))):
                d = np.array(p(w, 0, 0))
                quad("wood", [tuple(q[0] + d), tuple(q[1] + d), tuple(q[1] + d + (0, 0, 0.08)), tuple(q[0] + d + (0, 0, 0.08))], [(0, 0), (length, 0), (length, 0.1), (0, 0.1)], [c * 0.6 for c in WOOD], normal=n)
    w, h = (0.16, 0.30) if kind == "tile" else (0.11, 0.17)  # 용마루
    if axis == "u":
        block("render" if kind == "tile" else kind, s0, s1, mid - w, mid + w, ridge, ridge + h, [c * 0.7 for c in color], False)
    else:
        block("render" if kind == "tile" else kind, mid - w, mid + w, s0, s1, ridge, ridge + h, [c * 0.7 for c in color], False)


def door(axis, at, side, s, z, w=0.95, h=2.15, color=WOOD, closed=True):
    """벽 바깥 면(at)에 붙는 문. side는 바깥쪽 부호"""
    put = lambda a, b, lo, hi, o0, o1, c, k="wood", hard=False: block(k, a, b, min(at + side * o0, at + side * o1), max(at + side * o0, at + side * o1), lo, hi, c, hard) if axis == "u" else block(k, min(at + side * o0, at + side * o1), max(at + side * o0, at + side * o1), a, b, lo, hi, c, hard)
    for e in (-1, 1):
        put(s + e * w / 2 - 0.05, s + e * w / 2 + 0.05, z, z + h, -0.2, 0.03, color)
    put(s - w / 2 - 0.22, s + w / 2 + 0.22, z + h, z + h + 0.11, -0.2, 0.05, color)
    put(s - w / 2, s + w / 2, z - 0.02, z + 0.10, -0.25, 0.10, WHITE, "granite")
    if closed:
        for e in (-1, 1):
            put(s + (e - 1) * w / 4 + 0.006, s + (e + 1) * w / 4 - 0.006, z + 0.1, z + h, -0.19, -0.14, color, hard=True)


def window(axis, at, side, s, z, w=0.85, h=1.05, color=WOOD, bars=True, glass=True):
    put = lambda a, b, lo, hi, o0, o1, c, k="wood": block(k, a, b, min(at + side * o0, at + side * o1), max(at + side * o0, at + side * o1), lo, hi, c, False) if axis == "u" else block(k, min(at + side * o0, at + side * o1), max(at + side * o0, at + side * o1), a, b, lo, hi, c, False)
    for e in (-1, 1):
        put(s + e * w / 2 - 0.045, s + e * w / 2 + 0.045, z, z + h, -0.16, 0.02, color)
    for q in (z, z + h - 0.06):
        put(s - w / 2 - 0.1, s + w / 2 + 0.1, q, q + 0.07, -0.16, 0.04, color)
    if glass:
        put(s - w / 2, s + w / 2, z, z + h, -0.17, -0.15, (0.05, 0.06, 0.06), "glass")
    for x in np.linspace(-w / 2, w / 2, 7 if bars else 4)[1:-1]:
        put(s + x - 0.012, s + x + 0.012, z, z + h, -0.10, -0.075, color)
    if not bars:
        put(s - w / 2, s + w / 2, z + h / 2 - 0.015, z + h / 2 + 0.015, -0.10, -0.075, color)


def column(u, v, z, h, size=0.32, kind="granite", color=WHITE):
    block(kind, u - size / 2, u + size / 2, v - size / 2, v + size / 2, z, z + h, color)
    if kind == "granite":
        block(kind, u - size * 0.72, u + size * 0.72, v - size * 0.72, v + size * 0.72, z, z + 0.24, color)
        block(kind, u - size * 0.6, u + size * 0.6, v - size * 0.6, v + size * 0.6, z + 0.24, z + 0.34, color)


def steps(u0, u1, v, low, high, side, tread=0.30, kind="granite"):
    """v에서 side 쪽으로 내려가는 계단. 걷는 면은 비탈로 둔다."""
    n = max(1, round((high - low) / 0.155))
    for i in range(n):
        a, b = v + side * tread * i, v + side * tread * (i + 1)
        block(kind, u0, u1, min(a, b), max(a, b), low - 0.4, high - (high - low) / n * (i + 1) + (high - low) / n, WHITE if i % 2 else (0.93,) * 3, False)
    foot = v + side * tread * n
    for t in ([(u0, v, high), (u1, v, high), (u1, foot, low)], [(u0, v, high), (u1, foot, low), (u0, foot, low)]):
        for p in t:
            solid.extend(world(p))
    return foot


def rod(a, b, s, color=IRON):
    lo, hi = np.minimum(a, b) - s / 2, np.maximum(a, b) + s / 2
    block("iron", lo[0], hi[0], lo[1], hi[1], lo[2], hi[2], color, False)


def litter(at, count, tilt=0.35, size=1.0):
    for _ in range(count):
        p = np.array(at())
        n = np.array([rng.normal() * tilt, rng.normal() * tilt, 1.0])
        a = rng.uniform(0, math.tau)
        d = np.array([math.cos(a), math.sin(a), 0]) * rng.uniform(0.03, 0.10) * size
        e2 = np.cross(n, d) * rng.uniform(0.5, 1.0)
        d[2] = -(n[0] * d[0] + n[1] * d[1])
        c0 = np.array(TRASH[int(rng.integers(len(TRASH)))]) * rng.uniform(0.5, 1.0)
        quad("litter", [tuple(p - d - e2), tuple(p + d - e2), tuple(p + d + e2), tuple(p - d + e2)], [(0, 0), (1, 0), (1, 1), (0, 1)], c0, normal=n)


def lantern(u, v, z):
    """붉은 등"""
    ring = [(math.cos(a), math.sin(a)) for a in np.linspace(0, math.tau, 13)]
    shape = [(0.07, 0), (0.15, 0.06), (0.18, 0.15), (0.15, 0.24), (0.07, 0.30)]
    for (r0, h0), (r1, h1) in zip(shape, shape[1:]):
        for (x0, y0), (x1, y1) in zip(ring, ring[1:]):
            quad("wood", [(u + r0 * x0, v + r0 * y0, z + h0), (u + r0 * x1, v + r0 * y1, z + h0), (u + r1 * x1, v + r1 * y1, z + h1), (u + r1 * x0, v + r1 * y0, z + h1)], [(0, 0), (1, 0), (1, 1), (0, 1)], (0.5, 0.04, 0.03), normal=(x0 + x1, y0 + y1, 0.02))
    for h in (0, 0.29):
        block("wood", u - 0.07, u + 0.07, v - 0.07, v + 0.07, z + h - 0.02, z + h + 0.03, GOLD, False)
    rod((u, v, z + 0.3), (u, v, z + 0.62), 0.012)
    rod((u, v, z - 0.22), (u, v, z), 0.02, (0.5, 0.05, 0.03))


def lawn(shape, height, kind, step=1.0, color=WHITE):
    """평면 shape를 높이 함수로 덮는다."""
    if shape.is_empty:
        return
    u0, v0, u1, v1 = shape.bounds
    shapely.prepare(shape)
    for u in np.arange(u0, u1, step):
        for v in np.arange(v0, v1, step):
            cell = shape.intersection(box(u, v, min(u + step, u1), min(v + step, v1)))
            for g in getattr(cell, "geoms", [cell]):
                if g.geom_type != "Polygon" or g.area < 1e-4:
                    continue
                for t in shapely.constrained_delaunay_triangles(g).geoms:
                    c = [q[:2] for q in t.exterior.coords[:3]]
                    tri(kind, [(*q, height(*q)) for q in c], c, color, True, (0, 0, 1))


def leaf(p, d, up, length, width, color):
    d, side = np.array(d), np.cross(d, up)
    side = side / (np.linalg.norm(side) or 1) * width / 2
    a, b, t = np.array(p), np.array(p) + d * length * 0.5, np.array(p) + d * length + np.array([0, 0, -0.25 * length])
    n = np.cross(side, d)
    n = n if n[2] > 0 else -n
    tri("leaf", [tuple(a), tuple(b + side), tuple(b - side)], [(0, 0), (1, 0.5), (0, 0.5)], color, normal=n)
    tri("leaf", [tuple(b + side), tuple(t), tuple(b - side)], [(1, 0.5), (0.5, 1), (0, 0.5)], color, normal=n)


def tube(a, b, ra, rb, color):
    a, b = np.array(a, float), np.array(b, float)
    d = (b - a) / np.linalg.norm(b - a)
    x = np.cross(d, (0.3, 1, 0.1))
    x /= np.linalg.norm(x)
    y = np.cross(d, x)
    ring = [(math.cos(q) * x + math.sin(q) * y) for q in np.linspace(0, math.tau, 8)]
    for p, q in zip(ring, ring[1:]):
        quad("bark", [tuple(a + p * ra), tuple(a + q * ra), tuple(b + q * rb), tuple(b + p * rb)], [(0, 0), (0.1, 0), (0.1, 1), (0, 1)], color, normal=p + q)


def tree(u, v, z, height, spread, count, size=1.0):
    top = np.array([u + rng.uniform(-0.4, 0.4), v + rng.uniform(-0.4, 0.4), z + height * 0.55])
    tube((u, v, z - 0.1), top, 0.05 * height * 0.45, 0.03 * height * 0.45, (0.23, 0.19, 0.15))
    for u2, v2 in ((u, v),):
        block("bark", u2 - 0.12, u2 + 0.12, v2 - 0.12, v2 + 0.12, z - 0.1, z + 0.3, (0.23, 0.19, 0.15))
    for _ in range(7):
        q = rng.normal(size=3)
        q[2] = abs(q[2]) * 0.8 + 0.3
        q /= np.linalg.norm(q)
        tip = top + q * spread * rng.uniform(0.6, 1.0)
        tube(top, tip, 0.03 * height * 0.35, 0.012, (0.23, 0.19, 0.15))
        for _ in range(count // 7 * 3):
            o = rng.normal(size=3) * spread * 0.30
            d = rng.normal(size=3)
            d[2] = d[2] * 0.5
            d /= np.linalg.norm(d)
            shade = float(rng.uniform(0.55, 1.15)) * (0.6 + 0.4 * min(1, max(0, 0.5 + o[2] / spread)))
            leaf(tip + o, d, (0, 0, 1), rng.uniform(0.08, 0.15) * size, rng.uniform(0.04, 0.07) * size, (0.065 * shade, 0.105 * shade, 0.032 * shade))


def shrine(u, back, z, w, deep, high):
    """벽돌 턱 위의 작은 사당. 앞은 -v를 본다. 신상은 알 수 없어 붉은 신위만 둔다."""
    front = back - deep
    base = 0.24 * high
    block("granite", u - w / 2 - 0.12, u + w / 2 + 0.12, front - 0.28, back, z - 0.4, z + base, (0.62, 0.6, 0.56))
    for e in (-1, 1):
        block("brick", u + e * (w / 2 - 0.05) - 0.05, u + e * (w / 2 - 0.05) + 0.05, front, back, z + base, z + high * 0.8, (0.75, 0.42, 0.36))
    block("brick", u - w / 2, u + w / 2, back - 0.1, back, z + base, z + high * 0.8, SOOT)
    for k in range(2):  # 앞으로 기운 두 겹 지붕
        o, y = 0.13 - 0.07 * k, z + high * (0.8 + 0.09 * k)
        quad("tile", [(u - w / 2 - o, front - o, y), (u + w / 2 + o, front - o, y), (u + w / 2 + o, back, y + 0.16), (u - w / 2 - o, back, y + 0.16)], [(0, 0), (w, 0), (w, deep), (0, deep)], (0.55, 0.6, 0.55), True, (0, -0.2, 1))
        block("wood", u - w / 2 - o, u + w / 2 + o, front - o - 0.02, front - o + 0.03, y - 0.05, y + 0.03, GOLD if k else RED, False)
        quad("wood", [(u - w / 2 - o, front - o, y - 0.02), (u + w / 2 + o, front - o, y - 0.02), (u + w / 2 + o, back, y + 0.13), (u - w / 2 - o, back, y + 0.13)], [(0, 0), (w, 0), (w, deep), (0, deep)], SOOT, normal=(0, 0.2, -1))
    top = z + base
    t = min(0.34, w * 0.32)
    block("wood", u - t / 2 - 0.04, u + t / 2 + 0.04, back - 0.2, back - 0.1, top, top + high * 0.42, GOLD, False)
    block("wood", u - t / 2, u + t / 2, back - 0.22, back - 0.19, top + 0.03, top + high * 0.39, RED, False)
    for e in (-1, 1):  # 붉은 초와 등
        rod((u + e * w * 0.3, front + 0.12, top), (u + e * w * 0.3, front + 0.12, top + 0.16), 0.03, (0.5, 0.04, 0.03))
        block("wood", u + e * w * 0.3 - 0.012, u + e * w * 0.3 + 0.012, front + 0.108, front + 0.132, top + 0.17, top + 0.2, (1.0, 0.6, 0.2), False)
    block("iron", u - 0.1, u + 0.1, front - 0.02, front + 0.14, top, top + 0.12, (0.3, 0.2, 0.06), False)
    for _ in range(12):
        x, y = u + rng.uniform(-0.07, 0.07), front + 0.06 + rng.uniform(-0.05, 0.05)
        rod((x, y, top + 0.1), (x, y, top + rng.uniform(0.2, 0.32)), 0.006, (0.4, 0.08, 0.05))
    for x in (-0.2, -0.13, 0.17, 0.24):  # 귤
        block("wood", u + x * w - 0.03, u + x * w + 0.03, front - 0.16, front - 0.1, top, top + 0.055, (0.75, 0.28, 0.03), False)


def place(prop, u, v, z, face):
    """face는 소품의 앞(+Z)이 향하는 방향(u, v)"""
    n = turn((*face, 0))
    props.append({"prop": prop, "at": [round(q, 3) for q in world((u, v, z))], "yaw": round(math.degrees(math.atan2(n[0], n[2])), 2)})


def way(points):
    """(u, v, 해발) 점을 동서, 남북, 해발로 바꾼다."""
    return [[round(OX + EX * u - EY * v, 3), round(OY + EY * u + EX * v, 3), round(z, 3)] for u, v, z in points]


def save(name, **more):
    index, flat = [], []
    for kind, v in parts.items():
        index.append({"material": kind, "start": sum(len(q) for q in flat), "count": len(v)})
        flat.append(np.array(v, "<f4"))
    np.concatenate(flat).tofile(f"game/data/{name}.bin")
    np.array(solid, "<f4").tofile(f"game/data/{name}_collide.bin")
    json.dump({"parts": index, "props": props, **more}, open(f"game/data/{name}.json", "w"))
    return {p["material"]: p["count"] // 3 for p in index}
