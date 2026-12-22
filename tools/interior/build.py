"""계단실과 위층 복도에 문, 배관, 전선, 조명, 물건을 놓는다. tools/alley/build.py 다음에 실행한다.

입력: tools/graybox/work/rooms.json(plan.py가 만든 방 모양), game/data/route.json(걷는 길), data/props.csv와 props_indoor.csv(소품 크기)
결과: game/data/interior.json
이 건물들의 계단실 안을 찍은 사진은 아직 없다. 놓은 자리와 개수, 벽 색은 모두 추정이다(docs/crosscheck.md).
x는 동쪽, y는 북쪽(m). 한 층의 벽을 5cm 칸으로 나눠 아래(문 높이)와 위(문 위)를 따로 채운다.
"""
import csv
import json
import math

import numpy as np
import shapely
import shapely.affinity
import shapely.ops
from shapely import from_wkt
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import unary_union

d = json.load(open("tools/graybox/work/rooms.json"))
H, T, SL, SW, LA, LB, Z0 = (d[k] for k in ("H", "T", "SL", "SW", "LA", "LB", "Z0"))
houses = {k: {**v, **{n: from_wkt(v[n]) for n in ("shape", "landing", "shaft") if n in v}} for k, v in d["houses"].items()}
stairs = {k: h for k, h in houses.items() if "at" in h}
halls = [{**v, "area": from_wkt(v["area"]), "line": from_wkt(v["line"])} for v in d["halls"]]
bridges = [{**v, "area": from_wkt(v["area"])} for v in d["bridges"]]
routes = json.load(open("game/data/route.json"))["routes"]
size = {r["이름"]: (float(r["폭_m"]), float(r["깊이_m"])) for name in ("props", "props_indoor") for r in csv.DictReader(open(f"data/{name}.csv", encoding="utf-8-sig"))}
rng = np.random.default_rng(31)
CELL = 0.05
DOORS = ["home_door_wood", "home_door_iron", "home_door_paper"]
NOTES = ["sign_s_rubbish", "sign_s_keys", "sign_s_repair", "sign_s_rent"]
CORNER = ["water_cans", "plant_pot", "tub_blue", "barrel_red", "bin_broom", "gas_cylinder"]  # 원점이 가운데인 물건
ALONG = ["shoe_rack", "cartons_folded", "dustpan_mop", "shoe_rack"]  # 벽에 등을 대는 얕은 물건
# 벽 위쪽 색, 아래 띠 색, 띠 높이(추정)
PAINT = [([0.70, 0.70, 0.62], [0.20, 0.34, 0.29], 1.15), ([0.68, 0.71, 0.70], [0.22, 0.33, 0.42], 1.05), ([0.74, 0.69, 0.57], [0.42, 0.25, 0.19], 1.2),
         ([0.66, 0.70, 0.64], [0.33, 0.42, 0.32], 1.1), ([0.71, 0.70, 0.66], [0.36, 0.35, 0.33], 1.25)]
props, cables, hoses, rooms = [], [], [], []
godot = lambda x, y, z: [round(float(v), 3) for v in (x - 90, z, -(y - 150))]
level = lambda l: Z0 + l * H


def foot(k, l):
    return stairs[k]["floor"] if l == stairs[k]["first"] else level(l)


def local(k, u, v):
    """계단실 좌표: u는 층계참에서 계단 안쪽으로, v는 가로."""
    a, x, y = stairs[k]["at"]
    a, u = math.radians(a), u - SL / 2
    return x + u * math.cos(a) - v * math.sin(a), y + u * math.sin(a) + v * math.cos(a)


def quad(k, u0, u1, v0, v1):
    return Polygon([local(k, *c) for c in ((u0, v0), (u1, v0), (u1, v1), (u0, v1))])


def polys(shape):
    return [g for g in getattr(shape, "geoms", [shape]) if g.geom_type == "Polygon" and g.area > 0.05]


def lines(shape):
    return [g for g in getattr(shape, "geoms", [shape]) if g.geom_type == "LineString" and g.length > 0.3]


