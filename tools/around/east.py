"""성채 동쪽 동네: 東正道와 樂善道, 東頭邨 아파트와 학교, 새 아파트를 짓는 공사 터, 주차장, 石鼓壟道 운동장.

tools/street/build.py 다음에 실행한다. 입력: data/around/east.json(1987년 측량도에서 읽은 자리)
결과: game/data/around_east.bin, around_east.json, around_east_collide.bin, route.json의 E01부터
길가와 주차장의 차는 data/around/east.json의 "차_자리"(tools/around/east.py --cars 가 적음)를 보고 차량 쪽에서 놓는다.
좌표는 (x, y, 해발)을 그대로 쓴다. x는 동쪽, y는 북쪽이다.
"""
import json
import math
import re
import sys

import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import unary_union

sys.path[:0] = ["tools/yamen", "tools/around", "tools/street"]
import shapes  # noqa: E402
from land import g  # noqa: E402
from parts import CREAM, KERB, LINE, RECT, STEEL, STOREY, UP, WASH, arc, drum, fence, gallery, gallery_bays, kerb, lamp_post, lid, picture, pole, ribbon, sides, slab, stripes, tower, upright  # noqa: E402
from shapes import IRON, WHITE, lawn, litter, place, props, quad, rng, save, setup, solid, world  # noqa: E402

FILE = "data/around/east.json"
conf = json.load(open(FILE))
setup({"원점": [0, 0], "동쪽_방향": [1, 0]})
P = lambda q: Polygon(q).buffer(0)
mine = P(conf["땅"][0])
blocks = {k: P(v) for k, v in conf["블록"].items()}
land = unary_union(list(blocks.values()))
road = mine.difference(land)
site, foot = P(conf["공사_터"]["위"]), P(conf["공사_터"]["아래"])
deck = P(conf["康東樓_단"]["아래"])
built = {k: P(v["윤곽"]).difference(unary_union([P(h) for h in v.get("마당", [])])) for k, v in {**conf["건물"], **conf["낮은_건물"]}.items()}
school2 = P(conf["李求恩紀念中學"]["윤곽"]), P(conf["李求恩紀念中學"]["낮은_쪽"])
town = unary_union([*built.values(), *school2])
nullah = unary_union([P(q) for q in conf["개천"]])
for q in (land, road, foot, deck, town):
    shapely.prepare(q)

# --- 땅의 높이 -------------------------------------------------------------------
SEAM = LineString([(0, 300), (700, 300)])
open_edge = lambda q: q.exterior.difference(SEAM.buffer(0.3))  # 북쪽 동네와 이어지는 변은 비탈로 만들지 않는다
foot_edge, deck_edge = open_edge(foot), open_edge(deck)
RISE = 4.2


def rise(p, edge, level, y):
    s = min(edge.distance(p) / RISE, 1)
    return level * s * min(1, max(0, (300 - y) / 25))


def h(x, y):
    """찻길 턱을 뺀 땅의 해발. 공사 터와 康東樓 단은 비탈 위에 올라가 있다."""
    base, p = g(x, y), Point(x, y)
    if foot.contains(p):
        return base + rise(p, foot_edge, max(9.3 + 0.0006 * max(0, 330 - x) ** 2 - base, 0), y)
    if deck.contains(p):
        return base + rise(p, deck_edge, max(conf["康東樓_단"]["높이"] - base, 0), y)
    return base


def walk_z(x, y):
    return g(x, y) - KERB if road.contains(Point(x, y)) else h(x, y)


# --- 바닥 ----------------------------------------------------------------------
CLAY, PALE = (0.64, 0.375, 0.21), WHITE
courts = {k: P(v) for k, v in conf["운동장"].items()}
yards = unary_union([P([[313, 131], [361.5, 129.3], [361, 90.5], [350.5, 99], [318, 126.5]]), P([[394, 127], [422.5, 126.8], [400.3, 101.5], [393, 92.5]]), P([[303, 149.3], [310.8, 149.3], [310.5, 137.7], [303.2, 137.9], [301.3, 141.5]]), P([[428, 150.5], [434.5, 150.5], [444, 156], [444.5, 162], [431, 173], [421.5, 168], [421.5, 152]])])
paths = unary_union([unary_union([courts["핸드볼_서쪽"], courts["핸드볼_동쪽"]]).convex_hull.buffer(3.6), LineString([(406, 76), (418, 64), (430, 62), (441, 60), (445, 33), (470, 28), (512, 32), (548, 34), (560, 20), (570, 18)]).buffer(1.7), LineString([(436, 60), (438, 66), (446, 66)]).buffer(1.7), courts["테니스장"].buffer(1.2), courts["배구장"].buffer(0.8), P(conf["낮은_건물"]["화장실_石鼓壟道"]["윤곽"]).buffer(2.4)])
park = P([[400, 70], [436, 114], [445.5, 115], [484, 84.5], [494, 80.5], [506, 82.5], [576.5, 25], [559, 8], [525, -12], [480, -12], [414, 40], [407.5, 47], [397.5, 59], [396.8, 64]])
layers = [  # 앞의 것이 먼저 자리를 차지한다
    (nullah, None, 0, None),
    (site, "clay", 3.0, CLAY),
    (foot, "grass", 1.5, WHITE),
    (deck.intersection(deck_edge.buffer(RISE + 0.3)), "grass", 1.5, WHITE),
    (unary_union([P(q) for q in conf["주차장"].values()]), "asphalt", 4.0, WHITE),
    (unary_union([P(q) for q in conf["큰_주차장"].values()]), "paving", 5.0, PALE),
    (courts["테니스장"], "asphalt", 6.0, (0.95, 0.62, 0.50)),
    (courts["배구장"], "clay", 6.0, (0.50, 0.44, 0.35)),
    (unary_union([courts["핸드볼_서쪽"], courts["핸드볼_동쪽"]]), "asphalt", 6.0, WHITE),
    (paths, "footway", 4.0, WHITE),
    (unary_union([yards, park]), "grass", 4.0, WHITE),
    (unary_union([P(q) for q in conf["빈터"]]), "clay", 5.0, (0.42, 0.37, 0.29)),
    (unary_union([deck, *(P(q) for q in conf["마당"])]), "paving", 4.0, WHITE),
]
left = land.intersection(mine)
for shape, kind, step, color in layers:
    if kind:
        lawn(shape.intersection(left), h, kind, step, color)
    left = left.difference(shape)
lawn(left, h, "footway", 4.0)
lawn(road, lambda x, y: g(x, y) - KERB, "asphalt", 4.0)

# 턱. 1987년 측량도의 선. 다른 동네와 맞닿은 북쪽, 남쪽, 동쪽 끝에는 두지 않는다
limit = unary_union([LineString([(0, 300), (700, 300)]), LineString([(300, -25), (700, -25)]), LineString([(620, -100), (620, 400)])]).buffer(0.05)
for name, q in conf["블록"].items():
    ring = list(shapely.geometry.polygon.orient(Polygon(q), 1).exterior.coords)
    line = LineString(ring).difference(limit)
    line = shapely.line_merge(line) if line.geom_type != "LineString" else line
    for part in getattr(line, "geoms", [line]):
        if part.length > 0.5:
            a, b = part.interpolate(part.length / 2), part.interpolate(part.length / 2 + 0.05)
            d = np.array([b.x - a.x, b.y - a.y]) / 0.05
            kerb(part, -1 if blocks[name].contains(Point(a.x - d[1] * 0.2, a.y + d[0] * 0.2)) else 1)
kerb(LineString(conf["서쪽_턱"]), 1)
WORN, YELLOW = (0.50, 0.50, 0.47), (0.48, 0.33, 0.05)
for line in (LineString([(289, 149.5), (296, 137), (303, 128), (342, 95), (366, 74.5)]), LineString([(396.5, 74), (437, 122.5), (451, 140), (468, 165), (508, 219), (522, 236)]), LineString([(530, 246), (552, 268), (571, 287)]), LineString([(432, 186.5), (427, 194), (425.7, 206), (425.6, 230), (426.4, 262), (428.4, 299)])):
    ribbon(line, -0.06, 0.06, -KERB + 0.014, "paint", WORN, (3.0, 4.5))
for line, e in ((LineString([(302.5, 133.4), (366.5, 78)]), -1), (LineString([(389, 79.9), (429, 126.5)]), -1), (LineString([(301.5, 121), (360, 71.3)]), 1), (LineString([(397, 71.5), (435, 118)]), 1)):
    for o in (0.28, 0.46):
        ribbon(line, e * o, e * (o + 0.08), -KERB + 0.014, "paint", YELLOW)


