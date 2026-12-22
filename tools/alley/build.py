"""큰 골목 大井街 가운데 약 20m의 벽, 바닥, 소품 자리를 만든다. plan.py 다음에 실행한다.

입력: data/alley.json(범위와 벽 색), data/alley_props.csv(소품 자리), data/zone.json, data/graybox_floors.csv
결과: game/data/alley.bin, alley.json, game/alley/floor*.jpg, grime.png, route.json의 A01
x는 동쪽, y는 북쪽(m). 골목은 남쪽에서 북쪽으로 오르고 W는 서쪽 벽, E는 동쪽 벽이다.
"""
import csv
import json
import math
import sys

import numpy as np
import shapely
from PIL import Image
from scipy import ndimage as nd
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import unary_union
from skimage.graph import route_through_array

sys.path.insert(0, "tools/graybox")
from ground import g1, gr  # noqa: E402
from zone import buildings  # noqa: E402

STOREY = 2.7
PX = 110  # 바닥 그림 1m당 화소
rng = np.random.default_rng(7)
conf = json.load(open("data/alley.json"))
region = Polygon(conf["region"])
RX, RY, RX1, RY1 = region.bounds
houses = {b["id"]: Polygon(b["poly"]).buffer(0) for b in buildings()}
city = unary_union(list(houses.values()))
rows = csv.DictReader(open("data/graybox_floors.csv", encoding="utf-8-sig"))
tops = {r["id"]: (float(r["바닥_해발"]), float(r["옥상_해발"])) for r in rows}
buffer, parts = [], []
godot = lambda x, y, z: (x - 90, z, -(y - 150))


# --- 메시 ---------------------------------------------------------------
class Part:
    """꼭짓점 하나는 위치 3, 법선 3, UV 2, 땅에서 높이, 색 3."""

    def __init__(self, material):
        self.material, self.data = material, []

    def quad(self, corners, normal, uvs, heights, color):
        n = (normal[0], normal[2], -normal[1])
        for i in (0, 2, 1, 0, 3, 2):  # Godot은 시계 방향이 앞면
            self.data.append((*godot(*corners[i]), *n, *uvs[i], heights[i], *color))

    def close(self):
        if self.data:
            parts.append({"material": self.material, "start": sum(len(b) for b in buffer), "count": len(self.data)})
            buffer.append(self.data)


def panel(part, a, b, z0, z1, normal, color):
    """세운 벽 한 장. a→b는 바깥에서 볼 때 왼쪽에서 오른쪽."""
    length = math.dist(a, b)
    ground = [g1(a), g1(b)]
    corners = [(*a, z0), (*b, z0), (*b, z1), (*a, z1)]
    uvs = [(0, -z0), (length, -z0), (length, -z1), (0, -z1)]
    shift = a[0] * 3.7 + a[1] * 1.3
    part.quad(corners, (*normal, 0), [(u + shift, v) for u, v in uvs], [c[2] - g for c, g in zip(corners, (ground[0], ground[1], ground[1], ground[0]))], color)


def flat(part, corners, z, up, color):
    corners = [(*c, z) for c in corners]
    part.quad(corners if up else corners[::-1], (0, 0, 1 if up else -1), [c[:2] for c in corners], [c[2] - g1(c[:2]) for c in corners], color)


def block(part, a, b, normal, out, z0, z1, color):
    """벽에서 out만큼 내민 상자."""
    a2, b2 = [(p[0] + normal[0] * out, p[1] + normal[1] * out) for p in (a, b)]
    along = ((b[0] - a[0]) / math.dist(a, b), (b[1] - a[1]) / math.dist(a, b))
    panel(part, a2, b2, z0, z1, normal, color)
    panel(part, a, a2, z0, z1, (-along[0], -along[1]), color)
    panel(part, b2, b, z0, z1, along, color)
    flat(part, [a, a2, b2, b], z1, True, color)
    flat(part, [a, a2, b2, b], z0, False, color)


