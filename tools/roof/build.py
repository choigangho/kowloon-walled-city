"""옥상의 판잣집, 빨래, 물탱크, 안테나를 놓고 옥상을 걷는 길을 만든다. tools/interior/build.py 다음에 실행한다.

입력: tools/graybox/work/rooms.json(plan.py가 만든 옥상 모양과 널을 걸친 틈), data/props*.csv,
      data/roof_marks.csv(항공사진에서 읽은 집, 빨래, 풀의 자리), data/roof_grid.csv(4m 칸마다의 어수선함, 풀, 천)
결과: game/data/roof.bin, roof.json, route.json의 H01부터
사진에서 읽은 것을 먼저 놓고(자리 오차 2~4m), 나머지는 그 칸의 어수선한 정도에 맞춰 규칙으로 채운다. x는 동쪽, y는 북쪽(m).
"""
import csv
import functools
import json
import math
import sys

import numpy as np
import shapely
import shapely.ops
from shapely import from_wkt
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import unary_union
from skimage.graph import MCP, route_through_array

from cross import REST, WIDE

sys.path.append("tools/interior")
from catalog import DOORS  # noqa: E402

WINDOWS = ["window_steel", "win_slide", "win_timber", "win_board", "win_plastic", "win_planks", "win_screen", "win_louvre", "win_newspaper", "win_tophung"]  # 판잣집의 창

d = json.load(open("tools/graybox/work/rooms.json"))
SL, SW, LA = d["SL"], d["SW"], d["LA"]
size = {r["이름"]: (float(r["폭_m"]), float(r["깊이_m"])) for name in ("props", "props_indoor", "props_roof") for r in csv.DictReader(open(f"data/{name}.csv", encoding="utf-8-sig"))}
routes = json.load(open("game/data/route.json"))
heads = {r["id"]: r["pts"][-1] for r in routes["routes"] if r["kind"] == "stair"}
rows = lambda name: csv.DictReader(open(f"data/{name}.csv", encoding="utf-8-sig"))
GRID = {(float(r["x"]), float(r["y"])): (float(r["어수선함"]), float(r["풀"]), float(r["천"])) for r in rows("roof_grid")}
TYPICAL = tuple(np.mean(list(GRID.values()), axis=0))  # 사진이 닿지 않는 곳
rng = np.random.default_rng(1989)
looks = np.random.default_rng(1990)  # 판잣집의 문과 창 모양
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