def zebra(a, b, wide=3.2):
    """건널목의 흰 줄. a에서 b로 길을 건넌다."""
    a, b = np.array(a, float), np.array(b, float)
    d = (b - a) / np.linalg.norm(b - a)
    n = np.array([-d[1], d[0]])
    for t in np.arange(0.5, np.linalg.norm(b - a) - 0.6, 1.2):
        p = a + d * t
        ribbon(LineString([p - n * wide / 2, p + n * wide / 2]), -0.3, 0.3, -KERB + 0.013, "paint", (0.6, 0.6, 0.57))


zebra((431.8, 129.6), (443.2, 121.5))  # 1982년 정사영상에 보이는 건널목
zebra((452.6, 162.5), (463.5, 151.5))

# --- 개천(콘크리트 물길) -------------------------------------------------------------
DEEP = 3.4
GREY = (0.62, 0.61, 0.57)
for q in conf["개천"]:
    ch = P(q)
    lawn(ch, lambda x, y: g(x, y) - DEEP, "paving", 6.0, (0.8, 0.8, 0.76))
    lawn(ch.buffer(-4.5), lambda x, y: g(x, y) - DEEP + 0.03, "carpaint", 8.0, (0.055, 0.07, 0.06))
    ring = LineString(ch.exterior).segmentize(6.0)
    for a, b in zip(ring.coords, ring.coords[1:]):
        w = math.dist(a, b)
        n = ((b[1] - a[1]) / w, -(b[0] - a[0]) / w)
        za, zb = g(*a), g(*b)
        quad("render", [(*a, za - DEEP), (*b, zb - DEEP), (*b, zb + 0.95), (*a, za + 0.95)], [(0, 0), (w, 0), (w, DEEP + 0.95), (0, DEEP + 0.95)], GREY, True, (-n[0], -n[1], 0))
        o = np.array(n) * 0.18 * (1 if not ch.contains(Point((a[0] + b[0]) / 2 + n[0] * 0.2, (a[1] + b[1]) / 2 + n[1] * 0.2)) else -1)
        quad("render", [(a[0] + o[0], a[1] + o[1], za - 0.1), (b[0] + o[0], b[1] + o[1], zb - 0.1), (b[0] + o[0], b[1] + o[1], zb + 0.95), (a[0] + o[0], a[1] + o[1], za + 0.95)], [(0, 0), (w, 0), (w, 1), (0, 1)], GREY, normal=(*o, 0))
        quad("render", [(*a, za + 0.95), (*b, zb + 0.95), (b[0] + o[0], b[1] + o[1], zb + 0.95), (a[0] + o[0], a[1] + o[1], za + 0.95)], [(0, 0), (w, 0), (w, 0.2), (0, 0.2)], GREY, normal=(0, 0, 1))

# --- 아파트 ----------------------------------------------------------------------
PLAIN, SHADE, BROWN = (0.95, 0.94, 0.89), (0.80, 0.79, 0.74), (0.40, 0.17, 0.10)
SHUT = [(0.42, 0.52, 0.50), (0.55, 0.56, 0.54), (0.35, 0.42, 0.50), (0.62, 0.58, 0.48)]
many = {}


def put(prop, x, y, z, yaw):
    many.setdefault(prop, []).append([*(round(v, 3) for v in world((x, y, z))), round(yaw % 360, 1)])


def facing(n):
    m = shapes.turn((*n, 0))
    return math.degrees(math.atan2(m[0], m[2]))


def balconies(a, c, base, top, floors, bay=3.2, deep=1.15, wall=PLAIN):
    """집마다 딸린 발코니가 바둑판처럼 늘어선 앞면. a, c는 바깥에서 보아 왼쪽과 오른쪽"""
    a, c = np.array(a, float), np.array(c, float)
    long = np.linalg.norm(c - a)
    d = (c - a) / long
    n = np.array([d[1], -d[0]])
    v3 = lambda p, z: (*p, z)
    upright("estate", a - n * deep, c - n * deep, base, top, n, CREAM)
    for i in range(floors + 1):
        z = top - i * STOREY
        slab("painted", v3(a - n * deep, z - 0.15), (*(d * long), 0), (*(n * deep), 0), UP * 0.15, wall, False)
        if i:
            slab("painted", v3(a - n * 0.09, z), (*(d * long), 0), (*(n * 0.09), 0), UP * 0.92, wall, i == floors)
    upright("painted", a, c, base, top - floors * STOREY, n, SHADE)  # 비탈 때문에 1층 아래로 드러나는 기초 벽
    k = max(1, round(long / bay))
    for j in range(k + 1):
        p = a + d * min(max(long * j / k - 0.08, 0), long - 0.16)
        slab("painted", v3(p - n * deep, base), (*(d * 0.16), 0), (*(n * (deep + 0.05)), 0), UP * (top - base), wall)
    w = long / k
    for j in range(k):
        for i in range(1, floors + 1):
            z, p, u = top - i * STOREY, a + d * (j * w + 0.08), rng.random()
            if u < 0.17:  # 창을 달아 막은 발코니
                q = p + d * (w - 0.16)
                m = SHUT[int(rng.integers(4))]
                quad("glass", [v3(p - n * 0.05, z + 0.9), v3(q - n * 0.05, z + 0.9), v3(q - n * 0.05, z + 2.6), v3(p - n * 0.05, z + 2.6)], [(0, 0), (w, 0), (w, 2), (0, 2)], (0.10, 0.12, 0.12), normal=(*n, 0))
                for t in (0.0, 0.33, 0.66, 0.985):
                    e = p + d * (w - 0.2) * t - n * 0.045
                    quad("paint", [v3(e, z + 0.9), v3(e + d * 0.05, z + 0.9), v3(e + d * 0.05, z + 2.6), v3(e, z + 2.6)], [(0, 0), (1, 0), (1, 1), (0, 1)], m, normal=(*n, 0))
                e = p - n * 0.044
                quad("paint", [v3(e, z + 2.05), v3(e + d * (w - 0.16), z + 2.05), v3(e + d * (w - 0.16), z + 2.6), v3(e, z + 2.6)], [(0, 0), (1, 0), (1, 1), (0, 1)], [q2 * 0.8 for q2 in m], normal=(*n, 0))
            elif u < 0.40:  # 빨래
                for _ in range(int(rng.integers(1, 4))):
                    s, wide, high = rng.uniform(0.1, w - 0.9), rng.uniform(0.35, 0.7), rng.uniform(0.45, 0.95)
                    e = p + d * s - n * rng.uniform(0.12, 0.5)
                    quad("canvas", [v3(e, z + 2.3 - high), v3(e + d * wide, z + 2.3 - high), v3(e + d * wide, z + 2.3), v3(e, z + 2.3)], [(0, 0), (wide, 0), (wide, high), (0, high)], WASH[int(rng.integers(6))], normal=(*n, 0))


DIGITS = {"1": [[(0.5, 0), (0.5, 1), (0.25, 0.8)]], "2": [[(0.05, 0.78), (0.25, 1), (0.75, 1), (0.95, 0.78), (0.95, 0.6), (0.05, 0), (0.97, 0)]], "3": [[(0.05, 0.85), (0.3, 1), (0.75, 1), (0.95, 0.8), (0.72, 0.53), (0.4, 0.53)], [(0.72, 0.53), (0.97, 0.28), (0.75, 0), (0.28, 0), (0.03, 0.17)]],
          "7": [[(0.03, 1), (0.97, 1), (0.4, 0)]], "9": [[(0.93, 0.6), (0.7, 0.45), (0.28, 0.45), (0.05, 0.65), (0.05, 0.82), (0.28, 1), (0.7, 1), (0.95, 0.8), (0.95, 0.35), (0.7, 0), (0.15, 0)]]}


def number(text, centre, d, z, high):
    """옆벽에 칠한 동 번호. 자리와 글자 모양은 추정"""
    n = np.array([d[1], -d[0]])
    wide = high * 0.55
    for i, t in enumerate(text):
        o = centre + d * ((i - len(text) / 2) * wide * 1.35 + wide * 0.17) + n * 0.02
        for line in DIGITS[t]:
            for (u0, v0), (u1, v1) in zip(line, line[1:]):
                p, q = np.array([u0 * wide, v0 * high]), np.array([u1 * wide, v1 * high])
                e = (q - p) / np.linalg.norm(q - p)
                m = np.array([-e[1], e[0]]) * high * 0.07
                p, q = p - e * high * 0.06, q + e * high * 0.06
                quad("paint", [(*(o + d * s[0]), z + s[1]) for s in (p - m, q - m, q + m, p + m)], [(0, 0), (1, 0), (1, 1), (0, 1)], (0.33, 0.05, 0.04), normal=(*n, 0))


