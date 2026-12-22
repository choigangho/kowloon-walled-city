"""실제 모습으로 만드는 골목의 벽, 바닥, 소품 자리를 만든다. plan.py 다음에 실행한다.

입력: data/alley.json(범위, 벽 색, 골목 가운데 선), data/alley_props.csv(큰 골목의 소품 자리. 나머지 골목은 규칙으로 고름), data/zone.json, data/graybox_floors.csv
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


def polys(shape):
    return [g for g in getattr(shape, "geoms", [shape]) if g.geom_type == "Polygon"]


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
routes = json.load(open("game/data/route.json"))
stairs = [LineString([p[:2] for p in r["pts"][:40]]) for r in routes["routes"] if r["kind"] == "stair"]


def compass(n):
    return ("E" if n[0] > 0 else "W") if abs(n[0]) > abs(n[1]) else ("N" if n[1] > 0 else "S")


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
        a, b = (a[0] - d[0] * 0.015, a[1] - d[1] * 0.015), (b[0] + d[0] * 0.015, b[1] + d[1] * 0.015)  # 모서리에 틈이 없게
        ground = max(g1(a), g1(b))
        levels = [z for z in np.arange(top, base, -STOREY)[::-1] if z > ground + 1.0]
        eave = next(z for z in levels if z > ground + 2.75)
        facing = abs(normal[0]) > 0.7
        out = conf["overhang"].get(name, {}).get(compass(normal), 0) if seg.length > 2 else 0
        doors = []  # 계단실로 들어가는 문. 회색 상자 벽에 이미 뚫려 있다.
        for way in stairs:
            hit = way.intersection(LineString([a, b]))
            if not hit.is_empty:
                doors.append(LineString([a, b]).project(hit.centroid))
        doors = [(max(0, v - 0.62), min(seg.length, v + 0.62)) for v in doors]
        steps = max(1, round(seg.length / 2))
        whole = math.dist(a, b)
        spots = sorted({whole * i / steps for i in range(steps + 1)} | {round(v, 3) for door in doors for v in door})
        for s0, s1 in zip(spots, spots[1:]):  # 조명이 닿는 조각 수를 줄이려고 나눈다
            c, e = [(a[0] + d[0] * v, a[1] + d[1] * v) for v in (s0, s1)]
            part = Part("wall")
            foot = min(g1(c), g1(e))
            inside = any(u - 0.01 <= s0 and s1 <= v + 0.01 for u, v in doors)
            if inside:
                block(part, c, e, normal, 0.05, foot + 2.2, foot + 2.34, [v * 0.6 for v in tint])
            panel(part, c, e, foot + 2.25 if inside else foot - 0.3, eave if out else top, normal, tint)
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
        faces.append(dict(id=name, a=a, b=b, d=d, n=normal, out=out, eave=float(eave), levels=[float(z) for z in levels], top=top, side="W" if normal[0] > 0 else "E", facing=facing, doors=doors, length=seg.length))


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


# 골목 위를 건너는 위층 연결. 회색 상자의 통로를 벽 재질로 감싼다.
for r in routes["routes"]:
    if r["kind"] != "link":
        continue
    z = r["pts"][0][2]
    walk = LineString([p[:2] for p in r["pts"]])
    for shape in polys(walk.buffer(0.64, cap_style="flat").difference(city.buffer(0.02)).intersection(region)):
        if shape.area < 0.3:
            continue
        covers.append((shape, z - 0.25, z + 1.1))
        part = Part("wall")
        ring = list(shapely.geometry.polygon.orient(shape, 1).exterior.coords)
        for a, b in zip(ring, ring[1:]):
            length = math.dist(a, b)
            if length > 0.05:
                panel(part, a, b, z - 0.25, z + 1.04, ((b[1] - a[1]) / length, (a[0] - b[0]) / length), [0.6, 0.6, 0.57])
        for t in shapely.constrained_delaunay_triangles(shape).geoms:
            p, q, r3 = list(shapely.geometry.polygon.orient(t, 1).exterior.coords)[:3]
            flat(part, [p, q, r3, r3], z - 0.25, False, [0.5, 0.5, 0.48])
        part.close()


def spot(face, s):
    return face["a"][0] + face["d"][0] * s, face["a"][1] + face["d"][1] * s


def covered(face, s, z):
    return any(shape.distance(Point(spot(face, s))) < 0.9 and low - 1.6 < z < high for shape, low, high in covers)


# --- 소품 자리 ------------------------------------------------------------
size = {r["이름"]: (float(r["폭_m"]), float(r["깊이_m"]), r["부딪힘"] == "예") for r in csv.DictReader(open("data/props.csv", encoding="utf-8-sig"))}
size |= {"crate": (0.85, 0.52, True), "planks": (1.1, 0.42, True)}
placed, solids = [], []


def face_at(side, y):
    return next((f for f in faces if f["side"] == side and f["facing"] and f["a"][0] > 96.5 and min(f["a"][1], f["b"][1]) <= y <= max(f["a"][1], f["b"][1])), None)


def put(prop, face, s, z, out=0.0, solid=None, floor=False):
    """face의 왼쪽 끝에서 s만큼 떨어진 벽에 놓는다. floor면 원점이 가운데인 바닥 소품이다."""
    x, y = spot(face, s)
    n, d = face["n"], face["d"]
    width, depth, hard = size[prop]
    at = (x + n[0] * (0.005 + out), y + n[1] * (0.005 + out))
    placed.append({"prop": prop, "at": [round(v, 3) for v in godot(*at, z)], "yaw": round(math.degrees(math.atan2(n[0], -n[1])), 2)})
    if hard if solid is None else solid:
        w, e = width / 2, depth
        if floor:
            at = (at[0] - n[0] * depth / 2, at[1] - n[1] * depth / 2)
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
    along = (y - face["a"][1]) / face["d"][1]
    put(r["소품"], face, along, foot + float(r["높이"]), (depth / 2 + 0.05) if floor_prop and centre else 0.0, floor=centre)

# 나머지 골목의 1층: 문, 배관, 상자류를 번갈아 놓는다. 사진에서 본 물건을 쓰지만 자리는 지어낸 것이다.
hand = [face_at(s, y) for s, y in (("W", 134), ("W", 145), ("W", 150.5), ("E", 137), ("E", 145))]
DOORS = [("gate_slat", 3), ("gate_scissor", 3), ("shutter", 2), ("door_sheet", 4)]
PIPES = [("pipe_soil", 4), ("pipe_bundle", 2), ("pipe_soil_branch", 2), (None, 2)]
WALLS = [("window_steel", 4), ("meter_board", 2), ("switch_boxes", 2), ("fan_exhaust", 1), ("pipe_meters", 1), ("mailboxes", 1), ("sign_s_repair", 1), ("sign_s_candy", 1), (None, 3)]
FLOOR = ["tub_blue", "barrel_red", "water_cans", "plant_pot", "basket_pile"]
RAISE = {"window_steel": 1.15, "meter_board": 1.35, "switch_boxes": 1.35, "fan_exhaust": 2.2, "pipe_meters": 0.5, "mailboxes": 1.05, "sign_s_repair": 1.45, "sign_s_candy": 1.45}
SIGN_V = ["sign_v_dentist", "sign_v_bones", "sign_v_clinic", "sign_v_barber"]
SIGN_H = ["sign_h_dentist", "sign_h_clinic", "sign_h_fish", "sign_h_metal"]
lanes = {k: LineString(v) for k, v in conf["lanes"].items()}
new_lanes = unary_union([v for k, v in lanes.items() if k != "큰 골목"])


def pick(options):
    weight = np.array([w for _, w in options], float)
    return options[rng.choice(len(options), p=weight / weight.sum())][0]


def gap(face, s, extra=None):
    """벽 앞에 사람이 지나갈 폭이 얼마나 남는지."""
    things = [p for *_, p in solids] + ([extra] if extra is not None else [])
    here = unary_union([city] + things)
    best = 9.0
    for v in (s - 0.35, s, s + 0.35):
        x, y = spot(face, v)
        ray = LineString([(x, y), (x + face["n"][0] * 3, y + face["n"][1] * 3)]).difference(here)
        best = min(best, max((g.length for g in getattr(ray, "geoms", [ray])), default=0))
    return best


lit = []
for f in faces:
    if any(f is h for h in hand) or f["length"] < 1.0:
        continue
    middle = Point(spot(f, f["length"] / 2))
    if new_lanes.distance(middle) > 1.6:
        continue
    s, turn, floor_wait = 0.25, int(rng.integers(0, 3)), 1
    while s < f["length"] - 0.3:
        prop = pick([DOORS, PIPES, WALLS][turn % 3])
        turn += 1
        if prop is None:
            s += rng.uniform(0.4, 1.0)
            continue
        width = size[prop][0]
        door = next((u for u in f["doors"] if s < u[1] + 0.12 and s + width > u[0] - 0.12), None)
        if door:
            s = door[1] + 0.15
            continue
        if s + width > f["length"] - 0.12:
            s += 0.4
            if turn > 60:
                break
            continue
        at = s + width / 2
        x, y = spot(f, at)
        foot = g1((x + f["n"][0] * 0.3, y + f["n"][1] * 0.3))
        put(prop, f, at, foot + RAISE.get(prop, 0))
        if prop in ("gate_slat", "gate_scissor", "shutter", "door_sheet"):
            over, roll = foot + 2.45, rng.random()
            clear = f["eave"] - foot
            if prop != "shutter" and roll < 0.4:
                put("awning_zinc" if roll < 0.25 else "awning_bent", f, at, over, solid=False)
            elif prop != "shutter" and roll < 0.75 and clear > 3.3:
                put(str(rng.choice(SIGN_H)), f, at, over)
            if all(math.dist((x, y), q) > 4.6 for q in lit):
                put("lamp_tube", f, min(f["length"] - 0.66, at + width / 2 + 0.1), foot + 2.38, 0.02)
                lit.append((x, y))
            elif rng.random() < 0.5 and s + width + 0.2 < f["length"]:
                put(str(rng.choice(SIGN_V)), f, s + width + 0.12, foot + 2.15)
        elif prop in ("window_steel", "switch_boxes") and rng.random() < 0.35:
            put("cable_coil", f, at, foot + 2.7)
        floor_wait -= 1
        if floor_wait <= 0 and prop.startswith(("pipe", "window", "meter", "sign", "fan")):
            thing = str(rng.choice(FLOOR))
            w, depth, _ = size[thing]
            reach = max(at, w / 2 + 0.1)
            x, y = spot(f, reach)
            back = size[prop][1] if prop.startswith("pipe") else 0.0
            n, d = f["n"], f["d"]
            shape = Polygon([(x + d[0] * u * w / 2 + n[0] * v, y + d[1] * u * w / 2 + n[1] * v) for u, v in ((-1, 0), (1, 0), (1, depth + back + 0.05), (-1, depth + back + 0.05))])
            if gap(f, reach, shape) > 0.82 and all(shape.distance(LineString([spot(f, u), spot(f, v)])) > 0.3 for u, v in f["doors"]):
                put(thing, f, reach, foot, depth / 2 + back + 0.04, True, True)
                floor_wait = 3
        s += width + rng.uniform(0.06, 0.35)

# 위층: 창, 철창, 에어컨, 배관, 빨래. 사진처럼 빽빽하게 두되 자리는 지어낸 것이다.
everything = unary_union(list(lanes.values()))
for f in faces:
    if f["id"] not in conf["tint"] or f["length"] < 1.5 or everything.distance(Point(spot(f, f["length"] / 2))) > 2.2:
        continue
    out = f["out"]
    levels = [z for z in f["levels"] if z >= f["eave"] - 0.01]
    slots = np.arange(1.1, f["length"] - 0.9, 2.05)
    for i, z in enumerate(levels[:6]):
        for k, y in enumerate(slots):
            roll = rng.random()
            if covered(f, y, z + 0.9):
                continue
            if roll < 0.36:
                put("cage_window", f, y, z + 0.75, out)
            elif roll < 0.86:
                put("window_steel", f, y, z + 0.95, out)
            if roll > 0.6 and i < 5:
                put("ac_window" if roll < 0.9 else "ac_caged", f, y + 0.98, z + 0.9, out)
            if roll > 0.92 and i > 1:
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
bend = 0.05 * np.sin(gy * 2.1) + 0.06 * (low - 0.5)  # 물길은 골목 가운데를 조금씩 굽으며 흐른다
drain = nd.zoom(shapely.distance(everything, shapely.points(gx[::4, ::4] + bend[::4, ::4], gy[::4, ::4] + bend[::4, ::4])), 4, order=1)
drain = np.pad(drain, ((0, max(0, H - drain.shape[0])), (0, max(0, W - drain.shape[1]))), "edge")[:H, :W]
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
for _ in range(900):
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

# --- 전선 자리: 골목 폭의 비율(0 왼쪽 벽, 1 오른쪽 벽)과 땅에서의 높이 -------------------


def across(lane, s, t):
    s = min(max(s, 0), lane.length)
    p, q = lane.interpolate(max(0, s - 0.2)), lane.interpolate(min(lane.length, s + 0.2))
    length = p.distance(q)
    d = ((q.x - p.x) / length, (q.y - p.y) / length)
    c = lane.interpolate(s)
    line = LineString([(c.x - d[1] * 1.35, c.y + d[0] * 1.35), (c.x + d[1] * 1.35, c.y - d[0] * 1.35)])
    line = line.difference(city)
    near = min(getattr(line, "geoms", [line]), key=lambda g: g.distance(c))
    (x0, y0), (x1, y1) = near.coords[0], near.coords[-1]
    return x0 + (x1 - x0) * t, y0 + (y1 - y0) * t


def hang(lane, s, t, z):
    p = across(lane, s, t)
    return [round(v, 3) for v in godot(*p, g1(p) + z)]


cables, hoses, bars, sheets = [], [], [], []
CLOTH = [[0.62, 0.64, 0.58], [0.30, 0.36, 0.44], [0.50, 0.47, 0.42], [0.36, 0.42, 0.36]]
for number, lane in enumerate(lanes.values()):
    heavy = [0.7, 0.3, 0.66, 0.35][number % 4]  # 굵은 다발이 몰리는 쪽
    light = 1 - heavy
    span = np.linspace(0, lane.length, max(2, round(lane.length / 3)) + 1)
    for a, b in zip(span, span[1:]):
        cables.append([hang(lane, a, heavy, 2.95), hang(lane, b, heavy, 2.95), 38 if number == 0 else int(rng.integers(20, 36)), 0.18, 0.42])
        side = 0.87 if heavy > 0.5 else 0.13
        cables.append([hang(lane, a, side, 2.65), hang(lane, b, side, 2.68), 14, 0.09, 0.22])
        cables.append([hang(lane, a + 1, light, 3.05), hang(lane, b + 1, light, 3.0), 10, 0.1, 0.25])
    for i, s in enumerate(np.arange(0.8, lane.length - 0.8, 1.2)):
        cables.append([hang(lane, s, 0.02, 2.6 + 0.12 * (i % 4)), hang(lane, s + 0.6 * (-1) ** i, 0.98, 2.75 + 0.1 * (i % 3)), 6, 0.12, 0.18])
    for k in range(4):
        hoses.append([hang(lane, s, 0.42 + 0.05 * k, 3.05 - 0.08 * (i % 2)) for i, s in enumerate(np.arange(0, lane.length, 2.1))])
    for s in np.arange(1.5, lane.length - 0.5, 3.3):
        z = float(rng.uniform(2.6, 3.0))
        bars.append([hang(lane, s, 0.0, z), hang(lane, s + 0.1, 1.0, z + 0.05)])
    if number:
        for s in np.arange(float(rng.uniform(1.5, 3)), lane.length - 2, 5.5):  # 머리 위에 걸친 천막과 비닐
            e = s + float(rng.uniform(1.2, 1.8))
            sheets.append({"corners": [hang(lane, s, 0.1, 2.85), hang(lane, s - 0.1, 0.92, 2.75), hang(lane, e, 0.95, 2.85), hang(lane, e + 0.1, 0.1, 3.0)], "color": CLOTH[int(rng.integers(0, 4))], "sag": 0.22})
    else:
        for s, e, l0, l1, k in ((9.8, 11.3, 0.12, 0.92, 0), (14.4, 15.8, 0.3, 0.98, 1), (5.2, 6.6, 0.45, 0.98, 2)):
            sheets.append({"corners": [hang(lane, s, l0, 2.8), hang(lane, s - 0.2, l1, 2.6), hang(lane, e, l1, 2.7), hang(lane, e + 0.1, l0, 3.0)], "color": CLOTH[k], "sag": 0.25})

# --- 걷는 길: 소품을 피해 지나갈 수 있는지 -----------------------------------------
STEP = 0.05
GX, GY = RX + 0.5, RY + 0.5
px, py = np.meshgrid(np.arange(GX, RX1 - 0.5, STEP), np.arange(GY, RY1 - 0.5, STEP))
blocked = unary_union([city] + [p for *_, p in solids])
near = shapely.distance(blocked, shapely.points(px, py))
cost = np.where(near > 0.27, 1 + 0.3 / near.clip(0.2), -1)


def track(p, q):
    ends = [np.unravel_index(np.argmin(np.where(cost > 0, np.hypot(px - e[0], py - e[1]), 99)), cost.shape) for e in (p, q)]
    cells = route_through_array(cost, *ends, fully_connected=True)[0]
    narrow = min(cells, key=lambda k: near[k])
    line = LineString([(px[k], py[k]) for k in cells]).simplify(0.03).segmentize(0.8)
    return line, near[narrow] * 2, (px[narrow].round(1), py[narrow].round(1))


routes["routes"] = [r for r in routes["routes"] if not r["id"].startswith("A0")]
for i, (name, lane) in enumerate(lanes.items()):
    line, width, where = track(lane.coords[0], lane.coords[-1])
    print(name, "가장 좁은 곳", round(width, 2), "m", where, "길이", round(line.length, 1))
    assert line.length < lane.length * 1.25, ("골목이 막혀 돌아감", name)
    routes["routes"].append({"id": f"A0{i + 1}", "kind": "alley", "pts": [[round(x, 3), round(y, 3), round(g1((x, y)), 3)] for x, y in line.coords]})
frame, tight = box(GX, GY, RX1 - 0.5, RY1 - 0.5), unary_union([p for *_, p in solids]).buffer(0.26)
for r in routes["routes"]:  # 성채 전체를 도는 길이 소품에 걸리면 만든 골목 안에서만 비켜 가게 한다
    if r["kind"] != "alley" or r["id"].startswith("A0"):
        continue
    pts, i = r["pts"], 0
    while i < len(pts):
        j = i
        while j < len(pts) and frame.contains(Point(pts[j][:2])):
            j += 1
        if j - i > 1 and LineString([p[:2] for p in pts[i:j]]).intersects(tight):
            new = track(pts[i], pts[j - 1])[0].coords
            pts[i:j] = [[round(x, 3), round(y, 3), round(g1((x, y)), 3)] for x, y in new]
            j = i + len(new)
        i = max(j, i + 1)
json.dump(routes, open("game/data/route.json", "w"), ensure_ascii=False)

np.array([v for b in buffer for v in b], "<f4").tofile("game/data/alley.bin")
json.dump({"parts": parts, "props": placed, "cables": cables, "hoses": hoses, "sheets": sheets, "bars": bars}, open("game/data/alley.json", "w"))
print("벽면", len(faces), "소품", len(placed), "조명", sum(p["prop"] == "lamp_tube" for p in placed), "조각", len(parts), "삼각형", sum(len(b) for b in buffer) // 3)
