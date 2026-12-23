"""성채 바깥: 東頭村道와 동쪽 길, 보도, 1층 치과와 가게, 간판, 쉼터, 사당, 임시 건물, 운동장.

plan.py와 tools/alley 다음에 실행한다. 입력: data/street.json(1987년 측량도에서 읽은 자리), tools/graybox/work/street.json(건물 윤곽).
결과: game/data/street.bin, street.json, street_collide.bin, route.json의 V01부터
좌표는 (x, y, 해발)을 그대로 쓴다. x는 동쪽, y는 북쪽이다.
"""
import csv
import json
import math
import sys
import zlib

import numpy as np
import shapely
from shapely import wkt
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import substring, unary_union

sys.path[:0] = ["tools/graybox", "tools/yamen"]
from ground import g1  # noqa: E402
import shapes  # noqa: E402
from shapes import IRON, RED, WHITE, lantern, lawn, litter, place, props, quad, rng, save, setup, shrine, solid, tree, tube, turn, world  # noqa: E402

conf = json.load(open("data/street.json"))
RECT = json.load(open("tools/street/signs.json"))
setup({"원점": [0, 0], "동쪽_방향": [1, 0]})
work = {k: wkt.loads(v) for k, v in json.load(open("tools/graybox/work/street.json")).items()}
town, edge = work["city"], work["edge"]
shapely.prepare(town)
KERB = 0.13
UP = np.array([0, 0, 1.0])


def g(x, y):
    return g1((min(max(x, -4), 304), min(max(y, 11), 289)))


# --- 모양 ---------------------------------------------------------------------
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


# --- 땅의 나눔 -------------------------------------------------------------------
south, north, east = (LineString(conf[k]) for k in ("남쪽_턱", "북쪽_턱", "동쪽_턱"))
near = lambda line, tol=0.0: line.simplify(tol)
area = box(-60, -20, 340, 345)
city_side = Polygon([*conf["남쪽_턱"], (340, 78), (340, -20), (-60, -20)]).buffer(0)
north_side = Polygon([*conf["북쪽_턱"], (-60, 345)]).buffer(0)
east_side = Polygon([*conf["동쪽_턱"], (345, 78), (345, 345)]).buffer(0)
island = Polygon(conf["교통섬"])
road = area.difference(unary_union([city_side, north_side, east_side, island]))
court, west_court, field, works = (Polygon(conf[k]) for k in ("농구장", "서쪽_농구장", "축구장", "공사장"))
garden = Polygon(conf["쉼터_둘레"])
sheds = [Polygon(p).buffer(0) for p in conf["임시_건물"].values()]
free = city_side.difference(edge)
lip = work["done"].intersection(edge.buffer(1)).difference(edge)  # 골목 바닥이 바깥으로 조금 나온 자리
paved = free.intersection(unary_union([edge.buffer(3.6), south.buffer(6.5), Polygon([(180, 285), (245, 250), (300, 130), (268, 130), (225, 205), (180, 262)]), court.buffer(3.5), west_court.buffer(2.5)])).difference(works.buffer(-0.01).difference(edge.buffer(2.6)))
play = unary_union([court, west_court]).intersection(free)
paved = paved.difference(play)
dirt = free.intersection(works).difference(paved).difference(play)
grass = free.difference(unary_union([paved, play, dirt]))
paved, dirt, grass = (q.difference(lip) for q in (paved, dirt, grass))
detail = box(-10, 40, 300, 300)
for shape, kind, step, color in ((paved, "footway", 2.0, WHITE), (play, "asphalt", 3.0, (1.15, 1.2, 1.1)), (dirt, "soil", 4.0, (2.4, 2.1, 1.7)), (grass, "grass", 4.0, WHITE), (north_side.union(east_side), "footway", 4.0, WHITE), (island, "footway", 2.0, WHITE)):
    lawn(shape.intersection(detail), g, kind, step, color)
    lawn(shape.intersection(area).difference(detail), g, kind, 12.0, color)
lawn(lip.intersection(free), lambda x, y: g(x, y) - 0.012, "footway", 2.0)
lawn(road.intersection(detail), lambda x, y: g(x, y) - KERB, "asphalt", 2.0)
lawn(road.difference(detail), lambda x, y: g(x, y) - KERB, "asphalt", 12.0)
for x0, y0, x1, y1 in ((-260, -220, 540, -20), (-260, 345, 540, 545), (-260, -20, -60, 345), (340, -20, 540, 345)):  # 먼 땅
    z = lambda x, y: g(x, y) - 0.02
    quad("grass" if y1 < 0 else "footway", [(x0, y0, z(x0, y0)), (x1, y0, z(x1, y0)), (x1, y1, z(x1, y1)), (x0, y1, z(x0, y1))], [(x0, y0), (x1, y0), (x1, y1), (x0, y1)], (0.9,) * 3, normal=(0, 0, 1))

# 턱: 화강석 줄과 앞면. 몸은 작은 비탈로 오르내린다.
for line, out in ((south, 1), (north, -1), (east, 1), (LineString([*conf["교통섬"], conf["교통섬"][0]]), None)):
    line = line.intersection(area)
    if out is None:
        out = -1 if Polygon(line.coords).exterior.is_ccw else 1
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

# 차선: 턱 옆의 노란 두 줄(GW22835), 가운데 흰 점선
WORN, YELLOW = (0.50, 0.50, 0.47), (0.48, 0.33, 0.05)
s_part = substring(south, south.project(Point(-20, 165)), south.project(Point(280, 158)))
for o in (0.28, 0.46):
    ribbon(s_part, o, o + 0.08, -KERB + 0.014, "paint", YELLOW)
middle = LineString([[(a.x + b.x) / 2, (a.y + b.y) / 2] for a in (south.interpolate(t) for t in np.arange(20, 250, 6)) for b in [north.interpolate(north.project(a))]])
ribbon(middle, -0.06, 0.06, -KERB + 0.014, "paint", WORN, (3.0, 4.5))
east_mid = LineString([[(a.x + b.x) / 2, (a.y + b.y) / 2] for a in (south.interpolate(t) for t in np.arange(south.project(Point(238, 246)), south.project(Point(285, 150)), 5)) for b in [east.interpolate(east.project(a))]])
ribbon(east_mid, -0.06, 0.06, -KERB + 0.014, "paint", WORN, (3.0, 4.5))

# --- 가게가 비워야 할 길 -------------------------------------------------------------
route = json.load(open("game/data/route.json"))
walks = [LineString([p[:2] for p in r["pts"]]) for r in route["routes"] if r["kind"] not in ("street", "roof", "home") and len(r["pts"]) > 1 and abs(np.median([p[2] - g(*p[:2]) for p in r["pts"]])) < 1.2]
for r in route["routes"]:  # 계단실 길은 땅에 닿은 앞부분만
    if r["kind"] == "stair":
        for a, b in zip(r["pts"], r["pts"][1:]):
            if max(p[2] - g(*p[:2]) for p in (a, b)) < 1.0 and edge.boundary.distance(Point(a[:2])) < 2.5 and a[:2] != b[:2]:
                walks.append(LineString([a[:2], b[:2]]))
keep = unary_union([w.buffer(0.62) for w in walks if w.distance(edge.exterior if edge.geom_type == "Polygon" else edge.boundary) < 6])

main_road = substring(south, south.project(Point(12, 174)), south.project(Point(190, 278.6)))
kerb_way = main_road.offset_curve(-0.95)
links, ends = [], []  # 골목 끝에서 큰길 보도로 나오는 길
for w in walks:
    if w.distance(kerb_way) > 5:
        continue
    for p in (Point(w.coords[0]), Point(w.coords[-1])):
        k = LineString([p, kerb_way.interpolate(kerb_way.project(p))])
        if 0.3 < k.length < 4.5 and k.intersection(town.buffer(0.24)).length < 0.02 and all(p.distance(e) > 1.0 for e in ends):
            ends.append(p)
            links.append(k)
keep = unary_union([keep, *(k.buffer(0.45) for k in links)])
faces = []
for part in getattr(town.buffer(0.25, join_style="mitre").buffer(-0.25, join_style="mitre"), "geoms", [town]):
    q = list(shapely.geometry.polygon.orient(Polygon(part.exterior).simplify(0.07), 1).exterior.coords)
    for a, b in zip(q, q[1:]):
        long = math.dist(a, b)
        if long < 1.2:
            continue
        d = ((b[0] - a[0]) / long, (b[1] - a[1]) / long)
        faces.append((a, d, (d[1], -d[0]), long))


def spot(face, s, out, z=0.0):
    a, d, n, _ = face
    return np.array([a[0] + d[0] * s + n[0] * out, a[1] + d[1] * s + n[1] * out, z])


