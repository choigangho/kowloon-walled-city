"""옛 관아와 옆 학교를 만든다. plan.py 다음에 실행한다.

입력: data/yamen.json(건물 자리와 높이), 땅 높이는 tools/graybox/ground.py
결과: game/data/yamen.bin, yamen.json, yamen_collide.bin, route.json의 Y01부터
좌표는 (u, v, z). u는 관아 앞면을 따라 동쪽, v는 안쪽(북쪽), z는 해발이다.
"""
import csv
import json
import math
import sys

import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import unary_union

sys.path.insert(0, "tools/graybox")
from ground import g1  # noqa: E402
from zone import city, promoted  # noqa: E402

conf = json.load(open("data/yamen.json"))
OX, OY = conf["원점"]
EX, EY = conf["동쪽_방향"]
FLOOR, HOUSE = conf["바닥"], conf["건물"]
rng = np.random.default_rng(1847)
parts, solid, props = {}, [], []
WHITE = (1, 1, 1)
WOOD, IRON, GREEN = (0.085, 0.040, 0.026), (0.055, 0.045, 0.04), (0.045, 0.095, 0.07)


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


def lawn(shape, height, kind, step=1.0, color=WHITE):
    """평면 shape를 높이 함수로 덮는다."""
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


rect = lambda h: (*HOUSE[h]["u"], *HOUSE[h]["v"])
area = {k: box(h["u"][0], h["v"][0], h["u"][1], h["v"][1]) for k, h in HOUSE.items()}
back = lambda x, y: ((x - OX) * EX + (y - OY) * EY, -(x - OX) * EY + (y - OY) * EX)
cells = {b["id"]: Polygon([back(*p) for p in b["poly"]], [[back(*p) for p in r] for r in b["holes"]]).buffer(0) for b in city()}
site = unary_union([Polygon(cells[k].exterior).buffer(0.3, join_style="mitre") for k in conf["대신하는_칸"]] + [area[k] for k in area] + [Polygon(conf["터"])]).buffer(-0.12, join_style="mitre")
others = unary_union([c for k, c in cells.items() if k not in conf["대신하는_칸"] and c.distance(site) < 5]).difference(unary_union(list(area.values())))
site = Polygon(site.exterior).difference(others.buffer(-0.05)) if site.geom_type == "Polygon" else site
site = max(getattr(site, "geoms", [site]), key=lambda g: g.area)
earth = lambda u, v: g1((OX + EX * u - EY * v, OY + EY * u + EX * v))
lane = lambda v: float(np.interp(v, [0, 43.8], [9.62, 12.75]))  # 학교와 관아 사이 길의 높이


def land(u, v):
    k = min(1, max(0, (v + 7) / 6))
    return earth(u, v) * (1 - k) + lane(max(0, v)) * k


# --- 땅과 마당 ----------------------------------------------------------------
YARD = {"앞마당": box(0.4, 7.4, 13.9, 20.7), "뒷마당": box(0.2, 28.1, 13.4, 43.8)}
built = unary_union([*area.values(), *YARD.values()])
garden = site.difference(built)
beds = unary_union([box(-1.0, -8.6, 4.9, -2.6), box(9.2, -8.8, 15.6, -1.6), box(-15.4, 6, -13.2, 41)]).intersection(garden)
lawn(garden.difference(beds), land, "paving")
lawn(beds, lambda u, v: land(u, v) + 0.05, "soil")
for k, y in YARD.items():
    if k == "뒷마당":
        y = y.difference(box(5.3, 28.0, 8.7, 29.02))  # 가운데채 뒷문의 계단 자리
    lawn(y, lambda u, v, z=FLOOR[k]: z, "paving", 2.0)
for u in (4.9, 8.7):  # 마당에 박힌 화강석 줄(WM078)
    for k, (v0, v1) in (("앞마당", (7.9, 19.6)), ("뒷마당", (29.4, 42.0))):
        block("granite", u, u + 0.32, v0, v1, FLOOR[k] - 0.1, FLOOR[k] + 0.012, hard=False)
for (u0, u1, v0, v1), z in ((rect("앞채"), FLOOR["앞채"]), (rect("가운데채"), FLOOR["가운데채"]), ((0.0, 13.4, 43.8, 48.8), FLOOR["뒤채"])):
    block("floor_brick", u0, u1, v0, v1, z - 1.6, z, (0.5,) * 3)

# --- 앞채 ----------------------------------------------------------------------
u0, u1, v0, v1 = rect("앞채")
f, e, r = FLOOR["앞채"], HOUSE["앞채"]["처마"], HOUSE["앞채"]["용마루"]
DARK = 0.42
for u, side in ((u0 + 0.16, "E"), (u1 - 0.16, "W")):
    wall("brick", "v", u, v0, v1, f - 1.2, f + e, inner={side: 0.6})
    gable("brick", "v", u, v0, v1, f + e, f + r)
