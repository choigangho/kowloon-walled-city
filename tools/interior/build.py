"""계단실과 위층 복도에 문, 배관, 전선, 조명, 물건을 놓는다. tools/alley/build.py 다음에 실행한다.

입력: tools/graybox/work/rooms.json(plan.py가 만든 방 모양), game/data/route.json(걷는 길), data/props.csv, props_indoor.csv, props_rooms.csv(소품 크기)
결과: game/data/interior.json
이 건물들의 계단실 안을 찍은 사진은 아직 없다. 놓은 자리와 개수, 벽 색은 모두 추정이다(docs/crosscheck.md).
층과 방마다 이름으로 만든 난수를 따로 쓰므로 한 곳을 고쳐도 다른 방의 물건은 그대로다.
x는 동쪽, y는 북쪽(m). 한 층의 벽을 5cm 칸으로 나눠 아래(문 높이)와 위(문 위)를 따로 채운다.
"""
import csv
import json
import math
import zlib
from multiprocessing import get_context

import numpy as np
import shapely
import shapely.affinity
import shapely.ops
from shapely import from_wkt as read_wkt
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import unary_union


def from_wkt(text):
    """rooms.json은 0.1mm로 반올림되어 있어 얇은 모서리가 스스로 겹치는 도형이 있다. 그런 것만 바로잡는다."""
    g = read_wkt(text)
    return g if g.is_valid else g.buffer(0)


d = json.load(open("tools/graybox/work/rooms.json"))
H, T, SL, LA, LB, Z0 = (d[k] for k in ("H", "T", "SL", "LA", "LB", "Z0"))
houses = {k: {**v, **{n: from_wkt(v[n]) for n in ("shape", "landing", "shaft") if n in v}} for k, v in d["houses"].items()}
stairs = {k: h for k, h in houses.items() if "at" in h}
halls = [{**v, "area": from_wkt(v["area"]), "line": from_wkt(v["line"])} for v in d["halls"]]
bridges = [{**v, "area": from_wkt(v["area"])} for v in d["bridges"]]
routes = json.load(open("game/data/route.json"))["routes"]
table = [r for name in ("props", "props_indoor", "props_rooms") for r in csv.DictReader(open(f"data/{name}.csv", encoding="utf-8-sig"))]
usual = {r["이름"]: float(r["놓는 높이_m"] or 0) for r in table}
tall = {r["이름"]: float(r["높이_m"]) for r in table}
mount = {r["이름"]: r["붙는 곳"] for r in table}
size = {r["이름"]: (float(r["폭_m"]), float(r["깊이_m"])) for r in table}


def extent(name):
    """원점에서 잰 모델의 두 끝. 원점이 가운데에서 벗어난 소품이 있어 모델에서 직접 잰다."""
    data = json.load(open(f"game/props/{name}.gltf"))
    used = [data["accessors"][i] for i in {p["attributes"]["POSITION"] for m in data["meshes"] for p in m["primitives"]}]
    return np.min([v["min"] for v in used], 0), np.max([v["max"] for v in used], 0)


ends = {r["이름"]: extent(r["이름"]) for r in table}
back = {r["이름"]: -float(ends[r["이름"]][0][2]) for r in table if r["붙는 곳"] == "바닥"}
aside = {k: float(a[0] + b[0]) / 2 for k, (a, b) in ends.items()}  # 가운데가 원점에서 옆으로 벗어난 거리
rng = np.random.default_rng(31)
bounds = [shapely.box(min(p[0] for p in r["pts"]), min(p[1] for p in r["pts"]), max(p[0] for p in r["pts"]), max(p[1] for p in r["pts"])) for r in routes]
CELL = 0.05
DOORS = ["home_door_wood", "home_door_iron", "home_door_paper"]
NOTES = ["sign_s_rubbish", "sign_s_keys", "sign_s_repair", "sign_s_rent"]
CORNER = ["water_cans", "plant_pot", "tub_blue", "barrel_red", "bin_broom", "gas_cylinder"]  # 원점이 가운데인 물건
ALONG = ["shoe_rack", "cartons_folded", "dustpan_mop", "shoe_rack"]  # 벽에 등을 대는 얕은 물건
# 벽 위쪽 색, 아래 띠 색, 띠 높이(추정)
PAINT = [([0.70, 0.70, 0.62], [0.20, 0.34, 0.29], 1.15), ([0.68, 0.71, 0.70], [0.22, 0.33, 0.42], 1.05), ([0.74, 0.69, 0.57], [0.42, 0.25, 0.19], 1.2),
         ([0.66, 0.70, 0.64], [0.33, 0.42, 0.32], 1.1), ([0.71, 0.70, 0.66], [0.36, 0.35, 0.33], 1.25)]
homes = d["homes"]
for h in homes:
    h["room"] = from_wkt(h["room"])
props, cables, hoses, rooms = [], [], [], []


def seed(*name):
    """이 자리만의 난수로 바꾼다."""
    global rng
    rng = np.random.default_rng([31, zlib.crc32(repr(name).encode())])


def work(job):
    """한 층이나 방 하나를 채우고 거기서 나온 것만 돌려준다."""
    kept = (props, cables, hoses, rooms, visits, panes)
    for v in kept:
        v.clear()
    seed(job[1])
    more = job[0](*job[2])
    return [list(v) for v in kept], more


