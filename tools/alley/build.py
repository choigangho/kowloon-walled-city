"""실제 모습으로 만드는 골목의 벽, 바닥, 소품 자리를 만든다. plan.py 다음에 실행한다.

쓰는 법: python3 tools/alley/build.py [구역 이름 ...]. 이름이 없으면 data/alley.json의 구역을 모두 차례로 만든다.

입력: data/alley.json(범위, 벽 색, 골목 가운데 선), data/alley_props.csv(큰 골목의 소품 자리), data/places/(구역마다 직접 정한 자리와 골목 성격. 설명은 data/places/README.md. 나머지는 규칙으로 고름), data/zone.json, data/graybox_floors.csv
결과: game/data/alley.bin, alley.json, 바닥 그림(floor.py), grime.png, route.json의 A01부터(다른 구역은 이름 뒤에 _east 같은 말이 붙고 번호도 따로 시작한다)
x는 동쪽, y는 북쪽(m). 골목은 남쪽에서 북쪽으로 오르고 W는 서쪽 벽, E는 동쪽 벽이다.
"""
import csv
import fcntl
import json
import math
import os
import re
import subprocess
import sys

import numpy as np
import shapely
from shapely import wkt
from PIL import Image
from scipy import ndimage as nd
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import unary_union
from skimage.graph import route_through_array

from floor import write as write_floor

sys.path.insert(0, "tools/graybox")
from ground import g1, gr  # noqa: E402
from zone import buildings, city as whole_city, dropped, special  # noqa: E402

STOREY = 2.7
COVER = 2.78  # 덮인 통로의 천장 높이. plan.py의 2.8에서 겹쳐 보이지 않게 조금 내린다
ROOMS = {"S13": 4, "S14": 4, "S15": 3, "S16": 3}  # 덮인 통로 위의 층수(plan.py와 같음)
PX = 110  # 바닥 그림 1m당 화소
zones = json.load(open("data/alley.json"))
if len(sys.argv) != 2:
    for key in sys.argv[1:] or zones:
        subprocess.run([sys.executable, __file__, key], check=True)
    sys.exit()
conf = zones[sys.argv[1]]
MAIN = "큰 골목" in conf["lanes"]  # 소품을 손으로 놓은 첫 구역
FILE, START = conf.get("파일", ""), conf.get("첫_번호", 1)
rng = np.random.default_rng(6 + START)
yamen = json.load(open("data/yamen.json"))  # 옛 관아와 학교 터는 tools/yamen이 만든다
(OX, OY), (EX, EY) = yamen["원점"], yamen["동쪽_방향"]
SITE, YARD = special()
GAPS = dropped()
# 관아 건물 벽 밑까지 골목 바닥을 깔아 틈을 없앤다. 앞마당 쪽(v 17.4 아래)은 마당 바닥과 겹치지 않게 그대로 둔다
YARD_FLOOR = unary_union([YARD.buffer(-0.5, join_style="mitre"), YARD.intersection(Polygon([(OX + EX * u - EY * v, OY + EY * u + EX * v) for u, v in ((-30, -20), (30, -20), (30, 17.4), (-30, 17.4))]))])
YARD_FLOOR = unary_union([YARD_FLOOR, YARD.intersection(box(150, 205, 180, 235)).buffer(-0.12)])  # 天后廟 앞마당은 바닥이 따로 있다
# 관아 북쪽 긴 채도 바닥이 따로 있다. 땅이 방 바닥보다 높아 골목 바닥을 깔면 방 안의 물건을 덮는다
YARD_FLOOR = unary_union([YARD_FLOOR, Polygon([(OX + EX * u - EY * v, OY + EY * u + EX * v) for u, v in ((-23.5, 43.7), (13.15, 43.7), (13.15, 50.75), (-23.5, 50.75))])])
QUIET = unary_union([Polygon(p) for p in json.load(open("data/shrine.json"))["비울_곳"]])  # 작은 사당과 우물 앞. tools/yamen/shrine.py가 만든다
region = Polygon(conf["region"])
RX, RY, RX1, RY1 = region.bounds
borrow = Polygon(conf.get("borrow", []))  # 이웃 구역이 벽을 이미 만든 곳. 소품만 놓는다
houses = {b["id"]: Polygon(b["poly"]).buffer(0) for b in buildings()}
rows = csv.DictReader(open("data/graybox_floors.csv", encoding="utf-8-sig"))
tops = {r["id"]: (float(r["바닥_해발"]), float(r["옥상_해발"])) for r in rows}
# 구역과 맞닿은 이웃 건물. plan.py와 같은 방법으로 겹친 부분을 뺀다.
zone_shape = unary_union(list(houses.values()))
zone_near = zone_shape.buffer(0.15, join_style="mitre")
around = {r["id"]: (float(r["땅_해발"]), float(r["옥상_해발"])) for r in csv.DictReader(open("data/city_heights.csv", encoding="utf-8-sig"))}
low_walls = []
FENCES = {b["id"] for b in whole_city() if b.get("담")}  # 건물이 아닌 담. 문과 창을 달지 않는다
for b in whole_city():
    shape = Polygon(b["poly"], b["holes"]).buffer(0)
    if b["id"] in GAPS or not shape.intersects(box(*region.bounds)) or shape.intersection(zone_shape).area > 0.5 * shape.area:
        continue
    for i, piece in enumerate(getattr(shape.difference(zone_near), "geoms", [shape.difference(zone_near)])):
        if piece.geom_type == "Polygon" and piece.area > 1.5:
            if b["id"] not in SITE:
                houses[f"{b['id']}/{i}"] = piece
                tops[f"{b['id']}/{i}"] = around[b["id"]]
            elif not YARD.contains(piece.centroid):
                low_walls.append(piece)  # 길을 막지만 벽은 tools/yamen이 만든다
if not MAIN:
    low_walls.append(YARD.buffer(0.15, join_style="mitre"))
city = unary_union(list(houses.values()) + low_walls)
PALETTE = [[0.66, 0.68, 0.64], [0.62, 0.69, 0.66], [0.74, 0.7, 0.6], [0.6, 0.61, 0.6], [0.7, 0.66, 0.58], [0.6, 0.66, 0.68], [0.72, 0.7, 0.64], [0.66, 0.62, 0.56], [0.62, 0.68, 0.62], [0.58, 0.64, 0.6]]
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
LANES = unary_union([LineString(v) for v in conf["lanes"].values()])
routes = json.load(open("game/data/route.json"))
stairs = [LineString([p[:2] for p in r["pts"][:40]]) for r in routes["routes"] if r["kind"] in ("stair", "front")]  # 계단실 입구와 골목에 바로 난 집 문
narrow = [r["kind"] == "front" for r in routes["routes"] if r["kind"] in ("stair", "front")]
rounds = unary_union([LineString([p[:2] for p in r["pts"]]) for r in routes["routes"] if r["kind"] == "alley" and r["id"].startswith("G")])


def compass(n):
    return ("E" if n[0] > 0 else "W") if abs(n[0]) > abs(n[1]) else ("N" if n[1] > 0 else "S")


def open_parts(line):
    """벽에서 옆 건물에 붙지 않은 부분. 가운데가 가려지면 보이는 토막만 남긴다."""
    for piece in getattr(line, "geoms", [line]):
        if piece.geom_type != "LineString" or piece.length < 0.05:
            continue
        (ax, ay), (bx, by) = piece.coords[0], piece.coords[-1]
        n = ((by - ay) / piece.length * 0.2, (ax - bx) / piece.length * 0.2)
        shifted = LineString([(ax + n[0], ay + n[1]), (bx + n[0], by + n[1])])
        if not city.contains(shifted.interpolate(0.5, normalized=True)):
            yield piece
            continue
        rest = shifted.difference(city)
        for part in getattr(rest, "geoms", [rest]):
            if part.length > 0.3:
                yield LineString([(x - n[0], y - n[1]) for x, y in (part.coords[0], part.coords[-1])])


