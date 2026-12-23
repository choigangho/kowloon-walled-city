"""주변 동네의 길가에 물건을 놓는다: 난간, 건널목 등, 표지판, 이름판, 정류장, 우체통, 노점, 상자, 쓰레기.

tools/vehicles/build.py 다음에 실행한다. 입력: data/around/dress.json(자리와 성격), 주변 동네와 차의 구운 자료
결과: game/data/around_dress.json, .bin, _collide.bin
턱을 따라가며 놓아 보고, 걷는 길과 가게 문을 막거나 벽, 차, 다른 물건과 닿으면 앞뒤로 옮기고, 그래도 안 되면 놓지 않는다.
모델은 tools/props/roadside.py. 어떤 자리가 추정인지는 dress.json의 "근거"에 있다.
"""
import csv
import json
import math
import sys
from collections import Counter
from pathlib import Path

import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import unary_union

sys.path[:0] = ["tools/yamen", "tools/around", "tools/street"]
import shapes  # noqa: E402
from parts import pole  # noqa: E402
from shapes import litter, save, setup, solid, world  # noqa: E402

DATA = Path("game/data")
conf = json.load(open("data/around/dress.json"))
source = {k: json.load(open(f"data/around/{k}.json")) for k in ("south", "east", "north")}
setup({"원점": [0, 0], "동쪽_방향": [1, 0]})
rng = np.random.default_rng(1986)
P = lambda q: Polygon(q).buffer(0)
mine = unary_union([P(q) for d in source.values() for q in d["땅"]]).difference(P(json.load(open("data/street.json"))["땅_둘레"]).difference(unary_union([P(q) for d in source.values() for q in d["땅"]])))
shapely.prepare(mine)
CSV = {r["이름"]: r for r in csv.DictReader(open("data/props_roadside.csv", encoding="utf-8-sig"))}

# --- 이미 있는 것 -----------------------------------------------------------------
T = np.concatenate([np.fromfile(f, "<f4").reshape(-1, 3, 3) for f in sorted(DATA.glob("*_collide.bin")) if f.name != "around_dress_collide.bin"]).astype(float)
T = np.stack([T[..., 0] + 90, 150 - T[..., 2], T[..., 1]], -1)  # (x, y, 해발)
near = shapely.STRtree(shapely.box(*T[..., :2].min(1).T, *T[..., :2].max(1).T))


def floor(x, y):
    """그 자리에서 가장 낮은 면의 높이"""
    t = T[near.query(Point(x, y))]
    a, b, c = t[:, 0], t[:, 1], t[:, 2]
    det = (b[:, 1] - c[:, 1]) * (a[:, 0] - c[:, 0]) + (c[:, 0] - b[:, 0]) * (a[:, 1] - c[:, 1])
    with np.errstate(all="ignore"):
        u = ((b[:, 1] - c[:, 1]) * (x - c[:, 0]) + (c[:, 0] - b[:, 0]) * (y - c[:, 1])) / det
        v = ((c[:, 1] - a[:, 1]) * (x - c[:, 0]) + (a[:, 0] - c[:, 0]) * (y - c[:, 1])) / det
        z = u * a[:, 2] + v * b[:, 2] + (1 - u - v) * c[:, 2]
        ok = (abs(det) > 1e-9) & (u > -1e-6) & (v > -1e-6) & (u + v < 1 + 1e-6)
    return float(z[ok].min()) if ok.any() else None


def walls(shape, z):
    """발치에서 머리 위까지의 높이에서 벽이나 물건의 충돌 면이 자리를 지나는지"""
    t = T[near.query(shape)]
    for h in (0.35, 0.8, 1.4, 2.0):
        d = t[..., 2] - (z + h)
        cut = t[(d.min(1) < 0) & (d.max(1) > 0)]
        for tri in cut:
            e = tri[:, 2] - (z + h)
            q = [tri[i, :2] + (tri[j, :2] - tri[i, :2]) * e[i] / (e[i] - e[j]) for i, j in ((0, 1), (1, 2), (2, 0)) if e[i] * e[j] < 0]
            if len(q) == 2 and shape.intersects(LineString(q)):
                return True
    return False


SIZE = {}


def size(prop):
    if prop not in SIZE:
        d = json.load(open(f"game/props/{prop}.gltf"))
        a = [d["accessors"][q["attributes"]["POSITION"]] for m in d["meshes"] for q in m["primitives"]]
        SIZE[prop] = np.min([q["min"] for q in a], 0), np.max([q["max"] for q in a], 0)
    return SIZE[prop]