def together(jobs):
    """서로 영향을 주지 않는 일을 나눠 하고 차례대로 모은다."""
    kept = (props, cables, hoses, rooms, visits, panes)
    before = [list(v) for v in kept]
    with get_context("fork").Pool(4) as pool:
        done = pool.map(work, jobs, chunksize=4)
    for v, old, i in zip(kept, before, range(6)):
        v[:] = old
        for got, _ in done:
            v.extend(got[i])
    return [more for _, more in done]


visits, panes = [], []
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

    def __init__(self, a, b, floor, cavity, solid, behind=None):
        self.a, self.length = np.array(a), math.dist(a, b)
        self.d = (np.array(b) - a) / self.length
        self.n = np.array([-self.d[1], self.d[0]])
        s = (np.arange(int(self.length / CELL)) + 0.5) * CELL
        at = lambda out: shapely.points(self.a + s[:, None] * self.d + self.n * out)
        wall = shapely.contains(solid, at(-0.08)) & ~shapely.contains(cavity, at(-0.08)) & shapely.contains(floor, at(0.12))
        self.low, self.high = wall.copy(), wall.copy()
        # 문 뒤에는 집이 들어갈 자리가 있어야 한다
        behind = solid if behind is None else behind
        self.home = wall & shapely.contains(behind, at(-0.6)) & shapely.contains(behind, at(-1.3)) & ~shapely.intersects(cavity, at(-0.6)) & ~shapely.intersects(cavity, at(-1.3))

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


def room_for(wall, spots, width, depth, inside, taken):
    """spots 가운데 물건이 inside 안에 들어가고 taken에 닿지 않는 자리."""
    if not len(spots):
        return spots
    corners = [wall.a + (spots + i * width / 2)[:, None] * wall.d + wall.n * o for i, o in ((-1, 0), (1, 0), (1, depth), (-1, depth), (-1, 0))]
    shapes = shapely.polygons(np.stack(corners, 1))
    return spots[shapely.contains(inside, shapes) & ~shapely.intersects(taken, shapes)]


def put(prop, wall, s, z, out=0.004):
    x, y = wall.at(s, out)
    props.append({"prop": prop, "at": godot(x, y, z), "yaw": round(math.degrees(math.atan2(wall.n[0], -wall.n[1])), 2)})


def nearest(walls, free, width, p, reach=9.0):
    """점 p에서 가장 가까운 빈 벽."""
    best = None
    for i, w in enumerate(walls):
        s = w.spots(getattr(w, free) if isinstance(free, str) else free(w), width)
        if len(s):
            away = np.hypot(*(w.a + s[:, None] * w.d - p).T)
            j = int(away.argmin())
            if best is None or away[j] < best[0]:
                best = (away[j], i, s[j])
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
    here = cavity.buffer(3)
    solid = unary_union([h["shape"] for h in houses.values() if h["top"] * H + Z0 > z + 1 and h["shape"].intersects(here)])
    lived = [h for h in homes if abs(h["z"] - z) < 0.1 and h["house"] in {*landings, *(k for k in houses if corridor and houses[k]["shape"].intersects(cavity))}]
    behind = solid.difference(unary_union([h["room"].buffer(0.1) for h in lived])) if lived else solid  # 이미 집이 있는 쪽에는 닫힌 문을 달지 않는다
    ways = unary_union([LineString([p[:2] for p in part]) for r, reach in zip(routes, bounds) if r["kind"] not in ("alley", "home") and reach.intersects(here) for part in runs(r["pts"], z)] or [Point(0, 0)])
    walls = []
    for shape in polys(cavity.buffer(0.01, join_style="mitre").buffer(-0.01, join_style="mitre").simplify(0.015)):
        shape = shapely.geometry.polygon.orient(shape, 1)
        for ring in (shape.exterior, *shape.interiors):
            c = list(ring.coords)
            walls += [Wall(a, b, floor, cavity, solid, behind) for a, b in zip(c, c[1:]) if math.dist(a, b) > 0.3]
    fronts = []  # 문 앞은 비워 둔다
    for h in lived:  # 열린 집 문
        gate = np.array(h["origin"]) + np.array(h["d"]) * h["door"] - np.array(h["n"]) * 0.12
        w = min(walls, key=lambda w: LineString([w.a, w.at(w.length)]).distance(Point(gate)))
        s = float(np.dot(gate - w.a, w.d))
        if LineString([w.a, w.at(w.length)]).distance(Point(gate)) < 0.1:
            put(f"home_open_{h['kind']}", w, s, z)
            w.fill(s, 1.06, high=False)
            fronts.append(w.front(s, 1.0, 0.7))
            lo, hi = int(max(0, (s - 0.9) / CELL)), int((s + 0.9) / CELL)
            w.home[lo:hi] = False
    # 계단실을 오르내리는 배관과 전선 다발은 모든 층에서 같은 자리에 둔다
    for k in landings:
        for v, kind in ((-1, "pipe"), (1, "cable")):
            p = local(k, 0.6, v * stairs[k]["wide"] / 2)
            hit = nearest(walls, "low", 0.2, p, 0.3)
            if not hit:
                continue
            w, s = hit
            s = float(np.clip(np.dot(np.array(p) - w.a, w.d), 0.1, w.length - 0.1))
            if kind == "pipe" and stairs[k]["wide"] > 1.5:  # 좁은 계단에서는 굵은 관이 몸에 걸린다
                put("pipe_soil", w, s, top + T - 2.7)
            else:
                x, y = w.at(s, 0.06)
                cables.append([godot(x, y, z - 0.05), godot(x, y, top + 0.05), 14, 0.035, 0.0])
            w.fill(s, 0.3)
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
        hit = nearest(walls, "low", 0.4, local(k, 0.2, -stairs[k]["wide"] / 2))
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
    clear = unary_union([ways.buffer(0.34), *fronts])
    count, last, wide_floor = 0, None, floor.buffer(0.02)
    limit = 2 + 2 * len(corridor)
    for w in [walls[int(i)] for i in rng.permutation(len(walls))] * 2:  # 걷는 길과 문 앞을 비우고 남는 벽가의 물건
        along = rng.random() < 0.6
        prop = str(rng.choice(ALONG if along else CORNER))
        width, depth = size[prop]
        ok = room_for(w, w.spots(w.low, width + 0.04), width, depth, wide_floor, clear)
        if len(ok) and count < limit and prop != last:
            put(prop, w, ok[0], z, 0.004 if along else back[prop] + 0.01)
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