wall("brick", "u", v0 + 1.9, u0, u1, f, f + e + 0.9, [(6.2, 7.7, f, f + 2.7)], inner={"N": DARK})  # 정문이 난 앞벽(WM073)
for x in (6.09, 7.81):
    block("granite", x - 0.13, x + 0.13, v0 + 1.68, v0 + 2.12, f, f + 2.7)
block("granite", 5.85, 8.05, v0 + 1.66, v0 + 2.14, f + 2.7, f + 3.12)
for x in (4.5, 9.4):
    column(x, v0 + 0.35, f, e - 0.1)
    column(x, v1 - 0.35, f, e - 0.1, 0.30, "render", (0.95, 0.95, 0.9))
for v in (v0 + 0.35, v1 - 0.35):
    block("wood", u0 + 0.3, u1 - 0.3, v - 0.09, v + 0.09, f + e - 0.32, f + e - 0.06, [c * 0.8 for c in WOOD], False)
wall("render", "u", v1 - 0.3, 9.55, u1 - 0.3, f, f + e, [(11.0, 11.9, f + 0.9, f + 2.1)], 0.25, (0.9, 0.9, 0.84), {"S": DARK})
window("u", v1 - 0.175, 1, 11.45, f + 0.9, 0.9, 1.2)
roof("cement_sheet", "u", u0 - 0.15, 9.9, v0, v1, f + e, f + r, color=(1.7, 1.75, 1.6))  # 사진에서 서쪽 세 칸만 새 골판으로 밝다
roof("cement_sheet", "u", 9.9, u1 + 0.15, v0, v1, f + e - 0.14, f + r - 0.14, color=(0.72, 0.74, 0.74))
steps(4.9, 9.0, v0, land(7, -0.7), f, -1)
for a, b in ((u0, 4.9), (9.0, u1)):
    block("granite", a, b, v0 - 0.12, v0 + 0.25, f - 1.2, f + 0.01)

# --- 가운데채 --------------------------------------------------------------------
u0, u1, v0, v1 = rect("가운데채")
f, e, r = FLOOR["가운데채"], HOUSE["가운데채"]["처마"], HOUSE["가운데채"]["용마루"]
for u, side in ((u0 + 0.16, "E"), (u1 - 0.16, "W")):
    wall("brick", "v", u, v0, v1, f - 1.2, f + e, inner={side: 0.55})
    gable("brick", "v", u, v0, v1, f + e, f + r)
wall("brick", "u", v1 - 0.16, u0, u1, f - 1, f + e, [(5.5, 8.5, f, f + 2.9)], inner={"S": DARK})
wall("render", "u", v0 + 0.16, u0, 4.2, f - 1, f + e, [(1.7, 2.7, f + 1.0, f + 2.3)], color=(0.92, 0.92, 0.86), inner={"N": DARK})
wall("render", "u", v0 + 0.16, 9.8, u1, f - 1, f + e, [(11.3, 12.3, f + 1.0, f + 2.3)], color=(0.92, 0.92, 0.86), inner={"N": DARK})
for s in (2.2, 11.8):
    window("u", v0, -1, s, f + 1.0, 1.0, 1.3)
for x in (4.4, 9.6):
    for v in (v0 + 0.4, v0 + 2.6, v1 - 1.9):
        column(x, v, f, e + (0 if v < v0 + 1 else 1.2), 0.24, "wood", WOOD)
for x in (4.4, 9.6):
    block("wood", x - 0.1, x + 0.1, v0 + 0.3, v1 - 0.3, f + e - 0.2, f + e + 0.04, [c * 0.7 for c in WOOD], False)
for v in np.linspace(v0 + 0.7, v1 - 0.7, 7):  # 도리
    h = e + (r - e) * (1 - abs(v - (v0 + v1) / 2) / ((v1 - v0) / 2))
    block("wood", u0 + 0.3, u1 - 0.3, v - 0.07, v + 0.07, f + h - 0.2, f + h - 0.06, [c * 0.7 for c in WOOD], False)
roof("rust_sheet", "u", u0 - 0.15, u1 + 0.15, v0, v1, f + e, f + r, 0.55, (0.62, 0.64, 0.66))
steps(4.7, 9.3, v0, FLOOR["앞마당"], f, -1)
foot = steps(5.3, 8.7, v1 + 0.92, f, FLOOR["뒷마당"], -1)  # 뒷마당이 더 높다
for a, b in ((5.45, 6.2), (7.8, 8.55)):  # 열어 둔 나무 문짝
    block("wood", a, b, v1 + 0.0, v1 + 0.05, FLOOR["뒷마당"], f + 2.85, (0.13, 0.035, 0.025), False)