for (name, shape), area in ((h, a) for h in houses.items() for a in (region, borrow)):
    if not shape.intersects(area):
        continue
    ring = list(shapely.geometry.polygon.orient(shape, 1).exterior.coords)
    tint = conf["tint"].get(name) or PALETTE[sum(map(ord, name)) * 7 % len(PALETTE)]
    base, top = tops[name]
    for seg in (piece for p, q in zip(ring, ring[1:]) for piece in open_parts(LineString([p, q]).intersection(area))):
        a, b = seg.coords[0], seg.coords[-1]
        d = ((b[0] - a[0]) / seg.length, (b[1] - a[1]) / seg.length)
        normal = (d[1], -d[0])
        mid = seg.interpolate(0.5, normalized=True)
        if YARD.contains(Point(mid.x + normal[0] * 0.4, mid.y + normal[1] * 0.4)):
            continue
        off = lambda c, t: (c[0] + normal[0] * t, c[1] + normal[1] * t)
        a, b = off(a, 0.015), off(b, 0.015)
        a, b = (a[0] - d[0] * 0.015, a[1] - d[1] * 0.015), (b[0] + d[0] * 0.015, b[1] + d[1] * 0.015)  # 모서리에 틈이 없게
        ground = max(g1(a), g1(b))
        levels = [z for z in np.arange(top, base, -STOREY)[::-1] if z > ground + 1.0]
        eave = next((z for z in levels if z > ground + 2.75), top)
        facing = abs(normal[0]) > 0.7
        high = top
        if not MAIN:  # 트인 마당에서 보이는 곳이 많아, 골목에서 먼 벽과 5층쯤 위는 창이 그려진 외벽(facade.gdshader)을 그대로 둔다
            if LANES.distance(LineString([a, b])) > 2.6:
                continue
            high = next((z for z in levels if z >= eave + 1.9 * STOREY), top)
        out = conf["overhang"].get(name, {}).get(compass(normal), 0) if seg.length > 2 else 0
        doors = []  # 계단실이나 집으로 들어가는 문. 회색 상자 벽에 이미 뚫려 있다.
        for way, slim in zip(stairs, narrow):
            hit = way.intersection(LineString([a, b]))
            if not hit.is_empty:
                doors.append((LineString([a, b]).project(hit.centroid), 0.5 if slim else 0.62))
        doors = [(max(0, v - half), min(seg.length, v + half)) for v, half in doors]
        steps = max(1, round(seg.length / 2))
        whole = math.dist(a, b)
        spots = sorted({whole * i / steps for i in range(steps + 1)} | {round(v, 3) for door in doors for v in door})
        for s0, s1 in zip(spots, spots[1:]) if area is region else ():  # 조명이 닿는 조각 수를 줄이려고 나눈다
            c, e = [(a[0] + d[0] * v, a[1] + d[1] * v) for v in (s0, s1)]
            part = Part("wall")
            foot = min(g1(c), g1(e))
            inside = any(u - 0.01 <= s0 and s1 <= v + 0.01 for u, v in doors)
            if inside:
                block(part, c, e, normal, 0.05, foot + 2.2, foot + 2.34, [v * 0.6 for v in tint])
            panel(part, c, e, foot + 2.25 if inside else foot - 0.3, eave if out else high, normal, tint)
            part.close()
        if area is borrow:
            out = 0
        elif out:
            part = Part("wall")
            block(part, a, b, normal, out, eave - 0.2, high, tint)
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
        faces.append(dict(id=name, a=a, b=b, d=d, n=normal, out=out, eave=float(eave), levels=[float(z) for z in levels], top=top, high=float(high), side="W" if normal[0] > 0 else "E", facing=facing, doors=doors, length=seg.length))


# 1987년 측량도에 점선과 X로 표시된 덮인 곳. 바닥 높이와 층수는 추정이다.
covers = []
marked = list(conf["covers"])
for r in csv.DictReader(open("data/alleys.csv", encoding="utf-8-sig")):
    if MAIN and r["덮임"] == "덮임":  # 회색 상자의 천장(plan.py)을 벽 재질로 감싼다
        line = LineString([(float(r[k + "_x"]), float(r[k + "_y"])) for k in ("시작", "끝")])
        marked.append({"poly": line.buffer(float(r["폭_중앙값_m"]) * 0.62 + 0.02, cap_style="flat").exterior.coords, "높이": COVER, "층수": ROOMS[r["id"]], "색": [0.62, 0.62, 0.57], "선": line})
for c in marked:
    shape = Polygon(c["poly"]).difference(city.buffer(0.02))
    shape = max(getattr(shape, "geoms", [shape]), key=lambda g: g.area)
    low = (max(gr(c["선"].coords)) if "선" in c else max(g1(p) for p in shape.exterior.coords)) + c["높이"]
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


if not borrow.is_empty:
    done = [Point(p["at"][0] + 90, 150 - p["at"][2]) for p in json.load(open("game/data/alley.json"))["props"]]
    faces = [f for f in faces if not borrow.contains(LineString([f["a"], f["b"]]).centroid) or all(LineString([f["a"], f["b"]]).distance(p) > 0.5 for p in done)]


def spot(face, s):
    return face["a"][0] + face["d"][0] * s, face["a"][1] + face["d"][1] * s


def ceiling(x, y):
    """덮인 곳이면 땅에서 천장까지의 높이."""
    return min((low for shape, low, high in covers if shape.distance(Point(x, y)) < 0.3), default=99) - g1((x, y))


def covered(face, s, z):
    return any(shape.distance(Point(spot(face, s))) < 0.9 and low - 1.6 < z < high for shape, low, high in covers)


# --- 소품 자리 ------------------------------------------------------------
usual = {}  # 소품 목록에 적힌 놓는 높이
centred = set()  # 원점이 바닥 가운데인 소품. 나머지는 원점이 벽 쪽이다
size = {r["이름"]: (float(r["폭_m"]), float(r["깊이_m"]), r["부딪힘"] == "예") for r in csv.DictReader(open("data/props.csv", encoding="utf-8-sig"))}
size |= {"crate": (0.85, 0.52, True), "planks": (1.1, 0.42, True)}
tall = {"crate": 1.3, "planks": 1.0}
for sheet in ("data/props.csv", "data/props_indoor.csv", "data/props_facade.csv", "data/props_rooms.csv", "data/props_south.csv", "data/props_signs.csv", "data/props_doors.csv", "data/props_variety.csv"):
    for r in csv.DictReader(open(sheet, encoding="utf-8-sig")):
        size.setdefault(r["이름"], (float(r["폭_m"]), float(r["깊이_m"]), r["부딪힘"] == "예"))
        tall[r["이름"]] = float(r["높이_m"])
        if r["놓는 높이_m"] and float(r["놓는 높이_m"]):
            usual[r["이름"]] = float(r["놓는 높이_m"])
        if r["붙는 곳"] == "바닥" and float(r.get("벽에서 나온 길이_m", 0)) < 0.8 * float(r["깊이_m"]):
            centred.add(r["이름"])
placed = []
solids = [("우물", p[0][1], Polygon(p)) for p in json.load(open("data/shrine.json"))["막는_곳"] if Polygon(p).intersects(region)]  # tools/yamen/shrine.py가 만드는 우물. 길이 비켜 간다
seen = []  # 놓은 것과 그 자리
used = []  # 벽마다 물건이 차지한 자리: (벽, 시작, 끝, 아래, 위)
kept = []  # data/places에서 직접 정한 자리: (벽, 시작, 끝, 아래, 위). 규칙으로 놓는 물건은 비켜 간다
SEAM = rounds.intersection(region.difference(region.buffer(-0.9))).buffer(0.32)  # 이웃 구역과 이어지는 곳의 걷는 길. 여기서는 길을 비킬 수 없어 물건을 두지 않는다
placing = False
BY_HAND = MAIN  # 첫 구역에서 손으로 놓는 동안은 길을 막는지 따지지 않는다(자리를 직접 확인했다)


FIRST = LineString(next(iter(conf["lanes"].values())))


def face_at(side, y):
    return next((f for f in faces if f["side"] == side and f["facing"] and min(f["a"][1], f["b"][1]) <= y <= max(f["a"][1], f["b"][1]) and FIRST.distance(Point(f["a"][0] + (f["b"][0] - f["a"][0]) * (y - f["a"][1]) / (f["b"][1] - f["a"][1]), y)) < 2.2), None)


# --- 겹침 -----------------------------------------------------------------
# 물건을 감싸는 상자로 견준다. 천이 늘어진 빨래는 창 앞에, 간판은 차양 끝에 조금 걸쳐도 된다.
boxes = {}  # 2m 칸마다 이미 놓은 물건: (이름, 바닥 모양, 아래, 위)
walls_of = [(shape, tops[name][1]) for name, shape in houses.items()]
walls_tree = shapely.STRtree([shape for shape, _ in walls_of])
ends = {}