def entry(k):
    """땅에서 들어오는 층."""
    h, half = stairs[k], stairs[k]["wide"] / 2
    enter = from_wkt(h["enter"]["area"]).intersection(h["shape"])
    line = from_wkt(h["enter"]["line"])
    flat = shapely.ops.substring(line, 0, min(0.65, h["enter"]["door"] * 0.4)).buffer(0.6)  # 이 뒤로는 골목 높이까지 비탈이다
    furnish(unary_union([h["landing"], quad(k, 0, LA, -half, half), enter.intersection(flat)]), unary_union([h["landing"], h["shaft"], enter]).buffer(0), h["floor"], level(h["first"] + 1) - T, [k], [], True)


for h in homes:
    seed("문", h["house"], h["level"], h["origin"])
    h["kind"] = ["wood", "iron", "paper"][int(rng.choice(3, p=[0.45, 0.33, 0.22]))]
jobs = [(entry, ("입구", k), (k,)) for k in stairs]
for l in range(min(h["first"] for h in stairs.values()) + 1, max(h["top"] for h in stairs.values())):
    here = [k for k, h in stairs.items() if h["first"] < l < h["top"]]
    lanes = [v for v in halls if v["level"] == l]
    floor = unary_union([stairs[k]["landing"] for k in here] + [quad(k, 0, LA, -stairs[k]["wide"] / 2, stairs[k]["wide"] / 2) for k in here] + [v["area"] for v in lanes])
    cavity = unary_union([floor] + [stairs[k]["shaft"] for k in here] + [b["area"] for b in bridges if b["level"] == l])
    for shape in polys(cavity.buffer(0.005).buffer(-0.005)):
        near = shape.buffer(0.02)
        inside = [k for k in here if stairs[k]["landing"].intersects(shape)]
        jobs.append((furnish, ("층", l, inside), (floor.intersection(near), shape, level(l), level(l + 1) - T, inside, [v["line"] for v in lanes if v["line"].intersects(shape)], False)))
together(jobs)

