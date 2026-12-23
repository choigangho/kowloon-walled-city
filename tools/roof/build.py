"""옥상의 판잣집, 빨래, 물탱크, 안테나를 놓고 옥상을 걷는 길을 만든다. tools/interior/build.py 다음에 실행한다.

입력: tools/graybox/work/rooms.json(plan.py가 만든 옥상 모양), data/props.csv, data/props_indoor.csv
결과: game/data/roof.bin, roof.json, route.json의 H01부터
1989년 항공사진(위키미디어 Kowloon_Walled_City_-_1989_Aerial.jpg)에서 옥상마다 작은 집, 널린 빨래, 풀, 잡동사니가 보인다.
종류와 빽빽함만 사진을 따르고 자리와 크기는 지어낸 것이다. x는 동쪽, y는 북쪽(m).
"""
import csv
import json
import math

import numpy as np
import shapely
import shapely.ops
from shapely import from_wkt
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import unary_union
from skimage.graph import MCP, route_through_array

d = json.load(open("tools/graybox/work/rooms.json"))
SL, SW, LA = d["SL"], d["SW"], d["LA"]
size = {r["이름"]: (float(r["폭_m"]), float(r["깊이_m"])) for name in ("props", "props_indoor") for r in csv.DictReader(open(f"data/{name}.csv", encoding="utf-8-sig"))}
routes = json.load(open("game/data/route.json"))
heads = {r["id"]: r["pts"][-1] for r in routes["routes"] if r["kind"] == "stair"}
rng = np.random.default_rng(1989)
CHUNK = 14.0  # 이 크기로 나눠 담아 보이지 않는 곳은 그리지 않는다
HUT = {"sheet": [[0.62, 0.64, 0.62], [0.42, 0.52, 0.50], [0.60, 0.42, 0.30], [0.45, 0.50, 0.58]], "wood": [[0.60, 0.55, 0.48], [0.45, 0.40, 0.35]], "cement": [[0.74, 0.72, 0.64], [0.62, 0.68, 0.64], [0.78, 0.78, 0.74], [0.70, 0.62, 0.52]]}
CLOTH = [[0.80, 0.80, 0.78], [0.80, 0.80, 0.78], [0.75, 0.55, 0.60], [0.60, 0.12, 0.12], [0.20, 0.32, 0.55], [0.55, 0.62, 0.70], [0.72, 0.66, 0.48], [0.15, 0.17, 0.22]]
data, props, many, solids, cables = {}, [], {}, [], []
godot = lambda x, y, z: (x - 90, z, -(y - 150))
rounded = lambda x, y, z: [round(float(v), 3) for v in godot(x, y, z)]


def polys(shape):
    return [g for g in getattr(shape, "geoms", [shape]) if g.geom_type == "Polygon" and g.area > 0.05]


def tri(material, points, uvs, color, normal=None):
    """points는 바깥에서 볼 때 반시계 방향. Godot은 시계 방향이 앞면이라 순서를 바꾼다."""
    p = np.array([godot(*c) for c in points])
    if normal is None:
        normal = np.cross(p[1] - p[0], p[2] - p[0])
        normal = normal / (np.linalg.norm(normal) or 1)
    key = (material, int(p[0][0] // CHUNK), int(p[0][2] // CHUNK))
    data.setdefault(key, []).extend([(*p[i], *normal, *uvs[i], *color) for i in (0, 2, 1)])


def quad(material, corners, uvs, color):
    tri(material, corners[:3], uvs[:3], color)
    tri(material, [corners[0], corners[2], corners[3]], [uvs[0], uvs[2], uvs[3]], color)


class Frame:
    """가운데와 방향이 정해진 네모. a는 폭 방향, b는 깊이 방향이다."""

    def __init__(self, x, y, angle):
        self.x, self.y, self.angle = x, y, angle
        self.a, self.b = (math.cos(angle), math.sin(angle)), (-math.sin(angle), math.cos(angle))

    def at(self, u, v, z=None):
        p = (self.x + self.a[0] * u + self.b[0] * v, self.y + self.a[1] * u + self.b[1] * v)
        return p if z is None else (*p, z)

    def rect(self, w, h, u=0.0, v=0.0):
        return Polygon([self.at(u + i * w / 2, v + j * h / 2) for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))])