def extent(name):
    """원점에서 잰 모델의 두 끝(폭, 높이, 깊이). 목록의 높이로는 위아래 어디까지인지 알 수 없어 모델에서 읽는다."""
    if name not in ends and name in ("crate", "planks"):  # 모델 파일 없이 game/alley/alley.gd가 상자로 만드는 물건
        width, depth, _ = size[name]
        ends[name] = np.array([-width / 2, 0, 0]), np.array([width / 2, tall[name], depth])
    elif name not in ends:
        data = json.load(open(f"game/props/{name}.gltf"))
        used = [data["accessors"][i] for i in {p["attributes"]["POSITION"] for m in data["meshes"] for p in m["primitives"]}]
        ends[name] = np.min([v["min"] for v in used], 0), np.max([v["max"] for v in used], 0)
    return ends[name]


def body_of(prop, face, s, z, out, lift=0.0):
    """물건이 차지하는 바닥 모양과 아래, 위. lift만큼은 벽에 가까운 쪽을 뺀다."""
    (x0, y0, z0), (x1, y1, z1) = extent(prop)
    (x, y), n, d = spot(face, s), face["n"], face["d"]
    point = lambda u, v: (x + d[0] * u + n[0] * (0.005 + out + v), y + d[1] * u + n[1] * (0.005 + out + v))
    near = min(max(z0, lift - out), z1 - 0.01)
    return Polygon([point(x0, near), point(x1, near), point(x1, z1), point(x0, z1)]), z + y0, z + y1