# --- 날개채 네 채 ------------------------------------------------------------------
WINGS = [("앞채 서쪽 날개", "앞마당", 1, "tile", "brick", (0.8, 0.86, 0.92)), ("앞채 동쪽 날개", "앞마당", -1, "cement_sheet", "render", (0.86, 0.86, 0.8)), ("뒤채 서쪽 날개", "뒷마당", 1, "tile", "brick", WHITE), ("뒤채 동쪽 날개", "뒷마당", -1, "tile", "brick", WHITE)]
for name, yard, side, top, skin, color in WINGS:
    u0, u1, v0, v1 = rect(name)
    f, e, r = FLOOR[yard], HOUSE[name]["처마"], HOUSE[name]["용마루"]
    face, rear = (u1, u0) if side > 0 else (u0, u1)
    n = 3
    bay = (v1 - v0) / n
    doors = [v0 + bay * (i + 0.30) for i in range(n)]
    panes = [v0 + bay * (i + 0.72) for i in range(n)]
    high = [v0 + bay * (i + 0.5) for i in range(n)]
    if top != "tile":
        doors, panes = doors[:2], panes
    holes = [(s - 0.475, s + 0.475, f, f + 2.15) for s in doors] + [(s - 0.42, s + 0.42, f + 1.05, f + 2.1) for s in panes]
    wall(skin, "v", face - side * 0.16, v0, v1, f - 1.2, f + 2.7, holes, color=color)
    wall(skin, "v", face - side * 0.16, v0, v1, f + 2.7, f + e, [(s - 0.4, s + 0.4, f + 3.1, f + 4.1) for s in high], color=color)
    for s in doors:
        door("v", face, side, s, f, color=WOOD if top == "tile" else GREEN)
    for s in panes:
        window("v", face, side, s, f + 1.05, color=WOOD if top == "tile" else GREEN)
    for s in high:
        window("v", face, side, s, f + 3.1, 0.8, 1.0, WOOD if top == "tile" else GREEN, False)
    wall(skin, "v", rear + side * 0.16, v0, v1, f - 1.2, f + e, color=color)
    for v in (v0 + 0.16, v1 - 0.16):
        white = skin if name != "앞채 서쪽 날개" else "render"  # 사진에서 서쪽 날개의 박공은 흰 회벽이다
        wall(white, "u", v, u0, u1, f - 1.2, f + e, color=WHITE if white == "render" else color)
        gable(white, "u", v, u0, u1, f + e, f + r, color=WHITE if white == "render" else color)
    if top != "tile":
        window("u", v1, 1, (u0 + u1) / 2 + 0.3, f + 3.4, 0.9, 1.1, GREEN)
    if top == "tile":
        for i in range(n + 1):  # 벽기둥(WM080)
            s = min(v1 - 0.17, max(v0 + 0.17, v0 + bay * i))
            block("brick", min(face, face + side * 0.12), max(face, face + side * 0.12), s - 0.17, s + 0.17, f - 0.3, f + e - 0.1)
    roof(top, "v", v0 + 0.1, v1 - 0.1, u0, u1, f + e, f + r, 0.38, WHITE if top == "tile" else (0.62, 0.64, 0.66))
    block("granite", min(face, face + side * 0.22), max(face, face + side * 0.22), v0, v1, f - 0.3, f + 0.05, hard=False)

# --- 북쪽 긴 채: 동쪽 14m가 관아의 뒤채다 --------------------------------------------------
u0, u1, v0, v1 = rect("북쪽 긴 채")
f, e, r = FLOOR["뒤채"], HOUSE["북쪽 긴 채"]["처마"], HOUSE["북쪽 긴 채"]["용마루"]
wall("brick", "u", v0 + 0.16, 0.0, u1, f - 1.2, f + e, [(6.0, 7.6, f, f + 2.6)], inner={"N": DARK})
PALE = (0.8, 0.8, 0.74)
LANE_WINDOWS = [(v0 + 1.6, 1.0, 2.2, 1.4), (v0 + 5.2, 1.0, 2.4, 1.2)]  # 서쪽 골목으로 난 창: 자리, 폭, 바닥에서 높이, 높이
for a, b, lift in ((0.0, u1, 0.0), *HOUSE["북쪽 긴 채"]["서쪽_칸"]):  # 땅이 서쪽으로 높아져 칸마다 지붕이 올라간다
    g = f + lift
    middle = a == 0.0
    if not middle:
        bays = [a + (b - a) * (i + 0.5) / max(1, round((b - a) / 3)) for i in range(max(1, round((b - a) / 3)))]
        wall("render", "u", v0 + 0.16, a, b, f - 1.5, g + e, [(s - 0.5, s + 0.5, g + 1.2, g + 2.4) for s in bays], color=PALE)
        for s in bays:
            window("u", v0, -1, s, g + 1.2, 1.0, 1.2, GREEN)
    wall("render", "u", v1 - 0.16, a, b, f - 1.0, g + e, color=PALE)
    for u in (a + 0.16, b - 0.16):
        wall("brick" if u == 0.16 else "render", "v", u, v0, v1, f - 1.5, g + e, [(s - w / 2, s + w / 2, g + z, g + z + h) for s, w, z, h in LANE_WINDOWS] if a == u0 and u < a + 1 else (), color=PALE, inner={"E": DARK} if u < (a + b) / 2 else {"W": DARK})
        gable("render", "v", u, v0, v1, g + e, g + r, color=PALE)
    roof("cement_sheet", "u", a - 0.1, b + 0.1, v0, v1, g + e, g + r, 0.4, (0.72, 0.74, 0.74))