def block(material, f, u, v, w, h, z0, z1, color):
    """네모난 덩어리."""
    c = [(u - w / 2, v - h / 2), (u + w / 2, v - h / 2), (u + w / 2, v + h / 2), (u - w / 2, v + h / 2)]
    for p, q in zip(c, c[1:] + c[:1]):
        n = math.dist(p, q)
        quad(material, [f.at(*p, z0), f.at(*q, z0), f.at(*q, z1), f.at(*p, z1)], [(0, -z0), (n, -z0), (n, -z1), (0, -z1)], color)
    quad(material, [f.at(*p, z1) for p in c], c, color)
    quad(material, [f.at(*p, z0) for p in c[::-1]], c[::-1], color)


def hut(f, w, h, z, near):
    """판자나 함석으로 지은 옥상 집. 앞(-b 쪽)이 높고 뒤가 낮다."""
    material = str(rng.choice(["sheet", "wood", "cement"], p=[0.45, 0.15, 0.4]))
    color = HUT[material][int(rng.integers(len(HUT[material])))]
    front, back = z + float(rng.uniform(2.35, 2.6)), z + float(rng.uniform(2.1, 2.3))
    c = [(-w / 2, -h / 2, front), (w / 2, -h / 2, front), (w / 2, h / 2, back), (-w / 2, h / 2, back)]
    for p, q in zip(c, c[1:] + c[:1]):
        n = math.dist(p[:2], q[:2])
        quad(material, [f.at(*p[:2], z), f.at(*q[:2], z), f.at(*q), f.at(*p)], [(0, -z), (n, -z), (n, -q[2]), (0, -p[2])], color)
    over, tint = 0.18, HUT["sheet"][int(rng.integers(3))]
    slope = (back - front) / h
    top = [(u, v, front + (v + h / 2) * slope + 0.05) for u, v in ((-w / 2 - over, -h / 2 - over), (w / 2 + over, -h / 2 - over), (w / 2 + over, h / 2 + over), (-w / 2 - over, h / 2 + over))]
    uv = [(p[0], p[1]) for p in top]
    quad("sheet", [f.at(*p) for p in top], uv, tint)
    quad("sheet", [f.at(*p[:2], p[2] - 0.03) for p in top[::-1]], uv[::-1], [v * 0.7 for v in tint])
    for p, q in zip(top, top[1:] + top[:1]):
        quad("wood", [f.at(*p[:2], p[2] - 0.05), f.at(*q[:2], q[2] - 0.05), f.at(*q), f.at(*p)], [(0, 0), (1, 0), (1, 0.05), (0, 0.05)], [0.4, 0.36, 0.3])
    for _ in range(int(rng.integers(1, 5))):  # 바람에 날리지 않게 눌러 둔 벽돌
        u, v = rng.uniform(-w / 2, w / 2), rng.uniform(-h / 2, h / 2)
        at = front + (v + h / 2) * slope + 0.04
        block("cement", f, u, v, 0.22, 0.11, at, at + 0.09, [0.5, 0.3, 0.24] if rng.random() < 0.5 else [0.55, 0.55, 0.52])
    if near:
        solids.append([rounded(f.x, f.y, z + 1.2), [round(w, 3), 2.4, round(h, 3)], round(math.degrees(f.angle), 2)])
        face(["home_door_wood", "home_door_iron", "home_door_paper"][int(rng.integers(3))], f, float(rng.uniform(-w / 2 + 0.6, w / 2 - 0.6)), -h / 2, z)
        if h > 1.7:
            side = rng.random() < 0.5
            g = Frame(*f.at(0, 0), f.angle + (math.pi / 2 if side else -math.pi / 2))
            face("window_steel", g, 0.0, -w / 2, z + 0.85)
    else:
        u = rng.uniform(-w / 2 + 0.5, w / 2 - 0.5)
        block("wood", f, u, -h / 2, 0.8, 0.06, z, z + 1.95, [0.2, 0.3, 0.27])
    return (front + back) / 2