# --- 벽 -----------------------------------------------------------------
faces = []
for name, shape in houses.items():
    if not shape.intersects(region):
        continue
    ring = list(shapely.geometry.polygon.orient(shape, 1).exterior.coords)
    tint = conf["tint"].get(name, [0.60, 0.61, 0.59])
    base, top = tops[name]
    for p, q in zip(ring, ring[1:]):
        seg = LineString([p, q]).intersection(region)
        if seg.is_empty or seg.length < 0.05:
            continue
        a, b = seg.coords[0], seg.coords[-1]
        d = ((b[0] - a[0]) / seg.length, (b[1] - a[1]) / seg.length)
        normal = (d[1], -d[0])
        mid = seg.interpolate(0.5, normalized=True)
        if city.contains(Point(mid.x + normal[0] * 0.2, mid.y + normal[1] * 0.2)):
            continue
        off = lambda c, t: (c[0] + normal[0] * t, c[1] + normal[1] * t)
        a, b = off(a, 0.015), off(b, 0.015)
        ground = max(g1(a), g1(b))
        levels = [z for z in np.arange(top, base, -STOREY)[::-1] if z > ground + 1.0]
        eave = next(z for z in levels if z > ground + 2.75)
        facing = abs(normal[0]) > 0.7
        out = conf["overhang"].get(name, 0) if facing and normal[0] > 0 else 0
        steps = max(1, round(seg.length / 2))
        cuts = [(a[0] + (b[0] - a[0]) * i / steps, a[1] + (b[1] - a[1]) * i / steps) for i in range(steps + 1)]
        for c, e in zip(cuts, cuts[1:]):  # 조명이 닿는 조각 수를 줄이려고 나눈다
            part = Part("wall")
            panel(part, c, e, min(g1(c), g1(e)) - 0.3, eave if out else top, normal, tint)
            part.close()
        if out:
            part = Part("wall")
            block(part, a, b, normal, out, eave - 0.2, top, tint)
            part.close()
            part = Part("wall")
            block(part, off(a, out), off(b, out), normal, 0.03, eave - 0.22, eave + 0.02, [c * 0.8 for c in tint])
            for i in range(1, steps):  # 내민 바닥을 받치는 보
                along = ((b[0] - a[0]) * i / steps + a[0], (b[1] - a[1]) * i / steps + a[1])
                block(part, (along[0] - d[0] * 0.09, along[1] - d[1] * 0.09), (along[0] + d[0] * 0.09, along[1] + d[1] * 0.09), normal, out, eave - 0.42, eave - 0.2, tint)
            part.close()
        else:
            part = Part("wall")
            for z in [v for v in levels if v >= eave][:4]:  # 층마다 드러난 보
                block(part, a, b, normal, 0.03, z - 0.24, z, [c * 0.85 for c in tint])
            part.close()
        faces.append(dict(id=name, a=a, b=b, d=d, n=normal, out=out, eave=float(eave), levels=[float(z) for z in levels], top=top, side="W" if normal[0] > 0 else "E", facing=facing))


# 1987년 측량도에 점선과 X로 표시된 덮인 곳. 바닥 높이와 층수는 추정이다.
covers = []
for c in conf["covers"]:
    shape = Polygon(c["poly"]).difference(city.buffer(0.02))
    shape = max(getattr(shape, "geoms", [shape]), key=lambda g: g.area)
    low = max(g1(p) for p in shape.exterior.coords) + c["높이"]
    high = low + c["층수"] * STOREY
    covers.append((shape, low, high))
    part = Part("wall")
    ring = list(shapely.geometry.polygon.orient(shape, 1).exterior.coords)
    for a, b in zip(ring, ring[1:]):
        length = math.dist(a, b)
        if length > 0.05:
            panel(part, a, b, low, high, ((b[1] - a[1]) / length, (a[0] - b[0]) / length), c["색"])
    for t in shapely.constrained_delaunay_triangles(shape).geoms:
        p, q, r = list(shapely.geometry.polygon.orient(t, 1).exterior.coords)[:3]
        flat(part, [p, q, r, r], low, False, [v * 0.8 for v in c["색"]])
        flat(part, [p, q, r, r], high, True, c["색"])
    part.close()