g = f + HOUSE["북쪽 긴 채"]["서쪽_칸"][-1][2]
for s, w, z, h in LANE_WINDOWS:
    window("v", u0, -1, s, g + z, w, h, GREEN)
wall("brick", "u", 48.6, 0.0, u1, f, f + e + 1.2, inner={"S": DARK})
steps(4.4, 9.2, v0, FLOOR["뒷마당"], f, -1)
for x in (5.92, 7.68):
    block("wood", x - 0.08, x + 0.08, v0 - 0.02, v0 + 0.3, f, f + 2.6, WOOD)
block("wood", 5.6, 8.0, v0 - 0.03, v0 + 0.3, f + 2.6, f + 2.74, WOOD)

# --- 학교 -----------------------------------------------------------------------
u0, u1, v0, v1 = rect("학교")
f, e, r = FLOOR["학교"], HOUSE["학교"]["처마"], HOUSE["학교"]["용마루"]
CREAM = (1.0, 0.94, 0.78)
at = [v0 + 1.9 + 3.05 * i for i in range(13)]
for u, side in ((u0, -1), (u1, 1)):
    for row, (z, h) in enumerate(((f + 1.1, 1.5), (f + 4.0, 1.4))):
        lo, hi = (f - 2.0, f + 3.3) if row == 0 else (f + 3.3, f + e)
        good = [s for s in at if row or land(u, s) < z - 0.2]
        wall("render", "v", u - side * 0.16, v0, v1, lo, hi, [(s - 0.55, s + 0.55, z, z + h) for s in good], color=CREAM)
        for s in good:
            window("v", u, side, s, z, 1.1, h, GREEN, False)
            block("render", min(u, u + side * 0.3), max(u, u + side * 0.3), s - 0.7, s + 0.7, z + h + 0.06, z + h + 0.13, CREAM, False)
    for s in np.arange(v0 + 3.4, v1, 6.1):  # 빗물 홈통
        block("iron", min(u, u + side * 0.1), max(u, u + side * 0.1), s - 0.05, s + 0.05, land(u, s), f + e, (0.16, 0.13, 0.11), False)
mid = (u0 + u1) / 2
wall("render", "u", v0 + 0.16, u0, u1, f - 2, f + e, [(mid - 0.9, mid + 0.9, f, f + 2.5), (mid - 3.6, mid - 2.4, f + 1.1, f + 2.6), (mid + 2.4, mid + 3.6, f + 1.1, f + 2.6), (mid - 0.6, mid + 0.6, f + 4.0, f + 5.4)][:3], color=CREAM)
door("u", v0, -1, mid, f, 1.8, 2.5, GREEN)
for s in (mid - 3, mid + 3):
    window("u", v0, -1, s, f + 1.1, 1.2, 1.5, GREEN, False)
wall("render", "u", v1 - 0.16, u0, u1, f - 1, f + e, color=CREAM)
for v in (v0 + 0.16, v1 - 0.16):
    gable("render", "u", v, u0, u1, f + e, f + r, color=CREAM)
roof("cement_sheet", "v", v0 + 0.1, v1 - 0.1, u0, u1, f + e, f + r, 0.45, (0.66, 0.68, 0.68))
low = land(mid, -2.2)  # 남쪽으로 벌어지는 계단(1974, 1987년 측량도)
n = 9
block("granite", mid - 1.5, mid + 1.5, v0 - 0.9, v0, low - 0.5, f)
for i in range(n):
    w, a = 1.5 + 0.2 * i, v0 - 0.9 - 0.32 * i
    block("granite", mid - w, mid + w, a - 0.32, a, low - 0.4, f - (f - low) / n * (i + 1) + 0.0, WHITE if i % 2 else (0.92,) * 3, False)
end = v0 - 0.9 - 0.32 * n
for t in ([(mid - 1.5, v0 - 0.9, f), (mid + 1.5, v0 - 0.9, f), (mid + 3.2, end, low)], [(mid - 1.5, v0 - 0.9, f), (mid + 3.2, end, low), (mid - 3.2, end, low)]):
    for p in t:
        solid.extend(world(p))

# --- 담, 문, 울타리 -----------------------------------------------------------------
c = FLOOR["앞마당"]
wall("brick", "v", 0.35, 7.4, 9.0, c - 1, c + 2.7, thick=0.3)
wall("brick", "v", 0.35, 19.2, 20.7, c - 1, c + 2.75, [(19.42, 20.5, lane(20) - 0.1, lane(20) + 1.95)], thick=0.3)  # 옆길로 나가는 작은 문(WM080)
for i in range(6):  # 옆문으로 오르는 계단
    z = c + (lane(20) - c) * (6 - i) / 6
    block("granite", 0.5 + 0.28 * i, 0.5 + 0.28 * (i + 1), 19.35, 20.6, c - 0.2, z, WHITE if i % 2 else (0.92,) * 3, False)
