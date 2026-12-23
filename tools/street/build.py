"""성채 바깥: 東頭村道와 동쪽 길, 보도, 1층 치과와 가게, 간판, 쉼터, 사당, 임시 건물, 운동장.

plan.py와 tools/alley 다음에 실행한다. 입력: data/street.json(1987년 측량도에서 읽은 자리), tools/graybox/work/street.json(건물 윤곽).
결과: game/data/street.bin, street.json, street_collide.bin, route.json의 V01부터
좌표는 (x, y, 해발)을 그대로 쓴다. x는 동쪽, y는 북쪽이다.
"""
import csv
import glob
import json
import math
import sys
import zlib

import numpy as np
import shapely
from shapely import wkt
from shapely.affinity import rotate
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import substring, unary_union
from shapely.strtree import STRtree

sys.path[:0] = ["tools/yamen", "tools/around"]
from land import g, given  # noqa: E402
from parts import *  # noqa: E402,F403
import shapes  # noqa: E402
from shapes import IRON, RED, WHITE, lantern, lawn, litter, place, props, quad, rng, save, setup, shrine, solid, tree, tube, turn, world  # noqa: E402

conf = json.load(open("data/street.json"))
setup({"원점": [0, 0], "동쪽_방향": [1, 0]})
work = {k: wkt.loads(v) for k, v in json.load(open("tools/graybox/work/street.json")).items()}
town, edge = work["city"], work["edge"]
shapely.prepare(town)
gone = given()  # 주변 동네 스크립트(tools/around)가 땅까지 만드는 자리는 비운다
shapely.prepare(gone)
ours = lambda *p: not gone.contains(Point(*p))
pieces = lambda q: [p for p in getattr(q.difference(gone), "geoms", [q.difference(gone)]) if p.length > 0.5]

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
scraps = [q for q in getattr(grass, "geoms", [grass]) if q.area < 12]  # 보도 사이에 낀 자투리는 잔디가 아니라 보도다
print("보도로 돌린 자투리", [(round(q.centroid.x), round(q.centroid.y), round(q.area, 1)) for q in scraps])
paved, grass = paved.union(unary_union(scraps)), grass.difference(unary_union(scraps))
paved, dirt, grass = (q.difference(lip) for q in (paved, dirt, grass))
detail = box(-10, 40, 300, 300)
for shape, kind, step, color in ((paved, "footway", 2.0, WHITE), (play, "asphalt", 3.0, (1.15, 1.2, 1.1)), (dirt, "soil", 4.0, (2.4, 2.1, 1.7)), (grass, "grass", 4.0, WHITE), (north_side.union(east_side), "footway", 4.0, WHITE), (island, "footway", 2.0, WHITE)):
    shape = shape.difference(gone)
    lawn(shape.intersection(detail), g, kind, step, color)
    lawn(shape.intersection(area).difference(detail), g, kind, 12.0, color)
lawn(lip.intersection(free), lambda x, y: g(x, y) - 0.012, "footway", 0.5)
lawn(edge.boundary.buffer(0.3).difference(town.buffer(0)).difference(gone), lambda x, y: g(x, y) - 0.05, "footway", 0.5)  # 골목 바닥과 보도의 높이가 조금 달라도 이음매가 비치지 않게 밑에 깐다
lawn(road.intersection(detail).difference(gone), lambda x, y: g(x, y) - KERB, "asphalt", 2.0)
lawn(road.difference(detail).difference(gone), lambda x, y: g(x, y) - KERB, "asphalt", 12.0)
# area 밖의 먼 땅은 tools/around/far.py가 만든다

# 턱: 화강석 줄과 앞면. 몸은 작은 비탈로 오르내린다.
for line, out in ((south, 1), (north, -1), (east, 1), (LineString([*conf["교통섬"], conf["교통섬"][0]]), None)):
    line = line.intersection(area)
    if out is None:
        out = -1 if Polygon(line.coords).exterior.is_ccw else 1
    for part in pieces(line):
        kerb(part, out)

# 차선: 턱 옆의 노란 두 줄(GW22835), 가운데 흰 점선
WORN, YELLOW = (0.50, 0.50, 0.47), (0.48, 0.33, 0.05)
s_part = substring(south, south.project(Point(-20, 165)), south.project(Point(280, 158)))
for o in (0.28, 0.46):
    for part in pieces(s_part):
        ribbon(part, o, o + 0.08, -KERB + 0.014, "paint", YELLOW)
middle = LineString([[(a.x + b.x) / 2, (a.y + b.y) / 2] for a in (south.interpolate(t) for t in np.arange(20, 250, 6)) for b in [north.interpolate(north.project(a))]])
for part in pieces(middle):
    ribbon(part, -0.06, 0.06, -KERB + 0.014, "paint", WORN, (3.0, 4.5))
east_mid = LineString([[(a.x + b.x) / 2, (a.y + b.y) / 2] for a in (south.interpolate(t) for t in np.arange(south.project(Point(238, 246)), south.project(Point(285, 150)), 5)) for b in [east.interpolate(east.project(a))]])
for part in pieces(east_mid):
    ribbon(part, -0.06, 0.06, -KERB + 0.014, "paint", WORN, (3.0, 4.5))

# --- 가게가 비워야 할 길 -------------------------------------------------------------
route = json.load(open("game/data/route.json"))
walks = [LineString([p[:2] for p in r["pts"]]) for r in route["routes"] if r["kind"] not in ("street", "around", "roof", "home") and len(r["pts"]) > 1 and abs(np.median([p[2] - g(*p[:2]) for p in r["pts"]])) < 1.2]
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
SHEETS = ("data/props.csv", "data/props_indoor.csv", "data/props_rooms.csv", "data/props_south.csv", "data/props_fronts.csv")
SIZE = {r["이름"]: math.hypot(float(r["폭_m"]), float(r["깊이_m"])) / 2 for f in SHEETS for r in csv.DictReader(open(f, encoding="utf-8-sig"))}
DEEP = {r["이름"]: float(r["깊이_m"]) for f in SHEETS for r in csv.DictReader(open(f, encoding="utf-8-sig"))}
WIDE = {r["이름"]: float(r["폭_m"]) for f in SHEETS for r in csv.DictReader(open(f, encoding="utf-8-sig"))}
# 업종마다 (문을 열 확률, 차림 [(안쪽 벽에 놓을 것, 앞에 내놓을 것), ...]). 차림은 가까운 같은 업종과 겹치지 않는 것을 고른다
TRADE = {
    "飯店": (1.0, [(["noodle_counter", "cabinet_glass"], ["roast_window", "chair_folding"]), (["noodle_counter", "cabinet_glass"], ["cafe_booth"])]),
    "冰室": (1.0, [(["cafe_bar", "cabinet_glass"], ["cake_case", "chair_folding"]), (["cafe_bar", "cabinet_glass"], ["cafe_booth"])]),
    "茶室": (1.0, [(["cafe_bar", "cabinet_glass"], ["roast_window", "chair_folding"]), (["cabinet_glass", "noodle_counter"], ["cake_case", "steamer_stack"])]),
    "超級市場": (1.0, [(["market_rack", "market_rack"], ["carton_stack", "counter_glass"]), (["market_rack", "shop_shelves"], ["candy_tins", "drinks_cooler"])]),
    "雜貨": (1.0, [(["shop_shelves", "herb_jars"], ["rice_bins", "basket_pile"]), (["herb_jars", "shop_shelves"], ["sack_stack", "crates_basins"]), (["market_rack", "herb_jars"], ["rice_bins", "carton_stack"])]),
    "士多": (1.0, [(["shop_shelves", "shop_shelves"], ["drinks_cooler", "candy_tins"]), (["market_rack", "shop_shelves"], ["counter_wood", "chair_folding"])]),
    "藥": (0.55, [(["clinic_hatch"], ["bench_waiting"]), (["medicine_drawers", "cabinet_glass"], ["counter_glass"]), (["clinic_wall"], ["bench_waiting"]), (["clinic_hatch"], ["chair_folding", "chair_folding"]), (["medicine_drawers"], ["doctor_desk"])]),
    "牙": (0.42, [(["clinic_wall"], ["dentist_front"]), (["cabinet_glass", "medicine_drawers"], ["denture_case", "chair_folding"]), (["clinic_hatch"], ["denture_case", "bench_waiting"])]),
}
CLINICS = ("牙科", "鑲牙", "診所", "西醫", "皮膚科", "婦科", "跌打")


