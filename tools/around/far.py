"""옥상에서 보이는 먼 배경: 산, 바다, 공항, 고층 아파트 단지, 낮은 동네. 걸어갈 수 없는 곳이라
건물에는 충돌이 없고, 동네와 맞붙은 땅에만 발밑이 꺼지지 않게 바닥 충돌을 둔다.

자리는 data/around/far.json과 far_blocks.csv, 지형은 far_dem.npz(tools/far/dem.py)에서 읽는다.
주변 동네가 땅까지 만든 곳(각 json의 "땅")과 성채 둘레는 비운다. 동네를 넓히면 배경은 저절로 물러난다.
결과: game/data/far.json, far.bin(gzip), far_collide.bin, far_land.png. game/around/backdrop.gd가 읽고 재질은 game/around/far.gdshader.
"""
import csv
import gzip
import json
import math
import sys

import numpy as np
import shapely
from PIL import Image, ImageDraw, ImageFilter
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import unary_union

sys.path[:0] = ["tools/around", "tools/yamen"]
import shapes  # noqa: E402
from land import given  # noqa: E402
from land import g as near_ground  # noqa: E402

rng = np.random.default_rng(1987)
conf = json.load(open("data/around/far.json"))
dem = dict(np.load("data/around/far_dem.npz"))
SEA, FLOOR, HALF = 1.3, 2.75, 10000  # 바다 높이, 한 층, 바닥 그림이 덮는 반지름
HOLE = (-360, -330, 660, 570)  # 이 안은 동네와 맞붙으므로 land.g에 맞춰 따로 만든다
gone = unary_union([given(), box(-60, -20, 340, 345)]).buffer(0)  # 네모는 street/build.py가 만드는 성채 둘레(area)
shapely.prepare(gone)
rough_gone = gone.simplify(3)  # 거리만 잴 때


def grid(name, x, y):
    x0, y0, x1, y1, step = (int(v) for v in dem[name + "_box"])
    z = dem[name]
    u = np.clip((np.asarray(x, float) - x0) / step, 0, z.shape[0] - 1.001)
    v = np.clip((np.asarray(y, float) - y0) / step, 0, z.shape[1] - 1.001)
    i, j = u.astype(int), v.astype(int)
    u, v = u - i, v - j
    return (z[i, j] * (1 - u) * (1 - v) + z[i + 1, j] * u * (1 - v) + z[i, j + 1] * (1 - u) * v + z[i + 1, j + 1] * u * v) / 10


def dem_height(x, y):
    x0, y0, x1, y1, _ = dem["near_box"]
    inside = (np.asarray(x) >= x0) & (np.asarray(x) <= x1) & (np.asarray(y) >= y0) & (np.asarray(y) <= y1)
    return np.maximum(np.where(inside, grid("near", x, y), grid("wide", x, y)), 3.6)


def height(x, y):
    """해발. 동네 가까이에서는 표고점으로 이은 높이, 150m 밖에서는 지형 자료"""
    z = float(dem_height(x, y))
    if HOLE[0] - 160 < x < HOLE[2] + 160 and HOLE[1] - 160 < y < HOLE[3] + 160:
        s = min(rough_gone.distance(Point(x, y)) / 150, 1)
        s = s * s * (3 - 2 * s)
        z = z * s + near_ground(x, y) * (1 - s)
    return z


# ---- 바닥 그림: 색과 바다(투명도). 1칸에 약 9.8m
coast = Polygon([*conf["해안_九龍"], (6800, -4300), (6800, HALF), (-HALF, HALF), (-HALF, 900)]).buffer(0)
island = Polygon([*conf["해안_香港島"], (6800, -6600), (6800, -HALF), (-6200, -HALF), (-6200, -5600)]).buffer(0)
SIZE = 2048
cell = 2 * HALF / SIZE
axis = -HALF + (np.arange(SIZE) + 0.5) * cell
gx, gy = np.meshgrid(axis, -axis)
rough = np.maximum(grid("wide", gx, gy), 0)
mask = Image.new("L", (SIZE, SIZE), 0)
pen = ImageDraw.Draw(mask)


def px(pts):
    return [((x + HALF) / cell, (HALF - y) / cell) for x, y in pts]


for shape in (coast, island):
    pen.polygon(px(shape.exterior.coords), fill=255)