for t in ([(0.62, 19.3, lane(20)), (0.62, 20.65, lane(20)), (2.18, 20.65, c)], [(0.62, 19.3, lane(20)), (2.18, 20.65, c), (2.18, 19.3, c)], [(0.0, 19.3, lane(20)), (0.0, 20.65, lane(20)), (0.62, 20.65, lane(20))], [(0.0, 19.3, lane(20)), (0.62, 20.65, lane(20)), (0.62, 19.3, lane(20))]):
    for p in t:
        solid.extend(world(p))
wall("render", "v", 13.7, 18.9, 20.7, c - 1, c + 2.7, thick=0.3)
b = FLOOR["뒷마당"]
for u in (0.35, 13.1):
    for a0, a1 in ((28.1, 29.0), (39.6, 43.8)):
        wall("brick", "v", u, a0, a1, b - 1, b + 2.8, thick=0.3)


def rod(a, b, s, color=IRON):
    lo, hi = np.minimum(a, b) - s / 2, np.maximum(a, b) + s / 2
    block("iron", lo[0], hi[0], lo[1], hi[1], lo[2], hi[2], color, False)


def grille(u0, u1, v, z, h, color=IRON):
    """세로 창살 울타리. 가까이서 보아 창살 하나하나를 만든다."""
    for u in np.arange(u0, u1 + 0.01, 0.13):
        rod((u, v, z), (u, v, z + h), 0.016, color)
    for q in (0.12, h - 0.15):
        rod((u0, v, z + q), (u1, v, z + q), 0.03, color)
    for p in ((u0, v, z), (u1, v, z), (u1, v, z + h)), ((u0, v, z), (u1, v, z + h), (u0, v, z + h)):
        for q in p:
            solid.extend(world(q))


# 앞마당을 가로지르는 울타리와 붉은 아치 문(사진 fl_2575b13f)
line = 11.2
grille(4.35, 5.9, line, c, 1.35)
grille(8.0, 9.95, line, c, 1.35)
for u in (5.95, 7.95):
    rod((u, line, c), (u, line, c + 2.3), 0.07, (0.12, 0.1, 0.09))
arc = [(5.95 + 2.0 * t, line, c + 2.3 + 0.45 * math.sin(math.pi * t)) for t in np.linspace(0, 1, 13)]
for a, b2 in zip(arc, arc[1:]):
    for dz in (0, 0.26):
        p, q = (a[0], line, a[2] + dz), (b2[0], line, b2[2] + dz)
        quad("iron", [(p[0], line - 0.02, p[2]), (q[0], line - 0.02, q[2]), (q[0], line - 0.02, q[2] + 0.05), (p[0], line - 0.02, p[2] + 0.05)], [(0, 0)] * 4, (0.24, 0.025, 0.02), normal=(0, -1, 0))
        quad("iron", [(p[0], line + 0.02, p[2]), (q[0], line + 0.02, q[2]), (q[0], line + 0.02, q[2] + 0.05), (p[0], line + 0.02, p[2] + 0.05)], [(0, 0)] * 4, (0.24, 0.025, 0.02), normal=(0, 1, 0))
    disc = (np.array(a) + b2) / 2  # 둥근 판
    block("iron", disc[0] - 0.07, disc[0] + 0.07, line - 0.012, line + 0.012, disc[2] + 0.07, disc[2] + 0.23, (0.28, 0.035, 0.025), False)
for u, s in ((5.98, -1), (7.92, 1)):  # 북쪽으로 열린 문짝
    for k in np.linspace(0, 0.95, 8):
        rod((u + s * 0.12 * k, line + k, c + 0.08), (u + s * 0.12 * k, line + k, c + 2.1), 0.018)
    for q in (0.12, 1.0, 2.05):
        rod((u, line, c + q), (u + s * 0.12, line + 0.95, c + q), 0.03)

# 남쪽 담과 문(1987년 측량도의 울타리선, 28번 옆 문 표시)
edge = -9.55
for a, b2 in ((-15.6, 2.5), (8.3, 16.4)):
    for s in np.arange(a, b2, 3.0):
        t = min(b2, s + 3.0)
        z = min(earth(s, edge), earth(t, edge))
        block("render", s, t, edge - 0.12, edge + 0.12, z - 0.5, z + 1.0, (0.8, 0.8, 0.74))
        grille(s + 0.05, t, edge, z + 1.0, 0.95, (0.10, 0.16, 0.13))
for u in (5.45, 8.2):
    z = earth(u, edge)
    block("render", u - 0.22, u + 0.22, edge - 0.22, edge + 0.22, z - 0.5, z + 2.5, (0.9, 0.9, 0.84))