def footprint(prop, x, y, f, rect=None, grow=0.0):
    """앞이 f를 볼 때 바닥에서 차지하는 자리"""
    lo, hi = size(prop)
    x0, x1, z0, z1 = rect or (lo[0], hi[0], lo[2], hi[2])
    r = (-f[1], f[0])
    return Polygon([(x + r[0] * s + f[0] * o, y + r[1] * s + f[1] * o) for s, o in ((x0 - grow, z0 - grow), (x1 + grow, z0 - grow), (x1 + grow, z1 + grow), (x0 - grow, z1 + grow))])


filled = []
for f in sorted(DATA.glob("around_*.json")):
    if f.stem == "around_dress":
        continue
    d = json.load(open(f))
    for prop, x, h, z, yaw in [(p, *s) for p, spots in d["many"].items() for s in spots] + [(q["prop"], *q["at"], q["yaw"]) for q in d["props"]]:
        lo, hi = size(prop)
        if hi[1] - lo[1] < 0.02 or prop.startswith(("grave", "tree_hill", "win", "antenna")):
            continue
        a = math.radians(yaw)
        at = x + 90, 150 - z
        shape = Point(at).buffer(0.55) if prop.startswith("tree") else footprint(prop, *at, (math.sin(a), -math.cos(a)))
        filled.append((shape, h + lo[1], h + hi[1]))
things = shapely.STRtree([q[0] for q in filled])
kinds = json.load(open("game/vehicles/models.json"))
cars = []
for c in json.load(open(DATA / "vehicles.json"))["cars"]:
    m, a = kinds[c["kind"]], c["at"]
    o, right, back = np.array([a[0] + 90, 150 - a[2]]), np.array([a[3], -a[5]]), np.array([a[9], -a[11]])
    cars.append(Polygon([o - back * e + right * s * (m["half"] + 0.1) for e, s in ((m["front"], 1), (m["front"], -1), (m["rear"], -1), (m["rear"], 1))]))
cars = shapely.STRtree(cars)
paths = unary_union([LineString([p[:2] for p in r["pts"]]).buffer(0.5) for r in json.load(open(DATA / "route.json"))["routes"] if r["kind"] in ("street", "around")])
doors = unary_union([P(q).buffer(0.25) for q in json.load(open(DATA / "around_south.json"))["doors"]])
zebras = unary_union([LineString(q).buffer(2.0) for q in conf["건널목"]])
keep = unary_union([paths, doors])
shapely.prepare(keep)
shapely.prepare(zebras)

# --- 놓기 -----------------------------------------------------------------------
many, taken, skipped = {}, [], Counter()
POST = [(-0.06, 0.06, -0.06, 0.06)]
HARD = {  # 몸이 부딪히는 자리(왼쪽, 오른쪽, 뒤, 앞). 없으면 모델 전체
    **dict.fromkeys(("beacon", "sign_keepleft", "stop_minibus", "stop_bus", "sign_nostop", "sign_noentry", "sign_giveway", "signal_post", "meter_parking"), POST),
    "tree_guard": [(-0.33, 0.33, -0.33, 0.33)], "palm_pot": [(-0.3, 0.3, -0.3, 0.3)], "bollards": [(x - 0.11, x + 0.11, -0.11, 0.11) for x in (-0.95, 0, 0.95)],
    "cook_stall": [(-0.98, 0.98, -0.74, 0.04), (-0.8, 0.8, 0.35, 1.6)], "fruit_stall": [(-0.88, 0.88, -0.46, 0.54)], "bags_white": [(-0.7, 0.7, -0.4, 0.4)],
}
LOW = {**{k: v for k, v in HARD.items() if v is POST}, "tree_guard": [(-0.46, 0.46, -0.46, 0.46)], "palm_pot": HARD["palm_pot"], "fruit_stall": HARD["fruit_stall"]}  # 바닥에서 비어 있어야 할 자리. 위의 잎과 양산은 뺀다


def why_not(shape, gap, z_at):
    z = [floor(*p) for p in [*shape.exterior.coords[:4], shape.centroid.coords[0]]]
    if None in z or not mine.contains(shape):
        return "땅 밖"
    if max(z) - min(z) > 0.05 + 0.09 * math.sqrt(shape.area + 0.1):
        return "턱이나 비탈"
    if keep.intersects(shape):
        return "걷는 길이나 문"
    if len(cars.query(shape, "intersects")):
        return "차"
    if any(shape.distance(q) < gap for q in taken):
        return "앞서 놓은 물건"
    if any(filled[i][1] < z[-1] + 1.6 and filled[i][2] > z[-1] + 0.03 for i in things.query(shape, "intersects")):
        return "다른 동네의 물건"
    if walls(shape, z[-1]):
        return "벽"
    z_at.append((min(z) + z[-1]) / 2)
    return None


