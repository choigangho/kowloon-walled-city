"""성채 바깥 거리와 주변 동네가 함께 쓰는 모양: 상자, 쇠막대, 바닥 띠, 가로등, 울타리, 난간 복도 아파트.

부르기 전에 shapes.setup({"원점": [0, 0], "동쪽_방향": [1, 0]})을 한다. 높이는 tools/around/land.py의 g를 쓴다.
"""
import json
import math
import sys

import numpy as np
import shapely
from shapely.geometry import LineString, Point

sys.path[:0] = ["tools/yamen", "tools/around"]
import shapes  # noqa: E402
from land import g  # noqa: E402
from shapes import IRON, WHITE, quad, rng, solid, world  # noqa: E402

RECT = json.load(open("tools/street/signs.json"))
KERB = 0.13
UP = np.array([0, 0, 1.0])
LINE = (0.55, 0.55, 0.5)


def slab(kind, o, a, b, c, color=WHITE, hard=False):
    """꼭짓점 o에서 세 변 a, b, c로 뻗은 상자"""
    o, a, b, c = (np.array(q, float) for q in (o, a, b, c))
    for p, q, r in ((a, b, c), (b, c, a), (c, a, b)):
        n = np.cross(p, q)
        n = n if np.dot(n, r) > 0 else -n
        lp, lq = np.linalg.norm(p), np.linalg.norm(q)
        flip = abs(p[2]) > abs(q[2])  # 그림의 세로가 위를 보게
        uv = [(0, 0), (0, lp), (lq, lp), (lq, 0)] if flip else [(0, 0), (lp, 0), (lp, lq), (0, lq)]
        for s, base in ((-1, o), (1, o + r)):
            quad(kind, [tuple(base), tuple(base + p), tuple(base + p + q), tuple(base + q)], uv, color, hard, tuple(n * s))


def pole(a, b, w=0.04, color=IRON, kind="iron"):
    a, b = np.array(a, float), np.array(b, float)
    d = b - a
    x = np.cross(d, UP if abs(d[2]) < 0.9 * np.linalg.norm(d) else (1, 0, 0))
    x = x / np.linalg.norm(x) * w
    y = np.cross(d, x)
    y = y / np.linalg.norm(y) * w
    slab(kind, a - x / 2 - y / 2, d, x, y, color)


def picture(key, i, centre, right, w, h, normal):
    """간판 그림 한 장"""
    u0, v0, u1, v1 = RECT[key][i % len(RECT[key])]
    c, r = np.array(centre, float), np.array([*right[:2], 0], float) * w / 2
    u = UP * h / 2
    quad("sign", [tuple(c - r + u), tuple(c + r + u), tuple(c + r - u), tuple(c - r - u)], [(u0, v0), (u1, v0), (u1, v1), (u0, v1)], normal=tuple(normal))


def ribbon(line, a, b, lift, kind, color, dash=None, step=1.0):
    """길을 따라 바닥에 붙는 띠. a, b는 선에서 왼쪽으로 잰 거리"""
    kind = "line" if kind == "paint" else kind  # paint 재질은 바닥에 붙이면 햇빛을 못 받아 어둡게 나온다
    t = 0.0
    while t < line.length - 0.05:
        e = min(t + (dash[0] if dash else step), line.length)
        s = t
        while s < e - 0.02:
            f = min(s + step, e)
            pts = []
            for q, o in ((s, a), (f, a), (f, b), (s, b)):
                p, r = line.interpolate(q), line.interpolate(min(q + 0.3, line.length)) if q < line.length - 0.3 else None
                r = r or p
                k = line.interpolate(max(q - 0.3, 0))
                d = np.array([r.x - k.x, r.y - k.y])
                d /= np.linalg.norm(d)
                x, y = p.x - d[1] * o, p.y + d[0] * o
                pts.append((x, y, g(x, y) + lift))
            quad(kind, pts, [(s, a), (f, a), (f, b), (s, b)], color, normal=(0, 0, 1))
            s = f
        t = e + (dash[1] if dash else 0)


def kerb(line, out):
    """화강석 턱과 그 앞면. out은 찻길 쪽(왼쪽 1, 오른쪽 -1). 몸은 작은 비탈로 오르내린다."""
    ribbon(line, 0, -out * 0.16, 0.012, "granite", (0.85, 0.85, 0.82))
    n = max(2, int(line.length / 1.0))
    pts = [line.interpolate(i / n, normalized=True) for i in range(n + 1)]
    for a, b in zip(pts, pts[1:]):
        d = np.array([b.x - a.x, b.y - a.y]) / a.distance(b)
        o = np.array([-d[1], d[0]]) * out
        za, zb = g(a.x, a.y), g(b.x, b.y)
        quad("granite", [(a.x, a.y, za - KERB - 0.05), (b.x, b.y, zb - KERB - 0.05), (b.x, b.y, zb + 0.012), (a.x, a.y, za + 0.012)], [(0, 0), (1, 0), (1, 0.19), (0, 0.19)], (0.7, 0.7, 0.66), normal=(*o, 0))
        c, e = np.array([a.x, a.y]) + o * 0.4, np.array([b.x, b.y]) + o * 0.4
        for t in ([(a.x, a.y, za), (b.x, b.y, zb), (*e, zb - KERB)], [(a.x, a.y, za), (*e, zb - KERB), (*c, za - KERB)]):
            for p in t:
                solid.extend(world(p))