class Wall:
    """방 안을 바라보는 벽 한 장."""

    def __init__(self, a, b, floor, cavity, solid):
        self.a, self.length = np.array(a), math.dist(a, b)
        self.d = (np.array(b) - a) / self.length
        self.n = np.array([-self.d[1], self.d[0]])
        s = (np.arange(int(self.length / CELL)) + 0.5) * CELL
        at = lambda out: shapely.points(self.a + s[:, None] * self.d + self.n * out)
        wall = shapely.contains(solid, at(-0.08)) & ~shapely.contains(cavity, at(-0.08)) & shapely.contains(floor, at(0.12))
        self.low, self.high = wall.copy(), wall.copy()
        # 문 뒤에는 집이 들어갈 자리가 있어야 한다
        self.home = wall & shapely.contains(solid, at(-1.3)) & ~shapely.intersects(cavity, at(-0.6)) & ~shapely.intersects(cavity, at(-1.3))

    def at(self, s, out=0.0):
        return self.a + self.d * s + self.n * out

    def spots(self, free, width):
        """폭 width가 들어가는 가운데 자리들."""
        need = math.ceil(width / CELL)
        if len(free) < need:
            return np.array([])
        run = np.convolve(free.astype(int), np.ones(need, int), "valid")
        return (np.nonzero(run == need)[0] + need / 2) * CELL

    def fill(self, s, width, low=True, high=True):
        i, j = max(0, round((s - width / 2) / CELL)), round((s + width / 2) / CELL)
        if low:
            self.low[i:j] = False
        if high:
            self.high[i:j] = False

    def front(self, s, width, reach):
        return Polygon([self.at(s - width / 2), self.at(s + width / 2), self.at(s + width / 2, reach), self.at(s - width / 2, reach)])


def put(prop, wall, s, z, out=0.004):
    x, y = wall.at(s, out)
    props.append({"prop": prop, "at": godot(x, y, z), "yaw": round(math.degrees(math.atan2(wall.n[0], -wall.n[1])), 2)})


def nearest(walls, free, width, p, reach=9.0):
    """점 p에서 가장 가까운 빈 벽."""
    found = [(Point(w.at(s)).distance(Point(p)), i, s) for i, w in enumerate(walls) for s in w.spots(getattr(w, free) if isinstance(free, str) else free(w), width)]
    best = min(found, default=None)
    return (walls[best[1]], best[2]) if best and best[0] < reach else None


def ceiling_lines(line, inside, top):
    """복도 천장을 따라가는 전선 다발과 관."""
    for side, kind in ((0.40, "cable"), (0.30, "cable"), (-0.42, "pipe"), (-0.36, "pipe")):
        for piece in lines(line.offset_curve(side, join_style="mitre").intersection(inside.buffer(0.15))):
            c = list(piece.simplify(0.04).segmentize(2.4).coords)
            for i, end in ((0, c[0]), (len(c), c[-1])):  # 끝이 허공에 매달리지 않게 가까운 벽 속으로 넣는다
                wall = inside.boundary.interpolate(inside.boundary.project(Point(end)))
                far = wall.distance(Point(end))
                if inside.contains(Point(end)) and far > 0.02:
                    c.insert(i, tuple(end[j] + (wall.coords[0][j] - end[j]) * (far + 0.06) / far for j in (0, 1)))
            if kind == "cable":
                for a, b in zip(c, c[1:]):
                    cables.append([godot(*a, top - 0.1), godot(*b, top - 0.1), int(rng.integers(5, 10)), 0.045, 0.05])
            else:
                dense = LineString(c).segmentize(0.4).coords
                hoses.append([[godot(*p, top - 0.055) for p in dense], 0.021 if side < -0.4 else 0.013, [0.16, 0.10, 0.065] if side < -0.4 else [0.20, 0.21, 0.20]])