# 의원이 아닌 가게의 x 자리. 구간은 docs/street_research.md의 번지(한 칸쯤 어긋날 수 있음)를 따르고, 구간 안의 자리는 추정이다
STORES = [("士多", 14), ("士多", 45), ("雜貨", 26), ("雜貨", 38), ("飯店", 56), ("茶室", 68), ("飯店", 82), ("飯店", 97), ("冰室", 113), ("超級市場", 121), ("冰室", 134), ("雜貨", 150)]


def trade_at(x, room):
    """東頭村道의 업종. room은 문을 열 수 있는 큰길 가게인지"""
    near = min(STORES, key=lambda q: abs(q[1] - x), default=None)
    if room and near and abs(near[1] - x) < 6:
        STORES.remove(near)
        return near[0]
    return CLINICS[int(rng.choice(7, p=[0.32, 0.14, 0.22, 0.14, 0.06, 0.05, 0.07]))]
boards = []  # 매단 간판의 (안쪽 끝 x, y, 바깥 끝 x, y, 아래 해발, 위 해발). 외벽을 만들 때 비울 자리
fronts, counts = [], {"닫은 가게": 0, "연 가게": 0, "계단 입구": 0, "매단 간판": 0, "차양": 0}


def awning(face, s0, s1, out, z, color=None):
    """천막 차양과 받치는 쇠막대(WM019)"""
    color, reach = color or CANVAS[int(rng.integers(len(CANVAS)))], out + rng.uniform(0.9, 1.3)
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


hung = {"h": {}, "v": {}, **{k: {} for k in TRADE}}


def fresh(key, trades, at, fits=lambda i: True):
    """그 업종의 간판 그림이나 가게 차림 가운데 같은 것이 가장 멀리 있는 것"""
    pool = list(range(len(TRADE[key][1]))) if key in TRADE else [i for i, k in enumerate(RECT["업종" if key == "h" else "세로업종"]) if trades is None or k in trades]
    pool = [i for i in pool if fits(i)] or pool
    gap = [min((float(np.hypot(at[0] - q[0], at[1] - q[1])) for q in hung[key].get(i, [])), default=999.0) + rng.random() for i in pool]
    i = pool[int(np.argmax(gap))]
    hung[key].setdefault(i, []).append(at[:2])
    return i


def beside(trade):
    """가게 옆 세로판에 쓸 업종. 의원 옆에는 의원, 먹을거리 옆에는 먹을거리"""
    return CLINICS if trade in CLINICS else ("士多", "涼茶", "茶室", "五金")


# 골목 쪽에서 이미 이 벽에 놓은 창과 짐. 그 자리의 가게는 문을 닫은 것으로 해서 물건이 겹치지 않게 한다
dressed = STRtree([Point(q["at"][0] + 90, 150 - q["at"][2]) for f in sorted(glob.glob("game/data/alley_*.json")) for q in json.load(open(f)).get("props", [])])


def shop(face, s0, s1, deep, busy=1.0):
    """벽 앞에 붙여 낸 단층 가게 한 칸"""
    inner = Polygon([spot(face, s, o)[:2] for s, o in ((s0 + 0.2, 0.0), (s1 - 0.2, 0.0), (s1 - 0.2, deep), (s0 + 0.2, deep))])
    can_open = deep > 0.85 and s1 - s0 > 2.0 and not len(dressed.query(inner, predicate="intersects"))
    trade = trade_at(spot(face, (s0 + s1) / 2, 0)[0], can_open and busy == 1.0)
    room = trade if trade in TRADE else "牙" if trade in ("牙科", "鑲牙") else "藥"
    chance = TRADE[room][0]
    n = np.array([*face[2], 0])
    mid, w = (s0 + s1) / 2, s1 - s0
    base = [g(*spot(face, s, o)[:2]) for s in (s0, s1) for o in (0, deep)]
    z, low = max(base) - 0.02, min(base) - 0.3
    paint = PAINT[int(rng.integers(len(PAINT)))]
    fits = [k for k, (a, _) in GATES.items() if a < w - 0.24]
    opened = can_open and rng.random() < chance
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
            sets = TRADE[room][1]
            roomy = lambda i: all(WIDE[q] < gw - 0.03 for q in sets[i][0][:1]) and WIDE[sets[i][1][0]] < gw - 0.5 and DEEP[sets[i][1][0]] + DEEP[sets[i][0][0]] + 0.06 < deep
            inside, ahead = sets[fresh(room, None, spot(face, mid, 0), roomy)]
            free, at, back = gw - 0.02, s0 + side + 0.01, 0.0  # 안쪽 벽을 왼쪽부터 채운다
            for ware in inside + inside[:1] * (len(inside) > 1):
                if WIDE[ware] > free or DEEP[ware] > deep - 0.1:
                    continue
                place(ware, *spot(face, at + WIDE[ware] / 2, 0.035, z + 0.02), face[2])
                at, free, back = at + WIDE[ware] + 0.05, free - WIDE[ware] - 0.05, max(back, DEEP[ware] + 0.06)
            at, left = s0 + side + 0.06, gw - 0.5  # 한쪽은 드나들 자리로 남긴다
            for ware in ahead:
                if ware not in WIDE or WIDE[ware] > left or DEEP[ware] > deep - back:
                    continue
                place(ware, *spot(face, at + WIDE[ware] / 2, deep - DEEP[ware] / 2 - 0.02, z + 0.02), face[2])
                at, left = at + WIDE[ware] + 0.08, left - WIDE[ware] - 0.08
                counts["앞 물건"] = counts.get("앞 물건", 0) + 1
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

# --- 동쪽 東正道를 보는 1층 가게 ---------------------------------------------------------
# 진료소와 치과가 낮은 줄에 이어지고, 길가 쇠기둥에 건 간판이 보도 위로 나온다(WM019, WM039). 가게마다의 자리는 추정이다.
east_walk = substring(south, south.project(Point(232.7, 257.1)), south.project(Point(284, 148)))
tin = unary_union(sheds)