# --- 집, 작은 공장, 가게 ------------------------------------------------------
# 물건의 종류는 사진과 단면도 설명을 따르고(data/props_indoor.csv의 근거), 어느 집이 무엇이었는지는 지어낸 것이다.
HOME = ["bed_bunk", "kitchen_counter", "tv_drawers", "table_meal", "wardrobe", "altar_home", "clock_calendar", "clothes_rail", "shoe_rack", "carton_stack", "gas_cylinder", "water_cans", "slippers"]
USES = {
    "집": HOME, "집2": ["kitchen_counter", "bed_bunk", "wardrobe", "table_meal", "altar_home", "tv_drawers", "clothes_rail", "clock_calendar", "sack_stack", "plant_pot"],
    "사탕": ["bench_candy", "sack_stack", "tray_rack", "crates_basins", "switchboard", "carton_stack", "water_cans", "clock_calendar", "tub_blue"],
    "만두": ["bench_dumpling", "mill_wet", "pots_burner", "cold_store", "tray_rack", "sack_stack", "crates_basins", "shelf_kitchen", "altar_home", "gas_cylinder", "tub_blue"],
    "국수": ["noodle_machine", "bench_noodle", "noodle_rack", "pots_burner", "noodle_rack", "sack_stack", "switchboard", "crates_basins", "altar_home", "barrel_red"],
    "플라스틱": ["press_plastic", "switchboard", "carton_stack", "sack_stack", "crates_basins", "clothes_rail", "carton_stack", "clock_calendar"],
    "치과": ["dentist_chair", "dentist_unit", "denture_case", "medicine_drawers", "clock_calendar", "fan_desk", "altar_home"],
    "마작": ["mahjong_table", "tv_drawers", "altar_home", "clock_calendar", "fan_desk", "carton_stack"],
    "가게": ["shop_shelves", "counter_glass", "shop_shelves", "medicine_drawers", "cold_store", "altar_home", "clock_calendar", "carton_stack"],
    "이발소": ["barber_chair", "shelf_kitchen", "tv_drawers", "clock_calendar", "altar_home", "clothes_rail"],
}
MORE = {
    "사탕": ["bench_candy", "tray_rack", "carton_stack", "sack_stack", "shelf_kitchen", "clothes_rail", "wardrobe"],
    "만두": ["bench_dumpling", "tray_rack", "sack_stack", "water_cans", "clothes_rail", "table_meal", "cold_store"],
    "국수": ["noodle_rack", "sack_stack", "tray_rack", "carton_stack", "shelf_kitchen", "table_meal", "water_cans"],
    "플라스틱": ["press_plastic", "carton_stack", "tray_rack", "sack_stack", "carton_stack", "shelf_kitchen", "table_meal"],
    "치과": ["denture_case", "shop_shelves", "carton_stack", "medicine_drawers", "tv_drawers", "plant_pot"],
    "마작": ["shelf_kitchen", "clothes_rail", "shoe_rack", "wardrobe", "water_cans", "fan_desk"],
    "가게": ["shop_shelves", "shelf_office", "carton_stack", "sack_stack", "counter_glass", "shop_shelves", "water_cans"],
    "이발소": ["barber_chair", "wardrobe", "carton_stack", "shelf_kitchen", "table_meal", "water_cans", "plant_pot"],
}
# 둘째 묶음 소품(data/props_rooms.csv)으로 만드는 곳. 종류는 단면도 설명에 있는 것이다
USES |= {
    "식당": ["eatery_table", "noodle_counter", "drinks_cooler", "roast_window", "fan_stand", "pictures_wall", "altar_floor", "shelf_ply"],
    "진료소": ["doctor_desk", "exam_couch", "medicine_cabinet", "basin_mirror", "chair_folding", "fan_stand", "closet_steel"],
    "학교": ["school_desk", "blackboard", "school_desk", "school_desk", "office_desk", "fan_stand", "clock_calendar"],
    "부동산": ["office_desk", "chair_folding", "shelf_office", "closet_steel", "pictures_wall", "table_tea", "sofa_print", "altar_floor", "fan_stand"],
    "한약방": ["herb_jars", "counter_wood", "medicine_drawers", "chair_rattan", "picture_landscape", "altar_home", "bird_stand"],
    "돼지구이": ["roast_oven", "pig_rail", "crates_basins", "gas_cylinder", "tub_blue", "altar_floor", "shelf_ply"],
    "소시지": ["sausage_rack", "sausage_stuffer", "sausage_rack", "crates_basins", "cold_store", "tub_blue", "shelf_ply"],
    "빵": ["oven_deck", "steamer_stack", "tray_rack", "dough_mixer", "sacks_plastic", "shelf_ply", "altar_home"],
    "판금": ["bench_metal", "press_wheel", "switchboard", "crates_basins", "chair_folding", "shelf_ply", "clock_calendar"],
    "방적": ["spinning_frame", "yarn_shelf", "switchboard", "sacks_plastic", "carton_stack", "fan_stand", "clock_calendar"],
    "화장지": ["paper_winder", "paper_stack", "switchboard", "carton_stack", "chair_folding", "clock_calendar"],
    "장난감": ["bench_toys", "grinder_plastic", "press_wheel", "carton_stack", "sack_stack", "switchboard", "shelf_ply"],
}
MORE |= {k: v[3:] + ["carton_stack", "water_cans"] for k, v in USES.items() if k not in MORE and not k.startswith("집")}
# 자리마다 이 가운데 하나를 고른다. 같은 가구가 방마다 되풀이되지 않게 한다
SWAP = {
    "bed_bunk": ["bed_bunk", "bed_iron", "bed_loft", "bed_board"], "wardrobe": ["wardrobe", "wardrobe_arch", "closet_steel", "chest_tall"], "tv_drawers": ["tv_drawers", "tv_legs", "chest_tall"],
    "kitchen_counter": ["kitchen_counter", "kitchen_slab", "kitchen_stand"], "table_meal": ["table_meal", "table_round", "table_tea"], "altar_home": ["altar_home", "altar_home", "altar_floor"],
    "clock_calendar": ["clock_calendar", "pictures_wall", "picture_landscape"], "fan_desk": ["fan_desk", "fan_stand"], "shelf_kitchen": ["shelf_kitchen", "shelf_luggage", "utensil_rail"],
    "barber_chair": ["barber_chair", "barber_chair_old"], "dentist_chair": ["dentist_chair", "dentist_chair_drill"], "counter_glass": ["counter_glass", "counter_wood"],
    "bench_dumpling": ["bench_dumpling", "bench_wrap"], "bench_candy": ["bench_candy", "bench_candy_long"], "sack_stack": ["sack_stack", "sacks_plastic"], "press_plastic": ["press_plastic", "press_plastic", "press_wheel"],
    "oven_deck": ["oven_deck", "oven_deck", "oven_brick"], "dentist_unit": ["dentist_unit", "dentist_unit_round"],
}
LIVING = ["shelf_luggage", "pictures_wall", "picture_landscape", "sofa_print", "armchair_wood", "chair_rattan", "desk_study", "sewing_treadle", "cabinet_glass", "cupboard_mesh", "fridge_home", "washer_tub", "fan_stand", "utensil_rail", "crib", "wash_tub", "basin_mirror", "heater_gas", "chair_folding"]
USES["이발소"] = ["barber_chair", "barber_station", "hair_dryer", "basin_mirror", "clock_calendar", "altar_home", "chair_folding", "clothes_rail"]
USES["치과"] = ["dentist_chair", "dentist_unit", "denture_case", "medicine_cabinet", "chart_teeth", "basin_mirror", "clock_calendar", "fan_desk", "altar_home", "chair_folding"]
HIGH = {"altar_home": 1.45, "clock_calendar": 1.7, "clothes_rail": 1.75, "shelf_kitchen": 1.35, "switchboard": 1.45}
ABOVE = {p for p in tall if mount[p] == "벽" and HIGH.get(p, usual[p]) + ends[p][0][1] >= 1.2}  # 낮은 가구 위에 걸 수 있는 물건
HUNG_FULL = {p for p in tall if mount[p] != "벽" and tall[p] > 1.2}  # 벽 위쪽까지 차지하는 가구
WORK = [u for u in USES if not u.startswith("집")]
NEEDS = {"사탕": 9, "만두": 9, "국수": 9, "플라스틱": 9, "치과": 8, "마작": 9, "가게": 8, "이발소": 6, "식당": 9, "진료소": 9, "학교": 10, "부동산": 6, "한약방": 7, "돼지구이": 11, "소시지": 8, "빵": 11, "판금": 9, "방적": 9, "화장지": 10, "장난감": 8}
# 위쪽 색, 띠 색, 띠 높이, 바닥(0 시멘트, 1 모자이크 타일, 2 네모 타일)
ROOMS = [([0.74, 0.74, 0.64], [0.74, 0.74, 0.64], 0.0, 1), ([0.62, 0.72, 0.68], [0.62, 0.72, 0.68], 0.0, 1), ([0.78, 0.74, 0.62], [0.36, 0.46, 0.40], 1.0, 0), ([0.74, 0.70, 0.70], [0.74, 0.70, 0.70], 0.0, 2), ([0.66, 0.72, 0.76], [0.34, 0.44, 0.52], 0.95, 1),
         ([0.80, 0.78, 0.72], [0.50, 0.32, 0.26], 1.05, 0), ([0.66, 0.74, 0.60], [0.66, 0.74, 0.60], 0.0, 2), ([0.76, 0.66, 0.58], [0.76, 0.66, 0.58], 0.0, 0), ([0.80, 0.80, 0.76], [0.44, 0.58, 0.60], 1.25, 1), ([0.72, 0.66, 0.50], [0.40, 0.36, 0.28], 0.85, 2), ([0.58, 0.64, 0.66], [0.58, 0.64, 0.66], 0.0, 0)]