def furnish(floor, cavity, z, top, landings, corridor, street):
    solid = unary_union([h["shape"] for h in houses.values() if h["top"] * H + Z0 > z + 1])
    ways = unary_union([LineString([p[:2] for p in part]) for r in routes if r["kind"] != "alley" for part in runs(r["pts"], z)] or [Point(0, 0)])
    walls = []
    for shape in polys(cavity.buffer(0.01, join_style="mitre").buffer(-0.01, join_style="mitre").simplify(0.015)):
        shape = shapely.geometry.polygon.orient(shape, 1)
        for ring in (shape.exterior, *shape.interiors):
            c = list(ring.coords)
            walls += [Wall(a, b, floor, cavity, solid) for a, b in zip(c, c[1:]) if math.dist(a, b) > 0.3]
    # 계단실을 오르내리는 배관과 전선 다발은 모든 층에서 같은 자리에 둔다
    for k in landings:
        for v, kind in ((-1, "pipe"), (1, "cable")):
            p = local(k, 0.6, v * SW / 2)
            hit = nearest(walls, "low", 0.2, p, 0.3)
            if not hit:
                continue
            w, s = hit
            s = float(np.clip(np.dot(np.array(p) - w.a, w.d), 0.1, w.length - 0.1))
            if kind == "pipe":
                put("pipe_soil", w, s, top + T - 2.7)
            else:
                x, y = w.at(s, 0.06)
                cables.append([godot(x, y, z - 0.05), godot(x, y, top + 0.05), 14, 0.035, 0.0])
            w.fill(s, 0.3)
    fronts = []
    for w in walls:  # 집 문
        near = min((Point(w.at(w.length / 2)).distance(stairs[k]["landing"]) for k in landings), default=9)
        while len(spots := w.spots(w.low & w.home, 1.06)):
            s = spots[0] + min(rng.uniform(0, 0.5), spots[-1] - spots[0]) if spots[-1] - spots[0] > 0.6 else (spots[0] + spots[-1]) / 2
            if not len(w.spots(w.low & w.home, 1.06)) or np.min(np.abs(spots - s)) > CELL:
                s = spots[0]
            put(DOORS[int(rng.choice(3, p=[0.45, 0.33, 0.22]))], w, s, z)
            w.fill(s, 1.06, high=False)
            fronts.append(w.front(s, 0.9, 0.55))
            roll = rng.random()
            beside, wide = ("shrine_door", 0.36) if roll < 0.35 else ("slippers", 0.56) if roll < 0.7 else (None, 0)
            side = [t for t in w.spots(w.low, wide) if abs(t - s) < 0.9] if beside else []  # 문 옆 바닥의 작은 신단이나 신발
            if side:
                put(beside, w, side[0], z)
                w.fill(side[0], wide, high=False)
            low, high = int(max(0, (s - 0.5 - rng.uniform(0.5, 1.3)) / CELL)), int((s + 0.5 + rng.uniform(0.5, 1.3)) / CELL)
            w.home[low:high] = False
    for k in landings:  # 층 번호판
        hit = nearest(walls, "low", 0.4, local(k, 0.2, -SW / 2))
        number = round((top + T - Z0) / H) - 1 - stairs[k]["first"]
        if hit:
            put(f"plate_{min(13, number)}", *hit, z + 1.75)
            hit[0].fill(hit[1], 0.4, high=False)
    # 조명: 층계참마다 하나, 복도는 약 3.5m마다 하나. 가끔 꺼진 곳을 둔다
    spots = [stairs[k]["landing"].centroid.coords[0] for k in landings]
    for line in corridor:
        for s in np.arange(1.8, line.length, 3.4):
            p = line.interpolate(s)
            if all(math.dist(p.coords[0], q) > 2.9 for q in spots) and cavity.intersection(solid).buffer(-0.3).contains(p):
                spots.append(p.coords[0])
    for i, p in enumerate(spots):
        tube = nearest(walls, "high", 1.34, p, 1.6) if rng.random() < 0.45 or i == 0 and street else None
        if tube:
            put("lamp_tube", *tube, top - 0.24)
            tube[0].fill(tube[1], 1.34, low=False)
        else:
            props.append({"prop": "lamp_bulb", "at": godot(*p, top), "yaw": round(float(rng.uniform(0, 360)), 1)})
    centre = spots[0]
    wanted = [("meter_board", 1.02, 1.15), ("mailboxes", 1.04, 1.05)] if street else []
    if rng.random() < 0.45:
        wanted.append(("switch_boxes", 0.78, 0.95))
    if rng.random() < 0.4:
        wanted.append(("umbrella_hooks", 0.65, 1.5))
    wanted += [(NOTES[int(i)], 0.62, 1.45) for i in rng.permutation(4)[: int(rng.integers(0, 3))]]
    for prop, width, height in wanted:
        hit = nearest(walls, lambda w: w.low & w.high, width, centre, 6)
        if hit and height + 0.6 < top - z:
            put(prop, *hit, z + height)
            hit[0].fill(hit[1], width)
    clear = unary_union([ways.buffer(0.28), *fronts])
    count, last = 0, None
    limit = 2 + 2 * len(corridor)
    for w in [walls[int(i)] for i in rng.permutation(len(walls))] * 2:  # 걷는 길과 문 앞을 비우고 남는 벽가의 물건
        along = rng.random() < 0.6
        prop = str(rng.choice(ALONG if along else CORNER))
        width, depth = size[prop]
        ok = [s for s in w.spots(w.low, width + 0.04) if (f := w.front(s, width, depth)).within(floor.buffer(0.02)) and not f.intersects(clear)]
        if ok and count < limit and prop != last:
            put(prop, w, ok[0], z, 0.004 if along else depth / 2 + 0.01)
            w.fill(ok[0], width, high=False)
            clear = clear.union(w.front(ok[0], width, depth))
            count, last = count + 1, prop
    for line in corridor:  # 복도를 가로지른 빨랫줄
        for s in np.arange(3.6, line.length - 1, 6.8):
            p, q = line.interpolate(s - 0.2), line.interpolate(s + 0.2)
            across = shapely.affinity.rotate(LineString([p, q]), 90, line.interpolate(s))
            yaw = math.degrees(math.atan2(q.x - p.x, -(q.y - p.y)))
            room = shapely.affinity.scale(across, 2.6, 2.6).buffer(0.2, cap_style="flat")
            if p.distance(q) > 0.39 and cavity.intersection(solid).buffer(0.02).contains(room):
                props.append({"prop": "laundry_across", "at": godot(*line.interpolate(s).coords[0], z + 2.3), "yaw": round(yaw, 2)})
    for line in corridor:
        ceiling_lines(line, cavity, top)
    for shape in polys(cavity.intersection(solid)):
        rooms.append({"low": z - 0.3, "high": top + 0.25, "poly": [[round(x - 90, 2), round(150 - y, 2)] for x, y in shape.simplify(0.05).exterior.coords[:-1]]})