land = np.array(mask) > 0
outer = (gx > 5450) | (gx < -5200) | (gy < -5800) | (gy > 5000)  # 해안을 따로 읽지 않은 먼 곳은 지형 자료로 가른다
land = np.where(outer, rough > 2.5, land)
ink = Image.new("RGB", (SIZE, SIZE), (66, 72, 40))
pen = ImageDraw.Draw(ink)
FILL = {"tenement": (104, 100, 93), "flat": (98, 97, 86), "villa": (74, 82, 56), "factory": (112, 109, 103), "hut": (112, 104, 88), "shanty": (92, 84, 66), "estate": (104, 104, 92), "office": (110, 108, 104), "tower": (84, 88, 70)}
# 산기슭의 도시 바닥: 낮고 평평한 곳은 회색
sx, sy = np.gradient(rough, cell)
flat = np.clip((38 - rough) / 25, 0, 1) * np.clip((0.12 - np.hypot(sx, sy)) / 0.08, 0, 1)
base = np.array(ink, float) * (1 - flat[..., None]) + np.array([98, 97, 86.0]) * flat[..., None]
ink = Image.fromarray(base.astype("uint8"))
pen = ImageDraw.Draw(ink)
for p in conf["숲"]:
    pen.polygon(px(p), fill=(48, 60, 34))
for area in conf["구역"]:
    if area["모양"] != "shanty":
        pen.polygon(px(area["둘레"]), fill=FILL[area["모양"]])
for key, color in (("풀밭", (92, 104, 58)), ("맨땅", (176, 146, 106)), ("포장", (150, 147, 139))):
    for p in conf[key]:
        pen.polygon(px(p), fill=color)
for width, line in conf["큰길"]:
    pen.line(px(line), fill=(122, 120, 116), width=max(1, round(width / cell)), joint="curve")
pen.line(px(conf["활주로"]["가운데"]), fill=(84, 84, 84), width=round(conf["활주로"]["폭"] / cell))
for line in conf["물길"]:
    pen.line(px(line), fill=(48, 58, 56), width=5)
ink = ink.filter(ImageFilter.GaussianBlur(0.6))
soft = Image.fromarray((land * 255).astype("uint8")).filter(ImageFilter.GaussianBlur(0.8))
ink.putalpha(soft)
ink.save("game/data/far_land.png")


def at_sea(x, y):
    i, j = np.clip(((HALF - np.asarray(y)) / cell).astype(int), 0, SIZE - 1), np.clip(((np.asarray(x) + HALF) / cell).astype(int), 0, SIZE - 1)
    return ~land[i, j]


# ---- 삼각형 모으기. 한 줄 = 자리 3, 법선 3, uv 2, 색 3
bag = {}


def world(p):
    return np.stack([p[..., 0] - 90, p[..., 2], -(p[..., 1] - 150)], -1)


def add(kind, tris, uv, color, normal=None):
    """tris (n, 3, 3) 측량 좌표. 바깥에서 볼 때 반시계 방향으로 준다."""
    tris = np.asarray(tris, float)
    if normal is None:
        n = np.cross(tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0])
        n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)
        normal = np.repeat(n[:, None], 3, 1)
    out = np.concatenate([world(tris), np.stack([normal[..., 0], normal[..., 2], -normal[..., 1]], -1), np.asarray(uv, float).reshape(-1, 3, 2), np.broadcast_to(np.asarray(color, float).reshape(-1, 1, 3), (len(tris), 3, 3))], -1)
    bag.setdefault(kind, []).append(out[:, [0, 2, 1]].reshape(-1, 11))


def prism(kind, ring, z0, z1, color, roof=(0.40, 0.39, 0.37), top=True, foot=None):
    """ring: 반시계 방향 평면 꼭짓점. 벽의 uv는 (둘레를 따라 잰 m, 바닥에서 잰 m)"""
    ring = np.asarray(ring, float)
    nxt = np.roll(ring, -1, 0)
    run = np.r_[0, np.cumsum(np.linalg.norm(nxt - ring, axis=1))] + float(rng.integers(0, 40)) * 6
    base = z0 if foot is None else foot
    tris, uv = [], []
    for i, (a, b) in enumerate(zip(ring, nxt)):
        q = [(*a, z0), (*b, z0), (*b, z1), (*a, z1)]
        t = [(run[i], z0 - base), (run[i + 1], z0 - base), (run[i + 1], z1 - base), (run[i], z1 - base)]
        tris += [[q[0], q[1], q[2]], [q[0], q[2], q[3]]]
        uv += [[t[0], t[1], t[2]], [t[0], t[2], t[3]]]
    add(kind, tris, uv, color)
    if top:
        if len(ring) == 4:
            tri = [ring[[0, 1, 2]], ring[[0, 2, 3]]]
        else:
            tri = [np.array(t.exterior.coords)[:3] for t in shapely.constrained_delaunay_triangles(Polygon(ring)).geoms]
            tri = [t if np.cross(np.r_[t[1] - t[0], 0], np.r_[t[2] - t[0], 0])[2] > 0 else t[::-1] for t in tri]
        t3 = np.concatenate([np.array(tri), np.full((len(tri), 3, 1), z1)], -1)
        add("far_roof", t3, t3[..., :2], roof)