def panel(kind, face, s0, s1, o0, o1, z0, z1, color=WHITE, hard=False):
    d, n = np.array([*face[1], 0]), np.array([*face[2], 0])
    slab(kind, spot(face, s0, o0, z0), d * (s1 - s0), n * (o1 - o0), UP * (z1 - z0), color, hard)


PAINT = [(0.95, 0.93, 0.86), (0.80, 0.86, 0.80), (0.90, 0.82, 0.66), (0.72, 0.80, 0.84), (0.95, 0.95, 0.95), (0.86, 0.72, 0.68)]
CANVAS = [(0.09, 0.17, 0.11), (0.11, 0.20, 0.13), (0.22, 0.05, 0.04), (0.10, 0.14, 0.22), (0.20, 0.19, 0.16)]
GATES = {"shutter": (2.32, 2.71), "shutter_brown": (2.36, 2.71), "gate_white": (2.20, 2.37), "gate_slat": (2.02, 2.32), "gate_slat_top": (2.02, 2.32), "gate_timber": (1.96, 2.27), "gate_pleated": (1.84, 2.27), "gate_scissor": (1.72, 2.27), "gate_folded": (1.72, 2.27)}
SHEETS = ("data/props.csv", "data/props_indoor.csv", "data/props_rooms.csv", "data/props_south.csv")
SIZE = {r["이름"]: math.hypot(float(r["폭_m"]), float(r["깊이_m"])) / 2 for f in SHEETS for r in csv.DictReader(open(f, encoding="utf-8-sig"))}
DEEP = {r["이름"]: float(r["깊이_m"]) for f in SHEETS for r in csv.DictReader(open(f, encoding="utf-8-sig"))}
WIDE = {r["이름"]: float(r["폭_m"]) for f in SHEETS for r in csv.DictReader(open(f, encoding="utf-8-sig"))}
# 업종마다 (문을 열 확률, 안쪽 벽에 놓을 것, 앞에 내놓을 것). 앞쪽 물건은 가게 깊이에 들어가는 것만 놓는다
TRADE = {
    "飯店": (0.95, ["noodle_counter", "cabinet_glass"], ["roast_window", "roast_window", "chair_folding"]),
    "冰室": (0.95, ["cabinet_glass", "shop_shelves"], ["drinks_cooler", "counter_glass"]),
    "茶室": (0.9, ["cabinet_glass", "noodle_counter"], ["roast_window", "counter_glass"]),
    "超級市場": (0.95, ["shop_shelves", "shop_shelves"], ["candy_tins", "carton_stack", "counter_glass"]),
    "雜貨": (0.95, ["shop_shelves", "herb_jars"], ["sack_stack", "crates_basins", "basket_pile", "carton_stack"]),
    "士多": (0.95, ["shop_shelves", "shop_shelves"], ["drinks_cooler", "candy_tins", "counter_glass"]),
    "藥": (0.55, ["medicine_drawers", "cabinet_glass"], ["counter_glass"]),
    "牙": (0.42, ["cabinet_glass", "medicine_drawers"], ["denture_case", "counter_glass"]),
}
CLINICS = ("牙科", "鑲牙", "診所", "西醫", "皮膚科", "婦科", "跌打")


stores = []


def trade_at(x, road_side):
    """東頭村道의 업종. 구간은 docs/street_research.md의 번지(한 칸쯤 어긋날 수 있음)를 따른다."""
    if road_side:
        for x0, x1, odds in ((-20, 22, {"士多": 0.45, "雜貨": 0.2}), (22, 48, {"雜貨": 0.5, "士多": 0.1}), (48, 74, {"飯店": 0.3, "茶室": 0.1}), (74, 104, {"飯店": 0.12, "茶室": 0.06}), (104, 128, {"冰室": 0.22, "超級市場": 0.2}), (128, 400, {"雜貨": 0.08, "冰室": 0.06})):
            if x0 <= x < x1:
                roll = rng.random()
                for k, v in odds.items():
                    roll -= v
                    if roll < 0:
                        if any(q == k and abs(x - x2) < 12 for q, x2 in stores):  # 같은 업종이 나란히 서지 않게
                            break
                        stores.append((k, x))
                        return k
    return CLINICS[int(rng.choice(7, p=[0.32, 0.14, 0.22, 0.14, 0.06, 0.05, 0.07]))]
boards = []  # 매단 간판의 (안쪽 끝 x, y, 바깥 끝 x, y, 아래 해발, 위 해발). 외벽을 만들 때 비울 자리
fronts, counts = [], {"닫은 가게": 0, "연 가게": 0, "계단 입구": 0, "매단 간판": 0, "차양": 0}


def awning(face, s0, s1, out, z):
    """천막 차양과 받치는 쇠막대(WM019)"""
    color, reach = CANVAS[int(rng.integers(len(CANVAS)))], out + rng.uniform(0.9, 1.3)
    d, n = np.array([*face[1], 0]), np.array([*face[2], 0])
    k = 6
    for i in range(k):  # 살짝 처진 천
        p = []
        for j in (i, i + 1):
            t = j / k
            o, h = out + (reach - out) * t, z + 0.55 - 0.75 * t - 0.12 * math.sin(math.pi * t)
            p.append((o, h))
        for lift, e in ((0.0, 1), (-0.012, -1)):
            quad("canvas", [tuple(spot(face, s0, p[0][0], p[0][1] + lift)), tuple(spot(face, s1, p[0][0], p[0][1] + lift)), tuple(spot(face, s1, p[1][0], p[1][1] + lift)), tuple(spot(face, s0, p[1][0], p[1][1] + lift))], [(0, 0), (s1 - s0, 0), (s1 - s0, 0.2), (0, 0.2)], [c * (1 if e > 0 else 0.6) for c in color], normal=(n[0] * 0.5 * e, n[1] * 0.5 * e, e))
    low = z - 0.2
    quad("canvas", [tuple(spot(face, s0, reach, low)), tuple(spot(face, s1, reach, low)), tuple(spot(face, s1, reach + 0.02, low - 0.22)), tuple(spot(face, s0, reach + 0.02, low - 0.22))], [(0, 0), (s1 - s0, 0), (s1 - s0, 0.2), (0, 0.2)], [c * 0.8 for c in color], normal=(*n[:2], 0))
    for s in (s0, s1):
        pole(spot(face, s, out, z + 0.52), spot(face, s, reach, low), 0.025)
        pole(spot(face, s, out, z - 0.35), spot(face, s, reach, low), 0.02)
    pole(spot(face, s0, reach, low), spot(face, s1, reach, low), 0.03)
    counts["차양"] += 1


hung = {"h": {}, "v": {}}


def fresh(key, trades, at):
    """그 업종의 간판 그림 가운데 같은 그림이 가장 멀리 있는 것"""
    pool = [i for i, k in enumerate(RECT["업종" if key == "h" else "세로업종"]) if trades is None or k in trades]
    gap = [min((float(np.hypot(at[0] - q[0], at[1] - q[1])) for q in hung[key].get(i, [])), default=999.0) + rng.random() for i in pool]
    i = pool[int(np.argmax(gap))]
    hung[key].setdefault(i, []).append(at[:2])
    return i


def beside(trade):
    """가게 옆 세로판에 쓸 업종. 의원 옆에는 의원, 먹을거리 옆에는 먹을거리"""
    return CLINICS if trade in CLINICS else ("士多", "涼茶", "茶室", "五金")