z = earth(4, -8.4)  # 문간채(28번)
wall("render", "u", -9.5, 2.6, 5.2, z - 0.5, z + 2.5, [(3.4, 4.2, z + 1.0, z + 1.9)], 0.2)
window("u", -9.6, -1, 3.8, z + 1.0, 0.8, 0.9, GREEN)
wall("render", "u", -7.1, 2.6, 5.2, z - 0.5, z + 2.5, thick=0.2)
wall("render", "v", 2.7, -9.6, -7.0, z - 0.5, z + 2.5, thick=0.2)
wall("render", "v", 5.1, -9.6, -7.0, z - 0.5, z + 2.5, [(-8.7, -7.9, z, z + 2.0)], 0.2)
door("v", 5.2, 1, -8.3, z, 0.8, 2.0, GREEN)
block("cement_sheet", 2.3, 5.5, -9.9, -6.7, z + 2.5, z + 2.62, (0.7,) * 3)


# --- 풀과 나무 --------------------------------------------------------------------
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


def tree(u, v, height, spread, count):
    z = land(u, v)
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
            leaf(tip + o, d, (0, 0, 1), rng.uniform(0.08, 0.15), rng.uniform(0.04, 0.07), (0.065 * shade, 0.105 * shade, 0.032 * shade))


def banana(u, v, height):
    z = land(u, v)
    tube((u, v, z - 0.1), (u + 0.1, v, z + height * 0.5), 0.10, 0.06, (0.24, 0.27, 0.12))
    for i in range(8):
        a = math.tau * i / 8 + rng.uniform(-0.3, 0.3)
        lean = rng.uniform(0.5, 1.2)
        base, long = np.array([u + 0.1, v, z + height * 0.5]), height * rng.uniform(0.55, 0.75)
        shade = float(rng.uniform(0.7, 1.15))
        prev = None
        for k in range(8):
            t = k / 7
            c0 = base + np.array([math.cos(a) * long * t * lean * 0.8, math.sin(a) * long * t * lean * 0.8, long * (1.1 * t - 1.0 * lean * t * t)])
            w = 0.27 * math.sin(math.pi * min(1, 0.12 + t * 0.95)) ** 0.6
            s = np.array([-math.sin(a), math.cos(a), 0]) * w
            row = (c0 - s + (0, 0, 0.05), c0, c0 + s + (0, 0, 0.05))
            if prev:
                for j in (0, 1):
                    quad("leaf", [tuple(prev[j]), tuple(prev[j + 1]), tuple(row[j + 1]), tuple(row[j])], [(0.5, 0.5)] * 4, (0.085 * shade, 0.145 * shade, 0.04 * shade), normal=(0, 0, 1))
            prev = row


for u, v, h, s in ((-0.4, -4.6, 6.5, 2.0), (2.2, -4.0, 4.0, 1.5), (12.0, -5.2, 6.0, 1.9), (14.7, -7.4, 4.8, 1.5), (-14.4, 12, 4.0, 1.0), (-14.4, 25, 5.0, 1.1), (-11.5, -6.6, 5.5, 1.8)):
    tree(u, v, h, s, 1900)
for u, v, h in ((3.6, -3.3, 3.2), (4.4, -4.4, 2.6), (10.3, -3.0, 3.0), (9.9, -6.8, 2.8), (13.2, -3.2, 3.3), (0.9, -6.4, 2.6), (-14.2, 18, 2.6)):
    banana(u, v, h)
for g in getattr(beds, "geoms", [beds]):  # 화단의 낮은 풀
    x0, y0, x1, y1 = g.bounds
    for _ in range(int(g.area * 42)):
        p = (rng.uniform(x0, x1), rng.uniform(y0, y1))
        if g.contains(Point(p)):
            d = rng.normal(size=3)
            d[2] = abs(d[2]) + 0.6
            d /= np.linalg.norm(d)
            k = float(rng.uniform(0.6, 1.2))
            leaf((*p, land(*p) + 0.03), d, (0.2, 1, 0.1), rng.uniform(0.12, 0.38), rng.uniform(0.03, 0.08), (0.075 * k, 0.105 * k, 0.04 * k))

# --- 위에서 떨어진 쓰레기(사진: 동쪽 날개 지붕의 서쪽 비탈, 담 밑) ---------------------------------------
TRASH = [(0.50, 0.48, 0.43), (0.34, 0.27, 0.20), (0.24, 0.07, 0.05), (0.28, 0.31, 0.34), (0.14, 0.12, 0.10), (0.42, 0.34, 0.23)]


def litter(at, count, tilt=0.35):
    for _ in range(count):
        p = np.array(at())
        n = np.array([rng.normal() * tilt, rng.normal() * tilt, 1.0])
        a = rng.uniform(0, math.tau)
        d = np.array([math.cos(a), math.sin(a), 0]) * rng.uniform(0.03, 0.10)
        e2 = np.cross(n, d) * rng.uniform(0.5, 1.0)
        d[2] = -(n[0] * d[0] + n[1] * d[1])
        c0 = np.array(TRASH[int(rng.integers(len(TRASH)))]) * rng.uniform(0.5, 1.0)
        quad("litter", [tuple(p - d - e2), tuple(p + d - e2), tuple(p + d + e2), tuple(p - d + e2)], [(0, 0), (1, 0), (1, 1), (0, 1)], c0, normal=n)