def photo(code):
    """사진에서 읽은 색(#rrggbb)을 빛의 세기에 비례하는 값으로 바꾼다."""
    c = [int(code[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return [round(v ** 2.2, 3) for v in c]


SEEN = [photo(m["색"]) for m in rows("roof_marks") if m["종류"] == "집"]


def hut(f, w, h, z, near, tint=None):
    """판자나 함석으로 지은 옥상 집. 앞(-b 쪽)이 높고 뒤가 낮다. tint는 사진에서 읽은 지붕 색."""
    material = str(rng.choice(["sheet", "wood", "cement"], p=[0.45, 0.15, 0.4]))
    color = HUT[material][int(rng.integers(len(HUT[material])))]
    front, back = z + float(rng.uniform(2.35, 2.6)), z + float(rng.uniform(2.1, 2.3))
    c = [(-w / 2, -h / 2, front), (w / 2, -h / 2, front), (w / 2, h / 2, back), (-w / 2, h / 2, back)]
    for p, q in zip(c, c[1:] + c[:1]):
        n = math.dist(p[:2], q[:2])
        quad(material, [f.at(*p[:2], z), f.at(*q[:2], z), f.at(*q), f.at(*p)], [(0, -z), (n, -z), (n, -q[2]), (0, -p[2])], color)
    over, cover = 0.18, "tin"
    if tint is None and rng.random() < 0.6:  # 사진에서 읽은 지붕 색 가운데 하나
        tint = SEEN[int(rng.integers(len(SEEN)))]
    if tint is None:
        cover, tint = "sheet", HUT["sheet"][int(rng.integers(3))]
    slope = (back - front) / h
    top = [(u, v, front + (v + h / 2) * slope + 0.05) for u, v in ((-w / 2 - over, -h / 2 - over), (w / 2 + over, -h / 2 - over), (w / 2 + over, h / 2 + over), (-w / 2 - over, h / 2 + over))]
    uv = [(p[0], p[1]) for p in top]
    quad(cover, [f.at(*p) for p in top], uv, tint)
    quad("sheet", [f.at(*p[:2], p[2] - 0.03) for p in top[::-1]], uv[::-1], [v * 0.7 for v in tint])
    for p, q in zip(top, top[1:] + top[:1]):
        quad("wood", [f.at(*p[:2], p[2] - 0.05), f.at(*q[:2], q[2] - 0.05), f.at(*q), f.at(*p)], [(0, 0), (1, 0), (1, 0.05), (0, 0.05)], [0.4, 0.36, 0.3])
    for _ in range(int(rng.integers(1, 5) + w * h / 5)):  # 바람에 날리지 않게 눌러 둔 벽돌
        u, v = rng.uniform(-w / 2, w / 2), rng.uniform(-h / 2, h / 2)
        at = front + (v + h / 2) * slope + 0.04
        block("cement", f, u, v, 0.22, 0.11, at, at + 0.09, [0.5, 0.3, 0.24] if rng.random() < 0.5 else [0.55, 0.55, 0.52])
    if near:
        solids.append([rounded(f.x, f.y, z + 1.2), [round(w, 3), 2.4, round(h, 3)], round(math.degrees(f.angle), 2)])
        rng.integers(3)  # 다른 물건의 자리가 바뀌지 않게 난수 차례를 지킨다
        face("home_door_" + DOORS[int(looks.integers(len(DOORS)))], f, float(rng.uniform(-w / 2 + 0.6, w / 2 - 0.6)), -h / 2, z)
        if h > 1.7:
            side = rng.random() < 0.5
            g = Frame(*f.at(0, 0), f.angle + (math.pi / 2 if side else -math.pi / 2))
            face(WINDOWS[int(looks.integers(len(WINDOWS)))], g, 0.0, -w / 2, z + 0.85)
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


def frame(f, w, h, z):
    """지붕 없이 서 있는 녹슨 쇠틀."""
    rust, high = [0.42, 0.17, 0.12], z + 2.3
    across, along = max(2, round(w / 2.2) + 1), max(2, round(h / 2.2) + 1)
    for u in np.linspace(-w / 2, w / 2, across):
        for v in (-h / 2, h / 2):
            block("wood", f, u, v, 0.06, 0.06, z, high, rust)
        block("wood", f, u, 0, 0.05, h, high, high + 0.06, rust)
    for v in np.linspace(-h / 2, h / 2, along):
        block("wood", f, 0, v, w, 0.05, high + 0.06, high + 0.11, rust)


def cell_of(x, y):
    """그 자리의 (어수선함, 풀, 천). 사진이 닿지 않으면 평균."""
    i, j = 2 + 4 * round((x - 2) / 4), 2 + 4 * round((y - 2) / 4)
    return GRID.get((float(i), float(j)), TYPICAL)


def beside(poly, x, y):
    """가장 가까운 난간과 나란한 방향. 폭이 동서에 가깝게 놓인다."""
    p = Point(x, y)
    a, b = min(zip(poly.exterior.coords, poly.exterior.coords[1:]), key=lambda e: LineString(e).distance(p) + (0 if math.dist(*e) > 1.2 else 5))
    angle = math.atan2(b[1] - a[1], b[0] - a[0])
    return angle - math.pi / 2 * round(angle / (math.pi / 2))


MOVES = sorted(((u, v) for u in np.arange(-3, 3.1, 0.5) for v in np.arange(-3, 3.1, 0.5)), key=lambda t: math.hypot(*t))


def fit(f, w, h, free, least=None):
    """그 자리에 놓되, 옥상 안의 빈 곳에 들어갈 때까지 조금 옮기거나 줄인다. (자리, 폭, 깊이) 또는 None.
    least는 줄일 수 있는 가장 짧은 변이고, 없으면 줄이지 않는다."""
    free = free.intersection(Point(f.x, f.y).buffer(3 * 1.5 + math.hypot(w, h) / 2))
    if free.area < (least * least if least else w * h):
        return None
    shapely.prepare(free)
    for scale in (1.0, 0.9, 0.8, 0.7, 0.6, 0.5) if least else (1.0,):
        sizes = [(w * scale, h * scale), (w * scale, h), (w, h * scale)]
        for a, b in sorted({s for s in sizes if min(s) >= (least or 0)}, key=lambda s: -s[0] * s[1]):
            for u, v in MOVES:
                g = Frame(*f.at(u, v), f.angle)
                if free.contains(g.rect(a, b)):
                    return g, a, b
    return None


TANKS = ["tank_steel", "tank_round", "tank_brick", "tank_stand", "tank_drums"]
JUNK = ["roof_junk", "junk_furniture", "junk_bags", "junk_rubble", "rubbish_heap"]
FROM_PHOTO = {"풀": ["roof_weeds", "roof_weeds", "roof_garden"], "화단": ["planter_long"], "장대": ["poles_pile", "poles_laundry"], "잡동사니": JUNK, "물탱크": TANKS}


@functools.cache
def middle(prop):
    """모형 원점에서 가운데까지의 (x, z). 벽 앞에 놓는 소품은 원점이 뒤쪽에 있다."""
    gltf = json.load(open(f"game/props/{prop}.gltf"))
    spans = [gltf["accessors"][p["attributes"]["POSITION"]] for m in gltf["meshes"] for p in m["primitives"]]
    return tuple((min(s["min"][k] for s in spans) + max(s["max"][k] for s in spans)) / 2 for k in (0, 2))


masts = []  # 이미 세운 안테나의 자리와 높이
spread = []  # 난간 안테나의 살과 사다리가 차지한 자리와 옥상 높이. 옆 옥상과도 견준다


def clear(at, z):
    """안테나 살이 서로 얽히지 않을 만큼 떨어졌으면 자리를 적고 참을 돌려준다."""
    if any(math.dist(at, m[:2]) < 1.3 and abs(z - m[2]) < 3 for m in masts):
        return False
    masts.append((*at, z))
    return True


def furnish(poly, z, near, keep, way, homes=(), marks=(), seen=False, rail=None):
    """옥상 한 곳을 채운다. keep은 비워 둘 곳, way는 걷는 길, homes는 먼저 자리를 잡은 집, marks는 사진에서 읽은 나머지 물건, rail은 난간."""
    free = poly.buffer(-0.2).difference(keep.buffer(0.1)).difference(way.buffer(0.38))
    whole = free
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

    def put(prop, f):
        nonlocal free
        w, h = size[prop]
        u, v = middle(prop)
        add(prop, f.at(-u, v), z, math.degrees(f.angle), near)
        free = free.difference(f.rect(w + 0.1, h + 0.1))
        if near and prop in ("antenna", "antenna_cluster", "antenna_mast"):  # 안테나에서 난간으로 내려오는 선
            edge = poly.exterior.interpolate(poly.exterior.project(Point(f.x, f.y)))
            cables.append([rounded(f.x, f.y, z + 2.2), rounded(edge.x, edge.y, z + 1.0), 3, 0.05, 0.25])
        if prop in TANKS:  # 탱크에서 집집으로 내려가는 관
            side = 1 if rng.random() < 0.5 else -1
            for way_out in (side, -side):
                runs = [Frame(*f.at(way_out * (w / 2 + size["pipe_run"][0] * (k + 0.5) + 0.05), 0.2), f.angle) for k in range(int(rng.integers(1, 4)))]
                runs = [g for i, g in enumerate(runs) if all(free.contains(r.rect(*size["pipe_run"])) for r in runs[:i + 1])]
                for g in runs:
                    add("pipe_run", (g.x, g.y), z, math.degrees(g.angle), near)
                    free = free.difference(g.rect(*size["pipe_run"]))
                if runs:
                    break

    for f, w, h, tint in homes:
        high, n = hut(f, w, h, z, near, tint), 1 + int(w * h / 14)
        taken += [(f, high, w, h, (k + 0.5) / n - 0.5) for k in range(n)]
        used += w * h
        free = free.difference(unary_union([f.rect(w + 0.4, h + 0.4), f.rect(w, 0.9, 0, -h / 2 - 0.45)]))
    for m in marks:
        kind, w, h = m["종류"], float(m["폭"]), float(m["깊이"])
        f = Frame(float(m["x"]), float(m["y"]), math.radians(float(m["각도"])) if m["각도"] else beside(poly, float(m["x"]), float(m["y"])))
        if h > w and kind != "빈":  # 긴 쪽을 폭으로
            f, w, h = Frame(f.x, f.y, f.angle + math.pi / 2), h, w
        if kind == "빈":
            free = free.difference(f.rect(w, h))
        elif kind == "뼈대":
            got = fit(f, w, h, free, 1.2)
            if got:
                frame(*got, z)
                free = free.difference(got[0].rect(got[1] + 0.3, got[2] + 0.3))
        else:  # 적힌 넓이를 물건 여러 개로 채운다
            for k in range(max(1, round(w * h / 4.5))):
                prop = str(rng.choice(FROM_PHOTO.get(kind, ["poles_laundry", "laundry"])))
                g = Frame(*(f.at(0, 0) if k == 0 else f.at(rng.uniform(-w / 2, w / 2), rng.uniform(-h / 2, h / 2))), f.angle)
                a, b = (min(w, 4.4), 0.7) if prop == "laundry" else size[prop]
                got = fit(g, max(a, 2.4) if prop == "laundry" else a, b, free)
                if got is None:
                    continue
                if prop == "laundry":
                    laundry(got[0], got[1], z, near)
                    free = free.difference(got[0].rect(got[1] + 0.2, 0.9))
                else:
                    put(prop, got[0])

    share = 0.24 if seen else 0.32  # 집이 차지하는 넓이. 사진에서 가려내지 못한 낡은 지붕이 더 있다
    for _ in range(int(poly.area / 5) + 1):
        if used > poly.area * share:
            break
        w, h = rng.uniform(1.9, 4.2), rng.uniform(1.6, 3.0)
        f = spot(w + 0.3, h + 0.3, 25)
        if f is None or rng.random() > cell_of(f.x, f.y)[0] + 0.15:
            continue
        door = f.rect(w, 0.9, 0, -h / 2 - 0.45)
        high = hut(f, w, h, z, near)
        used += w * h
        free = free.difference(unary_union([f.rect(w + 0.4, h + 0.4), door]))
        if rng.random() < 0.5:
            taken.append((f, high, w, h, 0.0))
    for f, high, w, h, share in taken:  # 지붕 위의 안테나. 긴 쪽을 따라 나눠 세운다
        u, v = rng.uniform(-0.6, 0.6, 2)
        at, yaw = f.at(share * w * 0.9 + u * (0.3 if share else 1), v) if w >= h else f.at(u, share * h * 0.9 + v * (0.3 if share else 1)), rng.uniform(0, 360)
        if clear(at, high):
            add("antenna", at, high + 0.02, yaw, near)

    if rail is not None:  # 난간에 수도관으로 세운 안테나
        for line in getattr(rail, "geoms", [rail]):
            for a, b in zip(line.coords, line.coords[1:]) if line.geom_type == "LineString" else []:
                n, at = math.dist(a, b), rng.uniform(0.7, 4.0)
                while at < n - 0.7:
                    prop = "antenna_blown" if rng.random() < 0.2 or min(at, n - at) < 1.4 and rng.random() < 0.6 else "antenna_parapet"
                    u, v = middle(prop)
                    for t in (at, at + 0.6, at - 0.6):  # 걸리는 것이 있으면 난간을 따라 조금 옮겨 본다
                        if not 0.7 <= t <= n - 0.7:
                            continue
                        f = Frame(a[0] + (b[0] - a[0]) * t / n, a[1] + (b[1] - a[1]) * t / n, math.atan2(b[1] - a[1], b[0] - a[0]))
                        if not poly.contains(Point(f.at(0, 0.3))):  # b 쪽이 옥상 안
                            f = Frame(f.x, f.y, f.angle + math.pi)
                        foot = f.rect(size[prop][0], 0.25, 0, 0.27)
                        arms = f.rect(size[prop][0], size[prop][1], -u, 0.125 + v)  # 위로 벌린 살까지의 자리. 모형의 x는 난간을 따라 거꾸로 간다
                        if free.buffer(0.15).contains(foot) and arms.intersection(whole.difference(free)).area < 0.02 and not any(abs(z - h) < 3.5 and arms.intersects(o) for o, h in spread) and clear(f.at(0, 0.5), z + 1):
                            add(prop, f.at(0, 0.125), z, math.degrees(f.angle) + 180, near)
                            free = free.difference(unary_union([foot, arms]))
                            spread.append((arms, z))
                            break
                    at += rng.uniform(3.0, 11.0)

    wanted = [("laundry", 0.16), ("poles_laundry", 0.15), ("poles_pile", 0.14), ("antenna_cluster", 0.09), ("antenna_mast", 0.06), ("antenna", 0.08), ("roof_garden", 0.07), ("planter_long", 0.03), ("roof_weeds", 0.03), ("roof_seat", 0.02)]
    wanted += [(t, 0.045) for t in TANKS] + [(j, 0.045) for j in JUNK]
    large = len(wanted)
    if near:
        wanted += [("carton_stack", 0.03), ("plant_pot", 0.05), ("water_cans", 0.03), ("tub_blue", 0.03), ("crates_basins", 0.03), ("bicycle", 0.015), ("sack_stack", 0.02)]
    names, weight = [w[0] for w in wanted], np.array([w[1] for w in wanted])
    green = np.array([n in ("roof_weeds", "planter_long", "roof_garden") for n in names])
    hung = np.array([n in ("laundry", "poles_laundry") for n in names])
    left = int(free.area / (2.4 if near else 6)) + 1
    for step in range(left * 40):
        p = Point(rng.uniform(x0, x1), rng.uniform(y0, y1))
        messy, grass, cloth = cell_of(p.x, p.y)
        if not free.contains(p) or rng.random() > 0.1 + messy:
            continue
        local = weight * np.where(green, 0.6 + grass / TYPICAL[1] * 0.4, 1) * np.where(hung, 0.4 + cloth / TYPICAL[2] * 0.6, 1) * (np.arange(len(names)) < (large if step < left * 20 else len(names)))  # 큰 것부터 놓는다
        prop = str(rng.choice(names, p=local / local.sum()))
        length = rng.uniform(2.4, 4.6)
        w, h = (length, 0.7) if prop == "laundry" else size[prop]
        if w * h < 0.8 and free.boundary.distance(p) > 0.55:  # 작은 물건은 난간, 집, 다른 물건 곁에 둔다
            continue
        got = fit(Frame(p.x, p.y, beside(poly, p.x, p.y) + rng.integers(4) * math.pi / 2), w, h, free)
        if got is None or prop.startswith("antenna") and not clear(got[0].at(0, 0), z + 1):
            continue
        if prop == "laundry":
            laundry(got[0], length, z, near)
            free = free.difference(got[0].rect(length + 0.2, 0.9))
        else:
            put(prop, got[0])
        left -= 1
        if left == 0:
            break


def add(prop, at, z, yaw, near):
    if near:
        props.append({"prop": prop, "at": rounded(*at, z), "yaw": round(float(yaw), 1)})
    else:
        many.setdefault(prop, []).append([*rounded(*at, z), round(float(yaw), 1)])


# --- 구역 옥상 -------------------------------------------------------------
CELL = 0.1
LADDER = 2.28  # ladder_wood의 높이
walks = []
shapes = [from_wkt(r["poly"]) for r in d["roofs"]]
tree = shapely.STRtree(shapes)
halls = {k: Frame(*h["at"][1:3], math.radians(h["at"][0])).rect(SL + 1.6, h.get("wide", SW) + 0.6, -0.3, 0) for k, h in d["houses"].items() if "at" in h}
bare = [s.buffer(-0.12).difference(unary_union([halls[k] for k in r["houses"] if k in halls])) for s, r in zip(shapes, d["roofs"])]
read = [[] for _ in shapes]
for m in rows("roof_marks"):
    p = Point(float(m["x"]), float(m["y"]))
    order = sorted((i for i in tree.query(p, predicate="dwithin", distance=4)), key=lambda i: shapes[i].distance(p))
    if m["종류"] == "집":  # 자리 오차가 있으므로 그만한 집이 들어가는 가까운 옥상을 고른다
        w, h = float(m["폭"]), float(m["깊이"])
        kept = {}
        for i in order:
            got = fit(Frame(p.x, p.y, math.radians(float(m["각도"])) if m["각도"] else beside(shapes[i], p.x, p.y)), w, h, bare[i], 1.5)
            kept[i] = round(got[1] * got[2] / (w * h) * 3) if got else -1
        order.sort(key=lambda i: -kept[i])
    read[order[0]].append(m)
covered = shapely.multipoints([Point(p) for p in GRID])
gates = [[] for _ in shapes]
for c in d["crossings"]:  # 틈에 걸친 널
    n = c["gap"]
    a = ((c["to"][0] - c["from"][0]) / n, (c["to"][1] - c["from"][1]) / n)
    f = Frame((c["from"][0] + c["to"][0]) / 2, (c["from"][1] + c["to"][1]) / 2, math.atan2(a[1], a[0]) - math.pi / 2)
    long = n + 2 * REST
    props.append({"prop": "plank_bridge", "at": rounded(f.x, f.y, c["z"]), "yaw": round(math.degrees(f.angle), 2), "long": round(long, 3)})
    solids.append([rounded(f.x, f.y, c["z"] - 0.02), [WIDE, 0.12, round(long, 3)], round(math.degrees(f.angle), 2)])
    for side in (-1, 1):  # 널 옆으로 떨어지지 않게 막는 보이지 않는 벽
        solids.append([rounded(*f.at(side * (WIDE / 2 + 0.05), 0), c["z"] + 0.5), [0.1, 1.0, round(n + 0.2, 3)], round(math.degrees(f.angle), 2)])
    ends = [f.at(0, side * (n / 2 + 0.75)) for side in (-1, 1)]
    gates[c["a"]].append((ends[0], f))
    gates[c["b"]].append((ends[1], f))
    name = lambda i: d["roofs"][i]["houses"][0]
    walks.append({"kind": "roof", "a": name(c["a"]), "b": name(c["b"]), "pts": [[round(x, 3), round(y, 3), c["z"]] for x, y in (ends[0], f.at(0, -n / 2), f.at(0, n / 2), ends[1])]})

climbs = []
for c in d["ladders"]:  # 한 층 높은 옆 옥상으로 오르는 사다리
    (x, y), (u, v) = c["from"], c["to"]
    f = Frame(x, y, math.atan2(v - y, u - x) - math.pi / 2)  # +b가 높은 옥상 안쪽
    spread.append((f.rect(0.7, 0.7), c["z"]))
    props.append({"prop": "ladder_wood", "at": rounded(*f.at(0, -0.02), c["z"]), "yaw": round(math.degrees(f.angle), 2), "tall": round((c["top"] - c["z"] + 0.8) / LADDER, 3)})
    climbs.append([*rounded(x, y, c["z"]), round(c["top"] - c["z"], 3), *[round(t, 4) for t in (-f.b[0], f.b[1])]])
    ends = [f.at(0, -0.75), f.at(0, 0.75)]
    gates[c["a"]].append((ends[0], f))
    gates[c["b"]].append((ends[1], f))
    name = lambda i: d["roofs"][i]["houses"][0]
    walks.append({"kind": "roof", "a": name(c["a"]), "b": f"{name(c['b'])} 사다리", "pts": [[round(t, 3) for t in (*ends[0], c["z"])], [round(t, 3) for t in (*ends[1], c["top"])]]})


def ground(poly, blocked):
    """걸을 수 있는 칸의 값. 벽에서 멀수록 싸고, 못 가는 칸은 -1."""
    x0, y0, x1, y1 = poly.bounds
    gx, gy = np.meshgrid(np.arange(x0, x1, CELL), np.arange(y0, y1, CELL))
    p = shapely.points(gx, gy)
    open_ = poly.difference(blocked)
    shapely.prepare(open_)
    near = shapely.distance(open_.boundary, p) * shapely.contains(open_, p)
    return gx, gy, np.where(near > 0.38, 1 + 0.4 / near.clip(0.3), -1)


dropped = 0
for index, roof in enumerate(d["roofs"]):
    poly, z = shapes[index], roof["z"]
    here = [k for k in roof["houses"] if k in heads]
    boxes, doors, posts = [], [], []
    for k in here:
        a, x, y = d["houses"][k]["at"]
        f, wide = Frame(x, y, math.radians(a)), d["houses"][k].get("wide", SW)
        boxes.append(f.rect(SL - LA + 0.4, wide + 0.4, LA / 2, 0))
        doors.append(f.rect(LA + 1.1, wide, -SL / 2 + (LA - 1.1) / 2, 0))  # 나온 자리
        if rng.random() < 0.7:  # 계단실 지붕 위
            prop = str(rng.choice(["tank_steel", "tank_round", "antenna", "antenna_cluster", "junk_bags"], p=[0.3, 0.2, 0.3, 0.1, 0.1]))
            if not prop.startswith("antenna") or clear(f.at(LA / 2, 0), z + 2.37):
                add(prop, f.at(LA / 2, 0), z + 2.37, a, True)
    doors += [f.rect(1.1, 1.2, 0, (1 if (f.at(0, 1)[0] - f.x) * (e[0] - f.x) + (f.at(0, 1)[1] - f.y) * (e[1] - f.y) > 0 else -1) * (math.dist(e, (f.x, f.y)) - 0.15)) for e, f in gates[index]]
    stairs = unary_union(boxes) if boxes else Polygon()
    keep = unary_union([stairs, *doors])
    ends = [(heads[k][:2], k) for k in here] + [(e, "건널목") for e, _ in gates[index]]
    # 사진에서 읽은 집을 먼저 놓는다. 드나드는 곳 사이의 길을 막는 집은 줄이거나 뺀다
    homes, free = [], poly.buffer(-0.12).difference(keep.buffer(0.1))
    for m in sorted((m for m in read[index] if m["종류"] == "집"), key=lambda m: -float(m["폭"]) * float(m["깊이"])):
        x, y, w, h = (float(m[k]) for k in ("x", "y", "폭", "깊이"))
        got = fit(Frame(x, y, math.radians(float(m["각도"])) if m["각도"] else beside(poly, x, y)), w, h, free, 1.5)
        if got is None:
            dropped += 1
            continue
        homes.append([*got, photo(m["색"])])
        free = free.difference(got[0].rect(got[1] + 0.2, got[2] + 0.2))
    body = lambda: unary_union([stairs, *[f.rect(w, h) for f, w, h, _ in homes]])
    way = Polygon()
    if ends:
        gx, gy, empty = ground(poly, stairs)
        cell = lambda p, cost: tuple(np.unravel_index(np.argmin(np.where(cost > 0, np.hypot(gx - p[0], gy - p[1]), 1e9)), cost.shape))
        order, left, pairs = [ends[0]], ends[1:], []
        while left:
            a, b = min(((a, b) for a in order for b in left), key=lambda t: math.dist(t[0][0], t[1][0]))
            pairs.append((a, b))
            order.append(b)
            left.remove(b)
        cost = ground(poly, body())[2]
        for a, b in pairs:  # 집이 길을 막으면 가장 적게 지나는 길을 찾아 그 길에 걸린 집을 옮긴다
            p, q = cell(a[0], empty), cell(b[0], empty)
            soft = np.where(empty > 0, np.where(cost > 0, cost, 40), -1)
            if p == q or not np.isfinite(MCP(soft, fully_connected=True).find_costs([p])[0][q]):
                continue
            cells = route_through_array(soft, p, q, fully_connected=True)[0]
            if all(cost[c] > 0 for c in cells[4:-4]):
                continue
            lane = LineString([(gx[c], gy[c]) for c in cells]).buffer(0.48)
            for home in [t for t in homes if t[0].rect(t[1], t[2]).intersects(lane)]:
                homes.remove(home)
                room = poly.buffer(-0.12).difference(unary_union([keep.buffer(0.1), lane, *[f.rect(w + 0.2, h + 0.2) for f, w, h, _ in homes]]))
                got = fit(*home[:3], room, 1.5)
                if got:
                    homes.append([*got, home[3]])
                else:
                    dropped += 1
            cost = ground(poly, body())[2]
        first = cell(ends[0][0], cost)
        reach, _ = MCP(cost, fully_connected=True).find_costs([first])
        far = np.unravel_index(np.argmax(np.where(np.isfinite(reach), reach, -1)), cost.shape)
        for p, q, a, b in [(cell(a[0], cost), cell(b[0], cost), a[1], b[1]) for a, b in pairs] + [(first, tuple(int(v) for v in far), ends[0][1], "끝")]:
            if not (np.isfinite(reach[p]) and np.isfinite(reach[q])) or p == q:
                print("옥상 길이 이어지지 않음", a, b, roof["houses"][0])
                continue
            cells = route_through_array(cost, p, q, fully_connected=True)[0]
            if len(cells) < 6:
                continue
            line = LineString([(gx[c], gy[c]) for c in cells]).simplify(0.04).segmentize(0.8)
            walks.append({"kind": "roof", "a": a, "b": b, "pts": [[round(x, 3), round(y, 3), round(z, 3)] for x, y in line.coords]})
            way = way.union(line)
    above = unary_union([s.buffer(0.2) for s, r in zip(shapes, d["roofs"]) if r["z"] > z and s.distance(poly) < 1])
    rail = poly.exterior.difference(above).difference(unary_union([f.rect(1.4, 6) for _, f in gates[index]]))
    furnish(poly, z, True, keep, way, homes, [m for m in read[index] if m["종류"] != "집"], poly.buffer(1).intersects(covered), rail)
print("사진에서 읽은 집 가운데 못 놓은 것", dropped)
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
json.dump({"parts": parts, "props": props, "many": many, "solids": solids, "cables": cables, "ladders": climbs}, open("game/data/roof.json", "w"), separators=(",", ":"))
routes["routes"] = [r for r in routes["routes"] if r["kind"] != "roof"] + [{"id": f"H{i + 1:02d}", **w} for i, w in enumerate(walks)]
json.dump(routes, open("game/data/route.json", "w"), ensure_ascii=False)
print("옥상", len(d["roofs"]), "소품", zone_props, "판잣집", len(solids), "걷는 길", len(walks), "나머지 옥상 소품", {k: len(v) for k, v in many.items()}, "삼각형", len(flat) // 3)