def rect(c, d, half, wide):
    """중심 c, 방향 d, 길이의 반, 폭의 반"""
    c, d = np.asarray(c, float), np.asarray(d, float)
    m = np.array([-d[1], d[0]])
    return [c - d * half - m * wide, c + d * half - m * wide, c + d * half + m * wide, c - d * half + m * wide]


def unit(deg):
    return np.array([math.cos(math.radians(deg)), math.sin(math.radians(deg))])


COLORS = {"cement": (0.46, 0.42, 0.35), "white": (0.72, 0.69, 0.62), "cream": (0.62, 0.52, 0.37), "pink": (0.60, 0.51, 0.42), "pastel": (0.62, 0.61, 0.53), "grey": (0.45, 0.46, 0.45), "redtop": (0.66, 0.58, 0.48), "office": (0.62, 0.61, 0.58), "glass": (0.40, 0.45, 0.47), "gold": (0.52, 0.42, 0.24)}


def shade(name, by=0.06):
    return np.clip(np.array(COLORS[name]) * (1 + rng.uniform(-by, by)), 0, 1)


taken = []


def clear(shape, z_reach=0):
    return not gone.intersects(shape)


def foot_of(ring):
    return min(height(*p) for p in ring), max(height(*p) for p in ring)


def crown(c, d, size, z, color, high=5.0):
    prism("far_plain", rect(c, d, size * 0.5, size * 0.32), z, z + high, color)
    prism("far_plain", rect(np.asarray(c) + np.asarray(d) * size * 0.1, d, size * 0.2, size * 0.2), z + high, z + high + 2.6, np.array(color) * 0.92)


def building(kind, ring, floors, color, storey=FLOOR, roof=(0.40, 0.39, 0.37)):
    lo, hi = foot_of(ring)
    prism(kind, ring, lo - 2, hi + floors * storey, color, roof, foot=hi)
    return hi + floors * storey