def covered(face, y, z):
    x = np.interp(y, *zip(*sorted([(face["a"][1], face["a"][0]), (face["b"][1], face["b"][0])])))
    return any(shape.distance(Point(x, y)) < 0.9 and low - 1.6 < z < high for shape, low, high in covers)


# --- 소품 자리 ------------------------------------------------------------
size = {r["이름"]: (float(r["폭_m"]), float(r["깊이_m"]), r["부딪힘"] == "예") for r in csv.DictReader(open("data/props.csv", encoding="utf-8-sig"))}
size |= {"crate": (0.85, 0.52, True), "planks": (1.1, 0.42, True)}
placed, solids = [], []


def face_at(side, y):
    return next((f for f in faces if f["side"] == side and f["facing"] and min(f["a"][1], f["b"][1]) <= y <= max(f["a"][1], f["b"][1])), None)


def put(prop, face, y, z, out=0.0, solid=None):
    t = (y - face["a"][1]) / (face["b"][1] - face["a"][1])
    x = face["a"][0] + (face["b"][0] - face["a"][0]) * t
    n, d = face["n"], face["d"]
    width, depth, hard = size[prop]
    at = (x + n[0] * (0.005 + out), y + n[1] * (0.005 + out))
    placed.append({"prop": prop, "at": [round(v, 3) for v in godot(*at, z)], "yaw": round(math.degrees(math.atan2(n[0], -n[1])), 2)})
    if hard if solid is None else solid:
        w, e = width / 2, depth
        solids.append((prop, y, Polygon([(at[0] + d[0] * s * w + n[0] * o, at[1] + d[1] * s * w + n[1] * o) for s, o in ((-1, 0), (1, 0), (1, e), (-1, e))])))


for r in csv.DictReader(open("data/alley_props.csv", encoding="utf-8")):
    y, side = float(r["y"]), r["벽"][-1]
    face = face_at(side, y)
    assert face, r
    width = size[r["소품"]][0]
    for end in (y - width / 2, y + width / 2):
        assert face_at(side, end) is face or r["소품"].startswith(("sign_v", "cable")), ("벽을 벗어남", r)
    floor_prop = r["벽"].startswith("F")
    depth = size[r["소품"]][1]
    centre = r["소품"] in ("tub_blue", "basket_pile")
    n = face["n"]
    foot = g1((face["a"][0] + n[0] * 0.3, y))
    put(r["소품"], face, y, foot + float(r["높이"]), (depth / 2 + 0.05) if floor_prop and centre else 0.0)
    if centre:  # 원점이 가운데인 소품은 벽 쪽으로 반을 옮긴다
        name, yy, poly = solids[-1]
        solids[-1] = (name, yy, shapely.affinity.translate(poly, -n[0] * depth / 2, -n[1] * depth / 2))

# 위층: 창, 철창, 에어컨, 배관, 빨래. 사진처럼 빽빽하게 두되 자리는 지어낸 것이다.
for f in faces:
    if not f["facing"] or f["id"] not in conf["tint"]:
        continue
    y0, y1 = sorted((f["a"][1], f["b"][1]))
    if y1 - y0 < 1.5:
        continue
    out = f["out"]
    levels = [z for z in f["levels"] if z >= f["eave"] - 0.01]
    slots = np.arange(y0 + 1.1, y1 - 0.9, 2.05)
    for i, z in enumerate(levels[:6]):
        for k, y in enumerate(slots):
            pick = rng.random()
            if covered(f, y, z + 0.9):
                continue
            if pick < 0.36:
                put("cage_window", f, y, z + 0.75, out)
            elif pick < 0.86:
                put("window_steel", f, y, z + 0.95, out)
            if pick > 0.6 and i < 5:
                put("ac_window" if pick < 0.9 else "ac_caged", f, y + 0.98, z + 0.9, out)
            if pick > 0.92 and i > 1:
                put("laundry_poles", f, y, z + 1.6, out)
    for y in slots[1::2] - 1.03:  # 아래층 배관에서 올라가는 관
        for z in levels[:5]:
            if covered(f, y, z + 1.0):
                continue
            put("pipe_soil", f, y, z, out, False)