# 넓은 방 가운데에 줄지어 놓는 물건. 단면도의 작업장처럼 기계와 짐을 가운데까지 놓되 자리는 지어낸 것이다
MIDDLE = {
    "집": ["table_round", "bed_bunk", "bed_bunk", "carton_stack", "bed_iron", "chair_folding", "sack_stack"], "학교": ["school_desk"], "식당": ["eatery_table", "eatery_table", "table_round"],
    "진료소": ["exam_couch", "chair_folding", "chair_folding"], "치과": ["dentist_chair", "dentist_unit_round", "chair_folding"], "마작": ["mahjong_table"], "이발소": ["barber_chair_old", "barber_chair"],
    "가게": ["shop_shelves", "shop_shelves", "carton_stack"], "부동산": ["office_desk", "chair_folding", "table_tea"], "한약방": ["counter_wood", "sack_stack", "carton_stack"],
    "사탕": ["bench_candy", "tray_rack", "sack_stack", "carton_stack"], "만두": ["bench_dumpling", "bench_wrap", "tray_rack", "sack_stack"], "국수": ["noodle_rack", "noodle_rack", "bench_noodle", "sack_stack"],
    "플라스틱": ["press_plastic", "sacks_plastic", "carton_stack"], "돼지구이": ["crates_basins", "tub_blue", "sack_stack"], "소시지": ["sausage_rack", "sausage_rack", "crates_basins"],
    "빵": ["tray_rack", "tray_rack", "bench_wrap", "sacks_plastic"], "판금": ["bench_metal", "press_wheel", "crates_basins"], "방적": ["spinning_frame", "spinning_frame", "sacks_plastic"],
    "화장지": ["paper_winder", "paper_stack", "carton_stack"], "장난감": ["bench_toys", "bench_toys", "carton_stack", "sacks_plastic"],
}