def runs(pts, z):
    """길에서 이 층 높이에 있는 구간."""
    out, now = [], []
    for p in pts:
        if abs(p[2] - z) < 0.8:
            now.append(p)
        else:
            out.append(now)
            now = []
    return [r for r in (*out, now) if len(r) > 1]


for k, h in stairs.items():  # 땅에서 들어오는 층
    z = h["floor"]
    enter = from_wkt(h["enter"]["area"]).intersection(h["shape"])
    line = from_wkt(h["enter"]["line"])
    flat = shapely.ops.substring(line, 0, min(0.65, h["enter"]["door"] * 0.4)).buffer(0.6)  # 이 뒤로는 골목 높이까지 비탈이다
    furnish(unary_union([h["landing"], quad(k, 0, LA, -SW / 2, SW / 2), enter.intersection(flat)]), unary_union([h["landing"], h["shaft"], enter]).buffer(0), z, level(h["first"] + 1) - T, [k], [], True)
for l in range(min(h["first"] for h in stairs.values()) + 1, max(h["top"] for h in stairs.values())):
    here = [k for k, h in stairs.items() if h["first"] < l < h["top"]]
    lanes = [v for v in halls if v["level"] == l]
    floor = unary_union([stairs[k]["landing"] for k in here] + [quad(k, 0, LA, -SW / 2, SW / 2) for k in here] + [v["area"] for v in lanes])
    cavity = unary_union([floor] + [stairs[k]["shaft"] for k in here] + [b["area"] for b in bridges if b["level"] == l])
    for shape in polys(cavity.buffer(0.005).buffer(-0.005)):
        near = shape.buffer(0.02)
        furnish(floor.intersection(near), shape, level(l), level(l + 1) - T, [k for k in here if stairs[k]["landing"].intersects(shape)], [v["line"] for v in lanes if v["line"].intersects(shape)], False)

for k, h in stairs.items():  # 계단 옆벽의 손잡이
    for l in range(h["first"], h["top"]):
        z, up = foot(k, l), level(l + 1)
        for v, z0, z1 in ((-1, z, (z + up) / 2), (1, up, (z + up) / 2)):
            rail = lambda t, out: godot(*local(k, LA + 0.05 + (SL - LB - LA - 0.1) * t, v * (SW / 2 - out)), z0 + (z1 - z0) * t + 0.86)
            hoses.append([[rail(t, 0.06) for t in np.linspace(0, 1, 6)], 0.017, [0.10, 0.17, 0.14] if sum(map(ord, k)) % 2 else [0.17, 0.10, 0.07]])
            for t in (0.06, 0.5, 0.94):
                a, b = rail(t, 0.0), rail(t, 0.06)
                hoses.append([[[a[0], a[1] - 0.06, a[2]], [b[0], b[1], b[2]]], 0.008, [0.12, 0.10, 0.09]])

paint = {k: PAINT[sum(map(ord, k)) * 3 % len(PAINT)] for k in houses}
json.dump({"props": props, "cables": cables, "hoses": hoses, "rooms": rooms, "paint": paint}, open("game/data/interior.json", "w"), separators=(",", ":"))
count = lambda *names: sum(p["prop"].startswith(names) for p in props)
print("계단실", len(stairs), "방", len(rooms), "소품", len(props), "문", count("home_door"), "조명", count("lamp"), "전선", len(cables), "관과 손잡이", len(hoses))