def on_roof(name, yard, west, bias):
    u0, u1, v0, v1 = rect(name)
    f, e, r = FLOOR[yard], HOUSE[name]["처마"], HOUSE[name]["용마루"]

    def at():
        t = rng.beta(1.2, bias)
        half = (u1 - u0) / 2
        u = u0 - 0.2 + t * half if west else u1 + 0.2 - t * half
        return u, rng.beta(2, 1.6) * (v1 - v0) + v0, f + e + (r - e) * (t * half - 0.2) / half + 0.16
    return at


litter(on_roof("앞채 동쪽 날개", "앞마당", True, 1.6), 900)
litter(on_roof("앞채 동쪽 날개", "앞마당", False, 1.6), 200)
litter(on_roof("뒤채 동쪽 날개", "뒷마당", True, 1.6), 260)
litter(on_roof("학교", "학교", False, 1.0), 160)
litter(on_roof("학교", "학교", True, 1.0), 260)
spots = [p for p in (rng.uniform((-16, -9.3), (16, 42), (60000, 2)))]
edges = garden.buffer(-0.1)
near = [p for p in spots if edges.contains(Point(p)) and edges.exterior.distance(Point(p)) < rng.exponential(0.5)]
index = iter(near[:1500])
litter(lambda: (lambda p: (*p, land(*p) + 0.05))(next(index)), min(1500, len(near)), 0.2)

# --- 물건 ----------------------------------------------------------------------
def place(prop, u, v, z, face):
    """face는 소품의 앞(+Z)이 향하는 방향(u, v)"""
    n = turn((*face, 0))
    props.append({"prop": prop, "at": [round(q, 3) for q in world((u, v, z))], "yaw": round(math.degrees(math.atan2(n[0], n[2])), 2)})


def bench(u, v, z, along):
    """긴 나무 의자(사진의 앞채 처마 밑)"""
    a, b2 = (0.7, 0.14) if along == "u" else (0.14, 0.7)
    block("wood", u - a, u + a, v - b2, v + b2, z + 0.42, z + 0.46, (0.28, 0.16, 0.09))
    for s in (-0.8, 0.8):
        x, y = (u + a * s, v) if along == "u" else (u, v + b2 * s)
        w, d = (0.03, b2 * 0.9) if along == "u" else (a * 0.9, 0.03)
        block("wood", x - w, x + w, y - d, y + d, z, z + 0.42, (0.22, 0.12, 0.07), False)


f = FLOOR["앞채"]
for u, v in ((2.6, 6.3), (10.9, 6.3), (2.6, 3.1), (11.2, 3.0)):
    bench(u, v, f, "u")
f = FLOOR["가운데채"]
for u in (2.0, 3.1, 10.9, 12.0):
    for v in (22.6, 24.2, 25.8):
        bench(u, v, f, "v")
place("table_meal", 2.4, 27.0, f, (0, -1))
place("altar_home", 11.7, 27.77, f + 1.4, (0, -1))
place("clock_calendar", 3.4, 27.77, f + 1.7, (0, -1))
place("lamp_tube", 0.45, 24.4, f + 3.1, (1, 0))
place("lamp_tube", 13.55, 24.4, f + 3.1, (-1, 0))
place("lamp_tube", 3.0, 2.08, FLOOR["앞채"] + 3.2, (0, 1))
place("shoe_rack", 0.45, 5.0, FLOOR["앞채"], (1, 0))
place("tub_blue", 9.6, 17.9, FLOOR["앞마당"], (-1, 0))  # 사진: 동쪽 날개 벽 앞의 푸른 통
place("tub_blue", 4.9, 30.6, FLOOR["뒷마당"], (1, 0))
place("barrel_red", 8.7, 39.0, FLOOR["뒷마당"], (-1, 0))
for u, v in ((4.7, 9.6), (4.7, 13.7), (9.6, 13.0), (4.9, 33.0), (8.6, 35.0), (8.6, 31.0)):
    place("plant_pot", u, v, FLOOR["앞마당" if v < 20 else "뒷마당"], (1 if u < 7 else -1, 0))
place("laundry_across", 6.8, 36.0, FLOOR["뒷마당"] + 2.35, (0, 1))
place("basket_pile", 1.4, 46.8, FLOOR["뒤채"], (1, 0))