# --- 바닥 -----------------------------------------------------------------
W, H = int((RX1 - RX) * PX), int((RY1 - RY) * PX)
gx, gy = np.meshgrid(RX + (np.arange(W) + 0.5) / PX, RY1 - (np.arange(H) + 0.5) / PX)
open_ground = region.difference(city.buffer(-0.05))
coarse = 11
wall_near = nd.zoom(shapely.distance(city, shapely.points(gx[::coarse, ::coarse], gy[::coarse, ::coarse])), coarse, order=1)
wall_near = np.pad(wall_near, ((0, max(0, H - wall_near.shape[0])), (0, max(0, W - wall_near.shape[1]))), "edge")[:H, :W]


def noise(shape, scale, seed):
    r = np.random.default_rng(seed)
    out = np.zeros(shape, np.float32)
    for octave in range(5):
        s = max(1.0, scale / 2**octave)
        small = r.random((int(shape[0] / s) + 3, int(shape[1] / s) + 3)).astype(np.float32)
        out += nd.zoom(small, (shape[0] / (small.shape[0] - 2), shape[1] / (small.shape[1] - 2)), order=1)[: shape[0], : shape[1]] * 0.55**octave
    out -= out.min()
    return out / out.max()


low, mid, fine = noise((H, W), 160, 1), noise((H, W), 40, 2), noise((H, W), 7, 3)
centre = np.interp(gy, [128, 132.5, 140, 148, 153, 156], [100.9, 100.35, 100.2, 99.35, 98.7, 98.2])  # 물길
drain = np.abs(gx - centre + 0.05 * np.sin(gy * 2.1) + 0.06 * (low - 0.5))
slab_v = gy / 0.62
row = np.floor(slab_v)
slab_u = gx / 0.86 + 0.5 * (row % 2)
joint = np.minimum(np.abs(slab_v - np.round(slab_v)) * 0.62, np.abs(slab_u - np.round(slab_u)) * 0.86)
poured = np.clip((noise((H, W), 260, 5) - 0.42) * 10, 0, 1)  # 덧바른 시멘트가 판석을 덮은 곳
stone = np.random.default_rng(4).random((80, 400)).astype(np.float32)[(row.astype(int)) % 80, np.floor(slab_u).astype(int) % 400]
groove = np.exp(-((joint / 0.011) ** 2)) * (1 - poured)
channel = np.exp(-((drain / 0.13) ** 4))
height = 0.018 * low + 0.020 * mid + 0.006 * fine + (1 - poured) * (stone - 0.5) * 0.016 + poured * 0.006 - 0.012 * groove - 0.032 * channel
height += 0.05 * np.clip((drain - 0.1) / 1.2, 0, 1)  # 물길 쪽으로 기울어진 바닥
wet = np.clip((nd.gaussian_filter(low, 6) * -1.4 + 1.02 - drain * 0.55) * 2.2, 0, 1)
wet = np.maximum(wet, channel)
tone = 0.27 + 0.10 * (stone - 0.5) * (1 - poured) + 0.07 * poured + 0.22 * (mid - 0.5) + 0.16 * (fine - 0.5) + 0.12 * (low - 0.5)
tone *= (1 - 0.45 * groove * (0.4 + mid)) * (1 - 0.12 * channel) * (1 - 0.34 * wet) * (0.55 + 0.45 * np.clip(wall_near / 0.28, 0, 1))
rgb = np.stack([tone * 1.06, tone, tone * 0.88], -1)
r2 = np.random.default_rng(12)  # 바닥에 붙은 종이와 부스러기
for _ in range(260):
    cx, cy, w, h = int(r2.integers(0, W)), int(r2.integers(0, H)), int(r2.integers(2, 9)), int(r2.integers(2, 11))
    rgb[cy : cy + h, cx : cx + w] = rgb[cy : cy + h, cx : cx + w] * 0.4 + r2.choice([0.10, 0.16, 0.34]) * np.array([1.05, 1.0, 0.9])