def rig(face, s, out):
    """턱 쪽에 세운 쇠기둥과 벽 사이에 걸친 쇠틀, 그 끝에 건 간판(WM019)"""
    d, n = np.array([*face[1], 0]), np.array([*face[2], 0])
    z = g(*spot(face, s, out)[:2])
    high, h = rng.uniform(3.9, 4.6), rng.uniform(0.55, 0.75)
    w = h * 2.66
    pole(spot(face, s, out, z - 0.2), spot(face, s, out, z + high + h + 0.5), 0.07, (0.30, 0.31, 0.30))
    for t in (0.1, h + 0.16):
        for e in (-0.9, 0.0):  # 벽에서 기둥까지, 기둥에서 간판 끝까지
            pole(spot(face, s + e, 0.05, z + high + t), spot(face, s, out + (w + 0.15 if e == 0 else 0), z + high + t), 0.035)
    pole(spot(face, s, 0.05, z + high + h + 1.0), spot(face, s, out, z + high + h + 0.1), 0.025)
    pole(spot(face, s, out, z + high + h + 0.45), spot(face, s, out + w, z + high + h + 0.16), 0.02)
    o = out + 0.1
    panel("paint", face, s - 0.04, s + 0.04, o, o + w, z + high + 0.13, z + high + 0.13 + h, (0.42, 0.41, 0.38))
    i = fresh("h", CLINICS, spot(face, s, out))
    for e in (-1, 1):
        picture("h", i, spot(face, s + e * 0.043, o + w / 2, z + high + 0.13 + h / 2), n * e * -1, w - 0.02, h - 0.02, d * e)


rows = [(q, 0.0) for q in faces]  # 큰 건물의 벽에는 앞으로 붙이고, 헛간은 앞쪽 1.3m를 가게로 바꾼다
for hut in sheds:
    q = list(shapely.geometry.polygon.orient(hut, 1).exterior.coords)
    for a, b in zip(q, q[1:]):
        long = math.dist(a, b)
        if long > 1.6:
            d = ((b[0] - a[0]) / long, (b[1] - a[1]) / long)
            n = (d[1], -d[0])
            rows.append((((a[0] - n[0] * 1.3, a[1] - n[1] * 1.3), d, n, long), 1.3))
east_shops = rigs = 0
for face, inside in rows:
    front = LineString([spot(face, s, inside + 0.02)[:2] for s in (0, face[3])])
    m = front.interpolate(0.5, normalized=True)
    p = east_walk.interpolate(east_walk.project(m))
    v = np.array([p.x - m.x, p.y - m.y])
    if m.distance(p) > 20 or np.dot(v, face[2]) < 0.7 * np.linalg.norm(v) or not inside and tin.distance(m) < 1.0 or town.intersection(LineString([m, p])).length > 0.05:
        continue
    count = max(1, round(face[3] / 3.4))
    for i in range(count):
        s0, s1 = face[3] * i / count + 0.02, face[3] * (i + 1) / count - 0.02
        deep = inside or min(1.2, east_walk.distance(LineString([spot(face, s, 0)[:2] for s in (s0, s1)])) - 1.6)
        for a, b in ((s0, s1), (s0, (s0 + s1) / 2), ((s0 + s1) / 2, s1)):
            if deep < 0.18 or b - a < 1.1:
                continue
            q = Polygon([spot(face, s, o)[:2] for s, o in ((a, 0.06), (b, 0.06), (b, deep + 0.05), (a, deep + 0.05))])
            if q.intersects(keep) or q.intersection(town).area > 0.02 or any(q.intersection(f).area > 0.02 for f in fronts):
                continue
            shop(face, a, b, deep, 0.9)
            east_shops += 1
            out = min(deep + 1.5, east_walk.distance(Point(spot(face, a, 0)[:2])) - 0.35)
            if b - a > 2 and out > deep + 0.5 and rng.random() < 0.5 and Point(spot(face, a, out)[:2]).distance(keep) > 0.2:
                rig(face, a, out)
                rigs += 1
            if a == s0 and b == s1:
                break
print("동쪽 가게", east_shops, "기둥 간판", rigs)

# --- 길가 물건 ------------------------------------------------------------------
for x, y in filter(lambda p: ours(p), conf["가로등"]):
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
    lamp_post(x, y, line, Point(x, y).within(road))
for x, y in filter(lambda p: ours(p), conf["소화전"]):
    z, c = g(x, y), (0.42, 0.03, 0.02)
    for z0, z1, r0, r1 in ((-0.1, 0.08, 0.17, 0.17), (0.08, 0.62, 0.10, 0.10), (0.62, 0.70, 0.14, 0.14), (0.70, 0.84, 0.12, 0.04)):
        drum("iron", x, y, z + z0, z + z1, r0, r1, c, True)
    for a in (0.4, 2.0, 4.2):
        pole((x, y, z + 0.48), (x + 0.2 * math.cos(a), y + 0.2 * math.sin(a), z + 0.48), 0.09, c)

# --- 길에서 골목으로 내려가는 계단(1961년, 1974년 측량도) ------------------------------------
# 걷는 판정은 땅의 비탈 그대로 두고, 보이는 단만 그 위에 얹는다
flights = []
for name, (a, b) in conf["골목_계단"].items():
    a, b = np.array(a), np.array(b)
    long = np.linalg.norm(b - a)
    d = (b - a) / long
    n = max(3, round((g(*a) - g(*b)) / 0.155))
    run, side = long / n, np.array([-d[1], d[0]])
    cement = np.array([0.62, 0.61, 0.57]) * rng.uniform(0.9, 1.05)
    for i in range(n):
        o, m = a + d * run * i, a + d * run * (i + 0.5)
        cut = LineString([m - side * 1.4, m + side * 1.4]).difference(town.buffer(0.01))
        cut = min(getattr(cut, "geoms", [cut]), key=lambda q: q.distance(Point(m)))
        s0, s1 = sorted(float(np.dot(np.array(q) - m, side)) for q in cut.coords)
        s0, s1 = max(s0, -1.0) - 0.05, min(s1, 1.0) + 0.05
        z = g(*o) + 0.012
        slab("render", (*(o + side * s0), z - 0.55), (*(side * (s1 - s0)), 0), (*(d * run), 0), (0, 0, 0.55), cement * rng.uniform(0.94, 1.04))
        slab("granite", (*(o + side * s0 + d * (run - 0.045)), z - 0.03), (*(side * (s1 - s0)), 0), (*(d * 0.05), 0), (0, 0, 0.034), (0.55, 0.54, 0.5))  # 닳은 단 끝
    flights.append(LineString([a - d * 0.4, b + d * 0.4]).buffer(1.0))
    print("골목 계단", name, n, "단, 높이", round(g(*a) - g(*b), 2))