def end_wall(a, c, base, top, label=None, wall=PLAIN, strip=2.2):
    """창 없는 흰 옆벽 둘과 그 사이의 붉은 갈색 복도 끝(1980년대 항공사진)"""
    a, c = np.array(a, float), np.array(c, float)
    w = np.linalg.norm(c - a)
    d = (c - a) / w
    n = np.array([d[1], -d[0]])
    s0, s1 = (w - strip) / 2, (w + strip) / 2
    for s, e in ((0, s0), (s1, w)):
        upright("painted", a + d * s, a + d * e, base, top + 1.0, n, wall)
    for s, m in ((s0, d), (s1, -d)):
        upright("painted", a + d * s - n * 0.9, a + d * s, base, top + 1.0, m, SHADE)
    upright("painted", a + d * s0 - n * 0.9, a + d * s1 - n * 0.9, base, top + 1.0, n, BROWN)
    z = top - STOREY + 0.95
    while z > base + 1:
        upright("iron", a + d * (s0 + 0.5) - n * 0.88, a + d * (s1 - 0.5) - n * 0.88, z, z + 1.15, n, (0.03, 0.035, 0.035))
        slab("painted", (*(a + d * s0 - n * 0.9), z - 0.95 - 0.12), (*(d * strip), 0), (*(n * 0.86), 0), UP * 0.12, BROWN)
        z -= STOREY
    if label:
        number(label, a + d * s0 / 2 if s0 > 3.6 else (a + c) / 2, d, top - 5.2, 2.6)


def roofing(shape, top, count, wall=PLAIN):
    """옥상 바닥과 난간벽 안쪽, 물탱크와 계단 머리"""
    lid(shape, top, "footway", (0.72, 0.71, 0.67))
    for q in getattr(shape, "geoms", [shape]):
        for ring in (q.exterior, *q.interiors):
            for a, c in zip(ring.coords, ring.coords[1:]):
                if math.dist(a, c) > 0.3:
                    d = np.array([c[0] - a[0], c[1] - a[1]]) / math.dist(a, c)
                    slab("painted", (*a, top), (*(d * math.dist(a, c)), 0), (*(np.array([-d[1], d[0]]) * (0.15 if q.contains(Point(np.array(a) + d * 0.5 * math.dist(a, c) + np.array([-d[1], d[0]]) * 0.1)) else -0.15)), 0), UP * 1.0, wall)
    inner = shape.buffer(-3.4)
    spots = []
    rect = shape.minimum_rotated_rectangle.exterior.coords
    d = np.array(rect[1]) - rect[0] if math.dist(*rect[:2]) > math.dist(*rect[1:3]) else np.array(rect[2]) - rect[1]
    d /= np.linalg.norm(d)
    m = np.array([-d[1], d[0]])
    for _ in range(400):
        x0, y0, x1, y1 = inner.bounds
        p = np.array([rng.uniform(x0, x1), rng.uniform(y0, y1)])
        if len(spots) >= count or not inner.contains(Point(p)) or any(np.linalg.norm(p - s) < 13 for s in spots):
            continue
        spots.append(p)
        l, w = rng.uniform(2.6, 5.0), rng.uniform(2.4, 3.4)
        slab("painted", (*(p - d * l / 2 - m * w / 2), top), (*(d * l), 0), (*(m * w), 0), UP * rng.uniform(1.9, 3.2), SHADE)
    for _ in range(count * 2):
        p = np.array([rng.uniform(x0, x1), rng.uniform(y0, y1)])
        if inner.contains(Point(p)) and all(np.linalg.norm(p - s) > 4 for s in spots):
            put("antenna_cluster", *p, top, rng.uniform(0, 360))


def block_walls(shape):
    """벽이 실제로 막는 자리. 앞면 장식과 별개로 바닥부터 2.6m만"""
    for ring in (shape.exterior, *shape.interiors):
        for a, c in zip(ring.coords, ring.coords[1:]):
            lo, hi = min(h(*a), h(*c)) - 0.5, max(h(*a), h(*c)) + 2.6
            for p in ((*a, lo), (*c, lo), (*c, hi), (*a, lo), (*c, hi), (*a, hi)):
                solid.extend(world(p))


def footing(shape):
    return min(h(*p) for p in shape.exterior.coords), max(h(*p) for p in shape.exterior.coords)


def has_shops(name, w, n):
    """옛 동의 남쪽 긴 면에는 1층 가게가 있다(추정)"""
    return name in ("19座", "17座") and w >= 40 and n[1] <= 0


for name, spec in conf["건물"].items():
    shape = shapely.geometry.polygon.orient(built[name], 1)
    lo, hi = footing(shape)
    base, top = lo - 0.6, hi + 0.35 + spec["층수"] * STOREY
    number_text = re.match(r"\d+", name)
    number_text = number_text[0] if number_text else None
    block_walls(shape)
    if name == "22座_승강기":
        tower(shape, base, top, "painted", SHADE)
        continue
    rows = sides(Polygon(shape.exterior))
    tall = spec["층수"] >= 12
    cream = (0.92, 0.88, 0.76) if name == "康東樓" else PLAIN
    labelled = 0
    for a, c, n in rows:
        w = math.dist(a, c)
        if w > (9.5 if name == "康東樓" else 16):
            if tall or name == "학교":
                balconies(a, c, base, top, spec["층수"], 3.6 if name in ("康東樓", "학교") else 3.2, wall=cream)
                upright("painted", a, c, top, top + 1.0, n, cream)
            elif abs(n[0]) < 0.5:
                gallery(a, c, base, top, spec["층수"], has_shops(name, w, n))
                upright("painted", a, c, top, top + 0.9, n, PLAIN)
            else:  # 옛 동의 옆벽: 양쪽 채의 흰 벽과 가운데 이음 부분
                a2, d = np.array(a), (np.array(c) - a) / w
                for s, e, t in ((0, 11.2, number_text), (11.2, w - 11.2, None), (w - 11.2, w, number_text)):
                    if t:
                        end_wall(a2 + d * s, a2 + d * e, base, top, t, strip=1.8)
                    else:
                        upright("estate", a2 + d * s, a2 + d * e, base, top, n, SHADE, top)
                        upright("painted", a2 + d * s, a2 + d * e, top, top + 1.0, n, PLAIN)
        elif w > 8:
            end_wall(a, c, base, top, number_text, wall=cream)
        elif w > 0.05:
            upright("painted", a, c, base, top + 1.0, n, cream)
    for ring in shape.interiors:  # 옛 동의 가운데 마당
        for a, c, n in sides(Polygon(ring)):
            if math.dist(a, c) > 16:
                gallery(c, a, base, top, spec["층수"])
            else:
                upright("estate", c, a, base, top, (-n[0], -n[1]), SHADE, top)
    roofing(shape, top, max(2, round(shape.area / 260)))

# 중학교(李求恩紀念中學): 창이 층마다 이어진 낮은 건물
for shape, floors in zip(school2, (conf["李求恩紀念中學"]["층수"], 3)):
    shape = shapely.geometry.polygon.orient(shape, 1)
    lo, hi = footing(shape)
    base, top = lo - 0.6, hi + 0.35 + floors * 3.3
    block_walls(shape)
    for a, c, n in sides(shape):
        w = math.dist(a, c)
        upright("painted", a, c, base, top + 1.0, n, (0.84, 0.82, 0.72))
        v = (np.array(c) - a) / w
        for i in range(floors if w > 6 else 0):
            z = top - (i + 1) * 3.3 + 1.0
            p, q = np.array(a) + v * 0.8 + np.array(n) * 0.03, np.array(c) - v * 0.8 + np.array(n) * 0.03
            upright("glass", p, q, z, z + 1.7, n, (0.07, 0.085, 0.09))
            for t in np.arange(0, w - 1.6, 1.6):
                e = p + v * t + np.array(n) * 0.01
                upright("paint", e, e + v * 0.09, z, z + 1.7, n, (0.62, 0.64, 0.6))
            slab("painted", (*(p - np.array(n) * 0.03), z - 0.14), (*(q - p), 0), (*(np.array(n) * 0.4), 0), UP * 0.12, (0.84, 0.82, 0.72))
    roofing(shape, top, 2, (0.84, 0.82, 0.72))