def face(prop, f, u, v, z):
    """-b 쪽을 바라보는 벽에 거는 소품."""
    n = (-f.b[0], -f.b[1])
    x, y = f.at(u, v)
    props.append({"prop": prop, "at": rounded(x + n[0] * 0.01, y + n[1] * 0.01, z), "yaw": round(math.degrees(math.atan2(n[0], -n[1])), 2)})


def laundry(f, length, z, near):
    """기둥 두 개 사이의 줄에 넌 옷과 이불."""
    top = z + 2.05
    for u in (-length / 2, length / 2):
        block("wood", f, u, 0, 0.05, 0.05, z, top + 0.1, [0.5, 0.42, 0.3])
    rows = [0.0] if rng.random() < 0.5 else [-0.22, 0.22]
    for v in rows:
        sag = lambda u: top - 0.14 * (1 - (2 * u / length) ** 2)
        for a, b in zip(np.linspace(-length / 2, length / 2, 9), np.linspace(-length / 2, length / 2, 9)[1:]):
            quad("cloth", [f.at(a, v, sag(a) - 0.006), f.at(b, v, sag(b) - 0.006), f.at(b, v, sag(b) + 0.006), f.at(a, v, sag(a) + 0.006)], [(0, 0)] * 4, [0.6, 0.6, 0.55])
        u = -length / 2 + 0.15
        while u < length / 2 - 0.4:
            w, h = (rng.uniform(0.9, 1.4), rng.uniform(1.1, 1.5)) if rng.random() < 0.2 else (rng.uniform(0.32, 0.6), rng.uniform(0.45, 0.95))
            if u + w > length / 2 - 0.1:
                break
            color, phase, wind = CLOTH[int(rng.integers(len(CLOTH)))], rng.uniform(0, 6), rng.uniform(-0.1, 0.16)
            m, n = (12, 6) if near else (3, 2)
            fold = lambda i, k: (0.03 * math.sin(i / m * 11 + phase) + wind * k / n) * k / n
            p = lambda i, k: f.at(u + w * i / m, v + fold(i, k), sag(u + w * i / m) - h * k / n)
            for i in range(m):
                for k in range(n):
                    slope = (fold(i + 1, k + 0.5) - fold(i, k + 0.5)) / (w / m)
                    lean = (f.b[0] - f.a[0] * slope, 0.0, -(f.b[1] - f.a[1] * slope))
                    long = math.hypot(lean[0], lean[2])
                    normal = [-t / long for t in lean]
                    c = [p(i, k + 1), p(i + 1, k + 1), p(i + 1, k), p(i, k)]
                    tri("cloth", c[:3], [(0, 0)] * 3, color, normal)
                    tri("cloth", [c[0], c[2], c[3]], [(0, 0)] * 3, color, normal)
            u += w + rng.uniform(0.03, 0.3)