# 가게 앞 살림과 쓰레기
gutter = lambda o: (lambda t: (lambda p, q: (p.x + (q.y - p.y) / max(p.distance(q), 0.01) * o, p.y - (q.x - p.x) / max(p.distance(q), 0.01) * o))(main_road.interpolate(t), main_road.interpolate(t + 0.3)))
goods = ["bin_broom", "rubbish_heap", "carton_stack", "sack_stack", "crates_basins", "bicycle", "plant_pot", "tub_blue", "barrel_red", "basket_pile", "cartons_folded", "bin_steel", "bags_pile"]
built = unary_union(fronts)
parked = [rotate(box(x - 2.9, y - 1.2, x + 2.9, y + 1.2), turned, (x, y)) for x, y, turned, _ in conf["차_자리"]]  # tools/vehicles가 차를 세울 자리
east_way = LineString([kerb_way.interpolate(kerb_way.length), (194, 280), (197.5, 280.2), (200.3, 279.4), (202.4, 276.7), (205.5, 275.9), (216, 268), (228.5, 258.2), (233.6, 253.0), (236.0, 248.3), (238.6, 240), (242, 229), (249.4, 216.8), (259.6, 195.2), (266.2, 183.2), (269.6, 176.8)])  # 동쪽 길을 걷는 선
clear = unary_union([kerb_way.buffer(0.36), east_way.buffer(0.4), keep, *parked, *flights])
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

# 북동쪽 앞마당: 모퉁이의 파라솔 노점과 임시 건물 앞에 내놓은 짐(1982년 항공사진). 세운 차는 "차_자리"에 있다
def parasol(x, y, colors, wares):
    """여덟 폭 천을 번갈아 댄 둥근 파라솔과 그 밑의 팔 것"""
    z, tilt = g(x, y), rng.uniform(-0.05, 0.05, 2)
    drum("render", x, y, z - 0.05, z + 0.16, 0.24, 0.2, (0.55, 0.54, 0.5), True)
    pole((x, y, z + 0.1), (x + tilt[0] * 2, y + tilt[1] * 2, z + 2.3), 0.04, (0.62, 0.62, 0.6))
    top = np.array([x + tilt[0] * 2, y + tilt[1] * 2, z + 2.28])
    rim = [top + (math.cos(t), math.sin(t), -0.42 - tilt[0] * math.cos(t) * 3 - tilt[1] * math.sin(t) * 3) for t in np.arange(8) * math.tau / 8 + rng.uniform(0, 0.7)]
    for i in range(8):
        a, b = rim[i], rim[(i + 1) % 8]
        n = np.cross(a - top, b - top)
        n /= np.linalg.norm(n)
        for e, k in ((1, 1.0), (-1, 0.45)):
            shapes.tri("canvas", [tuple(top), tuple(a), tuple(b)], [(0.5, 0), (0, 1), (1, 1)], tuple(c * k for c in colors[i % len(colors)]), False, tuple(n * e))
            out = np.array([*(a + b)[:2] / 2 - top[:2], 0])
            quad("canvas", [tuple(a), tuple(b), tuple(b - UP * 0.14), tuple(a - UP * 0.14)], [(0, 0), (0.8, 0), (0.8, 0.14), (0, 0.14)], tuple(c * k for c in colors[(i + 1) % len(colors)]), False, tuple(out / np.linalg.norm(out) * e))
    for ware, dx, dy, turned in wares:
        q = (x + dx, y + dy)
        spots.append((Point(q), SIZE.get(ware, 0.5)))
        place(ware, *q, g(*q), (math.cos(math.radians(turned)), math.sin(math.radians(turned))))


dice_state = rng.bit_generator.state  # 여기서 쓴 난수가 뒤에 만드는 것들의 모양을 바꾸지 않게 되돌린다
for stall in conf["파라솔_노점"]:
    parasol(*stall["자리"], stall["빛깔"], stall["물건"])
yard = conf["앞마당"]
for line, near, far, step, wares in ((yard["건물_앞"], 0.55, 0.95, 2.1, goods), (yard["턱_앞"], 0.4, 0.9, 3.4, ["handcart", "bin_steel", "barrel_red", "rubbish_heap", "carton_stack", "sack_stack", "basket_pile"])):
    line = LineString(line)
    for t in np.arange(0.8, line.length - 0.5, step):
        if rng.random() < 0.72:
            t += rng.uniform(-0.6, 0.6)
            p, q = (np.array(line.interpolate(v).coords[0]) for v in (t, t + 0.1))
            n = np.array([-(q - p)[1], (q - p)[0]]) / np.linalg.norm(q - p)
            at = p + n * rng.uniform(near, far)
            drop(wares[int(rng.integers(len(wares)))], at, g(*at), n)
ground_yard = Polygon(yard["건물_앞"] + yard["턱_앞"]).buffer(-0.3)
x0, y0, x1, y1 = ground_yard.bounds
scrap = [p for p in rng.uniform((x0, y0), (x1, y1), (1400, 2)) if ground_yard.contains(Point(p))]
litter(lambda: (lambda p: (*p, g(*p) + 0.014))(scrap[int(rng.integers(len(scrap)))]), 260, 0.05, 0.6)
rng.bit_generator.state = dice_state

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

WALLS = [(0.74, 0.73, 0.68), (0.84, 0.68, 0.36), (0.88, 0.86, 0.78), (0.62, 0.66, 0.62), (0.70, 0.62, 0.52), (0.80, 0.80, 0.78)]
RUST = [(1.25, 1.22, 1.16), (0.95, 1.0, 0.98), (1.05, 0.72, 0.54), (0.80, 0.95, 0.88), (1.5, 1.46, 1.4), (0.85, 0.72, 0.62)]
PLANK = [(0.62, 0.56, 0.48), (0.50, 0.45, 0.40), (0.42, 0.46, 0.44)]


def dice(rng):
    """빛깔, 이름, 덧댄 함석과 널을 고르는 함수 셋"""
    tone = lambda pool, a=0.88, b=1.08: tuple(np.array(pool[int(rng.integers(len(pool)))]) * rng.uniform(a, b))
    pick = lambda *names: names[int(rng.integers(len(names)))]
    skin = lambda: [("rust_sheet", tone(RUST)), ("hoarding", tone(RUST, 0.45, 0.62)), ("hoarding", tone(RUST, 0.45, 0.62)), ("boards", tone(PLANK))][int(rng.integers(4))]
    return tone, pick, skin


hut_rng = np.random.default_rng(1987)
tint, choose, cover = dice(hut_rng)
before = None