rgb += np.stack([0.05, 0.03, 0.0], -1) * np.clip(noise((H, W), 90, 9) - 0.62, 0, 1)[..., None] * 2
dy, dx = np.gradient(nd.gaussian_filter(height, 0.7) * PX)
length = np.sqrt(dx**2 + dy**2 + 1)
film = 1 - 0.35 * wet  # 물이 고인 곳은 매끈하다
normal = np.stack([-dx * film / length, dy * film / length, 1 / length], -1)
rough = np.clip(0.62 - 0.42 * wet + 0.35 * (fine - 0.5), 0.05, 1)
image = lambda a: Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8))
image(rgb).save("game/alley/floor.jpg", quality=88)
image(normal * 0.5 + 0.5).save("game/alley/floor_n.jpg", quality=90)
image(rough).save("game/alley/floor_r.jpg", quality=85)


def tile(scale, seed, n=512):
    """이어 붙는 얼룩."""
    f = np.fft.fft2(np.random.default_rng(seed).standard_normal((n, n)))
    k = np.hypot(*np.meshgrid(np.fft.fftfreq(n) * n, np.fft.fftfreq(n) * n)) + 1
    a = np.fft.ifft2(f * k**-1.5 * np.exp(-((k / scale) ** 2))).real
    a = np.argsort(np.argsort(a.ravel())).reshape(n, n) / a.size
    return a


image(np.stack([tile(12, 1), tile(150, 2), tile(60, 3)], -1)).save("game/alley/grime.png")

CELL = 0.1
sample = lambda x, y: float(height[min(H - 1, max(0, int((RY1 - y) * PX))), min(W - 1, max(0, int((x - RX) * PX)))])
for band in np.arange(RY, RY1, 4.0):
    part = Part("floor")
    for y in np.arange(band, band + 4 - 1e-6, CELL):
        for x in np.arange(RX, RX1 - 1e-6, CELL):
            cell = box(x, y, x + CELL, y + CELL)
            if not open_ground.intersects(cell):
                continue
            corners = [(x, y), (x + CELL, y), (x + CELL, y + CELL), (x, y + CELL)]
            z = gr(corners)
            corners = [(*c, float(v) + sample(*c) * 0.8 - 0.01) for c, v in zip(corners, z)]
            part.quad(corners, (0, 0, 1), [((c[0] - RX) / (RX1 - RX), (RY1 - c[1]) / (RY1 - RY)) for c in corners], [0] * 4, (1, 1, 1))
    part.close()

# --- 전선 자리: 골목 폭의 비율(0 서쪽 벽, 1 동쪽 벽)과 땅에서의 높이 --------------
def across(y, t):
    line = LineString([(94, y), (106, y)]).difference(city)
    near = min(getattr(line, "geoms", [line]), key=lambda g: g.distance(Point(np.interp(y, [128, 140, 147, 156], [101.3, 100.1, 98.9, 97.5]), y)))
    x0, x1 = near.coords[0][0], near.coords[-1][0]
    x0 = max(x0, x1 - 2.6)
    return x0 + (x1 - x0) * t


def hang(y, t, z):
    x = across(y, t)
    return [round(v, 3) for v in godot(x, y, g1((x, y)) + z)]


cables = []
ys = np.arange(129.0, 156.1, 3.0)
for i, (a, b) in enumerate(zip(ys, ys[1:])):
    cables.append([hang(a, 0.70, 2.95), hang(b, 0.68, 2.95), 38, 0.2, 0.42])
    cables.append([hang(a, 0.86, 2.6), hang(b, 0.88, 2.7), 16, 0.1, 0.22])
    cables.append([hang(a + 1, 0.25, 3.05), hang(min(b + 1, 155.9), 0.3, 3.0), 12, 0.12, 0.25])
for i, y in enumerate(np.arange(131.0, 154.5, 1.15)):
    cables.append([hang(y, 0.02, 2.6 + 0.12 * (i % 4)), hang(y + 0.7 * (-1) ** i, 0.98, 2.75 + 0.1 * (i % 3)), 6, 0.13, 0.18])