def cells(shape):
    x0, y0, x1, y1 = shape.bounds
    return [(i, j) for i in range(int(x0 // 2), int(x1 // 2) + 1) for j in range(int(y0 // 2), int(y1 // 2) + 1)]


def clash(prop, face, s, z, out=0.0):
    """이미 놓은 물건이나 맞은편 집과 겹치는지. 작은 쪽 부피에서 겹친 몫으로 잰다."""
    shape, low, high = body_of(prop, face, s, z, out)
    for other, there, a, b in {id(q): q for c in cells(shape) for q in boxes.get(c, ())}.values():
        tall_part = min(high, b) - max(low, a)
        if tall_part < 0.02 or not shape.intersects(there):
            continue
        share = shape.intersection(there).area * tall_part / max(1e-6, min(shape.area * (high - low), there.area * (b - a)))
        soft = any(k.startswith(("laundry", "rack", "sign_v", "cable")) and k != "rack_plants" for k in (prop, other))
        if share > (0.25 if soft else 0.1):
            return True
    front_part = body_of(prop, face, s, z, out, 0.06)[0]
    return any(walls_of[i][1] > low + 0.3 and front_part.intersection(walls_of[i][0]).area > 0.04 * front_part.area for i in walls_tree.query(front_part))


def tight(face, s, z):
    """맞은편 벽이 60cm 안이면 창을 낼 수 없는 틈이다."""
    (x, y), n = spot(face, s), face["n"]
    ray = LineString([(x + n[0] * (v + face["out"]), y + n[1] * (v + face["out"])) for v in (0.06, 0.66)])
    return any(walls_of[i][1] > z and ray.intersects(walls_of[i][0]) for i in walls_tree.query(ray))


def put(prop, face, s, z, out=0.0, solid=None, floor=False):
    """face의 왼쪽 끝에서 s만큼 떨어진 벽에 놓는다. floor면 원점이 가운데인 바닥 소품이다. 놓지 못하면 빈 값을 돌려준다."""
    if prop is None or not (BY_HAND or placing) and clash(prop, face, s, z, out):
        return
    x, y = spot(face, s)
    n, d = face["n"], face["d"]
    width, depth, hard = size[prop]
    at = (x + n[0] * (0.005 + out), y + n[1] * (0.005 + out))
    w, e = width / 2, depth
    foot = (at[0] - n[0] * depth / 2, at[1] - n[1] * depth / 2) if floor else at
    body = Polygon([(foot[0] + d[0] * s * w + n[0] * o, foot[1] + d[1] * s * w + n[1] * o) for s, o in ((-1, 0), (1, 0), (1, e), (-1, e))])
    solid = hard if solid is None else solid
    if any(face is k[0] and s - w < k[2] and s + w > k[1] and z < k[4] and z + tall[prop] > k[3] for k in kept):
        return
    if solid and not BY_HAND and (not region.buffer(0.02).contains(body) or min((way.distance(body) for way in stairs), default=9) < 0.28):
        return  # 이웃 구역의 길이나 계단실 입구를 막는 물건은 두지 않는다
    if not (BY_HAND or placing) and z - g1(at) < 2.0 and min((way.distance(LineString([spot(face, s - w), spot(face, s + w)])) for way in stairs), default=9) < 0.3:
        return  # 계단실로 드는 문간이라 뒤에 벽이 없다
    if solid and not (BY_HAND or placing) and body.intersects(SEAM):
        return
    if z - g1(at) < 2.2 and QUIET.intersects(body):
        return
    seen.append((prop, (*spot(face, s), z)))
    used.append((face["id"], s - w, s + w, z, z + tall[prop]))
    held = (prop, *body_of(prop, face, s, z, out))
    for c in cells(held[1]):
        boxes.setdefault(c, []).append(held)
    placed.append({"prop": prop, "high": bool(z - g1(at) > 4), "at": [round(v, 3) for v in godot(*at, z)], "yaw": round(math.degrees(math.atan2(n[0], -n[1])), 2)})
    if solid:
        solids.append((prop, y, body))
    return True


for r in csv.DictReader(open("data/alley_props.csv", encoding="utf-8")) if MAIN else ():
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
BY_HAND = False

# 나머지 골목의 1층: 문, 배관, 상자류를 번갈아 놓는다. 사진에서 본 물건을 쓰지만 자리는 지어낸 것이다.
hand = [face_at(s, y) for s, y in (("W", 134), ("W", 145), ("W", 150.5), ("E", 137), ("E", 145))] if MAIN else []
DOORS = [("gate_slat", 2), ("gate_scissor", 3), ("shutter", 2), ("door_sheet", 4)]
PIPES = [("pipe_soil", 4), ("pipe_bundle", 2), ("pipe_soil_branch", 2), (None, 2)]
WALLS = [("window_steel", 4), ("meter_board", 2), ("switch_boxes", 2), ("fan_exhaust", 1), ("pipe_meters", 1), ("mailboxes", 1), ("sign_s", 2), (None, 3)]
FLOOR = ["tub_blue", "barrel_red", "water_cans", "plant_pot", "basket_pile"]
RAISE = {"window_steel": 1.15, "meter_board": 1.35, "switch_boxes": 1.35, "fan_exhaust": 2.2, "pipe_meters": 0.5, "mailboxes": 1.05}
RAISE |= {f"sign_s_{k}": 1.45 for k in ("repair", "candy", "rent", "rubbish", "keys", "buy", *(f"{i:02d}" for i in range(12)))}
SIGN_V = [f"sign_v_{k}" for k in ("dentist", "bones", "clinic", "barber", "teeth", "tailor", "noodle", "herbs")] + [f"sign_v_{i:02d}" for i in range(24)]
SIGN_H = [f"sign_h_{k}" for k in ("dentist", "clinic", "fish", "metal", "flower", "store", "roast", "knit")] + [f"sign_h_{i:02d}" for i in range(24)]
SIGN_S = [k for k in RAISE if k.startswith("sign_s_")]
lanes = {k: LineString(v) for k, v in conf["lanes"].items()}
new_lanes = unary_union([v for k, v in lanes.items() if not (MAIN and k == "큰 골목")])


WAY = unary_union(list(lanes.values())).buffer(0.3)  # 사람이 지나갈 자리


# 1층에도 쓰는 창은 벽에서 0.3m 안쪽으로만 나온 것이다. 부딪힘이 없어 더 나오면 몸이 뚫고 지나간다
WIN = ["window_steel", "win_board", "win_rust", "win_lattice", "win_louvre", "win_ochre", "win_wired", "win_slide", "win_slide_four", "win_shutters", "win_timber", "win_arched", "win_glassblock", "win_breeze", "win_sunburst", "win_wavebars", "win_squares", "win_boxgrille", "win_plastic", "win_exhaust", "win_newspaper", "win_blind", "win_ragcurtain", "win_twins", "win_toilet", "win_screen", "win_planks", "win_halfwall"]
KIN = {  # 서로 바꿔 놓을 수 있는 것. 생김새가 다른 것끼리 묶어, 가까이서 같은 것이 되풀이되지 않게 고른다(data/props_doors.csv, props_facade.csv, props_variety.csv)
    "gate_slat": ["gate_slat", "gate_slat_top", "gate_pleated", "gate_timber", "gate_white", "gate_glazed", "gate_tin", "gate_accordion"],
    "gate_scissor": ["gate_scissor", "gate_scissor_rust", "gate_folded", "gate_grille"],
    "shutter": ["shutter", "shutter_ajar", "shutter_brown", "shutter_mesh", "shutter_boards"],
    "door_sheet": ["door_sheet", "door_batten", "door_grille", "door_patched", "gate_leaf_dark", "door_half", "door_riveted", "door_curtained"],
    "home_door": ["home_door_iron", "home_door_planks", "home_door_bars", "home_door_teal", "home_door_perf", "home_door_wood", "home_door_paper", "home_door_louvre", "home_door_mesh", "home_door_diamond", "home_door_glass", "home_door_patched",
                  "home_door_poles", "home_door_double", "home_door_half", "home_door_panels", "home_door_broken", "home_door_expanded", "home_door_porthole", "home_door_office", "home_door_circles", "home_door_pipes", "home_door_folding", "home_door_cloth", "home_door_sheet", "home_door_bolted", "home_door_news", "home_door_transom", "home_door_rail", "home_door_sunray", "home_door_slats"],
    "window_steel": [*WIN, "win_bricked", "win_slot"],
    "meter_board": ["meter_board", "meter_column", "meter_cage", "meter_scatter", "meter_row", "meter_locker"],
    "switch_boxes": ["switch_boxes", "switch_knives", "switch_iron", "switch_junction"],
    "mailboxes": ["mailboxes", "mail_tins", "mail_steel"],
    "fan_exhaust": ["fan_exhaust", "fan_louvre", "fan_duct"],
    "umbrella_hooks": ["umbrella_hooks", "hooks_tools", "board_notices", "shelf_shrine", "vent_blocks"],
    "cable_coil": ["cable_coil", "coil_hose", "coil_dead"],
    "awning_zinc": ["awning_zinc", "awning_bent", "awning_stripe", "awning_canvas", "awning_long", "awning_nylon", "awning_plastic", "awning_rolled", "awning_mat", "awning_boards", "awning_concrete", "awning_gutter"],
    "lamp_tube": ["lamp_tube", "lamp_tube_short", "lamp_tube_guard", "lamp_tube_shade", "lamp_tube_up", "lamp_enamel", "lamp_bulkhead", "lamp_bulb_arm"],
    "위층창": [*WIN, "win_cream", "win_teal_open", "win_floral", "win_ac", "win_tophung", "win_tinflue", "win_ledge", "win_acbox", "win_factory", "win_eyebrow"],
    "cage_window": ["cage_window", "cage_heart", "cage_mesh", "cage_lattice", "cage_arch", "cage_blue", "cage_white", "cage_shut", "rack_plants", "cage_sun", "cage_belly", "cage_basket", "cage_glazed", "cage_timber", "cage_birds", "cage_storage", "cage_kitchen", "cage_mended", "cage_canvas", "cage_shelves", "cage_narrow", "cage_expanded"],
    "ac_window": ["ac_window", "ac_caged", "ac_slots", "ac_brown", "ac_cross", "ac_rounded", "ac_woodbox", "ac_stacked", "ac_long", "ac_bucket", "ac_wrapped", "ac_hung", "ac_ledge", "ac_ducted", "ac_split", "ac_twin_fans", "ac_upright", "ac_flush", "ac_shell", "ac_roofed", "ac_slab", "ac_cooler", "ac_naked", "ac_scoop"],
    "laundry_poles": ["laundry_poles", "rack_shirts", "rack_bare", "rack_sheets", "rack_outward", "rack_fold", "rack_rings", "rack_quilt", "rack_pulley", "rack_shoes", "rack_food"],
    # 굵은 하수관은 가운데가 같은 자리라 층마다 다른 것으로 이어진다. 가는 관과 전선은 한 줄이 끝까지 같은 것이다
    "pipe_soil": ["pipe_soil", "pipe_soil_branch", "pipe_soil_wires", "pipe_soil_mended", "pipe_cross", "pipe_soil_offset", "pipe_soil_vent", "pipe_soil_twin", "pipe_soil_trap", "pipe_soil_pvc", "pipe_soil_boxed", "pipe_soil_clamped", "pipe_soil_flanged", "pipe_soil_loop", "pipe_soil_comb", "pipe_soil_hatch", "pipe_soil_wye", "pipe_soil_clay", "pipe_soil_spiked", "pipe_soil_encased", "pipe_soil_flex"],
    "pipe_pair_slim": ["pipe_pair_slim", "pipe_bundle", "cable_riser", "pipe_rain", "pipe_conduit", "pipe_water_maze", "pipe_lagged", "pipe_cable_ladder", "pipe_gas", "pipe_hoses", "pipe_flue", "pipe_trunking", "pipe_phone", "pipe_zigzag"],
    "pipe_elbow": ["pipe_elbow", "pipe_elbow_hopper", "pipe_elbow_swept", "pipe_elbow_tee", "pipe_elbow_trap", "pipe_elbow_flex", "pipe_elbow_twin"],
    "pipe_tail": ["pipe_tail", "pipe_tail_box", "pipe_tail_fan", "pipe_tail_coil"],
    # 바닥 물건은 쓰임새가 비슷한 것끼리
    "화분": ["plant_pot", "foam_planters", "planter_drum"],
    "물통": ["water_cans", "tub_blue", "barrel_red", "pails_stacked", "sink_stone", "sink_lane", "tins_oil"],
    "짐": ["crate", "carton_stack", "cartons_folded", "basket_pile", "sacks_plastic", "sack_stack", "crates_bottles", "trolley_sack", "basket_coal", "bags_market", "tray_fish", "trays_bread"],
    "불": ["gas_cylinder", "gas_pair", "stove_coal"],
    "청소": ["bin_broom", "dustpan_mop", "mop_bucket", "fan_broken"],
    "앉는것": ["chair_folding", "stools_stacked", "drum_cable", "bench_plank", "chair_mended", "slippers", "tricycle_child"],
    "기댄것": ["ladder_wood", "planks", "lumber_lean", "pipes_lean", "signboard_a"],
}


def apart(prop, face, s, z=0.0, group=None, room=99.0, rise=None, out=0.0, wide=9.0):
    """가까이에 같은 것이 있으면 같은 무리에서 가까이에 없는 것으로 바꾼다. 모두 가까이에 있으면 가장 먼 것.

    room은 바닥에서 천장까지의 높이다. 그보다 높이 솟는 것은 고르지 않는다. wide보다 넓은 것도 고르지 않는다.
    rise를 주면 z에서 그만큼 위에 놓을 때 다른 물건과 겹치지 않는 것만 고르고, 없으면 None을 돌려준다.
    """
    here = (*spot(face, s), z)
    near = {}
    for q, p in seen:
        near[q] = min(near.get(q, 99), math.dist(here, p))
    group = KIN.get(group or prop) or next((g for g in KIN.values() if prop in g), None)
    free = lambda k: size[k][0] < wide and (rise is None or not clash(k, face, s, z + rise, out))
    if group and (prop in KIN or near.get(prop, 99) < 9 or not free(prop)):
        fit = [k for k in group if usual.get(k, 0) + tall[k] < room] or [prop if prop in size else group[0]]
        fit = [k for k in fit if free(k)]
        if not fit:
            return None
        prop = max(fit, key=lambda k: min(near.get(k, 99), 14) + rng.uniform(0, 2))
    elif prop not in size or not free(prop):
        return None
    return prop


# 간판의 업종. 번호가 붙은 간판은 tools/props/signs_alley.py의 업종 차례를 따른다
CRAFT = ["魚蛋", "五金", "膠花", "織造", "麵廠", "糖果", "理髮", "士多", "燒臘", "藥材", "牙科", "診所", "跌打", "洋服", "橡膠", "木器", "電器", "餐室"]
NAMED = {"fish": "魚蛋", "metal": "五金", "flower": "膠花", "knit": "織造", "noodle": "麵廠", "barber": "理髮", "store": "士多", "roast": "燒臘", "herbs": "藥材", "dentist": "牙科", "teeth": "牙科", "clinic": "診所", "bones": "跌打", "tailor": "洋服"}
SMALL_KIN = [("rubbish", 2, 1, 3), ("repair", 5, 7), ("keys", 5, 9), ("rent", 0, 11), ("candy", 6), ("buy", 4, 10)]
NEIGHBOUR = [{"洋服", "織造", "電器", "木器", "理髮"}, {"藥材", "診所", "跌打"}, {"牙科"}, {"魚蛋", "燒臘", "麵廠", "餐室"}, {"士多", "糖果", "餐室"}, {"五金", "膠花", "橡膠", "木器"}]


def craft(name):
    key, code = name.split("_")[1:]
    return NAMED[code] if code in NAMED else CRAFT[(int(code) + (7 if key == "v" else 0)) % 18]


def cousins(name):
    """같은 자리에 걸 수 있는 간판. 앞의 것이 더 가깝다: 자신, 같은 업종, 비슷한 업종"""
    kind = name[:7]
    if kind == "sign_s_":
        codes = next(q for q in SMALL_KIN if q[0] == name[7:])[1:] if not name[7:].isdigit() else ()
        return {name: 0} | {f"sign_s_{i:02d}": 1 for i in codes}
    mine = craft(name)
    near = set().union(*(q for q in NEIGHBOUR if mine in q))
    return {k: 0 if k == name else 1 if craft(k) == mine else 2 for k in (SIGN_V if kind == "sign_v_" else SIGN_H) if craft(k) == mine or craft(k) in near}


def fresh(names, face, s, z):
    """골목 성격에 맞는 간판 가운데, 가까이에 같은 것이 없는 것을 고른다. 목록이 짧으면 비슷한 업종까지 넓힌다."""
    here, first = (*spot(face, s), z), names[int(rng.integers(len(names)))]
    pool = {}
    for name in names:
        for k, step in cousins(name).items():
            pool[k] = min(pool.get(k, 9), step)
    gap_to = lambda k: min((math.dist(here, p) for q, p in seen if q == k), default=99)
    return max(pool, key=lambda k: min(gap_to(k), 16) - 1.5 * pool[k] + 0.5 * (k == first))


def pick(options):
    weight = np.array([w for _, w in options], float)
    return options[rng.choice(len(options), p=weight / weight.sum())][0]


def front(face, s, width, reach):
    """벽 앞에 놓은 물건이 차지하는 네모."""
    x, y = spot(face, s)
    n, d = face["n"], face["d"]
    return Polygon([(x + d[0] * u * width / 2 + n[0] * v, y + d[1] * u * width / 2 + n[1] * v) for u, v in ((-1, 0), (1, 0), (1, reach), (-1, reach))])


def gap(face, s, extra, half=0.35):
    """벽 앞에 사람이 지나갈 폭이 얼마나 남는지."""
    spot_here = Point(spot(face, s)).buffer(5)
    things = [p for *_, p in solids if p.intersects(spot_here)] + [extra]
    here = unary_union([city.intersection(spot_here)] + things)
    best = 9.0
    for v in np.arange(s - half, s + half + 0.01, max(0.1, half / 4)):
        x, y = spot(face, v)
        ray = LineString([(x, y), (x + face["n"][0] * 3, y + face["n"][1] * 3)]).difference(here)
        best = min(best, max((g.length for g in getattr(ray, "geoms", [ray])), default=0))
    return best


# 구역마다 직접 정한 자리와 골목 성격(data/places/README.md)
PLACE = "data/places/" + (FILE.strip("_") or "main")
own = list(csv.DictReader(open(PLACE + ".csv", encoding="utf-8-sig"))) if os.path.exists(PLACE + ".csv") else []
traits = json.load(open(PLACE + ".json", encoding="utf-8")) if os.path.exists(PLACE + ".json") else {"성격": {}, "골목": {}}
assert set(traits["골목"]) <= set(lanes) and set(traits["골목"].values()) <= set(traits["성격"]), "data/places의 골목이나 성격 이름이 틀림"
lit = []
placing = True  # 직접 정한 자리는 아래에서 남는 폭을 따로 확인한다
for r in sorted(own, key=lambda r: r["소품"] == "빈자리"):
    x, y, floor_prop = float(r["x"]), float(r["y"]), r["소품"] in centred
    face = min(faces, key=lambda f: LineString([f["a"], f["b"]]).distance(Point(x, y)))
    s = LineString([face["a"], face["b"]]).project(Point(x, y))
    assert math.dist(spot(face, s), (x, y)) < 0.8, ("가까운 벽이 없음", r)
    if r["소품"] == "빈자리":  # 폭만큼 아무것도 두지 않는다
        low = g1(spot(face, s))
        kept.append((face, s - float(r["폭"]) / 2, s + float(r["폭"]) / 2, low - 1, low + 2.4))
        if r["띄움"]:  # 다른 도구가 만드는 것(사당)이 벽에서 이만큼 나와 있다. 걷는 길이 비켜 간다
            solids.append(("빈자리", y, front(face, s, float(r["폭"]), float(r["띄움"]))))
        continue
    width, depth, hard = size[r["소품"]]
    assert width / 2 - 0.05 <= s <= face["length"] - width / 2 + 0.05, ("벽보다 넓거나 끝을 벗어남", r, round(s, 2), round(face["length"], 2))
    foot = g1((spot(face, s)[0] + face["n"][0] * 0.3, spot(face, s)[1] + face["n"][1] * 0.3))
    out = float(r["띄움"] or 0)
    if hard:
        shape = front(face, s, width, depth + out)
        assert not shape.intersects(WAY) and gap(face, s, shape, width / 2) > 0.6, ("길을 막음", r, round(gap(face, s, shape, width / 2), 2))
    z = foot + float(r["높이"] or usual.get(r["소품"], 0))
    if not put(r["소품"], face, s, z, out + (depth / 2 if floor_prop else 0), floor=floor_prop):
        shape = front(face, s, width, depth + out)  # 계단 입구나 이웃 구역의 길은 건물을 고치면 달라지므로 물건을 뺀다
        assert hard and (shape.intersects(SEAM) or any(way.distance(shape) < 0.3 for way in stairs)), ("놓을 수 없음(구역 밖, 계단실 입구, 사당 앞, 겹침)", r)
        print("계단 입구나 이웃 구역의 길과 겹쳐 뺀 물건", r["소품"], r["x"], r["y"])
        continue
    kept.append((face, s - width / 2, s + width / 2, z, z + tall[r["소품"]]))
    if r["소품"].startswith("lamp_tube"):
        lit.append(spot(face, s))
placing = False


def trait(face):
    """이 벽이 붙은 골목의 성격. 정하지 않은 골목은 빈 값이라 아래 기본 비율을 쓴다."""
    if not traits["골목"]:
        return {}
    middle = Point(spot(face, face["length"] / 2))
    return traits["성격"].get(traits["골목"].get(min(lanes, key=lambda k: lanes[k].distance(middle))), {})


def options(mine, key, usual_choice):
    return [(k or None, w) for k, w in mine[key].items()] if key in mine else usual_choice


for f in faces:
    if any(f is h for h in hand) or f["length"] < 1.0:
        continue
    middle = Point(spot(f, f["length"] / 2))
    if new_lanes.distance(middle) > (1.6 if MAIN else 2.3) or f["id"].split("/")[0] in FENCES:
        continue
    s, turn, floor_wait = 0.25, int(rng.integers(0, 3)), 1
    mine = trait(f)
    groups = [options(mine, "문", DOORS), options(mine, "배관", PIPES), options(mine, "벽", WALLS)]
    while s < f["length"] - 0.3:
        prop = pick(groups[turn % 3])
        turn += 1
        if prop == "sign_s":
            prop = fresh(mine.get("작은간판", SIGN_S), f, s, g1(spot(f, s)))
        if prop is None:
            s += rng.uniform(0.4, 1.0)
            continue
        kind, prop = prop, apart(prop, f, s, g1(spot(f, s)), room=ceiling(*spot(f, s)) + 0.05)
        width = size[prop][0]
        door = next((u for u in f["doors"] if s < u[1] + 0.12 and s + width > u[0] - 0.12), None)
        if door:
            s = door[1] + 0.15
            continue
        held = max((k[2] for k in kept if k[0] is f and s < k[2] + 0.05 and s + width > k[1] - 0.05 and k[3] - g1(spot(f, k[1])) < 2.1), default=None)
        if held is not None:
            s = held + 0.08
            continue
        if s + width > f["length"] - 0.12:
            s += 0.4
            if turn > 60:
                break
            continue
        at = s + width / 2
        if size[prop][2] and (front(f, at, width, size[prop][1]).intersects(WAY) or gap(f, at, front(f, at, width, size[prop][1]), width / 2 + 0.1) < 0.66):
            s += 0.4  # 놓으면 사람이 지나갈 수 없다
            if turn > 60:
                break
            continue
        x, y = spot(f, at)
        foot = g1((x + f["n"][0] * 0.3, y + f["n"][1] * 0.3))
        if not put(prop, f, at, foot + RAISE.get(prop, usual.get(prop, RAISE.get(kind, 0)))) and clash(prop, f, at, foot + RAISE.get(prop, usual.get(prop, RAISE.get(kind, 0)))):
            s += 0.4  # 옆 벽에 놓인 것과 부딪힌다
            continue
        if turn % 3 == 1:  # 방금 놓은 것이 문이다
            over, roll = foot + 2.45, rng.random()
            clear, roof = f["eave"] - foot, ceiling(x, y)
            if roof < 3.4:
                roll = 1.0  # 덮인 통로에는 간판과 차양을 달 높이가 없다
            if tall[prop] < 2.5 and roll < mine.get("차양", 0.4):
                put(apart(pick(options(mine, "차양종류", None)) if "차양종류" in mine else "awning_zinc", f, at, over, rise=0), f, at, over, solid=False)
            elif tall[prop] < 2.5 and roll < mine.get("차양", 0.4) + mine.get("간판", 0.35) and clear > 3.3:
                put(fresh(mine.get("가로간판", SIGN_H), f, at, over), f, at, over)
            if all(math.dist((x, y), q) > 4.6 for q in lit):
                along = max(0.66, min(f["length"] - 0.66, at + width / 2 + 0.1))
                for step in (0, 0.3, 0.6, 0.9, 1.2, -width - 0.2, -width - 0.6, -width - 1.0):  # 차양이나 간판에 가리지 않는 자리까지 옆으로 옮긴다
                    if not 0.66 <= along + step <= f["length"] - 0.66 and step:
                        continue
                    high = min(2.38, roof - 0.5)
                    lamp = apart("lamp_tube", f, along + step, foot, rise=high, out=0.02)
                    if lamp and put(lamp, f, along + step, foot + min(usual.get(lamp, 2.35) + 0.03, high), 0.02):
                        lit.append((x, y))
                        break
            elif roof > 4.2 and rng.random() < 0.5 and s + width + 0.2 < f["length"]:
                put(fresh(mine.get("세로간판", SIGN_V), f, s + width + 0.12, foot + 2.15), f, s + width + 0.12, foot + 2.15)
        elif kind in ("window_steel", "switch_boxes") and rng.random() < 0.35:
            hang = min(2.7, ceiling(x, y) - 0.65)
            put(apart("cable_coil", f, at, foot, rise=hang), f, at, foot + hang)
        floor_wait -= 1
        if floor_wait <= 0 and prop.startswith(("pipe", "win", "meter", "sign", "fan", "switchboard", "cable_riser", "umbrella")):
            thing = apart(str(rng.choice(mine.get("바닥", FLOOR))), f, at, foot, room=ceiling(x, y))
            w, depth, _ = size[thing]
            reach = max(at, w / 2 + 0.1)
            back = size[prop][1] if prop.startswith("pipe") else 0.0
            shape = front(f, reach, w, depth + back + 0.05)
            if not shape.intersects(WAY) and gap(f, reach, shape, w / 2 + 0.1) > 0.82 and all(shape.distance(LineString([spot(f, u), spot(f, v)])) > 0.3 for u, v in f["doors"]):
                put(thing, f, reach, foot, (depth / 2 if thing in centred else 0) + back + 0.04, True, thing in centred)
                floor_wait = mine.get("바닥_간격", 3)
        s += width + rng.uniform(0.06, 0.35)

# 위층: 창, 철창, 에어컨, 배관, 빨래. 사진처럼 빽빽하게 두되 자리는 지어낸 것이다.
everything = unary_union(list(lanes.values()))
for f in faces:
    if f["length"] < 1.5 or everything.distance(Point(spot(f, f["length"] / 2))) > 2.2:
        continue
    out = f["out"]
    levels = [z for z in f["levels"] if f["eave"] - 0.01 <= z < f["high"] - 1]
    mine = trait(f)
    one = lambda key, name: pick(options(mine, key, None)) if key in mine else name
    slots = np.arange(1.1, f["length"] - 0.9, 2.05)
    risers = set(range(0, len(slots) - 1, 2))  # 이 칸의 오른쪽 틈으로 배관이 지난다
    for y in slots[1::2] - 1.03:  # 위층 배관. 땅까지 이어 내리고, 막히면 벽 속으로 꺾는다
        above = False
        ground = g1((spot(f, y)[0] + f["n"][0] * 0.3, spot(f, y)[1] + f["n"][1] * 0.3))
        for z in levels[:5]:
            if covered(f, y, z + 1.0):
                above = False
                continue
            if not above:  # 새로 시작하는 줄
                pipe = apart(one("위층배관", "pipe_soil"), f, y, z, rise=0, out=out, wide=0.85)
            elif pipe not in KIN["pipe_pair_slim"]:
                pipe = apart(pipe, f, y, z, rise=0, out=out, wide=0.85)
            if not put(pipe, f, y, z, out, False):  # 간판이나 문에 막힌 층은 건너뛰고 그 위에서 다시 시작한다
                above = False
                continue
            fresh_run, above = not above, True
            if not fresh_run:
                continue
            width, depth, _ = size[pipe]
            body = front(f, y, width, depth)
            blocked = z > levels[0] or out > 0.05 or body.intersects(WAY) or gap(f, y, body, width / 2 + 0.1) < 0.66
            blocked = blocked or any(u - 0.1 < y + width / 2 and v + 0.1 > y - width / 2 for u, v in f["doors"])
            blocked = blocked or any(k == f["id"] and u < y + width / 2 and v > y - width / 2 and lo < z - 0.05 for k, u, v, lo, _ in used)
            low, down = z, []
            while not blocked and low > ground - 0.1:
                low -= STOREY
                down.append(low)
            names = [pipe if pipe in KIN["pipe_pair_slim"] else apart(pipe, f, y, q, rise=0, wide=0.85) for q in down]
            if blocked or any(covered(f, y, q + 1.0) for q in down) or any(k is None or clash(k, f, y, q) for k, q in zip(names, down)) or not all([put(k, f, y, q) for k, q in zip(names, down)]):
                put(apart("pipe_tail" if pipe in KIN["pipe_pair_slim"] else "pipe_elbow", f, y, z, rise=0, out=out), f, y, z, out)
    # 배관이 먼저 지나고, 창과 철창, 빨래, 에어컨 차례로 남은 자리에 들어가는 것을 고른다
    for i, z in enumerate(levels[:6]):
        rolls = rng.random(len(slots))
        for y, roll in zip(slots, rolls):
            if covered(f, y, z + 0.9) or tight(f, y, z + 1.5):
                continue
            if roll < 0.36:
                put(apart(one("위층철창", "cage_window"), f, y, z, rise=0.75, out=out), f, y, z + 0.75, out)
            elif roll < 0.86:
                put(apart(one("위층창", "위층창"), f, y, z, "위층창", rise=0.95, out=out), f, y, z + 0.95, out)
            if roll > 0.92 and i > 1:
                put(apart(one("위층빨래", "laundry_poles"), f, y, z, rise=1.6, out=out), f, y, z + 1.6, out)
        for k, (y, roll) in enumerate(zip(slots, rolls)):
            if covered(f, y, z + 0.9) or tight(f, y + 0.98, z + 1.5):
                continue
            if roll > (1.0 if k in risers else 0.35) and i < 5:  # 배관이 지나는 틈에는 에어컨을 달지 않는다
                put(apart(one("위층에어컨", "ac_window"), f, y + 0.98, z, rise=0.9, out=out), f, y + 0.98, z + 0.9, out)


# --- 바닥 -----------------------------------------------------------------
W, H = [int(v * PX) // 2 * 2 for v in (RX1 - RX, RY1 - RY)]
gx, gy = np.meshgrid((RX + (np.arange(W) + 0.5) / PX).astype(np.float32), (RY1 - (np.arange(H) + 0.5) / PX).astype(np.float32))
open_ground = region.difference(unary_union(list(houses.values())).buffer(-0.05)).difference(Polygon() if MAIN else YARD_FLOOR)
coarse = 11
wall_near = nd.zoom(shapely.distance(city, shapely.points(gx[::coarse, ::coarse], gy[::coarse, ::coarse])).astype(np.float32), coarse, order=1)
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
drain = nd.zoom(shapely.distance(everything, shapely.points(gx[::4, ::4] + bend[::4, ::4], gy[::4, ::4] + bend[::4, ::4])).astype(np.float32), 4, order=1)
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
rgb += np.array([0.05, 0.03, 0.0], np.float32) * np.clip(noise((H, W), 90, 9) - 0.62, 0, 1)[..., None] * 2
dy, dx = np.gradient(nd.gaussian_filter(height, 0.7) * PX)
length = np.sqrt(dx**2 + dy**2 + 1)
film = 1 - 0.35 * wet  # 물이 고인 곳은 매끈하다
normal = np.stack([-dx * film / length, dy * film / length, 1 / length], -1)
rough = np.clip(0.62 - 0.42 * wet + 0.35 * (fine - 0.5), 0.05, 1)
del slab_v, slab_u, row, joint, poured, stone, groove, channel, tone, low, mid, bend, drain, wall_near, dy, dx, length, film
image = lambda a: Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8))
# 건물 밑은 단색으로 비워 파일을 줄인다.
used = np.pad(np.repeat(np.repeat(shapely.distance(open_ground, shapely.points(gx[::coarse, ::coarse], gy[::coarse, ::coarse])) < 0.25, coarse, 0), coarse, 1), ((0, coarse), (0, coarse)))[:H, :W, None]
sheets_of = {"floor": (rgb, 0.2), "floor_n": (normal * 0.5 + 0.5, np.array([0.5, 0.5, 1.0], np.float32)), "floor_r": (rough[..., None], 0.6)}
pictures = {name: np.asarray(image(np.where(used, pixels, np.float32(blank)).squeeze())) for name, (pixels, blank) in sheets_of.items()}
del sheets_of, rgb, normal, rough, used


def tile(scale, seed, n=512):
    """이어 붙는 얼룩."""
    f = np.fft.fft2(np.random.default_rng(seed).standard_normal((n, n)))
    k = np.hypot(*np.meshgrid(np.fft.fftfreq(n) * n, np.fft.fftfreq(n) * n)) + 1
    a = np.fft.ifft2(f * k**-1.5 * np.exp(-((k / scale) ** 2))).real
    a = np.argsort(np.argsort(a.ravel())).reshape(n, n) / a.size
    return a


if MAIN:
    image(np.stack([tile(12, 1), tile(150, 2), tile(60, 3)], -1)).save("game/alley/grime.png")

CELL, BLOCK = 0.1, 4.0
WX, WY = W // 2 / PX, H // 2 / PX  # 바닥 그림 한 장이 덮는 크기
shapely.prepare(open_ground)
outline = wkt.loads(json.load(open("tools/graybox/work/street.json"))["edge"])  # 이 밖의 보도와 길은 tools/street가 만든다
shapely.prepare(outline)
for i in range(4):
    left, up = RX + (i % 2) * WX, RY1 - (i // 2) * WY
    for y0 in np.arange(0, WY, BLOCK):
        for x0 in np.arange(0, WX, BLOCK):
            xs = np.unique(np.clip(np.arange(x0, x0 + BLOCK + 1e-6, CELL), 0, WX).round(4))
            ys = np.unique(np.clip(np.arange(y0, y0 + BLOCK + 1e-6, CELL), 0, WY).round(4))
            u, v = [g.ravel() for g in np.meshgrid(xs, ys)]
            if len(xs) < 2 or len(ys) < 2:
                continue
            x, y = left + u, up - v
            px_, py_ = np.clip(((x - RX) * PX).astype(int), 0, W - 1), np.clip(((RY1 - y) * PX).astype(int), 0, H - 1)
            z = gr(np.stack([x, y], 1)) + height[py_, px_] * 0.8 - 0.01
            n = len(xs)
            part = Part(f"floor_{i}")
            k = (np.arange(len(ys) - 1)[:, None] * n + np.arange(n - 1)).ravel()
            cells = shapely.box(x[k], y[k + n], x[k + 1], y[k])
            inside_ = shapely.intersects(open_ground, cells)
            whole = shapely.contains(outline, cells)
            for a, cell in zip(k[inside_ & ~whole], cells[inside_ & ~whole]):  # 가장자리 칸은 윤곽선대로 자른다
                for piece in polys(cell.intersection(outline)):
                    for face in shapely.constrained_delaunay_triangles(piece).geoms:
                        c = shapely.geometry.polygon.orient(face, 1).exterior.coords[:3]
                        s_ = [((q[0] - x[a]) / (x[a + 1] - x[a]), (q[1] - y[a + n]) / (y[a] - y[a + n])) for q in c]
                        h_ = [(1 - e) * ((1 - d) * z[a + n] + d * z[a + n + 1]) + e * ((1 - d) * z[a] + d * z[a + 1]) for d, e in s_]
                        part.quad([(*q[:2], h) for q, h in zip((*c, c[2]), (*h_, h_[2]))], (0, 0, 1), [((q[0] - left) / WX, (up - q[1]) / WY) for q in (*c, c[2])], [0] * 4, (1, 1, 1))
            for a in k[inside_ & whole]:
                ring = (a + n, a + n + 1, a + 1, a)
                part.quad([(x[c], y[c], z[c]) for c in ring], (0, 0, 1), [(u[c] / WX, v[c] / WY) for c in ring], [0] * 4, (1, 1, 1))
            part.close()

# --- 전선 자리: 골목 폭의 비율(0 왼쪽 벽, 1 오른쪽 벽)과 땅에서의 높이 -------------------


def across(lane, s, t):
    s = min(max(s, 0), lane.length)
    p, q = lane.interpolate(max(0, s - 0.2)), lane.interpolate(min(lane.length, s + 0.2))
    length = p.distance(q)
    d = ((q.x - p.x) / length, (q.y - p.y) / length)
    c = lane.interpolate(s)
    line = LineString([(c.x - d[1] * 1.6, c.y + d[0] * 1.6), (c.x + d[1] * 1.6, c.y - d[0] * 1.6)])
    line = line.difference(city)
    near = min(getattr(line, "geoms", [line]), key=lambda g: g.distance(c))
    (x0, y0), (x1, y1) = near.coords[0], near.coords[-1]
    return x0 + (x1 - x0) * t, y0 + (y1 - y0) * t


def hang(lane, s, t, z):
    p = across(lane, s, t)
    z = min(z, ceiling(*p) - 0.1)
    return [round(v, 3) for v in godot(*p, g1(p) + z)]


def beside(lane, s, side, away, z):
    """벽에서 away만큼 떨어진 점과 벽까지의 거리. 그쪽에 벽이 없으면 None."""
    wall, other = across(lane, s, side), across(lane, s, 1 - side)
    width = math.dist(wall, other)
    if city.distance(Point(wall)) > 0.05 or width < away + 0.3:
        return None
    p = [wall[k] + (other[k] - wall[k]) * away / width for k in (0, 1)]
    return (*p, g1(p) + min(z, ceiling(*p) - 0.1))


def runs(lane, side, away, z):
    """벽을 따라가는 길. 골목이 갈라지는 3m까지는 건너가고, 그보다 넓거나 벽이 크게 꺾이면 끊는다."""
    found, line = [], []
    for s in np.linspace(0, lane.length, max(3, round(lane.length / 0.6) + 1)):
        p = beside(lane, s, side, away, z)
        if p is None:
            continue
        if line and (math.dist(line[-1][:2], p[:2]) > 3 or abs(p[2] - line[-1][2]) > 0.8 or city.intersects(LineString([line[-1][:2], p[:2]]).buffer(min(away, 0.1) * 0.5))):
            found.append(line)
            line = []
        if not line or math.dist(line[-1][:2], p[:2]) > 0.25:
            line.append(p)
    return [v for v in found + [line] if len(v) > 1 and LineString([p[:2] for p in v]).length > 1.2]


TRIM = {"wall": 0.05, "trunk": 0.24, "garland": 0.12, "twin": 0.09, "rails": 0.5, "tangle": 0.42, "hoses": 0.36}  # 벽에서 뭉치 가운데까지
HEIGHT = {"wall": 2.95, "trunk": 2.95, "garland": 3.05, "twin": 3.0, "rails": 2.92, "tangle": 2.95, "hoses": 2.98}
kinds = json.load(open("data/wires.json", encoding="utf-8"))
wire_rng = np.random.default_rng(900 + START)
wires, mains = [], {}


def wire(kind, points, wall=0.0, count=None):
    wires.append([kinds["종류"][kind][0], [[round(v, 3) for v in godot(*p)] for p in points], round(wall, 3), count or kinds["종류"][kind][1], int(wire_rng.integers(1, 10**6))])


def string_up(name, lane, number):
    """골목 하나의 전선. 종류는 data/wires.json에서 고른다."""
    choices = kinds["구역"][FILE]
    touching = {mains[k] for k in mains if lanes[k].distance(lane) < 1.5}
    choices = choices[number % len(choices):] + choices[:number % len(choices)]
    first, second, cross, gap, *count = kinds["골목"].get(FILE, {}).get(name) or next((c for c in choices if c[0] not in touching), choices[0])
    mains[name] = first
    heavy = [1, 0, 1, 0][number % 4]  # 굵은 다발이 몰리는 쪽
    for kind, side in ((first, heavy), (second, 1 - heavy)):
        model = kinds["종류"][kind][0]
        for line in runs(lane, side, TRIM[model], HEIGHT[model]):
            wire(kind, line, TRIM[model] * (1 if side else -1), *(count if kind == first else []))
    for i, s in enumerate(np.arange(float(wire_rng.uniform(0.8, 0.5 * gap)), lane.length - 0.6, gap)):
        s += float(wire_rng.uniform(-0.2, 0.2)) * gap
        side = i % 2
        start = beside(lane, s, side, 0.03, float(wire_rng.uniform(2.75, 3.05)))
        reach = [2.4, 0.5][cross == "건널목"]
        ends = [beside(lane, s + d, 1 - side, 0.03, float(wire_rng.uniform(2.6, 3.05))) for d in (np.linspace(-reach, reach, 7) if cross == "부챗살" else [float(wire_rng.uniform(-reach, reach))]) if 0 < s + d < lane.length]
        ends = [e for e in ends if e and start and not city.intersects(LineString([start[:2], e[:2]]))]
        if ends and (cross != "부챗살" or len(ends) > 2):
            wire(cross, [start, *ends])


hoses, bars, sheets = [], [], []
CLOTH = [[0.62, 0.64, 0.58], [0.30, 0.36, 0.44], [0.50, 0.47, 0.42], [0.36, 0.42, 0.36]]
for number, (name, lane) in enumerate(lanes.items()):
    mine = traits["성격"].get(traits["골목"].get(name), {})
    string_up(name, lane, number)
    for s in np.arange(1.5, lane.length - 0.5, 3.3):
        z = float(rng.uniform(2.6, 3.0))
        bars.append([hang(lane, s, 0.0, z), hang(lane, s + 0.1, 1.0, z + 0.05)])
    if number or not MAIN:
        for s in np.arange(float(rng.uniform(1.5, 3)), lane.length - 2, mine.get("천막_간격", 5.5)):  # 머리 위에 걸친 천막과 비닐
            e = s + float(rng.uniform(1.2, 1.8))
            if min(ceiling(*across(lane, v, 0.5)) for v in (s - 0.3, s, e, e + 0.3)) < 4:
                continue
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
pockets, _ = nd.label(near > 0.27, np.ones((3, 3)))
cost = np.where(near > 0.27, 1 + 0.3 / near.clip(0.2), -1)


def pocket_of(line):
    """길이 지나는 바닥 덩어리. 범위 밖으로 돌아야 이어지는 골목이 있어 덩어리가 여럿이다."""
    found = [pockets[min(px.shape[0] - 1, max(0, round((y - GY) / STEP))), min(px.shape[1] - 1, max(0, round((x - GX) / STEP)))] for x, y in line.segmentize(0.2).coords]
    count = np.bincount([v for v in found if v])
    return pockets == int(np.argmax(count))


def track(p, q, line, within=None):
    area = pocket_of(line)
    if within is not None:
        area &= within
    ends = [np.unravel_index(np.argmin(np.where(area, np.hypot(px - e[0], py - e[1]), 99)), cost.shape) for e in (p, q)]
    cells = route_through_array(cost if within is None else np.where(within, cost, -1), *ends, fully_connected=True)[0]
    narrow = min(cells, key=lambda k: near[k])
    line = LineString([(px[k], py[k]) for k in (cells if len(cells) > 1 else cells * 2)]).simplify(0.03).segmentize(0.8)
    return line, near[narrow] * 2, (px[narrow].round(1), py[narrow].round(1))


lock = open("game/data/.route.lock", "w")  # 구역 둘을 함께 만들 때 길 파일을 서로 덮어쓰지 않게 한다
fcntl.flock(lock, fcntl.LOCK_EX)
routes = json.load(open("game/data/route.json"))
routes["routes"] = [r for r in routes["routes"] if not (re.fullmatch(r"A\d+", r["id"]) and START <= int(r["id"][1:]) < START + 40)]
blocked_lanes = []
for i, (name, lane) in enumerate(lanes.items()):
    line, width, where = track(lane.coords[0], lane.coords[-1], lane)
    print(name, "가장 좁은 곳", round(width, 2), "m", where, "길이", round(line.length, 1))
    if line.length > lane.length * 1.25 + 1:
        blocked_lanes.append(name)
    routes["routes"].append({"id": f"A{i + START:02d}", "kind": "alley", "pts": [[round(x, 3), round(y, 3), round(g1((x, y)), 3)] for x, y in line.coords]})
assert not blocked_lanes, ("골목이 막혀 돌아감", blocked_lanes)
indoors = shapely.contains(region.intersection(outline), shapely.points(px, py))  # 구역 밖이나 성채 밖 빈터로 돌아가지 않게 한다
frame, tight = region.buffer(-0.5, join_style="mitre"), unary_union([p for *_, p in solids]).buffer(0.46)
for r in routes["routes"]:  # 성채 전체를 도는 길이 소품에 걸리면 만든 골목 안에서만 비켜 가게 한다
    if r["kind"] != "alley" or r["id"].startswith("A"):
        continue
    pts, i = r["pts"], 0
    while i < len(pts):
        j = i
        while j < len(pts) and frame.contains(Point(pts[j][:2])):
            j += 1
        if j - i > 1 and LineString([p[:2] for p in pts[i:j]]).intersects(tight):
            new = track(pts[i], pts[j - 1], LineString([p[:2] for p in pts[i:j]]), indoors)[0].coords
            pts[i:j] = [[round(x, 3), round(y, 3), round(g1((x, y)), 3)] for x, y in new]
            j = i + len(new)
        i = max(j, i + 1)
with open("game/data/route.json", "w") as f:
    json.dump(routes, f, ensure_ascii=False)
lock.close()

# 뒤를 완전히 가리는 벽. 문이나 위층 통로가 뚫린 벽은 뺀다.
openings = [LineString([p[:2] for p in r["pts"]]) for r in routes["routes"] if r["kind"] != "alley"]
hides = []
for f in faces:
    wall = LineString([f["a"], f["b"]])
    if f["length"] > 1.5 and not any(o.distance(wall) < 0.3 for o in openings):
        low = min(g1(f["a"]), g1(f["b"])) - 0.2
        hides.append([[round(v, 3) for v in godot(*f[k], z)] for k, z in (("a", low), ("b", low), ("b", f["top"]), ("a", f["top"]))])

vertices = np.array([v for b in buffer for v in b], "<f4")
vertices.tofile(f"game/data/alley{FILE}.bin")
write_floor(FILE, pictures, parts, vertices.reshape(-1, 12))
json.dump({"parts": parts, "props": placed, "wires": wires, "cables": [], "hoses": hoses, "sheets": sheets, "bars": bars, "hides": hides, "lanes": [[[round(x - 90, 2), round(150 - y, 2)] for x, y in v.coords] for v in lanes.values()]}, open(f"game/data/alley{FILE}.json", "w"))
print("벽면", len(faces), "소품", len(placed), "조명", sum(p["prop"].startswith("lamp") for p in placed), "조각", len(parts), "삼각형", sum(len(b) for b in buffer) // 3)