def hut_front(p, e, out, size, top):
    """임시 건물의 앞면. 옆 칸과 다른 모양으로: 조각 함석, 널벽, 시멘트 벽, 살창문 창고(모양은 추정)"""
    global before
    style = choose(*[k for k in ("조각", "널", "시멘트", "창고") if k != before and (k != "창고" or size > 2.7)])
    before = style
    face = (p, e, out, size)
    ware = {"조각": ("door_patched", "door_sheet"), "널": ("home_door_planks", "door_patched"), "시멘트": ("door_batten", "home_door_planks", "door_sheet"), "창고": ("gate_slat", "gate_timber", "gate_white")}[style]
    ware = choose(*ware)
    wide = WIDE.get(ware, 0.92)  # 살림집 널문의 폭은 0.92m
    if wide > size - 0.4:
        ware, wide = "home_door_planks", 0.92
    half, tall = wide / 2 - 0.03, (GATES[ware][1] if ware in GATES else 2.04) - 0.04
    m = size / 2 if ware in GATES or size < 2.6 else (half + 0.35 if hut_rng.random() < 0.5 else size - half - 0.35)
    z = max(g(*spot(face, s, 0)[:2]) for s in (m - half, m + half))

    def sheet(s0, s1, low, high, kind, color, lift=0.0):
        """low와 high가 None이면 땅과 지붕까지"""
        c = [spot(face, s, lift) for s in (s0, s1)]
        z0 = [g(*q[:2]) - 0.1 if low is None else low for q in c]
        z1 = [top(*q[:2]) if high is None else min(high, top(*q[:2])) for q in c]
        quad(kind, [(*c[0][:2], z0[0]), (*c[1][:2], z0[1]), (*c[1][:2], z1[1]), (*c[0][:2], z1[0])], [(s0, 0), (s1, 0), (s1, z1[1] - z0[1]), (s0, z1[0] - z0[0])], color, lift == 0, (*out, 0))

    one = {"조각": None, "널": ("boards", tint(PLANK)), "시멘트": ("render", tint(WALLS)), "창고": ("rust_sheet", tint(RUST))}[style]
    for a, b in ((0, m - half), (m + half, size)):
        n = max(1, round((b - a) / 0.8)) if style == "조각" else 1
        for i in range(n):
            s0, s1 = a + (b - a) * i / n, a + (b - a) * (i + 1) / n
            sheet(s0, s1, None, None, *(one or cover()))
        if style == "시멘트":  # 밑의 물때와 처마 밑 함석
            sheet(a, b, None, z + 0.55, "render", (0.42, 0.44, 0.42), 0.012)
            sheet(a, b, z + 2.05, None, *cover(), 0.012)
        if b - a > 1.45 and style != "창고":
            against(face, (a + b) / 2, z + (0.8 if style == "시멘트" else 1.0), choose("win_rust", "win_board", "win_wired"), 0.03)
        elif b - a > 0.7 and hut_rng.random() < 0.5:  # 덧댄 조각
            low = z + hut_rng.uniform(0.3, 1.0)
            sheet(a + 0.05, b - 0.05, low, low + 0.7, *cover(), 0.025)
    sheet(m - half, m + half, z + tall, None, *(one or cover()))
    sheet(m - half, m + half, None, z + tall, "iron", (0.05, 0.05, 0.05))
    against(face, m, z, ware)


def against(face, s, z, ware, out=0.02):
    place(ware, *spot(face, s, out, z), face[2])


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
                    if size <= 1.9:
                        quad("rust_sheet", [(*p, g(*p) - 0.1), (*r, g(*r) - 0.1), (*r, top(*r)), (*p, top(*p))], [(0, 0), (size, 0), (size, h), (0, h)], [c2 * 0.8 for c2 in color], True, (*out, 0))
                    else:
                        hut_front(p, e, out, size, top)
                        doors += 1
                        spare = (p + r) / 2 + e * min(1.1, size / 2 - 0.2) + out * 0.45
                        if rng.random() < 0.6 and not Point(spare).buffer(0.5).intersects(unary_union([town, lanes, keep, garden.boundary])):
                            place(["sack_stack", "carton_stack", "barrel_red", "crates_basins", "basket_pile", "plant_pot", "bicycle"][int(rng.integers(7))], *spare, g(*spare), out)
print("임시 건물 문", doors)

# --- 운동장, 울타리, 나무 -------------------------------------------------------------



closed = town.buffer(0).union(gone)
c0, c1, c2, c3 = map(np.array, conf["농구장"])
r, u = (c1 - c0) / np.linalg.norm(c1 - c0), (c3 - c0) / np.linalg.norm(c3 - c0)
hoops = []
for k in range(4):  # 농구장 네 면(면의 수는 추정)
    o = c0 + r * (2.0 + 17.8 * k) + u * 1.8
    W, H = 15.0, 26.0
    if not ours(*(o + r * W / 2 + u * H / 2)):
        continue
    stripes(o, r, u, [(0, 0, W, 0), (W, 0, W, H), (W, H, 0, H), (0, H, 0, 0), (0, H / 2, W, H / 2), *arc(W / 2, H / 2, 1.8, 0, math.tau), *[s for y0, e in ((0, 1), (H, -1)) for s in [(W / 2 - 1.8, y0, W / 2 - 1.8, y0 + 5.8 * e), (W / 2 + 1.8, y0, W / 2 + 1.8, y0 + 5.8 * e), (W / 2 - 1.8, y0 + 5.8 * e, W / 2 + 1.8, y0 + 5.8 * e)]]])
    hoops += [(o + r * W / 2, u), (o + r * W / 2 + u * H, -u)]
w0, w1, w2, _ = map(np.array, conf["서쪽_농구장"])
hoops.append(((w1 + w2) / 2 - (w1 - w0) / np.linalg.norm(w1 - w0) * 1.5, (w0 - w1) / np.linalg.norm(w1 - w0)))
for p, d in hoops:
    if ours(*p):
        hoop(p, d)
fence([c0, c1, c2, c3, c0], 3.0, [tuple(c3 + r * 6), tuple(c3 + r * 40), tuple(c0 + r * 30)], skip=closed)
fence([tuple(w0), tuple(w1), tuple(w2)], 3.0, [tuple(w1 * 0.6 + w2 * 0.4)], skip=closed)
f0, f1, f2, f3 = map(np.array, conf["축구장"])
r2, u2 = (f1 - f0) / np.linalg.norm(f1 - f0), (f3 - f0) / np.linalg.norm(f3 - f0)
if ours(*((f0 + f2) / 2)):
    stripes(f0 + r2 * 1.5 + u2 * 1.5, r2, u2, [(0, 0, 45, 0), (45, 0, 45, 78), (0, 78, 0, 0), (0, 39, 45, 39), *arc(22.5, 39, 8, 0, math.tau), (10, 0, 10, 14), (10, 14, 35, 14), (35, 14, 35, 0)])
    o = f0 + r2 * 24 + u2 * 1.5
    z = g(*o)
    for s in (-3.66, 3.66):
        pole((*(o + r2 * s), z), (*(o + r2 * s), z + 2.44), 0.12, (0.75,) * 3)
    pole((*(o - r2 * 3.7), z + 2.44), (*(o + r2 * 3.7), z + 2.44), 0.12, (0.75,) * 3)
    fence([f0, f1], 2.4, skip=closed)
# 1987년 5월에 공사 중이던 남서쪽 터: 가림막만 둔다
hoard = [(31, 90), (44, 66), (80, 53), (120, 69), (160, 82), (178, 88)]
fence(hoard, 2.4, mesh=False, skip=closed)

green = [(284, 135), (279, 142), (292, 112), (204, 112), (198, 96), (214, 70), (246, 62), (263, 80), (285, 82), (186, 84), (12, 158), (4, 146), (8, 108), (24, 92), (256, 226), (245.5, 226), (253.5, 209)]
crowns = 0
for x, y in green:
    p = Point(x, y)
    if not ours(p) or p.within(road) or town.distance(p) < 2.5 or any(s.distance(p) < 1.2 for s in sheds):
        continue
    tree(x, y, g(x, y), rng.uniform(5.5, 8.5), rng.uniform(1.9, 2.8), 800, 2.1)
    crowns += 1