hoses = [[hang(y, 0.42 + 0.05 * k, 3.05 - 0.08 * (i % 2)) for i, y in enumerate(np.arange(129.5, 155, 2.1))] for k in range(4)]
sheets = [  # 머리 위에 걸친 천막과 비닐: 네 모서리와 색
    {"corners": [hang(138.9, 0.12, 2.75), hang(138.6, 0.9, 2.5), hang(140.3, 0.95, 2.6), hang(140.5, 0.15, 2.95)], "color": [0.62, 0.64, 0.58], "sag": 0.28},
    {"corners": [hang(143.2, 0.3, 3.0), hang(143.4, 0.98, 2.75), hang(144.9, 0.98, 2.9), hang(144.6, 0.35, 3.05)], "color": [0.30, 0.36, 0.44], "sag": 0.22},
    {"corners": [hang(134.2, 0.45, 3.0), hang(134.1, 0.98, 2.8), hang(135.6, 0.98, 2.85), hang(135.5, 0.4, 3.05)], "color": [0.50, 0.47, 0.42], "sag": 0.2}]
bars = [[hang(y, 0.0, z), hang(y + s, 1.0, z + 0.05)] for y, s, z in ((134.0, 0, 2.95), (137.6, 0.1, 2.5), (139.1, 0.2, 2.7), (142.0, 0, 3.0), (145.2, 0.1, 2.9), (148.4, 0, 3.05), (151.2, 0, 2.9))]

# --- 걷는 길: 소품을 피해 지나갈 수 있는지 -----------------------------------------
STEP = 0.05
px, py = np.meshgrid(np.arange(97, 103, STEP), np.arange(130, 154, STEP))
blocked = unary_union([city] + [p for *_, p in solids])
near = shapely.distance(blocked, shapely.points(px, py))
cost = np.where(near > 0.27, 1 + 0.3 / near.clip(0.2), -1)
at = lambda x, y: (int(round((y - 130) / STEP)), int(round((x - 97) / STEP)))
way = route_through_array(cost, at(100.9, 130.5), at(98.3, 153.5), fully_connected=True)[0]
line = LineString([(px[i, j], py[i, j]) for i, j in way]).simplify(0.03).segmentize(0.8)
print("가장 좁은 곳(벽·소품까지)", round(min(near[i, j] for i, j in way) * 2, 2), "m, 길이", round(line.length, 1))
routes = json.load(open("game/data/route.json"))
frame, narrow = box(97.3, 130.3, 102.6, 153.6), unary_union([p for *_, p in solids]).buffer(0.26)
for r in routes["routes"]:  # 성채 전체를 도는 길이 소품에 걸리면 골목 안에서만 비켜 가게 한다
    if r["kind"] != "alley" or r["id"] == "A01":
        continue
    pts, i = r["pts"], 0
    while i < len(pts):
        j = i
        while j < len(pts) and frame.contains(Point(pts[j][:2])):
            j += 1
        if j - i > 1 and LineString([p[:2] for p in pts[i:j]]).intersects(narrow):
            ends = [np.unravel_index(np.argmin(np.where(cost > 0, np.hypot(px - p[0], py - p[1]), 99)), cost.shape) for p in (pts[i], pts[j - 1])]
            track = route_through_array(cost, *ends, fully_connected=True)[0]
            new = LineString([(px[k], py[k]) for k in track]).simplify(0.03).segmentize(0.8).coords
            pts[i:j] = [[round(x, 3), round(y, 3), round(g1((x, y)), 3)] for x, y in new]
            j = i + len(new)
        i = max(j, i + 1)
routes["routes"] = [r for r in routes["routes"] if r["id"] != "A01"] + [{"id": "A01", "kind": "alley", "pts": [[round(x, 3), round(y, 3), round(g1((x, y)), 3)] for x, y in line.coords]}]
json.dump(routes, open("game/data/route.json", "w"), ensure_ascii=False)

np.array([v for b in buffer for v in b], "<f4").tofile("game/data/alley.bin")
json.dump({"parts": parts, "props": placed, "cables": cables, "hoses": hoses, "sheets": sheets, "bars": bars}, open("game/data/alley.json", "w"))
print("벽면", len(faces), "소품", len(placed), "조각", len(parts), "삼각형", sum(len(b) for b in buffer) // 3)