STEEL, BODY = (0.33, 0.35, 0.34), (0.20, 0.23, 0.21)


def drum(kind, x, y, z0, z1, r0, r1, color, hard=False, sides=14):
    q = np.linspace(0, math.tau, sides + 1)
    for a, b in zip(q, q[1:]):
        p = lambda r, t, z: (x + r * math.cos(t), y + r * math.sin(t), z)
        m = (a + b) / 2
        quad(kind, [p(r0, a, z0), p(r0, b, z0), p(r1, b, z1), p(r1, a, z1)], [(a * r0, z0), (b * r0, z0), (b * r0, z1), (a * r0, z1)], color, hard, (math.cos(m), math.sin(m), 0.01))
        shapes.tri(kind, [(x, y, z1), p(r1, a, z1), p(r1, b, z1)], [(0, 0), (r1, 0), (0, r1)], color, hard, (0, 0, 1))


def lamp_post(x, y, line, on_road=False):
    z = g(x, y)
    p = line.interpolate(line.project(Point(x, y)))
    v = np.array([p.x - x, p.y - y])
    v = v / (np.linalg.norm(v) or 1) * (-1 if on_road else 1)
    drum("iron", x, y, z - 0.1, z + 1.1, 0.11, 0.10, STEEL, True)
    drum("iron", x, y, z + 1.1, z + 8.2, 0.075, 0.05, STEEL)
    a = np.array([x, y, z + 8.2])
    for i in range(6):
        f = lambda t: a + np.array([*(v * 1.7 * math.sin(t * math.pi / 2)), 0.55 * (1 - math.cos(t * math.pi / 2)) if t < 1 else 0.55])
        pole(f(i / 6), f((i + 1) / 6), 0.055, STEEL)
    tip = a + np.array([*(v * 1.65), 0.5])
    s = np.array([-v[1], v[0], 0]) * 0.13
    slab("iron", tip - s, np.array([*v, 0]) * 0.7, s * 2, UP * 0.13, (0.45, 0.46, 0.44))
    slab("paint", tip - s * 0.7 - UP * 0.03, np.array([*v, 0]) * 0.55, s * 1.4, UP * 0.03, (0.75, 0.72, 0.6))


def fence(points, high, gaps=(), mesh=True, skip=None):
    line = LineString(points)
    n = max(1, round(line.length / 2.5))
    pts = [line.interpolate(i / n, normalized=True) for i in range(n + 1)]
    for a, b in zip(pts, pts[1:]):
        m = Point((a.x + b.x) / 2, (a.y + b.y) / 2)
        if any(m.distance(Point(q)) < 1.6 for q in gaps) or skip is not None and skip.distance(m) < 0.3:
            continue
        za, zb = g(a.x, a.y), g(b.x, b.y)
        v = np.array([-(b.y - a.y), b.x - a.x, 0])
        w = a.distance(b)
        for p, z in ((a, za), (b, zb)):
            pole((p.x, p.y, z - 0.1), (p.x, p.y, z + high), 0.06, STEEL)
        for h in (0.08, high):
            pole((a.x, a.y, za + h), (b.x, b.y, zb + h), 0.04, STEEL)
        quad("mesh" if mesh else "rust_sheet", [(a.x, a.y, za - (0 if mesh else 0.1)), (b.x, b.y, zb - (0 if mesh else 0.1)), (b.x, b.y, zb + high), (a.x, a.y, za + high)], [(0, 0), (w, 0), (w, high), (0, high)], WHITE if mesh else (0.55, 0.62, 0.68), True, tuple(v))


def stripes(corner, right, up, items):
    """바닥 줄. items는 (x0, y0, x1, y1) m"""
    corner, right, up = map(np.array, (corner, right, up))
    for x0, y0, x1, y1 in items:
        p, q = corner + right * x0 + up * y0, corner + right * x1 + up * y1
        ribbon(LineString([p, q]), -0.03, 0.03, 0.02, "paint", LINE)


arc = lambda x, y, r, a0, a1: [(x + r * math.cos(a), y + r * math.sin(a), x + r * math.cos(b), y + r * math.sin(b)) for a, b in zip(np.linspace(a0, a1, 13), np.linspace(a0, a1, 13)[1:])]


def hoop(p, d):
    """농구 골대. p는 끝줄 가운데, d는 마당 쪽"""
    z = g(*p)
    s = np.array([-d[1], d[0]])
    base = p - d * 0.6
    drum("iron", *base, z - 0.1, z + 3.0, 0.07, 0.06, (0.25, 0.3, 0.33), True)
    pole((*base, z + 3.0), (*(p + d * 0.9), z + 3.2), 0.08, (0.25, 0.3, 0.33))
    slab("paint", (*(p + d * 0.9 - s * 0.9), z + 2.75), (*(s * 1.8), 0), (*(d * 0.04), 0), UP * 1.05, (0.62, 0.6, 0.55))
    ring3 = [p + d * 1.2 + np.array([math.cos(a), math.sin(a)]) * 0.23 for a in np.linspace(0, math.tau, 13)]
    for a, b in zip(ring3, ring3[1:]):
        pole((*a, z + 3.05), (*b, z + 3.05), 0.02, (0.5, 0.12, 0.03))