print("나무", crowns)

# --- 길 건너의 아파트 ---------------------------------------------------------------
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

# --- 가게가 없던 남쪽, 서쪽, 동쪽의 1층 -------------------------------------------------------------
# 남쪽 서편은 기둥 줄 뒤로 들어간 가게, 셔터, 흰 천 차양이 이어지고, 서쪽은 함석과 판자 울타리, 달아낸 헛간이 벽 밑을 가린다(fl_d987365f).
# 사진에 보이는 칸의 차례는 data/street.json의 "둘레_1층"에 있고, 나머지 칸은 추정이다. 외벽 2층(tools/facade)은 땅에서 3.2m 위부터 시작한다.
SKY = 3.2
DARK = (0.16, 0.16, 0.155)
low_plan = conf["둘레_1층"]
tone, pick, skin = dice(rng)


def levels(face, a, b, out):
    """칸의 바닥, 벽 밑, 외벽 2층 밑의 해발"""
    earth = [g(*spot(face, s, o)[:2]) for s in (a, b) for o in (0.05, out)]
    mid = spot(face, face[3] / 2, 1.0)
    return max(earth), min(earth) - 0.3, max(g(*mid[:2]) + SKY, max(earth) + 2.25)


def stand(face, s, out, z, ware):
    place(ware, *spot(face, s, out + DEEP[ware] / 2, z), face[2])


def sheet(face, a, b, out, z0, z1, kind, color):
    """세운 함석이나 널 한 장. 앞뒤가 모두 보인다"""
    p = [spot(face, a, out, z0), spot(face, b, out, z0), spot(face, b, out, z1), spot(face, a, out, z1)]
    uv = [(a, 0), (b, 0), (b, z1 - z0), (a, z1 - z0)]
    n = np.array([*face[2], 0])
    quad(kind, [tuple(q) for q in p], uv, color, True, tuple(n))
    quad(kind, [tuple(q - n * 0.012) for q in p], uv, tuple(0.5 * c for c in color), False, tuple(-n))


def lean(face, a, b, out, high, front, color):
    """벽에 기댄 함석 지붕"""
    n = face[2]
    c = [spot(face, a, 0, high), spot(face, b, 0, high), spot(face, b, out, front), spot(face, a, out, front)]
    for lift, k, e in ((0, 1.0, 1), (-0.02, 0.4, -1)):
        quad("rust_sheet", [tuple(q + UP * lift) for q in c], [(a, 0), (b, 0), (b, out), (a, out)], [q * k for q in color], lift == 0, (n[0] * 0.2 * e, n[1] * 0.2 * e, e))


def label_board(face, s, out, z, wide, trades):
    """기둥이나 들보에 붙인 가로 간판"""
    h = min(0.62, wide / 2.66)
    panel("render", face, s - h * 1.33 - 0.03, s + h * 1.33 + 0.03, out, out + 0.05, z - 0.03, z + h + 0.03, (0.9, 0.89, 0.85))
    picture("h", fresh("h", trades, spot(face, s, 0)), spot(face, s, out + 0.056, z + h / 2), face[1], h * 2.66, h, np.array([*face[2], 0]))


def columns(face, a, b, out=0.95):
    """기둥 줄과 들보. 안쪽은 어둡고 바닥이 조금 높다. (바닥, 천장)을 돌려준다"""
    z, low, sky = levels(face, a, b, out)
    color = tone(WALLS[2:4] + WALLS[5:])
    for s in (a, b - 0.32):
        panel("render", face, s, s + 0.32, out - 0.32, out, low, sky, color, True)
    head = max(z + 2.2, sky - 0.42)
    panel("render", face, a, b, out - 0.3, out - 0.02, head, sky, color, True)
    panel("render", face, a, b, 0.0, out - 0.3, sky - 0.08, sky, (0.4, 0.4, 0.38))
    panel("render", face, a, b, 0.0, out, low, z + 0.04, (0.6, 0.6, 0.57), True)
    panel("render", face, a, b, 0.012, 0.03, z, sky - 0.08, tone([(0.34, 0.35, 0.34), (0.44, 0.42, 0.37)]), True)
    return z + 0.04, head


def workshop(face, a, b):
    z, _ = columns(face, a, b)
    s = a + 0.4
    for ware in rng.permutation(["timber_lean", "carton_stack", "sack_stack", "cartons_folded", "bicycle", "barrel_red", "tank_hose", "rice_bins", "crates_basins"]):
        if ware in WIDE and s + WIDE[ware] < b - 0.4 and DEEP[ware] < 0.62:
            stand(face, s + WIDE[ware] / 2, 0.05, z, ware)
            s += WIDE[ware] + rng.uniform(0.1, 0.5)
    against(face, (a + b) / 2, z + 2.0, "lamp_tube", 0.04)


def pillared(face, a, b):
    z, head = columns(face, a, b)
    ware = pick("gate_scissor", "gate_pleated", "gate_timber", "gate_slat")
    if GATES[ware][0] > b - a - 0.7:
        ware = pick("door_batten", "door_patched")
    against(face, (a + b) / 2, z, ware, 0.05)
    label_board(face, (a + b) / 2, 0.93, head - 0.12, b - a - 0.7, CLINICS)


def shutters(face, a, b):
    """흰 셔터 두 짝까지. 한쪽 위에 작은 간판"""
    z, low, sky = levels(face, a, b, 0.4)
    color, top = tone(WALLS), z + min(2.75, sky - z)
    count = 2 if b - a > 5.0 else 1
    wide = (b - a) / count
    for i in range(count):
        m = a + wide * (i + 0.5)
        ware = pick("shutter", "gate_white", "gate_white", "gate_slat") if wide > 2.6 else "door_sheet"
        half = (GATES[ware][0] if ware in GATES else WIDE[ware]) / 2
        for p, q in ((m - wide / 2, m - half), (m + half, m + wide / 2)):
            panel("render", face, p, q, 0.0, 0.4, low, top, color, True)
        panel("iron", face, m - half, m + half, 0.0, 0.1, z - 0.2, top, (0.03,) * 3, True)
        against(face, m, z, ware, 0.12)
        if top - z > 2.55:
            panel("render", face, m - half, m + half, 0.1, 0.4, z + min(2.5, top - z - 0.05), top, color)
    panel("render", face, a, b, 0.0, 0.36, top, max(sky, top + 0.05), tone(WALLS))
    if sky - z > 2.9:
        label_board(face, a + wide / 2, 0.4, z + 2.52, 1.5, (*CLINICS, "士多"))


def canopy(face, a, b):
    """길게 친 흰 천 차양 아래의 가게"""
    z, low, sky = levels(face, a, b, 0.5)
    for s in (a, b - 0.25):
        panel("render", face, s, s + 0.25, 0.0, 0.5, low, sky, tone(WALLS), True)
    panel("tilewall", face, a + 0.25, b - 0.25, 0.012, 0.03, z, sky, (0.66, 0.68, 0.66), True)
    panel("render", face, a + 0.25, b - 0.25, 0.0, 0.48, z + 2.55, sky, (0.72, 0.72, 0.68))
    at = a + 0.35
    for ware in rng.permutation(["shop_shelves", "herb_jars", "medicine_drawers", "cabinet_glass", "market_rack", "counter_wood"]):
        if WIDE[ware] + at < b - 0.3 and DEEP[ware] < 0.62:
            stand(face, at + WIDE[ware] / 2, 0.04, z, ware)
            at += WIDE[ware] + 0.08
    awning(face, a + 0.05, b - 0.05, 0.5, z + 2.45, (0.62, 0.62, 0.59) if rng.random() < 0.7 else None)
    against(face, (a + b) / 2, z + 2.2, "lamp_tube", 0.06)