count = {}
for r in csv.DictReader(open("data/around/far_blocks.csv", encoding="utf-8-sig")):
    x0, y0, x1, y1, w = (float(r[k]) for k in ("x0", "y0", "x1", "y1", "폭"))
    floors, shape = int(r["층"]), r["모양"]
    for i in range(int(r["개수"])):
        a = np.array([x0 + i * float(r["dx"]), y0 + i * float(r["dy"])])
        color = shade(r["색"])
        line = shape in ("slab", "h", "shed")
        b = np.array([x1 + i * float(r["dx"]), y1 + i * float(r["dy"])]) if line else a
        c = (a + b) / 2
        L = np.linalg.norm(b - a) if line else w
        d = (b - a) / L if line else unit(x1)
        m = np.array([-d[1], d[0]])
        body = Polygon(rect(c, d, L / 2, w / 2))
        if not clear(body.buffer(2)):
            continue
        taken.append(body.buffer(6))
        count[r["모양"]] = count.get(r["모양"], 0) + 1
        if shape == "slab":
            kind = "far_slab" if floors > 5 else "far_ribbon"
            top = building(kind, rect(c, d, L / 2, w / 2), floors, color)
            if floors > 5:
                for s in (-0.28, 0.28) if L > 70 else (0.0,):  # 계단과 승강기 탑, 물탱크
                    crown(c + d * s * L, d, 9 if floors > 12 else 6, top, color, 5.5 if floors > 12 else 3)
                prism("far_plain", rect(c, d, L / 2, w / 2), top, top + 1.1, color * 0.95, top=False)
        elif shape == "h":  # 7층 재정착 아파트: 나란한 두 채와 가운데 공동 화장실 동
            for s in (-1, 1):
                top = building("far_slab", rect(c + m * s * (w / 2 - 5.5), d, L / 2, 5.5), floors, color)
                crown(c + m * s * (w / 2 - 5.5) + d * L * 0.3 * s, d, 5, top, color, 2.6)
            building("far_plain", rect(c, d, 6, w / 2 - 9), floors, color * 0.93)
        elif shape in ("cross", "tri", "twin", "round"):
            storey = 2.8
            parts = []
            if shape == "cross":  # 가운데 승강기 둘레로 네 날개
                parts = [rect(c, d, w / 2, w * 0.14), rect(c, m, w / 2, w * 0.14)]
            elif shape == "tri":
                parts = [rect(c + unit(x1 + k * 120) * w * 0.26, unit(x1 + k * 120), w * 0.26, 7.5) for k in range(3)]
            elif shape == "twin":  # 雙塔: 두 네모가 귀퉁이로 이어진다
                parts = [rect(c - d * w * 0.23 + m * w * 0.10, d, w * 0.21, w * 0.21), rect(c + d * w * 0.23 - m * w * 0.10, d, w * 0.21, w * 0.21)]
            else:
                parts = [[c + unit(k * 45 + 22.5) * w / 2 for k in range(8)]]
            for q, ring in enumerate(parts):
                top = building("far_tower", ring, floors, color * (1 - 0.03 * q), storey)
            tip = (0.62, 0.10, 0.06) if r["색"] == "redtop" else color
            crown(c, d, w * 0.30, top + (0 if shape != "cross" else 0.05), tip, 7)
        elif shape == "box":
            top = building("far_glass", rect(c, d, w / 2, w / 2), floors, color, 3.6)
            crown(c, d, w * 0.6, top, color, 5)
        elif shape == "drum":
            ring = [c + unit(k * 22.5) * w / 2 for k in range(16)]
            building("far_glass" if floors > 10 else "far_plain", ring, floors, color, 3.6)
        elif shape == "shed":  # 정비고: 낮은 톱니 지붕은 줄로만 보인다
            building("far_ribbon", rect(c, d, L / 2, w / 2), floors, color, roof=(0.60, 0.60, 0.57))
print("읽은 건물", count)