def furnish(poly, z, near, keep, way):
    """옥상 한 곳을 채운다. keep은 비워 둘 곳, way는 걷는 길."""
    free = poly.buffer(-0.2).difference(keep.buffer(0.1)).difference(way.buffer(0.38))
    x0, y0, x1, y1 = poly.bounds
    edges = [(a, b) for a, b in zip(poly.exterior.coords, poly.exterior.coords[1:]) if math.dist(a, b) > 1.2]
    if not edges:
        return
    used, taken = 0.0, []

    def spot(w, h, tries):
        """놓을 자리. 되도록 가장 가까운 가장자리와 나란히 둔다."""
        for _ in range(tries):
            p = Point(rng.uniform(x0, x1), rng.uniform(y0, y1))
            if not free.contains(p):
                continue
            a, b = min(edges, key=lambda e: LineString(e).distance(p))
            f = Frame(p.x, p.y, math.atan2(b[1] - a[1], b[0] - a[0]) + rng.integers(4) * math.pi / 2)
            if free.contains(f.rect(w, h)):
                return f
        return None

    for _ in range(int(poly.area / 5) + 1):  # 판잣집. 사진에서 옥상의 절반 가까이가 지붕이다
        if used > poly.area * 0.36:
            break
        w, h = rng.uniform(1.9, 4.2), rng.uniform(1.6, 3.0)
        f = spot(w + 0.3, h + 0.3, 25)
        if f is None:
            continue
        door = f.rect(w, 0.9, 0, -h / 2 - 0.45)
        high = hut(f, w, h, z, near)
        used += w * h
        free = free.difference(unary_union([f.rect(w + 0.4, h + 0.4), door]))
        if rng.random() < 0.5:
            taken.append((f, high))
    for f, high in taken:  # 지붕 위의 안테나와 물통
        add("antenna", f.at(*rng.uniform(-0.6, 0.6, 2)), high + 0.02, rng.uniform(0, 360), near)
    wanted = [("laundry", 0.30), ("tank_steel", 0.10), ("tank_round", 0.08), ("antenna_cluster", 0.12), ("roof_junk", 0.14), ("roof_garden", 0.12), ("antenna", 0.08), ("roof_seat", 0.02), ("rubbish_heap", 0.03)]
    if near:
        wanted += [("carton_stack", 0.05), ("plant_pot", 0.08), ("water_cans", 0.05), ("tub_blue", 0.05), ("crates_basins", 0.04), ("bicycle", 0.03), ("sack_stack", 0.03)]
    names, weight = [w[0] for w in wanted], np.array([w[1] for w in wanted])
    for i in range(int(poly.area / (2.6 if near else 6)) + 1):
        prop = names[i] if near and i < 5 and poly.area > 60 else str(rng.choice(names, p=weight / weight.sum()))
        if prop == "laundry":
            length = rng.uniform(2.4, 4.6)
            f = spot(length, 0.7, 25)
            if f:
                laundry(f, length, z, near)
                free = free.difference(f.rect(length + 0.2, 0.9))
            continue
        w, h = size[prop]
        f = spot(w, h, 25)
        if f is None:
            continue
        add(prop, (f.x, f.y), z, math.degrees(f.angle), near)
        free = free.difference(f.rect(w + 0.1, h + 0.1))
        if near and prop.startswith("antenna"):  # 안테나에서 난간으로 내려오는 선
            edge = poly.exterior.interpolate(poly.exterior.project(Point(f.x, f.y)))
            cables.append([rounded(f.x, f.y, z + 2.2), rounded(edge.x, edge.y, z + 1.0), 3, 0.05, 0.25])


def add(prop, at, z, yaw, near):
    if near:
        props.append({"prop": prop, "at": rounded(*at, z), "yaw": round(float(yaw), 1)})
    else:
        many.setdefault(prop, []).append([*rounded(*at, z), round(float(yaw), 1)])