def dwelling(face, a, b, color=None):
    """문 하나와 창이 난 살림집"""
    z, low, sky = levels(face, a, b, 0.12)
    panel("render", face, a, b, 0.0, 0.10, low, sky, color or tone(WALLS), True)
    panel("render", face, a, b, 0.10, 0.125, low, z + rng.uniform(0.3, 0.9), tone([(0.42, 0.44, 0.42), (0.35, 0.40, 0.42), (0.5, 0.42, 0.36)]))
    door = pick("door_patched", "door_batten", "door_sheet", "home_door_bars", "home_door_planks", "home_door_teal")
    left = rng.random() < 0.5
    m = a + 0.95 if left else b - 0.95
    against(face, m, z, door, 0.10)
    rest = b - a - 2.0
    for i in range(max(0, int(rest / 1.4))):
        s = (a + 2.55 if left else a + 0.75) + i * 1.4
        if s + 0.6 > b or sky - z < 2.4:
            break
        against(face, s, z + 1.0, pick("win_rust", "win_board", "window_steel", "win_lattice", "win_wired", "win_bricked"), 0.10)
    if sky - z > 2.75 and rng.random() < 0.6:
        against(face, m, z + 2.42, pick("awning_zinc", "awning_bent"), 0.10)
    if rng.random() < 0.5:
        stand(face, (a + b) / 2 + rng.uniform(-0.3, 0.3), 0.13, z, pick("plant_pot", "water_cans", "bin_broom", "bin_steel", "tub_blue"))
    if sky - z > 2.8:
        against(face, a + 0.12 if left else b - 0.12, z, pick("pipe_soil", "pipe_soil_mended"), 0.10)


def plain(face, a, b):
    """길이 바짝 붙어 지나는 벽: 물띠와 창, 배관만"""
    z, low, sky = levels(face, a, b, 0.12)
    panel("render", face, a, b, 0.0, 0.05, low, sky, tone(WALLS))
    panel("render", face, a, b, 0.05, 0.065, low, z + rng.uniform(0.5, 1.0), tone([(0.42, 0.44, 0.42), (0.35, 0.40, 0.42), (0.5, 0.42, 0.36)]))
    if b - a > 1.5 and sky - z > 2.6:
        against(face, (a + b) / 2, z + 1.15, pick("win_rust", "win_board", "window_steel", "win_bricked"), 0.05)
    if sky - z > 2.8:
        against(face, a + 0.15, z, pick("pipe_soil", "pipe_soil_mended"), 0.05)


def boarded(face, a, b, out=None):
    """벽 밑을 가린 함석과 널 울타리. 장마다 높이와 빛깔이 다르다"""
    out = out or rng.uniform(0.9, 1.3)
    s = a
    while s < b - 0.05:
        e = min(b, s + rng.uniform(0.7, 1.1))
        e = b if b - e < 0.4 else e
        z = min(g(*spot(face, q, out)[:2]) for q in (s, e))
        _, _, sky = levels(face, a, b, out)
        high = min(rng.uniform(1.95, 2.75), max(1.8, sky - z - 0.15))
        lap = rng.uniform(0.0, 0.05)
        sheet(face, s - 0.03, e + 0.03, out + lap, z - 0.1, z + high, *skin())
        if rng.random() < 0.22:  # 덧댄 조각
            h = rng.uniform(0.3, high - 0.9)
            sheet(face, s + 0.05, e - 0.05, out + lap + 0.03, z + h, z + h + rng.uniform(0.5, 0.8), *skin())
        pole(spot(face, s, out - 0.06, z - 0.2), spot(face, s, out - 0.06, z + high + rng.uniform(-0.1, 0.35)), 0.06, (0.20, 0.15, 0.11), "wood")
        s = e
    for s in (a, b):
        z = min(g(*spot(face, s, o)[:2]) for o in (0, out))
        c = [spot(face, s, 0, z - 0.1), spot(face, s, out, z - 0.1), spot(face, s, out, z + 1.95), spot(face, s, 0, z + 1.95)]
        for e in (-1, 1):
            quad("rust_sheet", [tuple(q) for q in c], [(0, 0), (out, 0), (out, 1.95), (0, 1.95)], tone(RUST), e == 1, (face[1][0] * e, face[1][1] * e, 0))


def shack(face, a, b):
    """벽에 달아낸 함석 헛간"""
    out, (kind, color) = rng.uniform(1.4, 1.9), skin()
    z, low, sky = levels(face, a, b, out)
    front, high = min(z + 2.1, sky - 0.45), min(z + 2.7, sky - 0.05)
    m = (a + b) / 2 + rng.uniform(-0.3, 0.3)
    for s, e in ((a, m - 0.5), (m + 0.5, b)):
        sheet(face, s, e, out, low, front, kind, color)
    sheet(face, m - 0.5, m + 0.5, out - 0.05, low, front, "boards", tone([(0.30, 0.42, 0.50), (0.38, 0.48, 0.40), (0.55, 0.45, 0.35)]))
    for s in (a, b):
        c = [spot(face, s, 0, low), spot(face, s, out, low), spot(face, s, out, front), spot(face, s, 0, high)]
        for e in (-1, 1):
            quad(kind, [tuple(q) for q in c], [(0, 0), (out, 0), (out, front - low), (0, high - low)], color, e == 1, (face[1][0] * e, face[1][1] * e, 0))
    lean(face, a - 0.1, b + 0.1, out + 0.25, high, front, tone(RUST))
    if rng.random() < 0.6:
        stand(face, a + 0.6, out + 0.1, g(*spot(face, a + 0.6, out + 0.4)[:2]), pick("barrel_red", "plant_pot", "bin_steel", "tub_blue"))


def garment(at, d, color, long):
    """줄에 건 옷 한 벌. 소매가 달린 윗옷이거나 아래로 긴 천"""
    at, d = np.array(at), np.array([*d, 0.0])
    n = np.array([-d[1], d[0], 0])
    sway = n * rng.uniform(-0.08, 0.08)
    cuts = [(0.0, 0.0, 0.46, long)] if long > 0.75 else [(0.0, 0.0, 0.44, long), (-0.29, 0.02, 0.17, 0.24), (0.29, 0.02, 0.17, 0.24)]
    for x, y, w, h in cuts:
        c = at + d * x - UP * y
        q = [c - d * w / 2, c + d * w / 2, c + d * w / 2 - UP * h + sway, c - d * w / 2 - UP * h + sway]
        for e in (-1, 1):
            quad("canvas", [tuple(p) for p in q], [(0, 0), (w, 0), (w, h), (0, h)], color, False, tuple(n * e))