# ---- 구역 채우기: 실제 필지가 아니라 거리 방향, 층수, 밀도만 맞춘 추정
STYLE = {  # 필지 앞너비, 깊이, 길 폭, 재질
    "tenement": ((9, 24), 15, 12, "far_low"), "flat": ((16, 34), 16, 14, "far_low"), "villa": ((13, 19), 12, 14, "far_low"), "factory": ((28, 62), 34, 15, "far_ribbon"),
    "hut": ((14, 34), 7, 5, "far_plain"), "shanty": ((4, 9), 5, 1.5, "far_plain"), "estate": ((55, 95), 15, 46, "far_slab"), "office": ((28, 48), 30, 16, "far_glass"), "tower": ((22, 32), 24, 30, "far_tower"),
}
TINT = [(0.44, 0.41, 0.35), (0.50, 0.47, 0.41), (0.39, 0.38, 0.34), (0.52, 0.44, 0.33), (0.41, 0.43, 0.39), (0.47, 0.38, 0.32), (0.58, 0.55, 0.49), (0.33, 0.32, 0.29)]
RUST = [(0.36, 0.27, 0.21), (0.46, 0.44, 0.41), (0.30, 0.31, 0.31), (0.42, 0.33, 0.25), (0.28, 0.35, 0.33), (0.55, 0.52, 0.47)]
taken_tree = shapely.STRtree(taken)
roads = unary_union([LineString(line).buffer(width / 2 + 4) for width, line in conf["큰길"]])
shapely.prepare(roads)
filled = 0
for area in conf["구역"]:
    kind = area["모양"]
    span, deep, street, skin = STYLE[kind]
    shape = Polygon(area["둘레"]).buffer(0)
    shapely.prepare(shape)
    c0, d = np.array(shape.centroid.coords[0]), unit(area["각도"])
    m = np.array([-d[1], d[0]])
    away = np.linalg.norm(c0)
    k = 1.0 if away < 2600 else 1.5 if away < 4200 else 2.0  # 멀수록 여러 필지를 한 덩어리로
    if kind in ("estate", "tower", "office"):
        k = 1.0
    rel = (np.array(shape.exterior.coords) - c0) @ np.stack([d, m], 1)
    (u0, v0), (u1, v1) = rel.min(0), rel.max(0)
    v, row = v0, 0
    while v < v1:
        u = u0 + rng.uniform(0, 10)
        left = rng.uniform(70, 130)
        while u < u1:
            long = rng.uniform(*span) * k
            gap = 0.0 if kind == "tenement" else rng.uniform(0.4, 1.2) if kind == "shanty" else rng.uniform(3, 9) if kind != "estate" else rng.uniform(16, 40)
            p = c0 + d * (u + long / 2) + m * (v + deep / 2)
            u += long + gap
            left -= long
            if left < 0:
                u, left = u + (3 if kind in ("shanty", "hut") else 11), rng.uniform(70, 130)
            if not shape.contains(Point(p)) or rng.random() > area.get("성김", 0.95 if kind != "shanty" else 0.9):
                continue
            turn_by = unit(area["각도"] + (rng.uniform(-14, 14) if kind == "shanty" else rng.uniform(-3, 3) if kind == "villa" else 0))
            ring = rect(p, turn_by, long / 2, deep / 2 * rng.uniform(0.85, 1.0))
            body = Polygon(ring)
            if gone.intersects(body) or roads.intersects(body) or len(taken_tree.query(body, "intersects")) or at_sea(p[0], p[1]):
                continue
            lo, hi = foot_of(ring)
            if hi - lo > (7 if kind == "shanty" else 12):
                continue
            floors = int(rng.integers(area["층"][0], area["층"][1] + 1))
            if kind in ("tenement", "flat") and floors >= 7 and rng.random() < 0.07:  # 드문드문 솟은 새 건물
                floors += int(rng.integers(4, 12))
            storey = {"factory": 3.9, "office": 3.5, "hut": 3.2, "shanty": 2.6}.get(kind, 2.9)
            color = np.array(RUST[rng.integers(len(RUST))] if kind in ("shanty", "hut") else TINT[rng.integers(len(TINT))]) * rng.uniform(0.88, 1.12)
            top = hi + floors * storey
            roof = np.array(RUST[rng.integers(len(RUST))]) * 1.05 if kind in ("shanty", "hut") else np.array([0.40, 0.39, 0.37]) * rng.uniform(0.8, 1.2)
            prism(skin, ring, lo - 1, top, np.clip(color, 0, 1), roof, foot=hi)
            filled += 1
            if kind not in ("shanty", "hut", "villa") and away < 3200:  # 계단탑과 옥상 헛간
                q = p + turn_by * rng.uniform(-0.3, 0.3) * long
                prism("far_plain", rect(q, turn_by, rng.uniform(1.8, 4), deep * 0.2), top, top + rng.uniform(2.4, 4.5), np.clip(color * rng.uniform(0.8, 1.05), 0, 1))
        row += 1
        paired = kind == "tenement" and row % 2 == 1  # 연립은 두 줄이 등을 맞댄다
        v += deep + (2.0 if paired else street)
print("채운 건물", filled)

# ---- 지형
def terrain(x0, y0, x1, y1, step, skip, fn):
    x, y = np.arange(x0, x1 + 1, step, float), np.arange(y0, y1 + 1, step, float)
    X, Y = np.meshgrid(x, y, indexing="ij")
    H = fn(X, Y)
    dx, dy = np.gradient(H, step)
    N = np.stack([-dx, -dy, np.ones_like(H)], -1)
    N /= np.linalg.norm(N, axis=-1, keepdims=True)
    P = np.stack([X, Y, H], -1)
    mx, my = (X[:-1, :-1] + step / 2), (Y[:-1, :-1] + step / 2)
    keep = ~((mx > skip[0]) & (mx < skip[2]) & (my > skip[1]) & (my < skip[3]))
    wet = at_sea(X, Y)
    keep &= ~(wet[:-1, :-1] & wet[1:, :-1] & wet[:-1, 1:] & wet[1:, 1:] & at_sea(mx, my))
    i, j = np.nonzero(keep)
    q = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]
    for a, b, c in ((0, 1, 2), (0, 2, 3)):
        t, n = (np.stack([V[q[k]] for k in (a, b, c)], 1) for V in (P, N))
        add("far_land", t, t[..., :2], (1, 1, 1), n)


near = dem["near_box"]
fine = np.vectorize(height)