def shop(face, s0, s1, deep, busy=1.0):
    """벽 앞에 붙여 낸 단층 가게 한 칸"""
    trade = trade_at(spot(face, (s0 + s1) / 2, 0)[0], busy == 1.0)
    chance, inside, ahead = TRADE.get(trade) or TRADE["牙" if trade in ("牙科", "鑲牙") else "藥"]
    n = np.array([*face[2], 0])
    mid, w = (s0 + s1) / 2, s1 - s0
    base = [g(*spot(face, s, o)[:2]) for s in (s0, s1) for o in (0, deep)]
    z, low = max(base) - 0.02, min(base) - 0.3
    paint = PAINT[int(rng.integers(len(PAINT)))]
    fits = [k for k, (a, _) in GATES.items() if a < w - 0.24]
    opened = deep > 0.85 and w > 2.0 and rng.random() < chance
    if not fits:  # 좁은 칸은 위층으로 오르는 계단 입구
        panel("render", face, s0, s0 + 0.2, 0.0, deep, low, z + 2.75, paint, True)
        panel("render", face, s1 - 0.2, s1, 0.0, deep, low, z + 2.75, paint, True)
        panel("render", face, s0 + 0.2, s1 - 0.2, 0.0, deep, z + 2.2, z + 2.75, paint, True)
        panel("iron", face, s0 + 0.2, s1 - 0.2, 0.02, 0.05, z, z + 2.2, (0.016, 0.017, 0.016), True)
        picture("v", fresh("v", CLINICS, spot(face, s0, 0)), spot(face, s0 + 0.1, deep + 0.012, z + 1.5), face[1], 0.19, 0.76, n)
        counts["계단 입구"] += 1
    else:
        gate = fits[int(rng.integers(len(fits)))] if rng.random() < 0.8 else fits[0]
        gw = GATES[gate][0] if not opened else w - 0.5
        side = (w - gw) / 2
        kind = "render" if rng.random() < 0.6 else "tilewall"
        for a, b in ((s0, s0 + side), (s1 - side, s1)):
            panel(kind, face, a, b, 0.0, deep, low, z + 2.95, paint, True)
            if rng.random() < 0.6 * busy:
                h = min(0.3, side * 0.9) if side > 0.2 else 0.2
                picture("v", fresh("v", beside(trade), spot(face, (a + b) / 2, 0)), spot(face, (a + b) / 2, deep + 0.012, z + 1.45), face[1], h, h * 4, n)
        panel("render", face, s0 + side, s1 - side, 0.0, deep, z + (2.5 if opened else 2.28), z + 2.95, paint, True)
        if opened:
            panel("render", face, s0 + side, s1 - side, 0.012, 0.03, z, z + 2.5, (0.5, 0.52, 0.5), True)
            quad("floor_brick", [tuple(spot(face, s, o, z + 0.015)) for s, o in ((s0 + side, 0), (s1 - side, 0), (s1 - side, deep), (s0 + side, deep))], [(0, 0), (w, 0), (w, deep), (0, deep)], (0.8, 0.75, 0.7), True, (0, 0, 1))
            free, at = gw - 0.1, s0 + side + 0.05  # 안쪽 벽을 왼쪽부터 채운다
            for k in range(3):
                ware = inside[k % 2]
                if WIDE[ware] > free or DEEP[ware] > deep - 0.1:
                    continue
                place(ware, *spot(face, at + WIDE[ware] / 2, 0.05, z + 0.02), face[2])
                at, free = at + WIDE[ware] + 0.06, free - WIDE[ware] - 0.06
            at, left = s0 + side + 0.1, gw - 0.75  # 한쪽은 드나들 자리로 남긴다
            for ware in [ahead[int(q)] for q in rng.permutation(len(ahead))]:
                if ware not in WIDE or WIDE[ware] > left or DEEP[ware] > deep - 0.35:
                    continue
                place(ware, *spot(face, at + WIDE[ware] / 2, deep - DEEP[ware] / 2 - 0.05, z + 0.02), face[2])
                at, left = at + WIDE[ware] + 0.08, left - WIDE[ware] - 0.08
            if trade in ("士多", "雜貨", "超級市場"):
                place("store_hang", *spot(face, mid, deep - 0.3, z + 1.42), face[2])
            place("lamp_tube", *spot(face, mid, 0.06, z + 2.36), face[2])
            counts["연 가게"] += 1
            counts[trade] = counts.get(trade, 0) + 1
        else:
            panel("iron", face, s0 + side, s1 - side, 0.0, deep - 0.14, z - 0.1, z + 2.3, (0.03, 0.03, 0.03), True)
            place(gate, *spot(face, mid, deep - 0.13, z), face[2])
            counts["닫은 가게"] += 1
    # 가게 이름판과 지붕
    if fits and rng.random() < 0.93 * busy:
        h = min(0.78, (w - 0.1) / 2.66)
        panel("render", face, s0 + 0.03, s1 - 0.03, deep, deep + 0.05, z + 2.3, z + 2.3 + h + 0.04, PAINT[int(rng.integers(len(PAINT)))])
        picture("h", fresh("h", (trade,), spot(face, mid, 0)), spot(face, mid, deep + 0.056, z + 2.32 + h / 2), face[1], h * 2.66, h, n)
    if deep > 0.5:
        slope = 0.18
        a, b, c, e = spot(face, s0 - 0.05, 0.0, z + 3.12 + slope), spot(face, s1 + 0.05, 0.0, z + 3.12 + slope), spot(face, s1 + 0.05, deep + 0.35, z + 3.1), spot(face, s0 - 0.05, deep + 0.35, z + 3.1)
        for lift, e2, k in ((0, 1, 0.9), (-0.02, -1, 0.35)):
            quad("rust_sheet", [tuple(q + UP * lift) for q in (a, b, c, e)], [(0, 0), (w, 0), (w, deep), (0, deep)], (k,) * 3, normal=(*(n[:2] * 0.1 * e2), e2))
        panel("render", face, s0, s1, 0.0, deep, z + 2.95, z + 3.08, (0.5, 0.5, 0.48))
    if fits and w > 2.4 and rng.random() < (0.75 if trade in ("雜貨", "士多", "飯店") else 0.22) * busy:
        awning(face, s0 + 0.1, s1 - 0.1, deep + 0.06, z + 2.72)
    fronts.append(Polygon([spot(face, s, o)[:2] for s, o in ((s0, -0.05), (s1, -0.05), (s1, deep), (s0, deep))]))


def hanging(face, density, low=3.5, high=9.5, reach=2.7):
    """벽에서 길 쪽으로 내민 간판과 쇠틀(GW44692)"""
    taken = []
    d, n = np.array([*face[1], 0]), np.array([*face[2], 0])
    for _ in range(int(face[3] * density * 4)):
        if len(taken) >= face[3] * density:
            break
        s, z = rng.uniform(0.25, face[3] - 0.25), low + (high - low) * rng.beta(1.0, 1.7)
        upright = rng.random() < 0.34
        h = rng.uniform(1.6, 2.9) if upright else rng.uniform(0.5, 0.95)
        w = h * 0.25 if upright else h * 2.66
        o = rng.uniform(1.0, max(1.05, reach - w))  # 외벽 발코니(tools/facade)가 0.92m 나온다
        if any(abs(s - q[0]) < 0.45 and o < q[2] + 0.1 and o + w > q[1] - 0.1 and z < q[4] + 0.12 and z + h > q[3] - 0.12 for q in taken):
            continue
        earth = g(*spot(face, s, 0)[:2])
        z += earth
        taken.append((s, o, o + w, z - earth, z - earth + h))
        if z - earth + h > 3.2:
            c, e = spot(face, s, o), spot(face, s, o + w)
            boards.append([round(float(q), 2) for q in (c[0], c[1], e[0], e[1], z, z + h)])
        panel("paint", face, s - 0.045, s + 0.045, o, o + w, z, z + h, (0.42, 0.41, 0.38))
        allowed = None if z - earth < 4.6 else (*CLINICS, "茶室", "藥房")  # 먹을거리와 잡화 간판은 낮은 곳에만 건다
        i = fresh("v" if upright else "h", allowed, spot(face, s, 0))
        for e in (-1, 1):
            picture("v" if upright else "h", i, spot(face, s + e * 0.047, o + w / 2, z + h / 2), n * e * -1, w - 0.02, h - 0.02, d * e)
        for h2 in (z - 0.03, z + h + 0.03):
            pole(spot(face, s, 0, h2), spot(face, s, o + w, h2), 0.035)
        pole(spot(face, s, 0, z + h + rng.uniform(0.6, 1.1)), spot(face, s, o + w * 0.7, z + h + 0.03), 0.018)
        if w > 1.2:
            for e in (-1, 1):
                pole(spot(face, s + e * 0.7, 0, z + h * 0.5), spot(face, s, o + 0.05, z + h + 0.02), 0.014)
    counts["매단 간판"] += len(taken)


def street_side(face, line, far):
    """이 벽이 길을 마주 보는지"""
    m = Point(spot(face, face[3] / 2, 0.8)[:2])
    p = line.interpolate(line.project(m))
    v = np.array([p.x - m.x, p.y - m.y])
    long = np.linalg.norm(v)
    return long < far and np.dot(v / long, face[2]) > 0.75 and not town.intersects(LineString([m, p])) and Point(m).within(city_side)


path = LineString([(80, 62), (118, 76), (150, 88), (176, 101), (205, 116), (240, 131), (272, 147)])  # LUNG CHUN ROAD
for face in faces:
    town_road = street_side(face, main_road, 8.5)
    lane = not town_road and street_side(face, path, 14) and face[2][1] < -0.5
    if not (town_road or lane):
        continue
    n = max(1, round(face[3] / 3.3))
    for i in range(n):
        s0, s1 = face[3] * i / n + 0.02, face[3] * (i + 1) / n - 0.02
        deep = 0.55
        if town_road:
            gap = south.distance(LineString([spot(face, s, 0)[:2] for s in (s0, s1)]))
            deep = min(1.25, gap - 1.35)
        if deep < 0.18 or s1 - s0 < 1.1:
            continue
        for a, b in ((s0, s1), (s0, (s0 + s1) / 2), ((s0 + s1) / 2, s1)):
            if b - a < 1.1:
                continue
            q = Polygon([spot(face, s, o)[:2] for s, o in ((a, 0.06), (b, 0.06), (b, deep + 0.05), (a, deep + 0.05))])
            if q.intersects(keep) or q.intersection(town).area > 0.02 or any(q.intersection(f).area > 0.02 for f in fronts):
                continue
            shop(face, a, b, deep, 1.0 if town_road else 0.55)
            break
    if town_road:
        m = spot(face, face[3] / 2, 0)
        hanging(face, 1.05 if 60 < m[0] < 170 else 0.7, reach=min(4.2, south.distance(Point(m[:2])) + 0.6))
    else:
        hanging(face, 0.12, 3.4, 6.0, 1.9)