# --- 마당을 둘러싼 높은 건물의 창살, 빨래, 차양(사진). 자리는 지어낸 것이고 외벽 그림(facade.gdshader)의 칸에 맞춘다 ----
many = {}
tops = {r["id"]: float(r["옥상_해발"]) for path in ("data/city_heights.csv", "data/graybox_floors.csv") for r in csv.DictReader(open(path, encoding="utf-8-sig"))}
cells |= {b["id"]: Polygon([back(*p) for p in b["poly"]]).buffer(0) for b in promoted()}  # 계단실까지 만드는 건물
reach = site.buffer(1.2)
for k, cell in cells.items():
    if k in conf["대신하는_칸"] or k not in tops or cell.distance(site) > 1.0:
        continue
    ring = list(shapely.geometry.polygon.orient(cell, 1).exterior.coords)
    for a, b2 in zip(ring, ring[1:]):
        long = math.dist(a, b2)
        if long < 1.5:
            continue
        d = ((b2[0] - a[0]) / long, (b2[1] - a[1]) / long)
        n = (d[1], -d[0])
        p, q, m = world((*a, 0)), world((*b2, 0)), turn((*n, 0))
        along = (m[2], -m[0])
        coord = lambda w: w[0] * along[0] + w[2] * along[1] + m[0] * 3.7 + m[2] * 1.9
        lo, hi = coord(p), coord(q)
        for i in range(math.floor(min(lo, hi) / 2.3), math.ceil(max(lo, hi) / 2.3)):
            t = ((i + 0.5) * 2.3 - lo) / (hi - lo) * long
            if not 0.85 < t < long - 0.85:
                continue
            spot = (a[0] + d[0] * t, a[1] + d[1] * t)
            front = (spot[0] + n[0] * 0.8, spot[1] + n[1] * 0.8)
            if not reach.contains(Point(front)) or others.contains(Point(front)):
                continue
            tall = unary_union([area[h] for h in area]).distance(Point(front)) < 0.6
            for s in range(40):
                z = tops[k] - (s + 1) * 2.7
                if z < earth(*spot) + (8.5 if tall else 2.6):
                    break
                pick = rng.random()
                yaw = round(math.degrees(math.atan2(m[0], m[2])), 2)
                put = lambda prop, h, side=0.0: many.setdefault(prop, []).append([round(c, 3) for c in world((spot[0] + d[0] * side + n[0] * 0.02, spot[1] + d[1] * side + n[1] * 0.02, z + h))] + [yaw])
                if pick < 0.5:
                    put("cage_window", 0.9)
                elif pick < 0.68:
                    put("window_steel", 0.95)
                    put("awning_zinc", 2.15)
                elif pick < 0.76:
                    put("ac_window", 1.35, 0.3)
                if rng.random() < 0.22:
                    put("laundry_line", 1.75 if pick >= 0.5 else 2.35)

# --- 걷는 길 --------------------------------------------------------------------
def way(points):
    out = []
    for (u, v, z) in points:
        x, y = OX + EX * u - EY * v, OY + EY * u + EX * v
        out.append([round(x, 3), round(y, 3), round(z, 3)])
    return out


A, M, Y1, Y2, B = FLOOR["앞채"], FLOOR["가운데채"], FLOOR["앞마당"], FLOOR["뒷마당"], FLOOR["뒤채"]
main = way([(6.8, -9.2, land(6.8, -9.2)), (6.95, -5, land(6.95, -5)), (6.95, -1.6, land(6.95, -1.6)), (6.95, 0.6, A), (6.95, 4.5, A), (6.95, 9.0, Y1), (6.95, 13, Y1), (7.0, 18.9, Y1), (7.0, 21.6, M), (7.0, 26.8, M), (7.0, 29.6, Y2), (6.8, 35, Y2), (6.8, 41.8, Y2), (6.8, 45.0, B), (6.8, 47.6, B)])
side = way([(7.0, 18.2, Y1), (3.0, 19.97, Y1), (-0.8, 19.97, lane(20)), (-0.85, 10, lane(10)), (-0.85, 1.0, lane(1)), (-1.2, -1.2, land(-1.2, -1.2)), (4.4, -1.7, land(4.4, -1.7)), (6.9, -2.2, land(6.9, -2.2))])
north = way([(-0.85, 19.97, lane(20)), (-0.85, 30, lane(30)), (-0.85, 42.6, lane(42.6))])
hall = way([(5.3, -1.9, land(5.3, -1.9)), (0, -1.6, land(0, -1.6)), (-4.0, -4.0, land(-4, -4)), (mid, -4.6, land(mid, -4.6)), (mid, 0.35, FLOOR["학교"])])
route = json.load(open("game/data/route.json"))
route["routes"] = [r for r in route["routes"] if r["kind"] != "yamen"] + [{"id": f"Y{i + 1:02d}", "kind": "yamen", "pts": p} for i, p in enumerate((main, side, north, hall))]
json.dump(route, open("game/data/route.json", "w"), ensure_ascii=False)

index, flat = [], []
for kind, v in parts.items():
    index.append({"material": kind, "start": sum(len(q) for q in flat), "count": len(v)})
    flat.append(np.array(v, "<f4"))
np.concatenate(flat).tofile("game/data/yamen.bin")
np.array(solid, "<f4").tofile("game/data/yamen_collide.bin")
json.dump({"parts": index, "props": props, "many": many, "label": {"at": world((6.95, 1.655, FLOOR["앞채"] + 2.91)), "yaw": round(math.degrees(math.atan2(*[turn((0, -1, 0))[i] for i in (0, 2)])), 2)}}, open("game/data/yamen.json", "w"))
print("관아", {p["material"]: p["count"] // 3 for p in index}, "충돌", len(solid) // 9, "소품", len(props), "둘레 외벽", {k: len(v) for k, v in many.items()}, "쓰레기 자리", len(near))