STOREY = 2.75
CREAM, FIN = (0.80, 0.77, 0.66), (0.90, 0.87, 0.76)
WASH = [(0.62, 0.62, 0.6), (0.2, 0.3, 0.45), (0.5, 0.16, 0.14), (0.55, 0.5, 0.36), (0.16, 0.32, 0.26), (0.7, 0.68, 0.62)]


def upright(kind, a, c, z0, z1, n, color, top=None):
    """a에서 c까지의 벽 한 장. top을 주면 그림의 세로를 옥상에서 재어 층이 맞는다."""
    w, top = math.dist(a, c), z1 if top is None else top
    quad(kind, [(*a, z0), (*c, z0), (*c, z1), (*a, z1)], [(0, z0 - top), (w, z0 - top), (w, z1 - top), (0, z1 - top)], color, normal=(*n, 0))


def gallery_bays(long):
    """난간 복도를 나누는 세로 벽의 칸 수. 벽 두께는 0.7m"""
    return max(1, round(long / 6.4))


def gallery(a, c, base, top, floors, shops=False):
    """긴 난간 복도가 층마다 이어지고 창 없는 세로 벽이 나누는 앞면(GW17591, 1989년 항공사진). a, c는 바깥에서 보아 왼쪽과 오른쪽

    shops면 1층의 바닥판과 난간을 비워 땅에서 바로 가게로 들어가게 한다."""
    a, c = np.array(a, float), np.array(c, float)
    long = np.linalg.norm(c - a)
    d = (c - a) / long
    n = np.array([d[1], -d[0]])
    deep = 1.45
    upright("estate", a - n * deep, c - n * deep, base, top, n, CREAM)
    low = floors - 1 if shops else floors  # 난간이 있는 가장 낮은 층
    for i in range(low + 1):
        z = top - i * STOREY
        slab("render", (*(a - n * deep), z - 0.16), (*(d * long), 0), (*(n * deep), 0), UP * 0.16, FIN)
        if i:  # 난간벽과 그 위의 쇠막대
            slab("render", (*(a - n * 0.1), z), (*(d * long), 0), (*(n * 0.1), 0), UP * 0.86, FIN)
            pole((*(a - n * 0.05), z + 1.02), (*(c - n * 0.05), z + 1.02), 0.04, (0.2, 0.2, 0.2))
    bays = gallery_bays(long)
    for k in range(bays + 1):
        p = a + d * min(max(long * k / bays - 0.35, 0), long - 0.7)
        slab("render", (*(p - n * deep), base), (*(d * 0.7), 0), (*(n * (deep + 0.12)), 0), UP * (top + 0.9 - base), FIN)
    for i in range(1, low + 1):  # 난간에 걸친 빨래
        for k in range(int(long / 1.1)):
            if rng.random() < 0.16:
                p, w, h = a + d * (0.8 + k * 1.1) + n * 0.04, rng.uniform(0.45, 0.85), rng.uniform(0.5, 0.95)
                z = top - i * STOREY + 1.05
                quad("canvas", [(*p, z - h), (*(p + d * w), z - h), (*(p + d * w), z), (*p, z)], [(0, 0), (w, 0), (w, h), (0, h)], WASH[int(rng.integers(6))], normal=(*n, 0))


def lid(shape, z, kind="footway", color=WHITE):
    for t in shapely.constrained_delaunay_triangles(shape).geoms:
        c3 = [v[:2] for v in t.exterior.coords[:3]]
        shapes.tri(kind, [(*v, z) for v in c3], c3, color, normal=(0, 0, 1))


def sides(shape):
    q = list(shapely.geometry.polygon.orient(shape, 1).exterior.coords)
    return [(a, c, ((c[1] - a[1]) / math.dist(a, c), -(c[0] - a[0]) / math.dist(a, c))) for a, c in zip(q, q[1:])]


def tower(shape, base, top, kind="render", color=FIN):
    """계단탑: 창 없는 벽에 층마다 가로로 뚫린 틈"""
    for a, c, n in sides(shape):
        upright(kind, a, c, base, top, n, color)
        w, v = math.dist(a, c), (np.array(c) - a) / math.dist(a, c)
        z = base + 1.6
        while w > 3 and z < top - 1.5:
            for h in (0, 0.22, 0.44):
                p, q = np.array(a) + v * (w / 2 - 1.1) + np.array(n) * 0.02, np.array(a) + v * (w / 2 + 1.1) + np.array(n) * 0.02
                upright("iron", p, q, z + h, z + h + 0.13, n, (0.05, 0.05, 0.05))
            z += STOREY
    lid(shape, top)