print(counts, "앞면", len(fronts))

# --- 길가 물건 ------------------------------------------------------------------
STEEL, BODY = (0.33, 0.35, 0.34), (0.20, 0.23, 0.21)


def drum(kind, x, y, z0, z1, r0, r1, color, hard=False, sides=14):
    q = np.linspace(0, math.tau, sides + 1)
    for a, b in zip(q, q[1:]):
        p = lambda r, t, z: (x + r * math.cos(t), y + r * math.sin(t), z)
        m = (a + b) / 2
        quad(kind, [p(r0, a, z0), p(r0, b, z0), p(r1, b, z1), p(r1, a, z1)], [(a * r0, z0), (b * r0, z0), (b * r0, z1), (a * r0, z1)], color, hard, (math.cos(m), math.sin(m), 0.01))
        shapes.tri(kind, [(x, y, z1), p(r1, a, z1), p(r1, b, z1)], [(0, 0), (r1, 0), (0, r1)], color, hard, (0, 0, 1))


def lamp_post(x, y, line):
    z = g(x, y)
    p = line.interpolate(line.project(Point(x, y)))
    v = np.array([p.x - x, p.y - y])
    side = Point(x, y).within(road)
    v = v / (np.linalg.norm(v) or 1) * (-1 if side else 1)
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


for x, y in conf["가로등"]:
    line = min((south, north, east), key=lambda q: q.distance(Point(x, y)))
    p = line.interpolate(line.project(Point(x, y)))
    v = np.array([x - p.x, y - p.y])
    if np.linalg.norm(v) < 1.0 or Point(x, y).within(road):  # 턱에서 0.45m 안쪽으로
        side = next(s for s in (city_side, north_side, east_side) if s.distance(p) < 0.01)
        t = line.project(p)
        q0, q1 = line.interpolate(t - 0.5), line.interpolate(t + 0.5)
        m = np.array([-(q1.y - q0.y), q1.x - q0.x]) * 0.42
        x, y = (p.x + m[0], p.y + m[1]) if side.contains(Point(p.x + m[0], p.y + m[1])) else (p.x - m[0], p.y - m[1])
        t = line.project(Point(x, y))
        for k in np.arange(0, 3, 0.25):  # 골목 입구를 막지 않게 턱을 따라 조금 옮긴다
            for e in (k, -k):
                m = line.interpolate(t + e)
                b = line.interpolate(t)
                q = Point(x + m.x - b.x, y + m.y - b.y)
                if q.distance(keep) > 0.15:
                    break
            else:
                continue
            x, y = q.x, q.y
            break
    lamp_post(x, y, line)
for x, y in conf["소화전"]:
    z, c = g(x, y), (0.42, 0.03, 0.02)
    for z0, z1, r0, r1 in ((-0.1, 0.08, 0.17, 0.17), (0.08, 0.62, 0.10, 0.10), (0.62, 0.70, 0.14, 0.14), (0.70, 0.84, 0.12, 0.04)):
        drum("iron", x, y, z + z0, z + z1, r0, r1, c, True)
    for a in (0.4, 2.0, 4.2):
        pole((x, y, z + 0.48), (x + 0.2 * math.cos(a), y + 0.2 * math.sin(a), z + 0.48), 0.09, c)

TAXI = [(0.35, 0.03, 0.02), (0.55, 0.55, 0.52), (0.10, 0.19, 0.14), (0.35, 0.03, 0.02), (0.08, 0.12, 0.16)]


def vehicle(x, y, turned, kind, color):
    """길가에 세운 짐차와 승합차. 특정 차종이나 상표를 본뜨지 않았다."""
    a = math.radians(turned)
    f, s = np.array([math.cos(a), math.sin(a), 0]), np.array([-math.sin(a), math.cos(a), 0])
    z = g(x, y) - KERB
    slope = (g(x + f[0], y + f[1]) - g(x - f[0], y - f[1])) / 2
    f[2] = slope
    o = np.array([x, y, z])
    at = lambda l, w, h: o + f * l + s * w + UP * h
    box3 = lambda k, l0, l1, w0, w1, h0, h1, c, hard=False: slab(k, at(l0, w0, h0), f * (l1 - l0), s * (w1 - w0), UP * (h1 - h0), c, hard)
    lorry, car = kind in ("lorry", "covered"), kind == "car"
    long, wide = (5.4, 1.9) if lorry else (4.3, 1.62 if car else 1.66)
    r = 0.38 if lorry else 0.30
    for l in (0.85, long - 1.1):
        for w in (-wide / 2 + 0.12, wide / 2 - 0.12):
            c = at(l, w, r)
            q = np.linspace(0, math.tau, 17)
            for q0, q1 in zip(q, q[1:]):
                p = lambda t, e, k=1.0: tuple(c + f * math.cos(t) * r * k + UP * math.sin(t) * r * k + s * e)
                m = math.cos((q0 + q1) / 2) * f + math.sin((q0 + q1) / 2) * UP
                quad("iron", [p(q0, -0.11), p(q1, -0.11), p(q1, 0.11), p(q0, 0.11)], [(0, 0), (0.1, 0), (0.1, 0.2), (0, 0.2)], (0.02,) * 3, normal=tuple(m))
                for e in (-0.11, 0.11):
                    shapes.tri("iron", [tuple(c + s * e), p(q0, e), p(q1, e)], [(0, 0), (0.1, 0), (0, 0.1)], (0.022,) * 3, normal=tuple(s * e))
                    shapes.tri("iron", [tuple(c + s * e * 1.03), p(q0, e * 1.03, 0.55), p(q1, e * 1.03, 0.55)], [(0, 0), (0.1, 0), (0, 0.1)], (0.3,) * 3, normal=tuple(s * e))
    half, top = wide / 2, 2.05 if lorry else 1.38 if car else 1.85
    front, rear = (3.1, 0.75) if car else (long, long - 1.65 if lorry else 0.0)
    belt = 1.18 if lorry else 0.88 if car else 1.02
    box3("carpaint", 0.0 if car else rear, long if car else front, -half, half, 0.30 if car else 0.42, belt - (0.12 if car else 0), color, True)
    if car:  # 보닛과 트렁크는 가운데로 조금 솟는다
        box3("carpaint", 0.06, long - 0.1, -half + 0.06, half - 0.06, belt - 0.12, belt, color, True)
    # 유리와 지붕은 앞으로 갈수록 좁아진다
    low = [at(l, w, belt) for l, w in ((rear, -half), (front, -half), (front, half), (rear, half))]
    high = [at(l, w, top) for l, w in ((rear + (0.5 if car else 0.05), -half + 0.1), (front - (0.75 if car else 0.38), -half + 0.1), (front - (0.75 if car else 0.38), half - 0.1), (rear + (0.5 if car else 0.05), half - 0.1))]
    for i in range(4):
        j = (i + 1) % 4
        m = np.cross(low[j] - low[i], high[i] - low[i])
        m = m if np.dot(m, (low[i] + low[j]) / 2 - (low[0] + low[2]) / 2) > 0 else -m
        quad("carpaint", [tuple(low[i]), tuple(low[j]), tuple(high[j]), tuple(high[i])], [(0, 0), (1, 0), (1, 1), (0, 1)], color, True, tuple(m))
        m = m / np.linalg.norm(m) * 0.012
        parts = 1 if i in (1, 3) else (1 if lorry else 2 if car else 3)
        for e in range(parts):
            u0, u1 = (e + 0.06 * parts / parts + 0.03) / parts, (e + 0.94) / parts
            mix = lambda u, v: tuple((low[i] * (1 - u) + low[j] * u) * (1 - v) + (high[i] * (1 - u) + high[j] * u) * v + m)
            quad("glass", [mix(u0, 0.1), mix(u1, 0.1), mix(u1, 0.86), mix(u0, 0.86)], [(0, 0), (1, 0), (1, 1), (0, 1)], (0.03, 0.04, 0.045), normal=tuple(m))
    quad("carpaint", [tuple(p) for p in high], [(0, 0), (1, 0), (1, 1), (0, 1)], color, True, (0, 0, 1))
    front = long
    box3("iron", front - 0.02, front + 0.10, -half, half, 0.40, 0.58, (0.12,) * 3)
    for e in (-1, 1):
        low2 = 0.56 if car else 0.70
        box3("paint", front, front + 0.03, e * (half - 0.32) - 0.13, e * (half - 0.32) + 0.13, low2, low2 + 0.14, (0.8, 0.8, 0.72))
        box3("paint", -0.03, 0.0, e * (half - 0.14) - 0.06, e * (half - 0.14) + 0.06, 0.72, 0.92, (0.45, 0.02, 0.01))
        if not car:
            pole(at(front - 0.3, e * half, 1.5), at(front - 0.1, e * (half + 0.2), 1.6), 0.02)
    box3("paint", front + 0.1, front + 0.11, -0.26, 0.26, 0.43, 0.55, (0.75, 0.74, 0.68))
    front = long
    if car:
        box3("iron", -0.06, 0.03, -half, half, 0.34, 0.50, (0.12,) * 3)
        if color[0] > 0.3 and color[1] < 0.1:  # 택시: 지붕 표시등
            box3("paint", 1.75, 1.87, -0.2, 0.2, top, top + 0.1, (0.7, 0.7, 0.62))
    if lorry:  # 나무 짐칸과 덮개
        box3("iron", 0.0, rear, -0.4, 0.4, 0.5, 0.72, (0.03,) * 3)
        box3("boards", 0.0, rear - 0.08, -half - 0.05, half + 0.05, 0.86, 0.96, (0.7, 0.65, 0.6), True)
        for e in (-1, 1):
            for h in (1.0, 1.24, 1.48):
                box3("boards", 0.0, rear - 0.08, e * (half + 0.03) - 0.02, e * (half + 0.03) + 0.02, h, h + 0.2, (0.6, 0.75, 0.62), h < 1.1)
            for l in (0.03, 1.2, 2.4, rear - 0.12):
                pole(at(l, e * (half + 0.03), 0.9), at(l, e * (half + 0.03), 1.75), 0.05)
        for h in (1.0, 1.24, 1.48):
            box3("boards", -0.02, 0.02, -half, half, h, h + 0.2, (0.6, 0.75, 0.62))
        if kind == "covered":  # 쇠테 위에 씌운 풀빛 천(GW22836)
            green, arch = (0.085, 0.10, 0.07), [(-half - 0.06, 1.0), (-half - 0.06, 2.1), (-half + 0.18, 2.42), (0.0, 2.52), (half - 0.18, 2.42), (half + 0.06, 2.1), (half + 0.06, 1.0)]
            for (w0, h0), (w1, h1) in zip(arch, arch[1:]):
                m = s * (h0 - h1) + UP * (w1 - w0)
                m = m if np.dot(m, s * (w0 + w1) / 2 + UP * ((h0 + h1) / 2 - 1.4)) > 0 else -m
                for e, k2 in ((1, 1.0), (-1, 0.4)):
                    quad("canvas", [tuple(at(l, w, h) + m * 0.01 * e) for l, w, h in ((-0.05, w0, h0), (rear - 0.05, w0, h0), (rear - 0.05, w1, h1), (-0.05, w1, h1))], [(0, 0), (3, 0), (3, 1), (0, 1)], [c * k2 for c in green], normal=tuple(m * e))
        for l, w, k in ((0.7, -0.4, 1), (0.7, 0.45, 1), (1.7, 0.1, 1), (2.6, -0.35, 1), (2.6, 0.5, 1)):
            place(["sack_stack", "carton_stack", "basket_pile"][int(rng.integers(3))], *at(l, w, 0.96), (s[0], s[1]))
    elif not car:
        box3("carpaint", 0.0, long, -half - 0.005, half + 0.005, 0.95, 1.0, (0.5, 0.5, 0.48))