def edge_fit(X, Y):
    """30m 격자. 동네 둘레 160m는 표고점 높이와 섞고, 바깥 테두리는 90m 격자와 맞춘다."""
    H = dem_height(X, Y)
    close = (X > HOLE[0] - 160) & (X < HOLE[2] + 160) & (Y > HOLE[1] - 160) & (Y < HOLE[3] + 160)
    H[close] = fine(X[close], Y[close])
    rim = np.minimum.reduce([X - near[0], near[2] - X, Y - near[1], near[3] - Y])
    t = np.clip(rim / 240, 0, 1)
    return H * t + np.maximum(grid("wide", X, Y), 3.6) * (1 - t)


terrain(*near[:4], 30, HOLE, edge_fit)
wide = dem["wide_box"]
terrain(*wide[:4], 90, near[:4], lambda X, Y: np.maximum(grid("wide", X, Y), 3.6))
shapes.setup({"원점": [0, 0], "동쪽_방향": [1, 0]})
shapes.lawn(box(HOLE[0] - 6, HOLE[1] - 6, HOLE[2] + 6, HOLE[3] + 6).difference(gone.buffer(-0.3)), lambda x, y: height(x, y) - 0.03, "far_land", 15.0)
seam = np.array(shapes.parts.pop("far_land"))
bag["far_land"].append(seam)
hem = [np.array(q.coords) for q in (lambda b: getattr(b, "geoms", [b]))(gone.buffer(0.1).intersection(box(*HOLE)).boundary.segmentize(7.5))]
hem.append(np.array(box(*HOLE).exterior.segmentize(7.5).coords))
for line in hem:  # 이음매마다 아래로 4m 내린 치마. 높이가 조금 달라도 바다가 비치지 않는다
    tall = np.array([height(*q) for q in line]) - 0.02
    a, b = np.c_[line, tall], np.c_[line, tall - 4]
    t = np.concatenate([np.stack([a[:-1], b[:-1], b[1:]], 1), np.stack([a[:-1], b[1:], a[1:]], 1)])
    t = np.concatenate([t, t[:, ::-1]])
    add("far_land", t, t[..., :2], (1, 1, 1), np.broadcast_to(np.array([0, 0, 1.0]), t.shape))
r = HALF * 1.6
add("far_sea", [[(-r, -r, SEA), (r, -r, SEA), (r, r, SEA)], [(-r, -r, SEA), (r, r, SEA), (-r, r, SEA)]], np.zeros((2, 3, 2)), (1, 1, 1))

# ---- 숲: 가까운 산기슭과 공원의 나무 덩어리
trees = []
for p in conf["숲"]:
    wood = Polygon(p).buffer(0)
    n = int(min(wood.area / 55, 3600))
    x0, y0, x1, y1 = wood.bounds
    trees += [q for q in np.c_[rng.uniform(x0, x1, n), rng.uniform(y0, y1, n)] if wood.contains(Point(q))]
for p in conf["풀밭"][:4]:  # 운동장과 공원 가장자리의 나무
    ring = Polygon(p).exterior
    trees += [np.array(ring.interpolate(s).coords[0]) + rng.normal(0, 5, 2) for s in np.arange(0, ring.length, 3.2)]
for area in conf["구역"]:
    if area["모양"] in ("villa", "estate", "flat") and np.linalg.norm(np.mean(area["둘레"], 0)) < 1900 or area["모양"] == "shanty":
        wood = Polygon(area["둘레"]).buffer(0)
        x0, y0, x1, y1 = wood.bounds
        n = int((x1 - x0) * (y1 - y0) / (260 if area.get("성김") else 700))
        trees += [q for q in np.c_[rng.uniform(x0, x1, n), rng.uniform(y0, y1, n)] if wood.contains(Point(q))]
planted = []
for q in trees:
    if gone.contains(Point(q)) or len(taken_tree.query(Point(q), "intersects")):
        continue
    s = 2.4 + 5.2 * rng.random() ** 1.8
    planted.append((*world(np.array([*q, height(*q) + s * 0.6])), s, s * rng.uniform(0.7, 1.0), rng.uniform(0, 360), rng.uniform(0.75, 1.3)))
print("나무", len(planted))