def drop(prop, x, y, f, gap=0.35):
    f = np.array(f, float) / np.linalg.norm(f)
    shape = unary_union([footprint(prop, x, y, f, r) for r in LOW.get(prop, [None])])
    z = []
    why = why_not(shape, gap, z)
    if why:
        return why
    taken.append(shape)
    many.setdefault(prop, []).append([*(round(v, 3) for v in world((x, y, z[0]))), round(math.degrees(math.atan2(f[0], -f[1])) % 360, 1)])
    if CSV[prop]["부딪힘"] == "예":
        high = min(size(prop)[1][1], 1.7)
        for r in HARD.get(prop, [None]):
            c = list(footprint(prop, x, y, f, r).exterior.coords)
            for a, b in zip(c, c[1:]):
                for v in ((*a, z[0] - 0.1), (*b, z[0] - 0.1), (*b, z[0] + high), (*a, z[0] - 0.1), (*b, z[0] + high), (*a, z[0] + high)):
                    solid.extend(world(v))
    return None


class Kerb:
    """턱 한 줄. inside는 보도 쪽(왼쪽 1, 오른쪽 -1)"""

    def __init__(self, points, kind, closed=False, inside=None):
        self.line = LineString([*points, points[0]] if closed else points)
        self.kind, self.closed, self.fixed = kind, closed, inside

    def at(self, t):
        t = t % self.line.length if self.closed else min(max(t, 0), self.line.length)
        a, b = self.line.interpolate(max(t - 0.4, 0)), self.line.interpolate(min(t + 0.4, self.line.length))
        d = np.array([b.x - a.x, b.y - a.y]) / math.dist((a.x, a.y), (b.x, b.y))
        p = self.line.interpolate(t)
        return np.array([p.x, p.y]), d

    def side(self, t):
        """보도가 있는 쪽의 방향. 찻길보다 높은 쪽이다"""
        p, d = self.at(t)
        n = np.array([-d[1], d[0]])
        if self.fixed:
            return p, d, n * self.fixed
        a, b = floor(*(p + n * 0.7)), floor(*(p - n * 0.7))
        return (p, d, None) if a is None or b is None or abs(a - b) < 0.06 else (p, d, n if a > b else -n)


FACE = {"road": lambda d, n: -n, "in": lambda d, n: n, "traffic": lambda d, n: -d if d[0] * n[1] - d[1] * n[0] > 0 else d}  # 좌측통행: 보도를 왼쪽에 두고 오는 차가 앞면을 본다
LOOK = {**dict.fromkeys(("stop_bus", "stop_minibus", "sign_nostop", "sign_noentry", "sign_giveway", "sign_keepleft", "signal_post"), "traffic"), **dict.fromkeys(("rack_cloth", "table_display", "news_stand", "fruit_stall", "cook_stall", "cobbler_stand", "pillar_power", "burner_tin", "bike_delivery"), "in"), "flatcart_load": "traffic"}