for i, (x, y, turned, kind) in enumerate(conf["세운_차"]):
    vehicle(x, y, turned, kind, TAXI[i % 5])

# 가게 앞 살림과 쓰레기
gutter = lambda o: (lambda t: (lambda p, q: (p.x + (q.y - p.y) / max(p.distance(q), 0.01) * o, p.y - (q.x - p.x) / max(p.distance(q), 0.01) * o))(main_road.interpolate(t), main_road.interpolate(t + 0.3)))
goods = ["bin_broom", "rubbish_heap", "carton_stack", "sack_stack", "crates_basins", "bicycle", "plant_pot", "tub_blue", "barrel_red", "basket_pile", "cartons_folded", "bin_steel", "bags_pile"]
built = unary_union(fronts)
clear = unary_union([kerb_way.buffer(0.36), keep])
spots = []


def drop(prop, p, z, face):
    r = SIZE[prop]
    q = Point(p)
    if q.buffer(r).intersects(clear) or any(q.distance(o) < r + e for o, e in spots):
        return
    spots.append((q, r))
    place(prop, *p, z, face)


BLACK = (0.035, 0.035, 0.035)
for s0, s1 in ((52, 61), (63.5, 72), (112, 121), (124, 133), (136, 145)):  # 턱을 따라 선 검은 두 줄 난간(GW44692). 자리는 추정
    posts = [np.array(gutter(0.13)(t)) for t in np.linspace(s0, s1, max(2, round((s1 - s0) / 1.5)) + 1)]
    if any(Point(p).within(clear) for p in posts):
        continue
    for p in posts:
        pole((*p, g(*p) - 0.05), (*p, g(*p) + 0.95), 0.055, BLACK)
        spots.append((Point(p), 0.03))
    for p, q in zip(posts, posts[1:]):
        for h in (0.5, 0.92):
            pole((*p, g(*p) + h), (*q, g(*q) + h), 0.045, BLACK)
        for c in ((*p, g(*p) - 0.1), (*q, g(*q) - 0.1), (*q, g(*q) + 0.95), (*p, g(*p) - 0.1), (*q, g(*q) + 0.95), (*p, g(*p) + 0.95)):
            solid.extend(world(c))
for f in fronts:  # 가게 앞에 내놓은 바구니, 통, 짐(GW22836)
    c = list(f.exterior.coords)
    a, b = np.array(c[3]), np.array(c[2])
    n = np.array([b[1] - a[1], -(b[0] - a[0])]) / np.linalg.norm(b - a)
    if zlib.crc32(repr(c[3]).encode()) % 6 == 0:  # 가게 앞의 노랗고 둥근 등(GW44692)
        p = a + (b - a) * 0.08
        place("lamp_globe", *p, g(*p) + 2.55, n)
    for t in (0.1, 0.32, 0.68, 0.9):
        if rng.random() < 0.62:
            p = a + (b - a) * t + n * rng.uniform(0.26, 0.42)
            drop(goods[int(rng.integers(len(goods)))], p, g(*p), n)
for t in np.arange(3, main_road.length, 2.6):  # 턱 쪽에 줄지은 통과 상자
    if rng.random() < 0.42:
        p = np.array(gutter(rng.uniform(0.27, 0.34))(t))
        if all(math.dist(p, q) > 1.0 for q in conf["소화전"] + conf["가로등"]):
            drop(["tub_blue", "barrel_red", "bin_steel", "bin_steel", "handcart", "bin_broom", "basket_pile"][int(rng.integers(7))], p, g(*p), (1, 0))
for t in np.arange(5, main_road.length, 11.0):  # 턱 옆에 내놓은 쓰레기(GW44692)
    if rng.random() < 0.55:
        p = gutter(-0.45)(t + rng.uniform(-3, 3))
        drop(["rubbish_heap", "bags_pile", "bags_pile", "handcart"][int(rng.integers(4))], p, g(*p) - KERB, (1, 0))
litter(lambda: (lambda p: (*p, g(*p) - KERB + 0.012))(gutter(-abs(rng.normal(0, 0.35)) - 0.05)(rng.uniform(1, main_road.length - 1))), 900, 0.06, 0.8)
litter(lambda: (lambda p: (*p, g(*p) + 0.014))(gutter(rng.uniform(0.2, 2.0))(rng.uniform(1, main_road.length - 1))), 420, 0.05, 0.6)