# --- 구역 옥상 -------------------------------------------------------------
CELL = 0.1
walks = []
for roof in d["roofs"]:
    poly, z = from_wkt(roof["poly"]), roof["z"]
    here = [k for k in roof["houses"] if k in heads]
    boxes, doors = [], []
    for k in here:
        a, x, y = d["houses"][k]["at"]
        f = Frame(x, y, math.radians(a))
        boxes.append(f.rect(SL - LA + 0.4, d["houses"][k].get("wide", SW) + 0.4, LA / 2, 0))
        doors.append(f.rect(LA + 1.1, d["houses"][k].get("wide", SW), -SL / 2 + (LA - 1.1) / 2, 0))  # 나온 자리
    huts = unary_union(boxes) if boxes else Polygon()
    way = Polygon()
    if here:
        x0, y0, x1, y1 = poly.bounds
        gx, gy = np.meshgrid(np.arange(x0, x1, CELL), np.arange(y0, y1, CELL))
        near = shapely.distance(unary_union([poly.boundary, huts]), shapely.points(gx, gy)) * shapely.contains(poly.difference(huts), shapely.points(gx, gy))
        cost = np.where(near > 0.38, 1 + 0.4 / near.clip(0.3), -1)
        cell = lambda p: tuple(np.unravel_index(np.argmin(np.where(cost > 0, np.hypot(gx - p[0], gy - p[1]), 1e9)), cost.shape))
        order, left = [here[0]], here[1:]
        pairs = []
        while left:
            a, b = min(((a, b) for a in order for b in left), key=lambda t: math.dist(heads[t[0]][:2], heads[t[1]][:2]))
            pairs.append((cell(heads[a]), cell(heads[b]), a, b))
            order.append(b)
            left.remove(b)
        reach, _ = MCP(cost, fully_connected=True).find_costs([cell(heads[here[0]])])
        far = np.unravel_index(np.argmax(np.where(np.isfinite(reach), reach, -1)), cost.shape)
        pairs.append((cell(heads[here[0]]), tuple(int(v) for v in far), here[0], "끝"))
        for p, q, a, b in pairs:
            if not (np.isfinite(reach[p]) and np.isfinite(reach[q])) or p == q:
                print("옥상 길이 이어지지 않음", a, b)
                continue
            cells = route_through_array(cost, p, q, fully_connected=True)[0]
            if len(cells) < 6:
                continue
            line = LineString([(gx[c], gy[c]) for c in cells]).simplify(0.04).segmentize(0.8)
            walks.append({"kind": "roof", "a": a, "b": b, "pts": [[round(x, 3), round(y, 3), round(z, 3)] for x, y in line.coords]})
            way = way.union(line)
    furnish(poly, z, True, unary_union([huts, *doors]), way)
    # 더 높은 옆 건물로 오르는 사다리
    for other in d["roofs"]:
        shared = poly.boundary.intersection(from_wkt(other["poly"]).buffer(0.15)) if other["z"] > z else LineString()
        if shared.length > 1.5:
            pieces = [g for g in getattr(shared, "geoms", [shared]) if g.geom_type == "LineString"]
            p = max(pieces, key=lambda g: g.length).interpolate(0.5, normalized=True)
            q = shapely.ops.nearest_points(poly.buffer(-0.3), p)[0]
            n = np.array([q.x - p.x, q.y - p.y]) / (p.distance(q) or 1)
            if way.is_empty or way.distance(p) > 0.8:
                props.append({"prop": "ladder_wood", "at": rounded(p.x + n[0] * 0.03, p.y + n[1] * 0.03, z), "yaw": round(math.degrees(math.atan2(n[0], -n[1])), 2), "tall": 1.55})
zone_props = len(props)

# --- 성채의 나머지 옥상 ------------------------------------------------------
for b in d["others"]:
    poly = from_wkt(b["poly"])
    for a, c in zip(poly.exterior.coords, poly.exterior.coords[1:]):  # 난간
        n = math.dist(a, c)
        if n > 0.3:
            f = Frame((a[0] + c[0]) / 2, (a[1] + c[1]) / 2, math.atan2(c[1] - a[1], c[0] - a[0]))
            inside = 0.06 if poly.contains(Point(f.at(0, 0.08))) else -0.06
            if b["z"] - b["ground"] > 12:
                block("cement", f, 0, inside, n, 0.12, b["z"], b["z"] + 0.9, [0.62, 0.62, 0.57])
    if b["z"] - b["ground"] > 12 and poly.area > 8:
        furnish(poly, b["z"], False, Polygon(), Polygon())

flat, parts = [], []
for (material, *_), v in sorted(data.items()):
    parts.append({"material": material, "start": len(flat), "count": len(v)})
    flat += v
np.array(flat, "<f4").tofile("game/data/roof.bin")
json.dump({"parts": parts, "props": props, "many": many, "solids": solids, "cables": cables}, open("game/data/roof.json", "w"), separators=(",", ":"))
routes["routes"] = [r for r in routes["routes"] if r["kind"] != "roof"] + [{"id": f"H{i + 1:02d}", **w} for i, w in enumerate(walks)]
json.dump(routes, open("game/data/route.json", "w"), ensure_ascii=False)
print("옥상", len(d["roofs"]), "소품", zone_props, "판잣집", len(solids), "걷는 길", len(walks), "나머지 옥상 소품", {k: len(v) for k, v in many.items()}, "삼각형", len(flat) // 3)