def by_kerb(k, t, prop, look=None, off=0.25, tries=9, step=0.5, gap=0.35):
    """턱에서 off만큼 띄워 놓는다. 막히면 앞뒤로 옮긴다"""
    why = "턱을 못 찾음"
    for i in range(tries):
        s = t + step * ((i + 1) // 2) * (1 if i % 2 else -1)
        p, d, n = k.side(s)
        if n is None:
            continue
        f = FACE[look or LOOK.get(prop, "road")](d, n)
        shape = unary_union([footprint(prop, 0, 0, f, r) for r in LOW.get(prop, [None])])
        reach = -min(np.dot(q, n) for q in (shape.convex_hull.exterior.coords))  # 턱 쪽으로 나오는 길이
        q = p + n * (off + reach)
        why = drop(prop, *q, f, gap)
        if why is None:
            return True
    skipped[f"{prop}: {why}"] += 1
    return False


kerbs = []
for row in conf["줄"]:
    d = source[row["자료"]]
    lines = [(d["구획"][q], True) for q in row.get("구획", [])] + [(d["블록"][q], True) for q in row.get("블록", [])] + [(d[q], False) for q in row.get("목록", [])] + [(q, False) for q in row.get("턱", [])]
    lines += [(q, False) for q in d[row["큰길"]].values()] if "큰길" in row else []
    row["턱들"] = [Kerb(q, row["성격"], c) for q, c in lines]
    if "길" in row:  # 턱이 없는 마을 길은 양쪽 가장자리
        mid = LineString([p[:2] for p in d[row["길"]]])
        for e in (1, -1):
            row["턱들"].append(Kerb(list(mid.offset_curve(e * row["폭"] / 2 * 0.72).coords), row["성격"], inside=e))
    kerbs += row["턱들"]


def nearest(x, y):
    k = min((k for k in kerbs if k.kind != "마을"), key=lambda k: k.line.distance(Point(x, y)))
    return k, k.line.project(Point(x, y))


# 자리가 정해진 것부터
for a, b in conf["건널목"]:
    for e, (p, q) in enumerate(((a, b), (b, a))):
        k, t = nearest(*p)
        by_kerb(k, t + (2.6 if e else -2.6), "beacon", off=0.25)
for x, y in conf["우체통"]:
    by_kerb(*nearest(x, y), "postbox", off=0.35, tries=21)
for prop, key in (("stop_bus", "버스"), ("stop_minibus", "소형버스")):
    for x, y in conf[key]:
        by_kerb(*nearest(x, y), prop, off=0.45, tries=31)
for prop, x, y in conf["노점"]:
    by_kerb(*nearest(x, y), prop, off=0.3, tries=41, step=0.7)

corners = []
for k in kerbs:  # 두 길이 만나는 모퉁이
    c = list(k.line.coords)
    for i in range(len(c) - (1 if k.closed else 0)):
        if not k.closed and i in (0, len(c) - 1):
            continue
        a, p, b = np.array(c[i - 1 if i else -2]), np.array(c[i]), np.array(c[(i + 1) % len(c)])
        u, v = (p - a) / np.linalg.norm(p - a), (b - p) / np.linalg.norm(b - p)
        if np.dot(u, v) < 0.6 and min(math.dist(a, p), math.dist(b, p)) > 14:
            corners.append((k, k.line.project(Point(p)) if i else 0.0, p))
for x, y in conf["신호등"]:
    for k, t, p in corners:
        if math.dist(p, (x, y)) < 21:
            by_kerb(k, t + 2.8, "signal_post", off=0.3, tries=13)

lanes = [(name.split("_")[0], LineString(q)) for d in source.values() for name, q in d["차로"].items()]
KEY = {"賈炳達道": "carpenter", "聯合道": "junction", "衙前圍道": "ntw", "衙前塱道": "ntl", "侯王道": "hauwong", "獅子石道": "lionrock", "南角道": "namkok", "龍崗道": "lungkong",
       "城南道": "southwall", "打鼓嶺道": "takkuling", "啟德道": "kaitak", "沙埔道": "sapo", "東正道": "tungtsing", "樂善道": "loksin"}
named = []
for i, (k, t, p) in enumerate(corners):  # 모퉁이마다 만나는 두 길 가운데 하나의 이름판
    for e in (1, -1) if i % 2 else (-1, 1):
        q, _ = k.at(t + e * 6)
        name, line = min(lanes, key=lambda w: w[1].distance(Point(q)))
        if name in KEY and line.distance(Point(q)) < 8 and not any(name == m and math.dist(q, o) < 45 for m, o in named) and by_kerb(k, t + e * 4.2, "name_" + KEY[name], off=0.3, tries=9):
            named.append((name, q))
            break
for i, (k, t, p) in enumerate(corners):
    if i % 3 == 0:
        by_kerb(k, t - 9.5, ["sign_giveway", "sign_noentry", "sign_nostop"][i // 3 % 3], off=0.3)

GREY = (0.40, 0.42, 0.42)
rails = 0


def railing(k, t0, t1):
    """두 줄 회색 쇠관 난간(fl_bc1fcfc1). 막히는 칸은 비운다"""
    global rails
    for t in np.arange(t0, t1 - 1.9, 2.0):
        (p, d, n), (q, _, n2) = k.side(t), k.side(t + 2.0)
        if n is None or n2 is None:
            continue
        a, b = p + n * 0.32, q + n2 * 0.32
        run = (b - a) / np.linalg.norm(b - a)
        m = np.array([-run[1], run[0]]) * 0.04
        shape, z = Polygon([a - m, b - m, b + m, a + m]), []
        if zebras.intersects(shape) or why_not(shape, 0.02, z):
            continue
        za, zb = floor(*a), floor(*b)
        for h in (0.52, 1.02):
            pole((*a, za + h), (*b, zb + h), 0.055, GREY, "paint")
        for o, zo in ((a, za), (b, zb)):
            pole((*o, zo - 0.1), (*o, zo + 1.05), 0.055, GREY, "paint")
        for v in ((*a, za), (*b, zb), (*b, zb + 1.05), (*a, za), (*b, zb + 1.05), (*a, za + 1.05)):
            solid.extend(world(v))
        taken.append(shape)
        rails += 1


for row in conf["줄"]:
    for k in row["턱들"]:
        if row.get("난간"):
            for j, (k2, t, _) in enumerate(corners):
                if k2 is k:  # 모퉁이는 건너게 비우고, 한쪽은 길게 한쪽은 짧게
                    railing(k, t + 5.5, t + 5.5 + (8 if j % 2 else 12))
                    railing(k, t - 5.5 - (12 if j % 2 else 6), t - 5.5)
for row in conf["요금기"]:
    a, b = row["턱"]
    k, t0 = nearest(*a)
    t1 = k.line.project(Point(b))
    for t in np.arange(min(t0, t1), max(t0, t1), row["간격"]):
        by_kerb(k, t, "meter_parking", "road", off=0.28, tries=5, step=0.3)

MIX = {  # 성격마다의 물건과 비율(추정)
    "상가": {"crates_market": 9, "buckets_sacks": 9, "bags_white": 8, "drums_basket": 6, "baskets_tall": 8, "flatcart_load": 7, "bike_delivery": 6, "cardboard_bale": 7, "bin_litter": 6, "rack_cloth": 4, "table_display": 5, "tub_stand": 6,
            "poles_bamboo": 3, "palm_pot": 4, "burner_tin": 4, "sign_nostop": 3, "pillar_power": 2, "trolley_shop": 3, "tree_guard": 3},
    "큰길": {"tree_guard": 9, "bin_litter": 6, "sign_nostop": 3, "pillar_power": 1.5, "bags_white": 3, "bollards": 3, "bike_delivery": 2, "cardboard_bale": 2, "flatcart_load": 1},
    "단지": {"tree_guard": 6, "bin_litter": 6, "laundry_stand": 4, "bollards": 4, "bags_white": 3, "bike_delivery": 4, "pillar_power": 1, "sign_nostop": 2, "cardboard_bale": 2, "trolley_shop": 2, "buckets_sacks": 2},
    "마을": {"laundry_stand": 6, "drums_basket": 4, "burner_tin": 4, "tub_stand": 5, "buckets_sacks": 4, "bike_delivery": 3, "palm_pot": 4, "poles_bamboo": 3, "bags_white": 2, "cardboard_bale": 2},
}
last = {}  # 물건마다 놓은 자리. 가까이에 같은 것을 되풀이하지 않는다
spots = []
for row in conf["줄"]:
    names, odds = list(MIX[row["성격"]]), np.array(list(MIX[row["성격"]].values()), float)
    for k in row["턱들"]:
        t = float(rng.uniform(2, row["간격"]))
        while t < k.line.length - 1:
            p = k.at(t)[0]
            w = np.array([o * (0.0 if any(math.dist(p, q) < 26 for q in last.get(m, [])) else 1.0) for m, o in zip(names, odds)])
            if w.sum() and mine.contains(Point(p)):
                m = names[int(rng.choice(len(names), p=w / w.sum()))]
                if by_kerb(k, t, m, off=float(rng.uniform(0.2, 0.34)), tries=7):
                    last.setdefault(m, []).append(p)
                    spots.append((k, t))
            t += row["간격"] * float(rng.uniform(0.6, 1.5))

for k, t in spots[::2]:  # 물건 둘레의 종이와 잎
    p, d, n = k.side(t)
    if n is not None and floor(*(p + n * 0.6)) is not None:
        def at():
            q = p + d * rng.normal() * 1.2 + n * rng.uniform(0.2, 1.3)
            return (*q, (floor(*q) or -99) + 0.014)
        if floor(*(p + n * 1.5)) is not None:
            litter(at, 5, 0.05, 0.8)

made = save("around_dress", many=many)
print("길가 물건", sum(map(len, many.values())), {k: len(v) for k, v in sorted(many.items())})
print("난간 칸", rails, "충돌", len(solid) // 9, "삼각형", sum(made.values()), "모델 삼각형", sum(int(CSV[k]["삼각형"]) * len(v) for k, v in many.items()))
print("못 놓은 것", sum(skipped.values()), dict(skipped.most_common(14)))
print("자리를 정한 것 가운데 못 놓은 것", {k: v for k, v in skipped.items() if k.startswith(("news", "fruit", "cook_", "cobbler", "stop_", "postbox", "beacon", "signal"))})