# --- 동쪽: 쉼터, 사당, 임시 건물 ------------------------------------------------------------
CONCRETE = (0.82, 0.8, 0.74)
q = conf["쉼터_둘레"]
for i, (a, b) in enumerate(zip(q, q[1:] + q[:1])):
    line = LineString([a, b])
    d = np.array([b[0] - a[0], b[1] - a[1]]) / line.length
    s = 0.0
    while s < line.length - 0.05:  # 낮은 담과 난간. 짧은 두 변 가운데는 비워 드나든다
        e = min(s + 1.6, line.length)
        m = line.interpolate((s + e) / 2)
        if not (i in (0, 2) and abs((s + e) / 2 - line.length / 2) < 1.6):
            p0, z = a + d * s, g(m.x, m.y)
            slab("render", (p0[0] + d[1] * 0.09, p0[1] - d[0] * 0.09, z - 0.4), (*(d * (e - s)), 0), (-d[1] * 0.18, d[0] * 0.18, 0), UP * 0.82, CONCRETE, True)
            for h in (0.62, 0.86):
                pole((*p0, z + h), (*(p0 + d * (e - s)), z + h), 0.04, (0.05, 0.13, 0.08))
            pole((*p0, z + 0.3), (*p0, z + 0.88), 0.045, (0.05, 0.13, 0.08))
        s = e
c = np.array(garden.centroid.coords[0])
axis = np.array([0.62, 0.78])
side = np.array([-axis[1], axis[0]])
mid = lambda a, b: np.array([(a[0] + b[0]) / 2, (a[1] + b[1]) / 2])
inn, out2 = mid(q[0], q[1]), mid(q[2], q[3])
garden_path = LineString([(233.2, 250.6), out2 + axis * 0.7, out2 - axis * 1.2, c, inn + axis * 1.6])
for l, w in ((-6.0, 1.9), (-3.0, -1.9), (1.8, 2.0), (4.5, -1.9), (7.0, 1.9)):
    p = c + axis * l + side * w
    if garden.buffer(-0.7).contains(Point(p)) and garden_path.distance(Point(p)) > 0.95:
        z = g(*p)
        drum("render", *p, z - 0.2, z + 0.36, 0.62, 0.62, CONCRETE, True, 12)
        drum("soil", *p, z + 0.3, z + 0.37, 0.52, 0.52, WHITE, sides=12)
        tree(*p, z + 0.3, rng.uniform(5.0, 6.5), rng.uniform(1.5, 2.0), 560, 1.9)
for l, w in ((-5, -1.7), (-0.6, 1.5), (4.0, 1.6), (3.4, -1.7)):  # 콘크리트 의자
    p = c + axis * l + side * w
    if garden.buffer(-0.5).contains(Point(p)) and garden_path.distance(Point(p)) > 0.6:
        z = g(*p)
        for e in (-0.6, 0.6):
            slab("render", (*(p + axis * (e - 0.08) - side * 0.18), z - 0.1), (*(axis * 0.16), 0), (*(side * 0.36), 0), UP * 0.48, CONCRETE, True)
        slab("render", (*(p - axis * 0.85 - side * 0.21), z + 0.38), (*(axis * 1.7), 0), (*(side * 0.42), 0), UP * 0.08, CONCRETE, True)

x, y, w, deep = conf["사당"]
setup({"원점": [x, y], "동쪽_방향": [0.783, -0.622]})
Z = max(g(x + a, y + b) for a in (-1.5, 1.5) for b in (-1.5, 1.5)) + 0.1
shapes.block("granite", -w / 2, w / 2, -deep / 2, deep / 2, Z - 0.6, Z, (0.75, 0.74, 0.7))
for p in ((-w / 2, -deep / 2, Z), (w / 2, -deep / 2, Z), (w / 2, -deep / 2 - 0.9, Z - 0.5), (-w / 2, -deep / 2, Z), (w / 2, -deep / 2 - 0.9, Z - 0.5), (-w / 2, -deep / 2 - 0.9, Z - 0.5)):  # 턱을 오르는 비탈
    solid.extend(world(p))
shapes.block("granite", -0.7, 0.7, -deep / 2 - 0.35, -deep / 2, Z - 0.6, Z - 0.13, (0.7, 0.69, 0.65), False)
shrine(0, deep / 2 - 0.15, Z, 1.6, 1.0, 1.9)
for u in (-w / 2 + 0.1, w / 2 - 0.1):
    for v, h in ((-deep / 2 + 0.1, 2.35), (deep / 2 - 0.1, 2.75)):
        shapes.block("iron", u - 0.035, u + 0.035, v - 0.035, v + 0.035, Z, Z + h, (0.10, 0.06, 0.05))
for lift, k, e in ((0, 0.85, 1), (-0.02, 0.4, -1)):
    quad("rust_sheet", [(-w / 2 - 0.3, -deep / 2 - 0.4, Z + 2.3 + lift), (w / 2 + 0.3, -deep / 2 - 0.4, Z + 2.3 + lift), (w / 2 + 0.3, deep / 2 + 0.2, Z + 2.8 + lift), (-w / 2 - 0.3, deep / 2 + 0.2, Z + 2.8 + lift)], [(0, 0), (4, 0), (4, 3), (0, 3)], (k,) * 3, normal=(0, -0.1 * e, e))
quad("rust_sheet", [(-w / 2 + 0.1, deep / 2 - 0.06, Z), (w / 2 - 0.1, deep / 2 - 0.06, Z), (w / 2 - 0.1, deep / 2 - 0.06, Z + 2.7), (-w / 2 + 0.1, deep / 2 - 0.06, Z + 2.7)], [(0, 0), (3.2, 0), (3.2, 2.7), (0, 2.7)], (0.6, 0.35, 0.3), True, (0, -1, 0))
m = turn((0, -1, 0))
label = {"text": "福德", "size": 0.0045, "color": [0.75, 0.5, 0.12], "at": world((0, -deep / 2 - 0.36, Z + 2.12)), "yaw": round(math.degrees(math.atan2(m[0], m[2])), 2)}  # 龍城路 밖에 福德廟가 있었다는 글(docs/research.md 7절). 이 사당인지는 추정
shapes.block("wood", -0.6, 0.6, -deep / 2 - 0.35, -deep / 2 - 0.32, Z + 1.93, Z + 2.3, RED, False)
for u in (-1.2, 1.2):
    lantern(u, -0.9, Z + 1.75)
place("plant_pot", -1.35, 0.4, Z, (0, -1))
place("plant_pot", 1.35, 0.5, Z, (0, -1))
setup({"원점": [0, 0], "동쪽_방향": [1, 0]})

TIN = [(0.75, 0.74, 0.72), (0.5, 0.62, 0.55), (0.8, 0.55, 0.42), (0.62, 0.66, 0.72)]
doors = 0
lanes = unary_union([w.buffer(0.75) for w in walks])
for name, shape in zip(conf["임시_건물"], sheds):
    whole = shape.buffer(-0.15).difference(town.buffer(0.06)).difference(lanes).difference(unary_union(fronts)).buffer(-0.35).buffer(0.35, join_style="mitre")
    for body in getattr(whole, "geoms", [whole]):
        if body.is_empty or body.area < 3.5:
            continue
        long = LineString(body.minimum_rotated_rectangle.exterior.coords[:2]), LineString(body.minimum_rotated_rectangle.exterior.coords[1:3])
        L = max(long, key=lambda q: q.length)
        a, b = map(np.array, L.coords)
        d = (b - a) / L.length
        for i in range(n := max(1, round(L.length / 4.2))):  # 긴 터를 4m 남짓한 칸으로 나눈다
            s0, s1 = L.length * i / n, L.length * (i + 1) / n
            m = np.array([-d[1], d[0]])
            strip = Polygon([a + d * s0 - m * 30, a + d * s1 - m * 30, a + d * s1 + m * 30, a + d * s0 + m * 30])
            for unit in getattr(body.intersection(strip), "geoms", [body.intersection(strip)]):
                if unit.geom_type != "Polygon" or unit.area < 2.5:
                    continue
                unit = unit.simplify(0.05)
                h, color, away = rng.uniform(2.35, 2.9), TIN[int(rng.integers(4))], np.array([0.79, 0.61]) * rng.uniform(0.05, 0.12)
                cx, cy = unit.centroid.coords[0]
                floor = max(g(*p) for p in unit.exterior.coords)
                top = lambda x, y: floor + h - (x - cx) * away[0] - (y - cy) * away[1]
                for lift, k in ((0.0, 0.85), (-0.03, 0.35)):
                    for t in shapely.constrained_delaunay_triangles(unit.buffer(0.12, join_style="mitre")).geoms:
                        c3 = [p[:2] for p in t.exterior.coords[:3]]
                        shapes.tri("rust_sheet", [(*p, top(*p) + lift) for p in c3], c3, [c2 * k for c2 in color], lift == 0, (0, 0, 1 if lift == 0 else -1))
                if unit.area > 7 and rng.random() < 0.5:
                    place("roof_junk", cx, cy, top(cx, cy) + 0.02, (1, 0))
                ring2 = list(shapely.geometry.polygon.orient(unit, 1).exterior.coords)
                for p, r in zip(ring2, ring2[1:]):
                    p, r = np.array(p), np.array(r)
                    size = np.linalg.norm(r - p)
                    if size < 0.2:
                        continue
                    e = (r - p) / size
                    out = np.array([e[1], -e[0]])
                    probe = Point((p + r) / 2 + out * 0.5)
                    if body.contains(probe) or town.distance(probe) < 0.45 and town.contains(Point((p + r) / 2 + out * 0.3)):
                        continue
                    hole = (size / 2 - 0.5, size / 2 + 0.5) if size > 1.9 else None
                    for s2, s3 in ((0, hole[0]), (hole[1], size)) if hole else ((0, size),):
                        q0, q1 = p + e * s2, p + e * s3
                        quad("rust_sheet", [(*q0, g(*q0) - 0.1), (*q1, g(*q1) - 0.1), (*q1, top(*q1)), (*q0, top(*q0))], [(s2, 0), (s3, 0), (s3, h), (s2, h)], [c2 * 0.8 for c2 in color], True, (*out, 0))
                    if hole:  # 문: 널문이나 어두운 안쪽
                        q0, q1 = p + e * hole[0], p + e * hole[1]
                        z = max(g(*q0), g(*q1))
                        inner = -out * 0.06
                        quad("boards", [(*(q0 + inner), z - 0.1), (*(q1 + inner), z - 0.1), (*(q1 + inner), z + 2.0), (*(q0 + inner), z + 2.0)], [(0, 0), (1, 0), (1, 2), (0, 2)], (0.6, 0.65, 0.6), True, (*out, 0))
                        quad("rust_sheet", [(*q0, z + 2.0), (*q1, z + 2.0), (*q1, top(*q1)), (*q0, top(*q0))], [(0, 2), (1, 2), (1, h), (0, h)], [c2 * 0.8 for c2 in color], True, (*out, 0))
                        doors += 1
                        spare = (p + r) / 2 + e * min(1.1, size / 2 - 0.2) + out * 0.45
                        if rng.random() < 0.6 and not Point(spare).buffer(0.5).intersects(unary_union([town, lanes, keep, garden.boundary])):
                            place(["sack_stack", "carton_stack", "barrel_red", "crates_basins", "basket_pile", "plant_pot", "bicycle"][int(rng.integers(7))], *spare, g(*spare), out)