# ---- 비행기와 배
def jet(x, y, deg):
    """주기장의 큰 여객기. 몸통 70m, 날개 60m. 항공사 표시는 넣지 않는다."""
    d, z = unit(deg), height(x, y) + 5.2
    m, c = np.array([-d[1], d[0]]), np.array([x, y])
    white, metal = (0.80, 0.80, 0.78), (0.50, 0.52, 0.54)
    along = [(-35, 0.6, 1.6), (-24, 2.4, 0.4), (-8, 3.2, 0), (22, 3.2, 0), (30, 2.4, 0.2), (34.5, 0.5, -0.6)]
    ring = [[(*(c + d * s + m * r * math.cos(a)), z + lift + r * math.sin(a)) for a in np.arange(8) * math.pi / 4] for s, r, lift in along]
    for p, q in zip(ring, ring[1:]):
        for k in range(8):
            n = (k + 1) % 8
            add("far_plain", [[p[k], q[k], q[n]], [p[k], q[n], p[n]]], np.zeros((2, 3, 2)) + (0, 9), white)

    def sheet(pts, color):
        for pp in (pts, pts[::-1]):
            add("far_plain", [[pp[0], pp[1], pp[2]], [pp[0], pp[2], pp[3]]], np.zeros((2, 3, 2)) + (0, 9), color)

    for s in (-1, 1):
        sheet([(*(c + d * a + m * s * b), z - 1.5 + h) for a, b, h in ((8, 2.5, 0), (-16, 30, 2.4), (-20, 30, 2.4), (-6, 2.5, 0))], metal)
        sheet([(*(c + d * a + m * s * b), z + 1.8) for a, b in ((-27, 1), (-35, 11), (-38, 11), (-34, 1))], metal)
        for e in (11, 20):  # 엔진
            prism("far_plain", rect(c + d * (3 - e * 0.75) + m * s * e, d, 2.6, 1.3), z - 4.6, z - 2.2, metal, metal, foot=z - 14)
    sheet([(*(c + d * a), z + h) for a, h in ((-24, 2), (-34, 13), (-38.5, 13), (-35, 2))], [(0.62, 0.14, 0.10), (0.14, 0.24, 0.45), (0.16, 0.38, 0.28), (0.75, 0.72, 0.66)][int(rng.integers(4))])


for x, y, deg in conf["비행기"]:
    if clear(Point(x, y).buffer(40)):
        jet(x, y, deg)
for x, y, deg, long in conf["배"]:
    d, c = unit(deg), np.array([x, y])
    beam, hull = long * 0.09 + 2, [(0.20, 0.09, 0.07), (0.10, 0.12, 0.14), (0.24, 0.24, 0.23)][int(rng.integers(3))]
    ring = [*rect(c - d * long * 0.06, d, long * 0.42, beam)]
    ring.insert(2, c + d * long * 0.5)
    prism("far_plain", ring, SEA - 1, SEA + 2 + long * 0.045, hull, (0.42, 0.33, 0.25), foot=SEA - 12)
    prism("far_plain", rect(c - d * long * 0.32, d, long * 0.09, beam * 0.8), SEA + 2, SEA + 6 + long * 0.11, (0.72, 0.70, 0.64), foot=SEA - 12)

# 같은 꼭짓점을 합쳐 자리, 법선, uv, 색, 차례를 따로 적고 압축한다
index, blob = [], []
for kind, rows in bag.items():
    rows = np.concatenate(rows)
    rows[:, :3] = rows[:, :3].round(2)
    rows[:, 3:8] = rows[:, 3:8].round(3)
    rows[:, 8:] = (rows[:, 8:].clip(0, 1) * 255).round() / 255
    if kind in ("far_land", "far_roof"):
        rows[:, 6:8] = 0  # 바닥과 지붕은 자리로 무늬를 잡는다
    only, order = np.unique(rows.astype("<f4"), axis=0, return_inverse=True)
    blob += [only[:, :3], only[:, 3:6], only[:, 6:8], np.c_[only[:, 8:], np.ones(len(only))], order.reshape(-1)]
    index.append({"material": kind, "points": len(only), "corners": len(order)})
blob.append(np.array(planted))
data = b"".join(np.asarray(v, "<i4" if np.issubdtype(np.asarray(v).dtype, np.integer) else "<f4").tobytes() for v in blob)
open("game/data/far.bin", "wb").write(gzip.compress(data, 6, mtime=0))
np.array(shapes.solid, "<f4").tofile("game/data/far_collide.bin")
json.dump({"size": len(data), "trees": len(planted), "parts": index}, open("game/data/far.json", "w"))
print({p["material"]: p["corners"] // 3 for p in index})