def islands(room, lane, solids, use, z, top, count):
    """넓은 방 가운데를 줄 맞춰 채운다. 걷는 길과 벽가 물건 앞은 비운다."""
    ring = shapely.oriented_envelope(room)
    c = [np.array(p) for p in ring.exterior.coords[:4]]
    a, b = (c[0], c[1]) if math.dist(c[0], c[1]) >= math.dist(c[1], c[2]) else (c[1], c[2])
    along = (b - a) / math.dist(a, b)
    out = np.array([-along[1], along[0]])
    mid = np.array(ring.centroid.coords[0])
    kinds = MIDDLE["집" if use.startswith("집") else use]
    inside = room.buffer(-0.55)
    taken = unary_union([lane.buffer(0.12)] + [q.buffer(0.6) for q, lo, _ in solids if lo < 1.6])
    reach, turn = math.hypot(*(b - a)), 0
    for row in sorted(np.arange(-12, 12.1, 2.1) + rng.uniform(-0.5, 0.5), key=abs):
        u = -reach / 2 + 0.6
        while u < reach / 2 and count > 0:
            prop = kinds[turn % len(kinds)]
            low, high = ends[prop]
            wide, deep = high[0] - low[0], high[2] - low[2]
            spot = mid + along * (u + wide / 2) + out * row
            shape = Polygon([spot + along * i * wide / 2 + out * j * deep / 2 for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
            if tall[prop] > top - z or not inside.contains(shape) or taken.intersects(shape):
                u += 0.3
                continue
            # 모델의 x는 -along, z는 out 쪽이다
            x, y = spot + along * (low[0] + high[0]) / 2 - out * (low[2] + high[2]) / 2
            props.append({"prop": prop, "at": godot(x, y, z), "yaw": round(math.degrees(math.atan2(out[0], -out[1])), 2)})
            taken = taken.union(shape.buffer(0.3))
            u += wide + (0.7 if turn % 3 == 2 else 0.35)
            turn += 1
            count -= 1


PLANTS = {r["id"] for r in json.load(open("data/promote.json"))["건물"] if r.get("공장")}  # 지도에 공장 점이 찍힌 건물
recent = []
def home(number, use):
    """집이나 가게 하나. 큰 물건이 들어가지 않으면 False."""
    h = homes[number]
    o, a, n, w, depth, z, top = np.array(h["origin"]), np.array(h["d"]), np.array(h["n"]), h["w"], h["depth"], h["z"], h["high"]
    at = lambda u, v: tuple(o + a * u + n * v)
    room = h["room"]
    end = depth - (1.45 if h["nook"] >= 0 else 0.6)
    middle = w / 2
    if w < 2.7 or use in ("만두", "사탕", "마작"):  # 통로를 문 쪽 벽으로 붙여 맞은편에 큰 물건을 놓는다
        middle = 0.55 if h["door"] <= w / 2 else w - 0.55
    end = 0.9 if use == "마작" else end  # 탁자가 방을 거의 채운다
    way = LineString([at(h["door"], -0.12), at(h["door"], 0.5), at((h["door"] + middle) / 2, 0.85), at(middle, max(1.0, min(1.4, end))), at(middle, max(1.1, end))])
    centre = (w / 2, depth / 2)
    if h.get("free"):  # 네모가 아닌 집: 문에서 방의 가장 넓은 곳까지 곧게 걷는다
        safe, start = room.buffer(-0.27), Point(at(h["door"], 0.6))
        pole = shapely.maximum_inscribed_circle(room).coords[0]
        goals = [Point(pole)] + [Point(p) for p in shapely.points(np.array([at(u, v) for u in np.arange(0.4, w, 0.25) for v in np.arange(0.7, depth, 0.25)] or [at(h["door"], 0.7)]))]
        reached = [g for g in goals if safe.contains(LineString([start, g]))]
        goal = goals[0] if goals[0] in reached else max(reached, key=start.distance, default=start)
        way = LineString([at(h["door"], -0.12), start, goal]) if goal.distance(start) > 0.15 else LineString([at(h["door"], -0.12), start])
        centre = (float(np.dot(np.array(pole) - o, a)), float(np.dot(np.array(pole) - o, n)))
    walls = []
    for shape in polys(room):
        ring = list(shapely.geometry.polygon.orient(shape, 1).exterior.coords)
        walls += [Wall(p, q, room, room, room.buffer(0.3)) for p, q in zip(ring, ring[1:]) if math.dist(p, q) > 0.25]
    gate = np.array(at(h["door"], 0))
    for v in walls:  # 문과 활짝 열린 문짝이 있는 벽은 위아래 모두 비운다
        s = float(np.dot(gate - v.a, v.d))
        if abs(float(np.dot(gate - v.a, v.n))) < 0.05 and -0.6 < s < v.length + 0.6:
            v.fill(s, 1.3)
    leaf = Polygon([at(h["door"] + u, v) for u, v in ((-0.62, 0), (0.62, 0), (0.62, 0.95), (-0.62, 0.95))])
    clear = unary_union([way.buffer(0.32), Point(way.coords[-1]).buffer(0.36), leaf])
    lane, solids = clear, [(leaf, 0, 2.05)]  # 놓은 물건의 (바닥 모양, 아래 끝, 위 끝). 옆벽의 물건끼리 구석에서 겹치지 않게 본다
    first = len(props)
    if h["nook"] >= 0:
        u = w - 0.5 if h["nook"] else 0.5
        x, y = at(u, depth - 0.52)
        props.append({"prop": "toilet_squat", "at": godot(x, y, z), "yaw": round(math.degrees(math.atan2(n[0], -n[1])) + 180, 2)})
        clear = clear.union(Polygon([at(u + i * 0.6, depth - 1.1 + j) for i, j in ((-1, -0.35), (1, -0.35), (1, 1.1), (-1, 1.1))]))
    far = [v for v in walls if np.dot(v.n, n) < -0.95 and v.length > 1.15]  # 안쪽 벽의 창
    for v in far:
        spots = v.spots(v.high, 1.14)
        if len(spots):
            s = spots[len(spots) // 2]
            put("window_steel", v, s, z + 1.0, 0.012)
            p, q = v.at(s - 0.5, 0.008), v.at(s + 0.5, 0.008)
            panes.append([godot(*p, z + 1.05), godot(*q, z + 1.05), godot(*q, z + 2.15), godot(*p, z + 2.15)])
            v.fill(s, 1.14, low=False)
            break
    tubes = nearest(walls, "high", 1.34, at(*centre), 4) if rng.random() < 0.6 or not use.startswith("집") else None
    if tubes:
        put("lamp_tube", *tubes, top - 0.24)
        tubes[0].fill(tubes[1], 1.34, low=False)
    else:
        props.append({"prop": "lamp_bulb", "at": godot(*at(*centre), top), "yaw": 0})
    for _ in range(min(5, int(room.area / 22) - 1) if room.area > 40 else 0):  # 넓은 방은 등을 더 단다
        lit = [np.array(p["at"])[[0, 2]] for p in props[first:] if p["prop"].startswith("lamp")]
        away = [(min(math.dist(godot(*v.at(s), 0)[::2], q) for q in lit), i, float(s)) for i, v in enumerate(walls) for s in v.spots(v.high, 1.34)[::8]]
        if away and max(away)[0] > 2.5:
            _, i, s = max(away)
            put("lamp_tube", walls[i], s, top - 0.24)
            walls[i].fill(s, 1.34, low=False)
    if room.area > 40:  # 벽의 등이 닿지 않는 가운데에는 전구를 매단다
        x0, y0, x1, y1 = room.bounds
        for x in np.arange(x0 + 1.5, x1, 3.6):
            for y in np.arange(y0 + 1.5, y1, 3.6):
                lit = [p["at"] for p in props[first:] if p["prop"].startswith("lamp")]
                if room.buffer(-0.8).contains(Point(x, y)) and min(math.dist(godot(x, y, 0)[::2], q[::2]) for q in lit) > 2.8:
                    props.append({"prop": "lamp_bulb", "at": godot(x, y, top), "yaw": 0})
    if depth > 3.2 and not h.get("free") and rng.random() < 0.45 and tubes:
        props.append({"prop": "fan_ceiling", "at": godot(*at(w / 2, depth * 0.45), top), "yaw": round(float(rng.uniform(0, 90)), 1)})
    elif use.startswith("집") and w > 2 and not h.get("free") and rng.random() < 0.5:
        u = w / 2 + rng.uniform(-0.3, 0.3)
        props.append({"prop": "laundry_across", "at": godot(*at(u, depth - 0.9), z + 2.28), "yaw": round(math.degrees(math.atan2(n[0], -n[1])), 2)})
        (x0, y0, z0), (x1, y1, z1) = ends["laundry_across"]
        solids.append((Polygon([at(u - i, depth - 0.9 + j) for i, j in ((x0, z0), (x1, z0), (x1, z1), (x0, z1))]), 2.28 + y0, 2.28 + y1))
    wanted = USES[use][:3] + [USES[use][3:][int(i)] for i in rng.permutation(len(USES[use]) - 3)]
    if room.area > 9:  # 넓은 방은 한 번 더 채운다
        more = ["wardrobe", "bed_bunk", "carton_stack", "tv_drawers", "shelf_kitchen", "sack_stack", "plant_pot", "fan_desk"] if use.startswith("집") else MORE[use]
        wanted += more + [more[int(i)] for i in rng.permutation(len(more))[:3]]
    if use.startswith("집"):
        wanted[3:3] = [LIVING[int(i)] for i in rng.permutation(len(LIVING))[:5]]
    if rng.random() < 0.45:  # 신단이 없는 집과 가게도 있다
        wanted = [p for p in wanted if p != "altar_home"]
    if room.area > 30:  # 아주 넓은 방은 벽을 따라 여러 번 채운다
        rest = [p for p in wanted if p not in ("blackboard", "altar_home", "altar_floor", "clock_calendar")]
        wanted += [rest[int(i)] for _ in range(math.ceil(room.area / 40)) for i in rng.permutation(len(rest))]
    wide_room, enough = room.buffer(0.02), max(30, room.area * 0.42)
    wanted = [str(rng.choice(SWAP[p])) if p in SWAP else p for p in wanted]
    for turn, prop in enumerate(wanted):
        if turn > 25 and len(props) - first > enough:
            break
        width, deep = size[prop]
        hung = mount[prop] == "벽"
        base = HIGH.get(prop, usual[prop])
        low, high = base + ends[prop][0][1], base + ends[prop][1][1]
        near = [q for q, lo, hi in solids if lo < high - 0.02 and hi > low + 0.02]
        if hung and low < 1.9 and deep > 0.12:
            near.append(lane)
        near = unary_union(near)
        options = []
        full = prop in HUNG_FULL
        fitting = walls if mount[prop] == "벽" or tall[prop] <= top - z + 0.01 else []  # 천장보다 높은 물건은 놓지 않는다
        for i, v in enumerate(fitting):
            spots = v.spots(v.high if prop in ABOVE else v.high & v.low if hung or full else v.low, width + 0.03)
            if not hung:
                spots = room_for(v, spots, width, max(0.05, deep), wide_room, clear)
            spots = room_for(v, spots, width - 0.005, max(0.03, deep), room.buffer(0.5), near)
            if len(spots):  # 구석부터 채운다
                cost = np.minimum(spots - width / 2, v.length - spots - width / 2) + rng.uniform(0, 0.4, len(spots)) + (0 if np.dot(v.n, n) < 0.5 else 0.5)
                j = int(cost.argmin())
                options.append((float(cost[j]), i, float(spots[j])))
        if not options:
            if prop == wanted[0] and not use.startswith("집"):
                return False
            continue
        _, i, s = min(options)
        v = walls[i]
        put(prop, v, s + aside[prop], z + base, back[prop] + 0.01 if mount[prop] == "바닥" else 0.004)
        v.fill(s, width + 0.02, low=prop not in ABOVE, high=hung or full)
        solids.append((v.front(s, width - 0.005, max(0.03, deep) + 0.01), low, high))
        if not hung:
            clear = clear.union(v.front(s, width, deep))
    if room.area > 30:
        islands(room, lane, solids, use, z, top, max(3, int(room.area / 5)))
    for item in props[first:]:
        item["home"] = number
    visits.append({"kind": "home", "id": f"R{number + 1:03d}", "use": use.rstrip("2"), "house": h["house"], "pts": [[round(float(c), 3) for c in (*p, z)] for p in (at(h["door"], -0.5), *way.coords)]})
    paint_of = ROOMS[int(rng.integers(len(ROOMS)))]
    for shape in polys(room):
        rooms.append({"low": z - 0.15, "high": top + 0.15, "poly": [[round(x - 90, 2), round(150 - y, 2)] for x, y in shape.exterior.coords[:-1]]})
    return paint_of


def settle(number, use):
    """못 넣은 가게나 공장은 집으로 바꾼다."""
    paint = home(number, use)
    if paint:
        return paint
    for v in (props, rooms, visits, panes):
        v.clear()
    return home(number, "집")


# 글에서 번지가 확인된 가게와 공장(docs/crosscheck.md의 남쪽 절). 그 건물에서 가장 낮은 방에 넣는다. 생선살 공장은 만두 작업대와 냉장고로 대신한다
KNOWN = {"D4-09": "이발소", "B97": "가게", "C4-02": "만두", "C4-11": "사탕"}
cells = {r["칸"]: r["id"] for r in json.load(open("data/promote.json"))["건물"] if "칸" in r}
fixed = {}
for cell, use in KNOWN.items():
    roomy = lambda i: homes[i]["room"].area if homes[i].get("free") else homes[i]["w"] * homes[i]["depth"]
    able = [i for i, h in enumerate(homes) if h["house"] == cells.get(cell, cell) and roomy(i) >= NEEDS[use]]
    if able:
        fixed[min(able, key=lambda i: homes[i]["level"])] = use
    else:
        print("확인된 가게를 넣을 방이 없음", cell, use)
for number, h in enumerate(homes):
    seed("쓰임", h["house"], h["level"], h["origin"])
    w, depth = (h["room"].area, 1) if h.get("free") else (h["w"], h["depth"])
    low = h["level"] - houses[h["house"]]["first"]
    fits = [u for u in WORK if NEEDS[u] <= w * depth and recent.count(u) < max(7, len(homes) // 18)]
    fits = [u for u in fits if recent.count(u) == min(map(recent.count, fits))]  # 고르게 섞는다
    if h["house"] in PLANTS and low < 3:
        fits = [u for u in ("사탕", "만두", "국수", "플라스틱", "돼지구이", "소시지", "빵", "판금", "방적", "화장지", "장난감") if NEEDS[u] <= w * depth] * 9
    use = str(rng.choice(fits)) if fits and rng.random() < (1 if len(fits) > 8 else 0.75 if low < 3 else 0.22) else ("집" if rng.random() < 0.6 else "집2")
    use = fixed.get(number, use)
    recent.append(use)
jobs = [(settle, ("방", h["house"], h["level"], h["origin"]), (number, use)) for number, (h, use) in enumerate(zip(homes, recent))]
for h, paint in zip(homes, together(jobs)):
    h["paint"] = paint
data = json.load(open("game/data/route.json"))
data["routes"] = [r for r in data["routes"] if r["kind"] != "home"] + visits
json.dump(data, open("game/data/route.json", "w"), ensure_ascii=False)

for k, h in stairs.items():  # 계단 옆벽의 손잡이
    for l in range(h["first"], h["top"]):
        z, up = foot(k, l), level(l + 1)
        for v, z0, z1 in ((-1, z, (z + up) / 2), (1, up, (z + up) / 2)):
            rail = lambda t, out: godot(*local(k, LA + 0.05 + (SL - LB - LA - 0.1) * t, v * (h["wide"] / 2 - out)), z0 + (z1 - z0) * t + 0.86)
            hoses.append([[rail(t, 0.06) for t in np.linspace(0, 1, 6)], 0.017, [0.10, 0.17, 0.14] if sum(map(ord, k)) % 2 else [0.17, 0.10, 0.07]])
            for t in (0.06, 0.5, 0.94):
                a, b = rail(t, 0.0), rail(t, 0.06)
                hoses.append([[[a[0], a[1] - 0.06, a[2]], [b[0], b[1], b[2]]], 0.008, [0.12, 0.10, 0.09]])

paint = {k: PAINT[sum(map(ord, k)) * 3 % len(PAINT)] for k in houses}
json.dump({"props": props, "cables": cables, "hoses": hoses, "rooms": rooms, "paint": paint, "homes": [{"paint": h["paint"], "level": h["level"], "z": round(h["z"], 2)} for h in homes], "panes": panes}, open("game/data/interior.json", "w"), separators=(",", ":"))
count = lambda *names: sum(p["prop"].startswith(names) for p in props)
print("계단실", len(stairs), "방", len(rooms), "소품", len(props), "닫힌 문", count("home_door"), "들어가는 집", len(homes), {u: sum(v["use"] == u for v in visits) for u in sorted({v["use"] for v in visits})}, "조명", count("lamp"), "전선", len(cables), "관과 손잡이", len(hoses))