print("임시 건물 문", doors)

# --- 운동장, 울타리, 나무 -------------------------------------------------------------
LINE = (0.55, 0.55, 0.5)


def fence(points, high, gaps=(), mesh=True):
    line = LineString(points)
    n = max(1, round(line.length / 2.5))
    pts = [line.interpolate(i / n, normalized=True) for i in range(n + 1)]
    for a, b in zip(pts, pts[1:]):
        m = Point((a.x + b.x) / 2, (a.y + b.y) / 2)
        if any(m.distance(Point(q)) < 1.6 for q in gaps) or town.distance(m) < 0.3:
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
c0, c1, c2, c3 = map(np.array, conf["농구장"])
r, u = (c1 - c0) / np.linalg.norm(c1 - c0), (c3 - c0) / np.linalg.norm(c3 - c0)
hoops = []
for k in range(4):  # 농구장 네 면(면의 수는 추정)
    o = c0 + r * (2.0 + 17.8 * k) + u * 1.8
    W, H = 15.0, 26.0
    stripes(o, r, u, [(0, 0, W, 0), (W, 0, W, H), (W, H, 0, H), (0, H, 0, 0), (0, H / 2, W, H / 2), *arc(W / 2, H / 2, 1.8, 0, math.tau), *[s for y0, e in ((0, 1), (H, -1)) for s in [(W / 2 - 1.8, y0, W / 2 - 1.8, y0 + 5.8 * e), (W / 2 + 1.8, y0, W / 2 + 1.8, y0 + 5.8 * e), (W / 2 - 1.8, y0 + 5.8 * e, W / 2 + 1.8, y0 + 5.8 * e)]]])
    hoops += [(o + r * W / 2, u), (o + r * W / 2 + u * H, -u)]
w0, w1, w2, _ = map(np.array, conf["서쪽_농구장"])
hoops.append(((w1 + w2) / 2 - (w1 - w0) / np.linalg.norm(w1 - w0) * 1.5, (w0 - w1) / np.linalg.norm(w1 - w0)))
for p, d in hoops:
    z = g(*p)
    s = np.array([-d[1], d[0]])
    base = p - d * 0.6
    drum("iron", *base, z - 0.1, z + 3.0, 0.07, 0.06, (0.25, 0.3, 0.33), True)
    pole((*base, z + 3.0), (*(p + d * 0.9), z + 3.2), 0.08, (0.25, 0.3, 0.33))
    slab("paint", (*(p + d * 0.9 - s * 0.9), z + 2.75), (*(s * 1.8), 0), (*(d * 0.04), 0), UP * 1.05, (0.62, 0.6, 0.55))
    ring3 = [p + d * 1.2 + np.array([math.cos(a), math.sin(a)]) * 0.23 for a in np.linspace(0, math.tau, 13)]
    for a, b in zip(ring3, ring3[1:]):
        pole((*a, z + 3.05), (*b, z + 3.05), 0.02, (0.5, 0.12, 0.03))
gate = c0 + r * 30 + u * 0
fence([c0, c1, c2, c3, c0], 3.0, [tuple(c3 + r * 6), tuple(c3 + r * 40), tuple(c0 + r * 30)])
fence([tuple(w0), tuple(w1), tuple(w2)], 3.0, [tuple(w1 * 0.6 + w2 * 0.4)])
f0, f1, f2, f3 = map(np.array, conf["축구장"])
r2, u2 = (f1 - f0) / np.linalg.norm(f1 - f0), (f3 - f0) / np.linalg.norm(f3 - f0)
stripes(f0 + r2 * 1.5 + u2 * 1.5, r2, u2, [(0, 0, 45, 0), (45, 0, 45, 78), (0, 78, 0, 0), (0, 39, 45, 39), *arc(22.5, 39, 8, 0, math.tau), (10, 0, 10, 14), (10, 14, 35, 14), (35, 14, 35, 0)])
o = f0 + r2 * 24 + u2 * 1.5
z = g(*o)
for s in (-3.66, 3.66):
    pole((*(o + r2 * s), z), (*(o + r2 * s), z + 2.44), 0.12, (0.75,) * 3)
pole((*(o - r2 * 3.7), z + 2.44), (*(o + r2 * 3.7), z + 2.44), 0.12, (0.75,) * 3)
fence([f0, f1], 2.4)
# 1987년 5월에 공사 중이던 남서쪽 터: 가림막만 둔다
hoard = [(31, 90), (44, 66), (80, 53), (120, 69), (160, 82), (178, 88)]
fence(hoard, 2.4, mesh=False)

green = [(284, 135), (279, 142), (292, 112), (204, 112), (198, 96), (214, 70), (246, 62), (263, 80), (285, 82), (186, 84), (12, 158), (4, 146), (8, 108), (24, 92), (256, 226), (245.5, 226), (253.5, 209)]
crowns = 0
for x, y in green:
    p = Point(x, y)
    if p.within(road) or town.distance(p) < 2.5 or any(s.distance(p) < 1.2 for s in sheds):
        continue
    tree(x, y, g(x, y), rng.uniform(5.5, 8.5), rng.uniform(1.9, 2.8), 800, 2.1)
    crowns += 1
print("나무", crowns)

# --- 길 건너와 길 끝의 아파트 ---------------------------------------------------------
STOREY = 2.75
CREAM, FIN = (0.80, 0.77, 0.66), (0.90, 0.87, 0.76)
WASH = [(0.62, 0.62, 0.6), (0.2, 0.3, 0.45), (0.5, 0.16, 0.14), (0.55, 0.5, 0.36), (0.16, 0.32, 0.26), (0.7, 0.68, 0.62)]


def upright(kind, a, c, z0, z1, n, color, top=None):
    """a에서 c까지의 벽 한 장. top을 주면 그림의 세로를 옥상에서 재어 층이 맞는다."""
    w, top = math.dist(a, c), z1 if top is None else top
    quad(kind, [(*a, z0), (*c, z0), (*c, z1), (*a, z1)], [(0, z0 - top), (w, z0 - top), (w, z1 - top), (0, z1 - top)], color, normal=(*n, 0))