# 변전소, 물탱크, 화장실, 주유소처럼 낮은 건물
for name, spec in conf["낮은_건물"].items():
    shape = shapely.geometry.polygon.orient(built[name], 1)
    lo, hi = footing(shape)
    top = hi + spec["높이"]
    color = (0.78, 0.80, 0.76) if name.startswith("물탱크") else (0.86, 0.83, 0.74)
    block_walls(shape)
    if name.startswith("주유소"):  # 기둥 위의 넓은 지붕
        for x, y in list(shape.buffer(-1.4).exterior.coords)[:4]:
            drum("iron", x, y, g(x, y) - 0.1, top, 0.16, 0.16, (0.7, 0.7, 0.66), True)
        for a, c, n in sides(shape):
            upright("paint", a, c, top, top + 0.7, n, (0.62, 0.60, 0.52))
        lid(shape, top + 0.7)
        lid(shape, top, "paint", (0.5, 0.5, 0.47))
        continue
    walls = sides(shape)
    best = max(walls, key=lambda q: math.dist(*q[:2]))
    for a, c, n in walls:
        upright("render", a, c, lo - 0.5, top, n, color)
        upright("render", np.array(a) + np.array(n) * 0.2, np.array(c) + np.array(n) * 0.2, top - 0.22, top + 0.12, n, SHADE)
        w = math.dist(a, c)
        v = (np.array(c) - a) / w
        if name.startswith("화장실") and w > 3:  # 높은 통풍 창
            for t in np.arange(0.5, w - 1.3, 1.5):
                p = np.array(a) + v * t + np.array(n) * 0.02
                upright("iron", p, p + v * 1.0, top - 1.1, top - 0.6, n, (0.05, 0.06, 0.06))
        if (a, c) == best[:2]:
            for t in np.arange(1.2, w - 1.0, 4.5):
                p = np.array(a) + v * t + np.array(n) * 0.03
                z = h(*p)
                upright("iron", p, p + v * (1.5 if name.startswith("변전소") else 0.95), z, z + 2.15, n, (0.10, 0.17, 0.14))
    lid(shape.buffer(0.2, join_style="mitre"), top + 0.12)