CLOTH = [(0.80, 0.80, 0.78), (0.72, 0.73, 0.74), (0.62, 0.11, 0.09), (0.12, 0.18, 0.32), (0.32, 0.42, 0.55), (0.08, 0.08, 0.09), (0.70, 0.52, 0.55), (0.55, 0.55, 0.42), (0.20, 0.34, 0.26)]


def clothes_line(points):
    """말뚝 사이에 맨 줄과 빨래(fl_d987365f)"""
    for a, b in zip(points, points[1:]):
        a, b = np.array(a, float), np.array(b, float)
        long = np.linalg.norm(b - a)
        d = (b - a) / long
        for p in (a, b):
            pole((*p, g(*p) - 0.2), (*p, g(*p) + 2.1), 0.06, (0.26, 0.21, 0.16), "wood")
        ends = [np.array([*p, g(*p) + 1.95]) for p in (a, b)]
        at = lambda t: ends[0] + (ends[1] - ends[0]) * t - UP * 0.5 * t * (1 - t)
        for i in range(6):
            pole(at(i / 6), at((i + 1) / 6), 0.012, (0.5, 0.5, 0.48))
        s = 0.45
        while s < long - 0.4:
            if rng.random() < 0.86:
                garment(at(s / long), d, tone(CLOTH), rng.uniform(0.5, 0.72) if rng.random() < 0.7 else rng.uniform(0.85, 1.25))
            s += rng.uniform(0.42, 0.75)


KINDS = {"기둥": pillared, "작업장": workshop, "셔터": shutters, "차양": canopy, "집": dwelling, "노란 집": lambda f, a, b: dwelling(f, a, b, WALLS[1]), "울타리": boarded, "헛간": shack, "민벽": plain}
REACH = {"기둥": 0.95, "작업장": 0.95, "셔터": 0.45, "차양": 1.4, "집": 0.35, "노란 집": 0.35, "울타리": 1.4, "헛간": 2.2, "민벽": 0.25}
NARROW = {"집", "노란 집", "울타리", "민벽"}  # 2.4m보다 좁아도 되는 칸
low_counts = {}
held = [*fronts, *(q.buffer(0.1) for q in sheds), *(LineString(q).buffer(0.45) for q in (garden_path.coords, [(238.6, 240), (239.2, 232.0), (235.05, 235.15)], east_way.coords))]
for side_name, plan in low_plan["벽"].items():
    line = LineString(plan["선"])
    rows, last = [], []
    for face in faces:
        m = Point(spot(face, face[3] / 2, 0)[:2])
        o = Point(spot(face, face[3] / 2, 4.0)[:2])
        c = line.interpolate(line.project(o))
        v = np.array([o.x - c.x, o.y - c.y])
        if m.distance(line) > 5.0 or np.linalg.norm(v) < 1.0 or np.dot(v, face[2]) < 0.6 * np.linalg.norm(v) or town.intersects(LineString([spot(face, face[3] / 2, 0.3)[:2], o])):
            continue
        rows.append((line.project(m), face))
    for _, face in sorted(rows, key=lambda q: q[0]):
        # 이미 있는 가게와 드나드는 길을 뺀 나머지 벽을 3.6m 남짓한 칸으로 나눈다
        run = LineString([spot(face, s, 0.2)[:2] for s in (0, face[3])]).difference(unary_union([keep.buffer(0.03), *(q.buffer(0.03) for q in fronts)]))
        spans = []
        for part in getattr(run, "geoms", [run]):
            if part.length > 1.0:
                s0, s1 = sorted(math.dist(face[0], np.array(q) - np.array(face[2]) * 0.2) for q in (part.coords[0], part.coords[-1]))
                count = max(1, round((s1 - s0) / 3.6))
                spans += [(s0 + (s1 - s0) * i / count, s0 + (s1 - s0) * (i + 1) / count) for i in range(count)]
        if line.project(Point(spot(face, 0, 0)[:2])) > line.project(Point(spot(face, face[3], 0)[:2])):
            spans.reverse()
        for whole in spans:
            half = sum(whole) / 2
            for a, b in (whole, (whole[0], half), (half, whole[1])):  # 온 칸이 안 되면 반 칸씩
                a, b = a + 0.02, b - 0.02
                if b - a < 1.1:
                    continue
                t = line.project(Point(spot(face, (a + b) / 2, 0)[:2]))
                kind = next((k for t0, t1, k in plan["칸"] if t0 <= t < t1), None)
                if kind is None:
                    weights = next(w for limit, w in plan["그밖"] if t < limit)
                    pool = [k for k in weights if k not in last[-1:]]
                    p = np.array([weights[k] for k in pool], float)
                    kind = pool[int(rng.choice(len(pool), p=p / p.sum()))]
                if b - a < 2.4 and kind not in NARROW:
                    kind = "집"
                done = False
                for kind in (kind, "집", "민벽"):
                    q = Polygon([spot(face, s, o)[:2] for s, o in ((a, 0.06), (b, 0.06), (b, REACH[kind]), (a, REACH[kind]))])
                    if q.intersects(keep) or q.intersection(town).area > 0.02 or any(q.intersection(f).area > 0.02 for f in held) or q.distance(kerb_way) < 0.45:
                        continue
                    KINDS[kind](face, a, b)
                    held.append(q)
                    low_counts[kind] = low_counts.get(kind, 0) + 1
                    last.append(kind)
                    done = True
                    break
                if done and b - a > (whole[1] - whole[0]) * 0.8:
                    break
for line in low_plan["빨랫줄"]:
    clothes_line(line)
for x, y, turned in low_plan["함석_부스"]:  # 남서쪽 모서리 앞의 작은 함석 헛간
    d = np.array([math.cos(math.radians(turned)), math.sin(math.radians(turned))])
    booth = (np.array([x, y]) - d * 1.4 - np.array([d[1], -d[0]]) * 1.1, d, np.array([d[1], -d[0]]), 2.8)
    z = min(g(*spot(booth, s, o)[:2]) for s in (0, 2.8) for o in (0, 2.2))
    for s0, s1, o in ((0, 2.8, 0.0), (0, 0.9, 2.2), (1.9, 2.8, 2.2)):
        sheet(booth, s0, s1, o, z - 0.1, z + 2.2, "hoarding", (0.62, 0.63, 0.62))
    for s in (0, 2.8):
        c = [spot(booth, s, 0, z - 0.1), spot(booth, s, 2.2, z - 0.1), spot(booth, s, 2.2, z + 2.2), spot(booth, s, 0, z + 2.5)]
        for e in (-1, 1):
            quad("render", [tuple(q) for q in c], [(0, 0), (2.2, 0), (2.2, 2.3), (0, 2.6)], (0.6, 0.6, 0.57), e == 1, (*(d * e), 0))
    lean(booth, -0.2, 3.0, 2.5, z + 2.5, z + 2.18, RUST[0])
print("남쪽, 서쪽, 동쪽 1층", low_counts)

# --- 걷는 길 --------------------------------------------------------------------
line3 = lambda q, low=0.0: [[round(x, 3), round(y, 3), round(g(x, y) - low, 3)] for x, y in q.segmentize(1.0).coords]
walk = [line3(kerb_way.simplify(0.02))]
walk.append(line3(east_way))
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