def gallery(a, c, base, top, floors):
    """긴 난간 복도가 층마다 이어지고 창 없는 세로 벽이 나누는 앞면(GW17591, 1989년 항공사진). a, c는 바깥에서 보아 왼쪽과 오른쪽"""
    a, c = np.array(a, float), np.array(c, float)
    long = np.linalg.norm(c - a)
    d = (c - a) / long
    n = np.array([d[1], -d[0]])
    deep = 1.45
    upright("estate", a - n * deep, c - n * deep, base, top, n, CREAM)
    for i in range(floors + 1):
        z = top - i * STOREY
        slab("render", (*(a - n * deep), z - 0.16), (*(d * long), 0), (*(n * deep), 0), UP * 0.16, FIN)
        if i:  # 난간벽과 그 위의 쇠막대
            slab("render", (*(a - n * 0.1), z), (*(d * long), 0), (*(n * 0.1), 0), UP * 0.86, FIN)
            pole((*(a - n * 0.05), z + 1.02), (*(c - n * 0.05), z + 1.02), 0.04, (0.2, 0.2, 0.2))
    bays = max(1, round(long / 6.4))
    for k in range(bays + 1):
        p = a + d * min(max(long * k / bays - 0.35, 0), long - 0.7)
        slab("render", (*(p - n * deep), base), (*(d * 0.7), 0), (*(n * (deep + 0.12)), 0), UP * (top + 0.9 - base), FIN)
    for i in range(1, floors + 1):  # 난간에 걸친 빨래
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


def tower(shape, base, top):
    """계단탑: 창 없는 벽에 층마다 가로로 뚫린 틈"""
    for a, c, n in sides(shape):
        upright("render", a, c, base, top, n, FIN)
        w, v = math.dist(a, c), (np.array(c) - a) / math.dist(a, c)
        z = base + 1.6
        while w > 3 and z < top - 1.5:
            for h in (0, 0.22, 0.44):
                p, q = np.array(a) + v * (w / 2 - 1.1) + np.array(n) * 0.02, np.array(a) + v * (w / 2 + 1.1) + np.array(n) * 0.02
                upright("iron", p, q, z + h, z + h + 0.13, n, (0.05, 0.05, 0.05))
            z += STOREY
    lid(shape, top)


mei = conf["아파트"]["美東樓"]
low = min(g(*q) for part in mei["동"] for q in part) - 0.5
roofs = []
for part in mei["동"]:  # 판마다 비탈을 따라 옥상 높이가 다르다
    p = Polygon(part)
    top = max(g(*q) for q in part) + 0.6 + mei["층수"] * STOREY
    roofs.append(top)
    outer = unary_union([Polygon(q).buffer(0.05, join_style="mitre") for q in mei["동"] + mei["계단탑"] if q is not part])
    core = p
    for a, c, n in sides(p):
        base = min(g(*a), g(*c)) - 0.5
        if math.dist(a, c) < 14:  # 옆벽: 창 없는 벽 둘 사이로 복도 끝이 보인다
            v = (np.array(c) - a) / math.dist(a, c)
            w = math.dist(a, c)
            if outer.contains(Point((np.array(a) + c) / 2)):
                continue
            for s, e in ((1.45, w * 0.42), (w * 0.58, w)) if n[0] < 0 else ((0, w * 0.42), (w * 0.58, w - 1.45)):
                upright("render", np.array(a) + v * s, np.array(a) + v * e, base, top + 0.9, n, FIN)
            upright("estate", np.array(a) + v * w * 0.42 - np.array(n) * 0.6, np.array(a) + v * w * 0.58 - np.array(n) * 0.6, base, top, n, (0.4, 0.39, 0.34), top)
        elif n[1] < 0:
            gallery(a, c, base, top, mei["층수"])
        else:
            upright("estate", a, c, base, top, n, CREAM)
            upright("render", a, c, top, top + 0.9, n, FIN)
    lid(p, top, "footway", (0.8, 0.78, 0.72))
    m, r = p.centroid, max(sides(p), key=lambda q: math.dist(*q[:2]))
    v = (np.array(r[1]) - r[0]) / math.dist(*r[:2])
    for s in (-0.3, 0.12, 0.34):  # 옥상 물탱크
        o = np.array([m.x, m.y]) + v * s * math.dist(*r[:2])
        slab("render", (*(o - v * 1.6 + np.array([-v[1], v[0]]) * 1.0), top), (*(v * 3.2), 0), (*(np.array([-v[1], v[0]]) * 2.2), 0), UP * rng.uniform(1.6, 2.4), CREAM)
for k, q in enumerate(mei["계단탑"]):
    tower(Polygon(q), low, max(roofs[k:k + 2]) + 2.8)
q = Polygon(mei["낮은_단"])
z = max(g(*v) for v in mei["낮은_단"]) + 2 * STOREY + 0.6
for a, c, n in sides(q):
    upright("estate" if math.dist(a, c) > 14 else "render", a, c, g(*a) - 1, z, n, CREAM)
    upright("render", a, c, z, z + 0.9, n, FIN)
lid(q, z)
front = LineString([[31, 201.7], [46, 205.8], [78, 215.5]])  # 길 쪽으로 나온 한 층짜리 단
base, step = g(46, 204) - 1, front.offset_curve(-2.4)
shelf = Polygon([*front.coords, *list(step.coords)[::-1]]).buffer(0)
for a, c, n in sides(shelf):
    upright("render", a, c, base, base + 4.4, n, CREAM)
lid(shelf, base + 4.4)

# 뒤의 깎은 비탈: 회색 시멘트를 뿌린 면에 가로 단과 물길(GW17591, GW22837). 자리와 높이는 추정
crest = [(-70, 214), (0, 232), (50, 246), (84, 262), (104, 288)]
back = LineString(crest)
for k in range(4):
    inner, outer = back.offset_curve(k * 8.5), back.offset_curve(k * 8.5 + 6.6)
    level = lambda s, up: 22.0 + up * 7.6 * min(1.0, (1 - s) * 3.2)
    rows = np.linspace(0, 1, 45)
    for s, e in zip(rows, rows[1:]):
        lo = [inner.interpolate(v, normalized=True).coords[0] for v in (s, e)]
        hi = [outer.interpolate(v, normalized=True).coords[0] for v in (s, e)]
        ledge = [back.offset_curve((k + 1) * 8.5).interpolate(v, normalized=True).coords[0] for v in (s, e)]
        for (p, h0, q, h1, tone) in ((lo, k, hi, k + 1, 0.82), (hi, k + 1, ledge, k + 1, 1.0)):
            pts = [(*p[0], level(s, h0)), (*p[1], level(e, h0)), (*q[1], level(e, h1)), (*q[0], level(s, h1))]
            L = back.length
            m = np.cross(np.array(pts[1]) - pts[0], np.array(pts[3]) - pts[0])
            m = m if m[2] > 0 else -m
            quad("render", pts, [(s * L, h0 * 9), (e * L, h0 * 9), (e * L, h0 * 9 + 9), (s * L, h0 * 9 + 9)], tuple(c * tone for c in (0.72, 0.70, 0.64)), normal=tuple(m / max(np.linalg.norm(m), 1e-6)))

b = conf["아파트"]["길_끝"]
p = shapely.geometry.polygon.orient(Polygon(b["윤곽"]), 1)
base, top = min(g(*q) for q in p.exterior.coords) - 0.5, max(g(*q) for q in p.exterior.coords) + 0.6 + b["층수"] * STOREY
for a, c, n in sides(p):
    if math.dist(a, c) > 20 and n[1] < 0:
        gallery(a, c, base, top, b["층수"])
    else:
        upright("render" if math.dist(a, c) < 20 else "estate", a, c, base, top + 0.9, n, CREAM, top)
lid(p, top)

# --- 걷는 길 --------------------------------------------------------------------
line3 = lambda q, low=0.0: [[round(x, 3), round(y, 3), round(g(x, y) - low, 3)] for x, y in q.segmentize(1.0).coords]
walk = [line3(kerb_way.simplify(0.02))]
start = kerb_way.interpolate(kerb_way.length)
walk.append(line3(LineString([start, (197.5, 279.3), (204.5, 277.3), (216, 268), (228.5, 258.2), (233.6, 253.0), (236.0, 248.3), (238.6, 240), (242, 229), (249.4, 216.8), (259.6, 195.2), (266.2, 183.2), (269.6, 176.8)])))
walk.append(line3(garden_path))
step = [tuple(np.array([235.05, 235.15]) - axis * k) for k in (4.2, 2.3)]
walk.append(line3(LineString([(238.6, 240), (239.2, 232.0), step[0], step[1]])))
walk += [line3(k) for k in links]
fine = [i for i, w in enumerate(walk) if LineString([p[:2] for p in w]).distance(town) < 0.2]
print("골목에서 큰길로 나오는 곳", len(links), "건물에 너무 가까운 길", fine)
route["routes"] = [r for r in route["routes"] if r["kind"] != "street"] + [{"id": f"V{i + 1:02d}", "kind": "street", "pts": p} for i, p in enumerate(walk)]
json.dump(route, open("game/data/route.json", "w"), ensure_ascii=False)
count = save("street", many={}, boards=boards, label=label)
print("바깥", count, "충돌", len(solid) // 9, "소품", len(props))