# 옛 동 1층의 가게. 옛 東頭邨에는 가게가 586곳 있었다(위키백과). 줄의 자리와 업종은 추정
# 문은 복도 안쪽 벽에, 간판은 기둥 사이 2층 난간벽에 붙인다. 기둥 앞에서 비껴 보아도 가리지 않게 한다
shops, DEEP_SHOP, PIER = 0, 1.45, 0.7
SHOP_WALL = [(0.86, 0.84, 0.76), (0.72, 0.80, 0.74), (0.84, 0.76, 0.62), (0.74, 0.79, 0.83)]
CLINICS = ("牙科", "鑲牙", "診所", "西醫", "皮膚科", "婦科", "跌打")
boards = [i for i, k in enumerate(RECT["업종"]) if k not in CLINICS]  # 아파트 가게는 먹을거리와 잡화가 많고 의원은 드물다(추정)
boards += [int(i) for i in rng.permutation([i for i, k in enumerate(RECT["업종"]) if k in CLINICS])[:len(boards) // 3]]
pile = []  # 다 쓸 때까지 같은 간판을 다시 걸지 않는다
for name in ("19座", "17座"):
    shape = shapely.geometry.polygon.orient(Polygon(built[name].exterior), 1)
    second = footing(shape)[1] + 0.35 + STOREY  # 2층 바닥의 해발
    for a, c, n in sides(shape):
        w = math.dist(a, c)
        if not has_shops(name, w, n):
            continue
        v, m = (np.array(c) - a) / w, np.array(n)
        bays = gallery_bays(w)
        for k in range(bays):
            s0, s1 = max(w * k / bays - PIER / 2, 0) + PIER, min(w * (k + 1) / bays - PIER / 2, w - PIER)
            half = (s1 - s0) / 2
            for s in (s0, s0 + half):
                p, q = np.array(a) + v * s, np.array(a) + v * (s + half)
                zp, zq = h(*(p + m * 0.1)), h(*(q + m * 0.1))
                quad("footway", [(*(p - m * DEEP_SHOP), zp), (*(q - m * DEEP_SHOP), zq), (*(q + m * 0.15), zq), (*(p + m * 0.15), zp)], [(0, 0), (half, 0), (half, 1.6), (0, 1.6)], normal=(0, 0, 1))
                back = m * (DEEP_SHOP - 0.03)
                upright("painted", p - back, q - back, min(zp, zq) - 0.1, second - 0.16, n, SHOP_WALL[int(rng.integers(4))])
                middle, room = (p + q) / 2, second - 0.16 - max(zp, zq)
                gate = ("shutter", "shutter_brown", "gate_white")[int(rng.choice(3, p=[0.45, 0.3, 0.25]))] if room > 2.8 else ("gate_white", "gate_slat")[int(rng.integers(2))]
                put(gate, *(middle - m * (DEEP_SHOP - 0.05)), (zp + zq) / 2, facing(n))
                pile = pile or [boards[int(i)] for i in rng.permutation(len(boards))]
                picture("h", pile.pop(), (*(middle + m * 0.07), second + 0.43), v, 2.0, 0.75, (*m, 0))
                shops += 1
print("옛 동 가게", shops)

# --- 장터 지붕 --------------------------------------------------------------------
market = P(conf["장터"])
c = list(market.exterior.coords)[:4]
base = max(g(*p) for p in c)
for i in range(4):
    for j in range(4):
        u, v = 0.06 + 0.88 * i / 3, 0.06 + 0.88 * j / 3
        p = (np.array(c[0]) * (1 - u) + np.array(c[1]) * u) * (1 - v) + (np.array(c[3]) * (1 - u) + np.array(c[2]) * u) * v
        drum("iron", *p, g(*p) - 0.1, base + 3.3 + 0.5 * math.sin(math.pi * u), 0.07, 0.07, (0.20, 0.30, 0.25), True, 8)
mix = lambda u, v: (np.array(c[0]) * (1 - u) + np.array(c[1]) * u) * (1 - v) + (np.array(c[3]) * (1 - u) + np.array(c[2]) * u) * v
for u0, u1 in ((-0.03, 0.5), (0.5, 1.03)):
    for v0, v1 in ((-0.03, 0.34), (0.34, 0.67), (0.67, 1.03)):
        k = rng.uniform(0.6, 1.0)
        for lift, s in ((0, 1), (-0.03, 0.4)):
            quad("rust_sheet", [(*mix(u, v), base + 3.35 + (0.7 if u == 0.5 else 0) + lift) for u, v in ((u0, v0), (u1, v0), (u1, v1), (u0, v1))], [(0, 0), (9, 0), (9, 5), (0, 5)], (k * s, k * s * 1.02, k * s), normal=(0, 0, s if lift == 0 else -1))
goods = ["crates_basins", "basket_pile", "tub_blue", "sack_stack", "carton_stack", "barrel_red", "clothes_rail"]
for v in (0.16, 0.36, 0.64, 0.84):
    for u in np.arange(0.1, 0.95, 0.105):
        p = mix(u, v)
        s = np.array(c[1]) - c[0]
        s = s / np.linalg.norm(s)
        m = np.array([-s[1], s[0]]) * (1 if v in (0.36, 0.84) else -1)
        z = g(*p)
        slab("boards", (*(p - s * 0.75 - m * 0.4), z + 0.62), (*(s * 1.5), 0), (*(m * 0.8), 0), UP * 0.05, (0.8, 0.75, 0.7), True)
        for e in (-0.7, 0.66):
            slab("boards", (*(p + s * e - m * 0.36), z), (*(s * 0.05), 0), (*(m * 0.7), 0), UP * 0.62, (0.6, 0.55, 0.5))
        if rng.random() < 0.7:
            put(goods[int(rng.integers(3))], *p, z + 0.67, rng.uniform(0, 360))
        if rng.random() < 0.4:
            q = p + m * 0.75
            put(goods[int(rng.integers(len(goods) - 1))], *q, z, rng.uniform(0, 360))

# --- 공사 터 ---------------------------------------------------------------------
gate = Point(conf["공사_터"]["드나드는_곳"])
RUST, BLUE = (0.72, 0.09, 0.06), (0.40, 0.56, 0.60)
ring = LineString([p for p in conf["공사_터"]["위"]])
n = round(ring.length / 2.4)
posts = [ring.interpolate(i / n, normalized=True) for i in range(n + 1)]
for i, (a, b) in enumerate(zip(posts, posts[1:])):  # 함석 가림막. 성채 쪽 모퉁이와 아래쪽은 붉고 흰 판이 섞였다
    m = Point((a.x + b.x) / 2, (a.y + b.y) / 2)
    if m.distance(gate) < 4.2:
        continue
    d = np.array([b.x - a.x, b.y - a.y])
    w = np.linalg.norm(d)
    side = np.array([-d[1], d[0]]) / w
    za, zb = h(a.x, a.y), h(b.x, b.y)
    red = m.x > 276 and m.y < 185
    color = (0.92, 0.91, 0.87) if (i // 3) % 3 == 1 else RUST if red else BLUE
    k = rng.uniform(0.85, 1.08)
    for e in (0.015, -0.015):
        o = side * e
        quad("rust_sheet" if i % 11 == 5 else "hoarding", [(a.x + o[0], a.y + o[1], za - 0.1), (b.x + o[0], b.y + o[1], zb - 0.1), (b.x + o[0], b.y + o[1], zb + 2.4), (a.x + o[0], a.y + o[1], za + 2.4)], [(0, 0), (w, 0), (w, 2.5), (0, 2.5)], [q * k for q in color], e > 0, (*(side * e), 0))
    pole((a.x, a.y, za - 0.2), (a.x, a.y, za + 2.5), 0.08, (0.4, 0.36, 0.3), "boards")
    pole((a.x, a.y, za + 2.4), (b.x, b.y, zb + 2.4), 0.06, (0.4, 0.36, 0.3), "boards")
for e in (-1, 1):  # 열린 문짝
    p = np.array([gate.x, gate.y + e * 4.0])
    z = h(*p)
    fence([tuple(p), (p[0] - 3.6, p[1] + e * 1.2)], 2.3)
    drum("iron", *p, z - 0.1, z + 2.7, 0.07, 0.07, (0.2, 0.3, 0.25), True, 8)


def mound(x, y, r, high, color=CLAY):
    """흙더미"""
    rings = [(1.0, 0.0), (0.72, 0.42), (0.4, 0.85), (0.0, 1.0)]
    q = np.linspace(0, math.tau, 15)
    wob = [rng.uniform(0.8, 1.2) for _ in q[:-1]]
    wob.append(wob[0])
    at = lambda i, k: (x + r * rings[k][0] * wob[i] * math.cos(q[i]), y + r * rings[k][0] * wob[i] * math.sin(q[i]))
    pt = lambda i, k: (*at(i, k), h(*at(i, k)) - 0.05 + high * rings[k][1])
    for k in range(3):
        for i in range(14):
            s = [pt(i, k), pt(i + 1, k), pt(i + 1, k + 1), pt(i, k + 1)]
            shade = [v * rng.uniform(0.85, 1.05) for v in color]
            quad("clay", s, [p[:2] for p in s], shade, True, (math.cos(q[i]) * 0.3, math.sin(q[i]) * 0.3, 1))


for x, y, r, high in ((262, 262, 7, 3.0), (274, 256, 5, 2.0), (300, 232, 8, 3.4), (312, 226, 6, 2.2), (346, 282, 7, 2.6), (392, 262, 6, 2.4), (400, 254, 5, 1.8), (290, 200, 4.5, 1.6), (268, 288, 6, 2.0)):
    mound(x, y, r, high)


def hut(x, y, long, wide, floors, turned, color):
    """현장 사무실: 함석 벽과 골함석 지붕, 창과 바깥 계단"""
    a = math.radians(turned)
    d, m = np.array([math.cos(a), math.sin(a)]), np.array([-math.sin(a), math.cos(a)])
    p = np.array([x, y])
    q = Polygon([p, p + d * long, p + d * long + m * wide, p + m * wide])
    z0, z1 = footing(q)
    top = z1 + 2.6 * floors
    block_walls(shapely.geometry.polygon.orient(q, 1))
    for s, e, n2 in sides(shapely.geometry.polygon.orient(q, 1)):
        upright("rust_sheet", s, e, z0 - 0.2, top, n2, color)
        w = math.dist(s, e)
        v = (np.array(e) - s) / w
        for f in range(floors):
            for t in np.arange(0.9, w - 1.6, 2.4):
                o = np.array(s) + v * t + np.array(n2) * 0.04
                upright("glass", o, o + v * 1.1, z1 + f * 2.6 + 1.0, z1 + f * 2.6 + 1.9, n2, (0.08, 0.09, 0.09))
                slab("paint", (*(o - v * 0.05), z1 + f * 2.6 + 0.94), (*(v * 1.2), 0), (*(np.array(n2) * 0.05), 0), UP * 0.06, (0.7, 0.7, 0.64))
    o = 0.4
    c2 = [p - d * o - m * o, p + d * (long + o) - m * o, p + d * (long + o) + m * wide / 2, p - d * o + m * wide / 2, p + d * (long + o) + m * (wide + o), p - d * o + m * (wide + o)]
    for r in ((0, 1, 2, 3), (5, 4, 2, 3)):
        quad("rust_sheet", [(*c2[i], top + (0.6 if i in (2, 3) else 0.0)) for i in r], [(0, 0), (long, 0), (long, wide / 2), (0, wide / 2)], (0.75, 0.75, 0.72), normal=(0, 0, 1))


hut(384, 236, 16, 4.6, 2, 2, (0.80, 0.82, 0.78))
hut(384, 246, 12, 4.2, 1, 2, (0.42, 0.55, 0.50))
hut(312, 183, 14, 4.4, 1, -2, (0.78, 0.76, 0.68))
hut(352, 181, 10, 4.0, 1, -2, (0.44, 0.52, 0.60))


def rig(x, y, high=11.5):
    """말뚝 구멍을 파는 세 발 쇠틀과 당김줄"""
    z, top = h(x, y), np.array([x, y, h(x, y) + high])
    for a in (0.3, 2.4, 4.5):
        p = (x + 2.6 * math.cos(a), y + 2.6 * math.sin(a))
        pole((*p, h(*p) - 0.1), top, 0.16, (0.55, 0.22, 0.05))
        for t in (0.3, 0.55):
            b = a + 2.1
            q = (x + 2.6 * math.cos(b), y + 2.6 * math.sin(b))
            pole(np.array([*p, z]) * (1 - t) + top * t, np.array([*q, z]) * (1 - t) + top * t, 0.07, (0.45, 0.18, 0.05))
    pole(top, (x, y, z + 3.4), 0.03, (0.05,) * 3)
    drum("iron", x, y, z + 1.2, z + 3.4, 0.35, 0.35, (0.16, 0.13, 0.11), True, 12)
    drum("render", x, y, z - 0.1, z + 0.5, 0.8, 0.8, (0.6, 0.58, 0.54), True, 14)
    for a in (1.3, 3.5):
        p = (x + 7.5 * math.cos(a), y + 7.5 * math.sin(a))
        pole((*p, h(*p)), top, 0.02, (0.06,) * 3)
    slab("iron", (x - 4.6, y - 0.8, h(x - 4, y)), (1.9, 0, 0), (0, 1.3, 0), UP * 1.25, (0.50, 0.36, 0.05), True)


for x, y in ((330, 206), (352, 211), (374, 205), (330, 252), (356, 254)):
    rig(x, y)
for x, y, turned in ((342, 194, 5), (366, 192, -4), (300, 262, 30), (376, 278, 8)):  # 쇠 말뚝과 철근 더미
    a = math.radians(turned)
    d, m = np.array([math.cos(a), math.sin(a)]), np.array([-math.sin(a), math.cos(a)])
    for k, row in enumerate((6, 5, 4)):
        for i in range(row):
            p = np.array([x, y]) + m * (i - row / 2) * 0.46
            z = h(x, y) + 0.24 + k * 0.40
            pole((*(p - d * 4.5), z), (*(p + d * 4.5), z), 0.34, (0.30, 0.16, 0.10))
for i in range(9):  # 흰 천을 덮은 자재 줄(1980년대 항공사진)
    x, y = 296 + i * 6.2, 279 - i * 0.6
    z = h(x, y)
    for (y0, z0), (y1, z1) in (((-1.6, 0.05), (0, 1.5)), ((0, 1.5), (1.6, 0.05))):
        quad("canvas", [(x - 2.8, y + y0, z + z0), (x + 2.8, y + y0, z + z0), (x + 2.8, y + y1, z + z1), (x - 2.8, y + y1, z + z1)], [(0, 0), (5.6, 0), (5.6, 2), (0, 2)], (0.72, 0.76, 0.80), True, (0, y0 + y1, 1))
for x, y in ((398, 230), (404, 243), (328, 187), (378, 187), (306, 190)):
    for k in range(3):
        put(["sack_stack", "barrel_red", "carton_stack", "rubbish_heap"][int(rng.integers(4))], x + k * 1.5, y + rng.uniform(-0.4, 0.4), h(x + k * 1.5, y), rng.uniform(0, 360))

# --- 비탈의 계단 -------------------------------------------------------------------
steps = []
for x, y, wide in conf["康東樓_단"]["계단"]:
    e = deck_edge.interpolate(deck_edge.project(Point(x, y)))
    a, b = deck_edge.interpolate(deck_edge.project(e) - 0.5), deck_edge.interpolate(deck_edge.project(e) + 0.5)
    v = np.array([b.x - a.x, b.y - a.y])
    v /= np.linalg.norm(v)
    m = np.array([-v[1], v[0]])
    m = m if deck.contains(Point(e.x + m[0], e.y + m[1])) else -m
    lo, hi = np.array([e.x, e.y]) - m * 0.35, np.array([e.x, e.y]) + m * (RISE + 0.55)
    z0, z1 = h(*lo), h(*hi)
    n = max(3, round((z1 - z0) / 0.16))
    run = np.linalg.norm(hi - lo) / n
    for i in range(n):
        p = lo + m * run * i
        slab("granite", (*(p - v * wide / 2), z0 - 0.6), (*(v * wide), 0), (*(m * (run + 0.02)), 0), UP * (0.6 + (z1 - z0) * (i + 1) / n + 0.03), (0.92, 0.9, 0.86))
    s = [(*(lo - v * wide / 2), z0 + 0.03), (*(lo + v * wide / 2), z0 + 0.03), (*(hi + v * wide / 2), z1 + 0.06), (*(hi - v * wide / 2), z1 + 0.06)]
    for i in (0, 1, 2, 0, 2, 3):
        solid.extend(world(s[i]))
    for e2 in (-1, 1):
        p, q = lo + v * wide / 2 * e2, hi + v * wide / 2 * e2
        pole((*p, z0 + 0.95), (*q, z1 + 1.0), 0.05, (0.10, 0.20, 0.15))
        for t in (0, 0.5, 1):
            o = p * (1 - t) + q * t
            pole((*o, z0 + (z1 - z0) * t - 0.1), (*o, z0 + (z1 - z0) * t + 0.98), 0.05, (0.10, 0.20, 0.15))
    steps.append((lo, hi))

# --- 울타리, 운동장 -----------------------------------------------------------------
fences = []
for q in conf["울타리"]:
    fence(q, 1.5)
    fences.append(LineString(q))
ways = {"서쪽": [(350, -10), (396, 41), (399, -8)], "동쪽": [(412.5, 10), (440, -24.2), (466, -24.6)]}
for k, q in conf["큰_주차장"].items():
    fence([*q, q[0]], 1.3, [w for w in ways[k]] + [(w[0], w[1] + 2.4) for w in ways[k][:1]] + ([(394.6, 39.4)] if k == "서쪽" else []))  # 걸어 들어가는 틈
    fences.append(LineString([*q, q[0]]))
gaps = {"배구장": [(445, 69), (467, 84)], "테니스장": [(447.4, 49), (480, 32.4)], "핸드볼_서쪽": [(478.4, 9), (506.2, 11)], "핸드볼_동쪽": [(510.4, 11), (538.3, 12)]}
for k, q in conf["운동장"].items():
    fence([*q, q[0]], 3.6 if k == "테니스장" else 2.6, gaps[k])
    fences.append(LineString([*q, q[0]]).difference(unary_union([Point(p).buffer(1.9) for p in gaps[k]])))


def frame(q):
    a, b, _, d = map(np.array, q)
    r, u = b - a, d - a
    return a, r / np.linalg.norm(r), u / np.linalg.norm(u), np.linalg.norm(r), np.linalg.norm(u)


def net(p, q, low, high):
    """그물과 두 기둥"""
    p, q = np.array(p), np.array(q)
    w = np.linalg.norm(q - p)
    d = (q - p) / w
    for o in (p, q):
        drum("iron", *o, g(*o) - 0.1, g(*o) + high + 0.08, 0.05, 0.05, STEEL, True, 8)
    quad("mesh", [(*p, g(*p) + low), (*q, g(*q) + low), (*q, g(*q) + high), (*p, g(*p) + high)], [(0, 0), (w, 0), (w, high - low), (0, high - low)], normal=(-d[1], d[0], 0))
    pole((*p, g(*p) + high), (*q, g(*q) + high), 0.05, (0.7, 0.7, 0.66))


a, r, u, W, H = frame(conf["운동장"]["테니스장"])
for k in range(4):  # 한 터에 네 면(면의 수는 추정)
    o = a + r * (W / 4 * k + (W / 4 - 10.97) / 2) + u * (H - 23.77) / 2
    for t in range(1):
        c2 = [o - r * 1.2 - u * 2.0, o + r * 12.17 - u * 2.0, o + r * 12.17 + u * 25.7, o - r * 1.2 + u * 25.7]
        quad("asphalt", [(*p, g(*p) + 0.022) for p in c2], [(0, 0), (13, 0), (13, 27), (0, 27)], (0.55, 0.80, 0.60), normal=(0, 0, 1))
    line = [(0, 0, 10.97, 0), (10.97, 0, 10.97, 23.77), (10.97, 23.77, 0, 23.77), (0, 23.77, 0, 0), (1.37, 0, 1.37, 23.77), (9.6, 0, 9.6, 23.77), (1.37, 5.48, 9.6, 5.48), (1.37, 18.29, 9.6, 18.29), (5.48, 5.48, 5.48, 18.29)]
    for x0, y0, x1, y1 in line:
        ribbon(LineString([o + r * x0 + u * y0, o + r * x1 + u * y1]), -0.03, 0.03, 0.034, "paint", (0.7, 0.7, 0.66), step=30)
    net(o - r * 0.9 + u * 11.885, o + r * 11.87 + u * 11.885, 0.05, 1.0)
a, r, u, W, H = frame(conf["운동장"]["배구장"])
for k in range(3):
    o = a + r * (W / 3 * k + (W / 3 - 9) / 2) + u * 4.5
    stripes(o, r, u, [(0, 0, 9, 0), (9, 0, 9, 18), (9, 18, 0, 18), (0, 18, 0, 0), (0, 6, 9, 6), (0, 12, 9, 12)])
    net(o - r * 0.8 + u * 9, o + r * 9.8 + u * 9, 1.4, 2.4)
for name in ("핸드볼_서쪽", "핸드볼_동쪽"):
    a, r, u, W, H = frame(conf["운동장"][name])
    w, l = W - 5, H - 4.5
    o = a + r * 2.5 + u * 2.25
    stripes(o, r, u, [(0, 0, w, 0), (w, 0, w, l), (w, l, 0, l), (0, l, 0, 0), (0, l / 2, w, l / 2), *arc(w / 2, l / 2, 1.6, 0, math.tau), *arc(w / 2, 0, 6, 0, math.pi), *arc(w / 2, l, 6, math.pi, math.tau)])
    for y, e in ((0, -1), (l, 1)):
        p, q = o + r * (w / 2 - 1.5) + u * y, o + r * (w / 2 + 1.5) + u * y
        z = g(*p)
        for s in (p, q):
            pole((*s, z), (*s, z + 2.0), 0.08, (0.75, 0.2, 0.15))
            pole((*s, z + 2.0), (*(s + u * e * 0.9), z), 0.04, (0.6,) * 3)
        pole((*p, z + 2.0), (*q, z + 2.0), 0.08, (0.8, 0.8, 0.76))
        b0, b1 = p + u * e * 0.9, q + u * e * 0.9
        quad("mesh", [(*b0, z), (*b1, z), (*q, z + 2.0), (*p, z + 2.0)], [(0, 0), (3, 0), (3, 2.2), (0, 2.2)], normal=(*(u * e), 0.4))
for q in conf["관람석"]:  # 세 단 콘크리트 자리
    a, r, u, W, H = frame(q)
    for k in range(3):
        o = a + r * W / 3 * k
        z = min(g(*o), g(*(o + u * H)))
        slab("render", (*o, z - 0.3), (*(r * W / 3), 0), (*(u * H), 0), UP * (0.3 + 0.42 * (k + 1)), (0.72, 0.71, 0.66), True)

# --- 가로등, 소화전, 나무 -------------------------------------------------------------
kerbs = [LineString([*q, q[0]]) for q in conf["블록"].values()]
lamps = []
for x, y in conf["가로등"]:
    p = Point(x, y)
    if road.contains(p) or road.distance(p) < 0.35:  # 도면 오차로 턱에 걸린 것은 0.45m 안쪽으로 옮긴다
        line = min(kerbs, key=lambda q: q.distance(p))
        t = line.project(p)
        a, b = line.interpolate(max(t - 0.4, 0)), line.interpolate(min(t + 0.4, line.length))
        m = np.array([-(b.y - a.y), b.x - a.x])
        m = m / np.linalg.norm(m) * 0.45
        q = line.interpolate(t)
        x, y = (q.x + m[0], q.y + m[1]) if land.contains(Point(q.x + m[0], q.y + m[1])) else (q.x - m[0], q.y - m[1])
    lamp_post(x, y, min(kerbs, key=lambda q: q.distance(Point(x, y))))
    lamps.append(Point(x, y))
for x, y in conf["소화전"]:
    line = min(kerbs, key=lambda q: q.distance(Point(x, y)))
    k = line.interpolate(line.project(Point(x, y)))
    w = math.dist((x, y), (k.x, k.y))
    put("hydrant", x, y, h(x, y), facing(((k.x - x) / w, (k.y - y) / w) if w > 0.05 else (0, -1)))  # 큰 꼭지가 찻길을 본다
    block_walls(box(x - 0.13, y - 0.13, x + 0.13, y + 0.13))
    lamps.append(Point(x, y))


def along(q, t0, t1, off):
    line = LineString(q)
    part = shapely.ops.substring(line, t0, t1)
    return part.offset_curve(off)


mid = conf["블록"]["가운데"]
walk = [
    [(224.8, 285.0), (232.7, 274.4), (238.7, 263.3), (251.3, 238.1), (257.6, 224.0), (273.2, 189.9), (281.5, 171.9), (287.9, 158.0), (290.4, 152.9), (292.9, 150.7), (295.2, 150.9), (298.0, 146.6), (299.6, 144.5), (299.3, 141.4), (300.2, 138.1), (302.5, 135.2), (337.6, 103.3), (340.2, 101.0), (368.4, 78.1), (372.5, 75.6), (378, 74.7), (383.4, 75.9), (386.4, 78.9), (390.4, 85.0), (393.0, 86.6), (429, 128.3), (433.9, 135.9), (436.2, 138.0), (447.9, 151.1), (449.8, 155.2), (450, 158.7), (448.1, 163.1), (443.2, 167.6)],
    [(448.6, 159.5), (452.6, 162.5), (463.5, 151.5), (464.8, 151.0), (466.4, 152.2), (468.1, 153.4), (508.2, 208.1), (521, 223.4), (553, 256.4)],
    [(464.8, 151.0), (456.0, 140.0), (451.6, 135.4), (450.4, 132), (451.6, 128.4), (459, 119.3), (483, 98.0), (488.6, 94.7), (494, 93.4), (500.3, 93.6), (505, 95.2), (512, 104.5), (509, 111), (500, 122), (503, 140), (514, 143), (536, 125)],
    [(428, 127.2), (431.8, 129.6), (443.2, 121.5), (441.8, 120.4), (437.2, 119), (395.5, 67.7), (393.3, 62.3), (395.3, 57.7), (404.9, 47.2), (410.2, 36.5), (411.6, 27.8), (411.6, 11.2), (416, 10), (450, -18)],
    [(395.3, 57.7), (391, 54), (388.8, 51.2), (394.4, 45), (396, 41), (392, 36), (374, 20), (362, 0)],
    [(466.4, 152.2), (459.8, 165), (461.8, 170.2), (467, 175.8), (474.2, 186.4), tuple(steps[0][0]), tuple(steps[0][1]), (472, 193.4), (478.5, 200.5), (498.5, 227), (497, 235), (490, 241.5), (478, 242.8), (440, 244.3), (434.5, 243.5), (431.2, 243.0), (431.3, 226), (431.6, 206)],
    [(299.6, 144.5), (303, 153.5), (308.5, 158.8), (332, 158.3), (340, 160), (360.7, 160), (361, 166), (378, 165), (398, 166.6), (404.4, 166.8), (405.3, 165), (405.4, 150.5), (406.2, 149.4), (416, 148.6), (422, 148.0), (422.5, 151)],
    [(404.8, 74.8), (412, 69.5), (418, 64), (430, 62), (440, 59.5), (444.8, 34), (446.3, 29.6), (452, 28.4), (470, 28.4), (474.5, 26), (473.4, 10), (474.9, -6)],
]
walk_line = [LineString(q) for q in walk]
clear = unary_union([q.buffer(0.5) for q in walk_line])
for i, q in enumerate(walk_line):
    for name, other in (("건물", town), ("나무나 가로등", unary_union(lamps).buffer(0.12)), ("울타리", unary_union(fences))):
        if q.distance(other) < 0.26 and not (name == "울타리" and i in (3, 4, 7, 2, 0, 1, 6)):
            print("길", i + 1, name, "에 가까움", round(q.distance(other), 2))

trunks = []
blocked = unary_union([town.buffer(1.7), road.buffer(0.8), unary_union([q.buffer(0.7) for q in walk_line]), market.buffer(1.5), nullah.buffer(1.5), unary_union(lamps).buffer(1.2), *(q.buffer(1.0) for q in courts.values()), *(P(q).buffer(0.6) for q in [*conf["주차장"].values(), *conf["큰_주차장"].values()]), *(P(q).buffer(0.6) for q in conf["관람석"])])


def plant(x, y, prop):
    z = h(x, y)
    put(prop, x, y, z, rng.uniform(0, 360))
    trunks.append(Point(x, y))
    r = 0.12 if prop == "tree_c" else 0.2
    for a, b in (((x - r, y - r), (x + r, y + r)), ((x - r, y + r), (x + r, y - r))):
        for p in ((*a, z - 0.1), (*b, z - 0.1), (*b, z + 2), (*a, z - 0.1), (*b, z + 2), (*a, z + 2)):
            solid.extend(world(p))


def grove(shape, gap, kinds, tries=900):
    x0, y0, x1, y1 = shape.bounds
    n = 0
    for _ in range(tries):
        p = Point(rng.uniform(x0, x1), rng.uniform(y0, y1))
        if shape.contains(p) and not blocked.contains(p) and all(p.distance(q) > gap for q in trunks):
            plant(p.x, p.y, kinds[int(rng.integers(len(kinds)))])
            n += 1
    return n


for x, y in ((463, 119.2), (482.6, 100.6), (486.4, 96.6), (491.2, 94.8)):  # 측량도에 나무 표시가 있는 곳
    if not clear.contains(Point(x, y)):
        plant(x, y, "tree_a")
count = [grove(yards, 5.0, ["tree_a", "tree_a", "tree_b", "tree_c"]), grove(P([[424, 150], [446, 153], [446.5, 163], [431, 175], [421.5, 171], [421.5, 152]]), 4.2, ["tree_a", "tree_b"]), grove(park, 7.0, ["tree_a", "tree_c", "tree_b"], 1600), grove(P([[414.8, 26], [414.8, -14], [420, -14], [420, 28]]).union(P([[385, 50], [395, 44], [391, 38], [380, 44]])), 6.0, ["tree_a"]),
         grove(deck.intersection(deck_edge.buffer(3.2)).intersection(box(430, 168, 520, 300)), 5.5, ["tree_c", "tree_c", "tree_a"]), grove(P(conf["빈터"][0]), 9.0, ["tree_a", "tree_c"]), grove(unary_union([P(q) for q in conf["마당"]]), 7.5, ["tree_a", "tree_b", "tree_c"]), grove(P([[432, 232], [432, 206], [437, 214], [445, 219], [440, 229]]), 5.0, ["tree_a", "tree_c"])]
print("나무", sum(count), count)
for q in ([[302.6, 148.7], [310, 148.7]], [[310, 148.7], [310, 138.4]], [[303.5, 138.4], [310, 138.4]], [[302.2, 141.5], [302.6, 148.7]], [[414.6, 24], [414.2, -10]], [[499, 41], [514, 42]], [[420, 48], [409, 62]]):  # 산울타리
    line = LineString(q)
    d = (np.array(q[1]) - q[0]) / line.length
    for t in np.arange(1.0, line.length - 0.5, 1.95):
        p = np.array(q[0]) + d * t
        if clear.distance(Point(p)) > 0.5 and not courts["테니스장"].buffer(0.6).contains(Point(p)):
            put("hedge", *p, h(*p), math.degrees(math.atan2(d[1], d[0])))

# --- 길가의 물건 -------------------------------------------------------------------
def bench(x, y, turned):
    z, a = h(x, y), math.radians(turned)
    d, m = np.array([math.cos(a), math.sin(a)]), np.array([-math.sin(a), math.cos(a)])
    for e in (-0.65, 0.55):
        slab("render", (*(np.array([x, y]) + d * e - m * 0.18), z - 0.1), (*(d * 0.14), 0), (*(m * 0.36), 0), UP * 0.5, (0.8, 0.79, 0.74), True)
    slab("render", (*(np.array([x, y]) - d * 0.85 - m * 0.21), z + 0.4), (*(d * 1.7), 0), (*(m * 0.42), 0), UP * 0.07, (0.8, 0.79, 0.74), True)


for x, y, turned in ((421, 66.5, -20), (434, 64.6, -10), (447, 27, -4), (462, 25.6, -4), (546.5, 6, 88), (546, 18, 88), (436, 172.5, -40), (440, 156, 50), (560, 190, -40), (548, 200, -40), (555, 236, 50), (486, 243.8, -2), (456, 243.6, -2)):
    if clear.distance(Point(x, y)) > 0.4 and town.distance(Point(x, y)) > 1:
        bench(x, y, turned)


def shelter(p, q, side):
    """버스 정류장 덮개와 표지. 자리는 추정"""
    p, q = np.array(p, float), np.array(q, float)
    w = np.linalg.norm(q - p)
    d = (q - p) / w
    m = np.array([-d[1], d[0]]) * side
    z = max(h(*p), h(*q))
    for t in (0.3, w / 2, w - 0.3):
        o = p + d * t + m * 1.0
        pole((*o, z - 0.2), (*o, z + 2.5), 0.09, (0.45, 0.08, 0.06))
    slab("paint", (*(p - m * 0.1), z + 2.5), (*(d * w), 0), (*(m * 1.5), 0), UP * 0.1, (0.62, 0.60, 0.55))
    slab("paint", (*(p - m * 0.12), z + 2.44), (*(d * w), 0), (*(m * 0.03), 0), UP * 0.24, (0.45, 0.05, 0.04))
    pole((*(p - d * 0.8 + m * 0.1), z - 0.2), (*(p - d * 0.8 + m * 0.1), z + 2.6), 0.06, STEEL)
    slab("paint", (*(p - d * 1.05 + m * 0.08), z + 2.1), (*(d * 0.5), 0), (*(m * 0.03), 0), UP * 0.5, (0.72, 0.70, 0.62))


shelter((407, 102.6), (414.5, 111.3), 1)
shelter((492, 188.3), (498, 196.4), -1)
STUFF = ["bin_steel", "bags_pile", "rubbish_heap", "handcart", "bicycle", "carton_stack", "basket_pile", "bin_broom"]
near = [q for q in ((318, 134), (330, 133.6), (352, 132.8), (396, 132.2), (410, 131.6), (346, 150.4), (356, 150), (390, 149), (414, 147.3), (398, 167.2), (386, 167.8), (447, 243), (462, 242.3), (478, 241.4), (505.5, 232), (440, 247), (470, 184), (490, 184), (470, 146), (515, 212), (500, 150), (507, 146), (472, 121), (516, 180), (545, 176), (560, 163))]
for x, y in near:
    p = Point(x, y)
    if clear.distance(p) > 0.6 and town.distance(p) > 0.7 and land.contains(p):
        for k in range(int(rng.integers(1, 4))):
            q = (x + k * 1.1, y + rng.uniform(-0.2, 0.2))
            if clear.distance(Point(q)) > 0.6 and town.distance(Point(q)) > 0.6:
                place(STUFF[int(rng.integers(len(STUFF)))], *q, h(*q), (math.cos(k), math.sin(k)))
edge_land = LineString(mid[4:29])
litter(lambda: (lambda p: (p.x, p.y, g(p.x, p.y) - KERB + 0.014))(edge_land.interpolate(rng.uniform(0, edge_land.length))), 60, 0.05, 0.8)

# --- 차가 설 자리 -------------------------------------------------------------------
if "--cars" in sys.argv:
    cars, pick = [], np.random.default_rng(1987)
    kinds = ["sedan", "sedan", "hatch", "taxi", "van", "car", "lorry_canvas", "lorry_open", "lorry_box"]

    def lot(q, dx, dy, turned, share, names):
        shape, a = P(q).buffer(-2.4), math.radians(turned)
        d, m = np.array([math.cos(a), math.sin(a)]), np.array([-math.sin(a), math.cos(a)])
        o = np.array(shape.centroid.coords[0])
        for i in range(-20, 21):
            for j in range(-6, 7):
                p = o + m * dx * i + d * (dy * j + (2.6 if j % 2 else -0.4))
                if pick.random() < share and shape.contains(Point(p)) and all(q.distance(Point(p)) > 2.6 for q in walk_line):
                    cars.append([round(p[0], 1), round(p[1], 1), round((turned + (180 if pick.random() < 0.3 else 0)) % 360), names[int(pick.integers(len(names)))]])

    lot(conf["주차장"]["22座"], 2.7, 6.2, 88, 0.6, kinds[:6])
    lot(conf["주차장"]["康東樓"], 2.7, 6.2, 88, 0.5, kinds[:6])
    lot(conf["주차장"]["23座"], 2.7, 6.4, 50, 0.6, kinds)
    lot(conf["큰_주차장"]["서쪽"], 2.9, 6.8, 88, 0.42, kinds)
    lot(conf["큰_주차장"]["동쪽"], 2.9, 6.8, 88, 0.42, kinds)
    for (a, b), names, share in ((((321, 116.2), (350, 91.6)), kinds, 0.6), (((426.2, 238), (427.8, 297)), kinds[4:], 0.6), (((486, 203.6), (512, 235.5)), kinds, 0.55), (((524, 226.9), (548, 251.5)), kinds, 0.5), (((470, 162), (504, 208)), kinds, 0.35), (((466, 109), (481, 95.8)), kinds[4:], 0.6)):
        a, b = np.array(a), np.array(b)  # 길가: 턱에서 1.2m 떨어져 나란히
        w = np.linalg.norm(b - a)
        line = min(kerbs, key=lambda q: q.distance(Point((a + b) / 2)))
        for t in np.arange(3, w, 6.6):
            if pick.random() < share:
                p = Point(a + (b - a) * t / w)
                q = line.interpolate(line.project(p))
                e = line.interpolate((line.project(p) + 1) % line.length)
                d = np.array([e.x - q.x, e.y - q.y]) / math.dist((e.x, e.y), (q.x, q.y))
                m = np.array([-d[1], d[0]])
                m = m if road.contains(Point(q.x + m[0] * 0.5, q.y + m[1] * 0.5)) else -m
                left = d if d[0] * m[1] - d[1] * m[0] < 0 else -d  # 왼쪽 통행: 턱이 차의 왼쪽
                cars.append([round(q.x + m[0] * 1.2, 1), round(q.y + m[1] * 1.2, 1), round(math.degrees(math.atan2(left[1], left[0])) % 360), names[int(pick.integers(len(names)))]])
    cars = [c2 for c2 in cars if all(q.distance(Point(c2[:2])) > 1.7 for q in walk_line)]
    text = re.sub(r',\n "차_자리": .*\n', "\n", open(FILE).read()).rstrip()
    open(FILE, "w").write(text[:-1].rstrip() + ',\n "차_자리": ' + json.dumps(cars, ensure_ascii=False) + "\n}\n")
    print("차 자리", len(cars))

# --- 걷는 길 ----------------------------------------------------------------------
route = json.load(open("game/data/route.json"))
route["routes"] = [r for r in route["routes"] if not (r["kind"] == "around" and r["id"].startswith("E"))]
for i, q in enumerate(walk_line):
    pts = [[round(x, 3), round(y, 3), round(walk_z(x, y) + 0.02, 3)] for x, y in q.segmentize(1.0).coords]
    route["routes"].append({"id": f"E{i + 1:02d}", "kind": "around", "pts": pts})
json.dump(route, open("game/data/route.json", "w"), ensure_ascii=False)
count = save("around_east", many=many)
print("동쪽 동네", count, "충돌", len(solid) // 9, "소품", len(props) + sum(map(len, many.values())), "걷는 길 %.0fm" % sum(q.length for q in walk_line))
