"""東頭村道 북쪽: 단지 뒷길과 놀이터, 시멘트를 뿌린 절개면, 산과 공동묘지, 培民村, 美寶樓, 큰길과 공사장.

tools/street 다음에 실행한다. 입력: data/around/north.json(옛 측량도와 항공사진에서 읽은 자리), data/street.json(美東樓 윤곽).
결과: game/data/around_north.*, route.json의 N01부터. 좌표는 (x, y, 해발)이다.
"""
import json
import math
import sys

import numpy as np
import shapely
from scipy.interpolate import LinearNDInterpolator, NearestNDInterpolator
from scipy.ndimage import gaussian_filter
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import unary_union
from skimage.measure import find_contours

sys.path[:0] = ["tools/yamen", "tools/around", "tools/street"]
from land import g as shared  # noqa: E402
from parts import CREAM, FIN, KERB, STEEL, STOREY, UP, WASH, slab  # noqa: E402
import shapes  # noqa: E402
from shapes import IRON, WHITE, place, quad, rng, save, setup, solid  # noqa: E402

conf = json.load(open("data/around/north.json"))
street = json.load(open("data/street.json"))
setup({"원점": [0, 0], "동쪽_방향": [1, 0]})
many = {}
GREY = (0.72, 0.70, 0.65)
CLAY = (0.64, 0.375, 0.21)  # 드러난 주황색 흙(fl_96a7a83c). 동쪽 공사 터와 같은 색
lit = lambda c, k=1.4: tuple(min(q * k, 1.7) for q in c)  # 바랜 석회 칠은 무늬 그림보다 밝다(WM017, fl_96a7a83c)
CREAM, FIN = lit(CREAM, 1.3), lit(FIN, 1.3)


def poly(points):
    return Polygon(points).buffer(0)


def side(a, b):
    """a에서 b로 갈 때의 방향과 오른쪽(반시계로 도는 윤곽의 바깥)"""
    a, b = np.array(a, float), np.array(b, float)
    d = (b - a) / np.linalg.norm(b - a)
    return d, np.array([d[1], -d[0]])


def ring(shape):
    q = [p[:2] for p in shapely.geometry.polygon.orient(shape, 1).exterior.coords]
    return [(np.array(a), np.array(b)) for a, b in zip(q, q[1:]) if math.dist(a, b) > 0.02]


# --- 땅의 나눔 -------------------------------------------------------------------
kerb_n = street["북쪽_턱"]
i0 = next(i for i, p in enumerate(kerb_n) if p[0] >= 1)
i1 = next(i for i, p in enumerate(kerb_n) if p[1] >= 279)
kerb = [kerb_n[i] for i in range(i0, i1)] + conf["북쪽_큰길"]["서쪽_턱"]  # 東頭村道 북쪽 턱에서 북쪽 큰길 서쪽 턱까지
west_n, west_s, west_w = conf["북쪽_턱_서쪽"], conf["남쪽_턱_서쪽"], conf["서쪽_큰길_서쪽_턱"]
east_kerb = conf["북쪽_큰길"]["동쪽_턱"]
SEAM = 300.0  # 이 위의 북쪽 큰길은 이 스크립트가 만든다
NORTH = 460.0
block = poly(west_n[::-1] + kerb[1:] + [(kerb[-1][0], NORTH), (-137.5, NORTH)]).intersection(box(-200, 0, 400, NORTH))
road_w = poly(west_n + [(-153, NORTH)] + west_w[::-1] + west_s)
road_n = poly([*conf["북쪽_큰길"]["서쪽_턱"], *east_kerb[::-1]]).intersection(box(100, SEAM, 400, NORTH))
south = unary_union([poly(q) for q in json.load(open("data/around/south.json"))["땅"]])  # 남쪽 턱과 교차로 남쪽은 남쪽 동네가 만든다
road_w = unary_union([road_w.intersection(box(-400, 165, 2, NORTH)), box(-186, 175, -160, 200.5)]).difference(unary_union([south, block]))
far_w = poly([(-215, 200), (-180, 200), *[p for p in west_w if p[1] > 201], (-153, NORTH), (-215, NORTH)]).difference(south)
site = poly(conf["공사장"])
yard = poly([*[p for p in east_kerb if p[1] >= SEAM], (430, NORTH), (430, SEAM), (207.9, SEAM)])
estate_road = poly(conf["단지_길"]["남"] + conf["단지_길"]["북"][::-1])
play = poly(conf["평지"]["놀이터"])
land = unary_union([block, road_w, road_n, far_w, yard]).buffer(0.02).simplify(0.01)  # 바깥 거리가 비울 자리. north.json의 "땅"과 같아야 한다
if "--땅" in sys.argv:
    conf["땅"] = [[[round(x, 2), round(y, 2)] for x, y in q.exterior.coords[:-1]] for q in getattr(land, "geoms", [land])]
    rows = ",\n".join(f" {json.dumps(k, ensure_ascii=False)}: {json.dumps(v, ensure_ascii=False)}" for k, v in conf.items())
    open("data/around/north.json", "w").write("{\n" + rows + "\n}\n")
    sys.exit()
if unary_union([poly(q) for q in conf["땅"]]).symmetric_difference(land).area > 3:
    sys.exit("길이나 턱을 고쳤으면 먼저 python3 tools/around/north.py --땅 으로 비울 자리를 다시 적는다")
lower, upper = LineString(conf["절개면"]["아래"]), LineString(conf["절개면"]["위"])
slope = poly(conf["절개면"]["아래"] + conf["절개면"]["위"][::-1])
yard_new, dig = poly(conf["새_길"]["길"]), poly(conf["새_길"]["흙"])
grave_land = poly(conf["묘지"])
lane = LineString([p[:2] for p in conf["培民街"]])
lane_area = lane.buffer(conf["培民街_폭"] / 2, cap_style="flat")
stairs = [LineString([p[:2] for p in q]) for q in conf["골목"]]

# --- 높이 -------------------------------------------------------------------------
pts = [tuple(p) for p in conf["표고점"] + conf["높이_더함"] if not (slope.contains(Point(p[:2])))]
pts = [p for p in pts if land.exterior.distance(Point(p[:2])) > 5]
pts += [(x, y, shared(x, y)) for x, y in land.exterior.segmentize(3).coords]  # 이웃과 맞닿는 선은 함께 쓰는 높이
for part in street["아파트"]["美東樓"]["동"]:
    for a, b in ring(Polygon(part)):
        n = max(1, int(np.linalg.norm(b - a) / 5))
        for t in np.linspace(0, 1, n, endpoint=False):
            p = a + (b - a) * t
            if p[0] > 1 and Polygon(part).exterior.distance(Point(p)) < 0.1 and side(a, b)[1][1] < 0:
                pts.append((*p, shared(*p)))
for line, high in ((lower, conf["절개면"]["아래_높이"]), (upper, conf["절개면"]["위_높이"])):
    s = [line.project(Point(p)) for p in line.coords]
    for t in np.arange(0, line.length + 0.1, 1.5):
        q = line.interpolate(t)
        flat = line is lower and play.distance(q) < 2.5  # 놀이터에 닿는 아래 선은 놀이터와 같은 높이
        pts.append((q.x, q.y, float(np.interp(q.x, *zip(*conf["평지"]["높이"])) if flat else np.interp(t, s, high))))
e = LineString([p[:2] for p in conf["단지_길_높이"]])  # 단지 뒷길은 가로로 평평하고, 놀이터 쪽만 짧은 비탈이다
eh = ([e.project(Point(p[:2])) for p in conf["단지_길_높이"]], [p[2] for p in conf["단지_길_높이"]])
pts = [p for p in pts if estate_road.distance(Point(p[:2])) > 0.6 or land.exterior.distance(Point(p[:2])) < 0.1]
pts += [(x, y, float(np.interp(e.project(Point(x, y)), *eh))) for x, y in estate_road.segmentize(3).exterior.coords]
lx, lh = zip(*conf["평지"]["높이"])
for p in play.buffer(-0.6).segmentize(3).exterior.coords:
    pts.append((*p, float(np.interp(p[0], lx, lh))))
for x in range(-10, 116, 6):
    for y in range(236, 300, 6):
        if play.buffer(-1).contains(Point(x, y)):
            pts.append((x, y, float(np.interp(x, lx, lh))))
s = [lane.project(Point(p[:2])) for p in conf["培民街"]]
lane_z = lambda t: float(np.interp(t, s, [p[2] for p in conf["培民街"]]))
pts = [p for p in pts if lane.distance(Point(p[:2])) > 3.2]
for o in (-2.1, 0, 2.1):
    e = lane.offset_curve(o) if o else lane
    pts += [(*e.interpolate(t).coords[0], lane_z(lane.project(e.interpolate(t)))) for t in np.arange(0, e.length, 2.0)]
pts = np.array(pts)
X, Y = np.arange(-216, 432.0), np.arange(150, 462.0)
grid = np.stack(np.meshgrid(X, Y, indexing="ij"), -1)
Z = LinearNDInterpolator(pts[:, :2], pts[:, 2])(grid)
Z = np.where(np.isnan(Z), NearestNDInterpolator(pts[:, :2], pts[:, 2])(grid), Z)
soft = gaussian_filter(Z, 1.2)
keep_sharp = shapely.contains_xy(unary_union([slope.buffer(2), play.buffer(1), estate_road.buffer(1), lane_area.buffer(1)]), grid[..., 0], grid[..., 1])
near_edge = shapely.distance(shapely.points(grid), land.exterior) < 2.5
Z = np.where(keep_sharp | near_edge, Z, soft)
bump = gaussian_filter(rng.normal(size=Z.shape), 2.2) * 6 + gaussian_filter(rng.normal(size=Z.shape), 5) * 11  # 바위가 비치는 울퉁불퉁한 면(WM017)
deep_in = np.where(shapely.contains_xy(slope, grid[..., 0], grid[..., 1]), np.minimum(1, shapely.distance(shapely.points(grid), slope.exterior) / 6), 0)
Z = Z + bump * deep_in * np.where(grid[..., 0] < 45, 1.0, 0.35)


def hz(x, y):
    """배열로도 부를 수 있는 땅 높이"""
    u, v = np.clip(np.asarray(x, float) - X[0], 0, len(X) - 1.001), np.clip(np.asarray(y, float) - Y[0], 0, len(Y) - 1.001)
    i, j = u.astype(int), v.astype(int)
    u, v = u - i, v - j
    return Z[i, j] * (1 - u) * (1 - v) + Z[i + 1, j] * u * (1 - v) + Z[i, j + 1] * (1 - u) * v + Z[i + 1, j + 1] * u * v


g = lambda x, y: float(hz(x, y))


def cover(shape, kind, color=WHITE, step=2.0, lift=0.0, hard=True, tilt=False):
    """땅을 덮는다. 칸 안쪽은 한꺼번에, 가장자리만 잘라 만든다. tilt면 무늬를 비탈 길이에 맞춘다."""
    if shape.is_empty:
        return
    shapely.prepare(shape)
    x0, y0, x1, y1 = shape.bounds
    xs, ys = np.arange(math.floor(x0 / step) * step, x1, step), np.arange(math.floor(y0 / step) * step, y1, step)
    cx, cy = (q.ravel() for q in np.meshgrid(xs, ys, indexing="ij"))
    cells = shapely.box(cx, cy, cx + step, cy + step)
    whole = shapely.contains_properly(shape, cells)
    c = np.stack([cx[whole], cy[whole]], -1)
    k = np.array([[0, 0], [1, 0], [1, 1], [0, 0], [1, 1], [0, 1]]) * step
    flat = [(c[:, None] + k).reshape(-1, 2)]
    for cell in shapely.intersection(shape, cells[~whole & shapely.intersects(shape, cells)]):
        for part in getattr(cell, "geoms", [cell]):
            if part.geom_type == "Polygon" and part.area > 1e-3:
                for t in shapely.constrained_delaunay_triangles(part).geoms:
                    q = np.array(t.exterior.coords)[:3, :2]
                    flat.append(q if np.linalg.det([q[1] - q[0], q[2] - q[0]]) > 0 else q[::-1])
    p = np.concatenate(flat)
    z = hz(*p.T) + lift
    e = 0.6
    n = np.stack([hz(p[:, 0] - e, p[:, 1]) - hz(p[:, 0] + e, p[:, 1]), hz(p[:, 0], p[:, 1] - e) - hz(p[:, 0], p[:, 1] + e), np.full(len(p), 2 * e)], -1)
    n /= np.linalg.norm(n, axis=1, keepdims=True)
    row = np.concatenate([np.stack([p[:, 0] - 90, z, 150 - p[:, 1], n[:, 0], n[:, 2], -n[:, 1], p[:, 0], p[:, 1] + (z if tilt else 0)], -1), np.tile(color, (len(p), 1))], 1)
    order = (np.arange(len(p)).reshape(-1, 3)[:, [0, 2, 1]]).ravel()
    shapes.parts.setdefault(kind, []).extend(map(tuple, row[order].tolist()))
    if hard:
        solid.extend(row[:, :3].ravel().tolist())


def wall(kind, a, b, z0, z1, color=WHITE, hard=True, normal=None):
    """a에서 b까지 선 벽. z0, z1은 값이나 (a쪽, b쪽)"""
    z0, z1 = (q if isinstance(q, tuple) else (q, q) for q in (z0, z1))
    w = math.dist(a, b)
    n = side(a, b)[1] if normal is None else normal
    quad(kind, [(*a, z0[0]), (*b, z0[1]), (*b, z1[1]), (*a, z1[0])], [(0, z0[0]), (w, z0[1]), (w, z1[1]), (0, z1[0])], color, hard, (*n, 0))


def pole(a, b, w=0.05, color=IRON, kind="iron", hard=False):
    a, b = np.array(a, float), np.array(b, float)
    d = b - a
    x = np.cross(d, UP if abs(d[2]) < 0.9 * np.linalg.norm(d) else (1, 0, 0))
    x = x / np.linalg.norm(x) * w
    y = np.cross(d, x)
    y = y / np.linalg.norm(y) * w
    slab(kind, a - x / 2 - y / 2, d, x, y, color, hard)


def lid(shape, z, kind="footway", color=WHITE, hard=True):
    for part in getattr(shape, "geoms", [shape]):
        for t in shapely.constrained_delaunay_triangles(part).geoms:
            c = [v[:2] for v in t.exterior.coords[:3]]
            shapes.tri(kind, [(*v, z) for v in c], c, color, hard, (0, 0, 1))


def put(prop, x, y, z, face):
    """여러 번 되풀이하는 물건. face는 앞이 보는 쪽(x, y)"""
    many.setdefault(prop, []).append([round(x - 90, 3), round(z, 3), round(150 - y, 3), round(math.degrees(math.atan2(face[0], -face[1])), 1)])


def ribbon(line, a, b, lift, kind, color, dash=None, step=1.5):
    """길을 따라 바닥에 붙는 띠. a, b는 선에서 왼쪽으로 잰 거리"""
    t = 0.0
    while t < line.length - 0.05:
        e = min(t + (dash[0] if dash else step), line.length)
        q = np.linspace(t, e, max(2, int((e - t) / step) + 1))
        for u, v in zip(q, q[1:]):
            c = []
            for w, o in ((u, a), (v, a), (v, b), (u, b)):
                p, m, n = (np.array(line.interpolate(min(max(k, 0), line.length)).coords[0]) for k in (w, w - 0.3, w + 0.3))
                d = (n - m) / np.linalg.norm(n - m)
                x, y = p + np.array([-d[1], d[0]]) * o
                c.append((x, y, g(x, y) + lift))
            quad(kind, c, [(u, a), (v, a), (v, b), (u, b)], color, normal=(0, 0, 1))
        t = e + (dash[1] if dash else 0)


def curb(line, road_side):
    """화강석 턱. road_side는 길이 왼쪽이면 1, 오른쪽이면 -1"""
    n = max(2, int(line.length / 1.2))
    p = [np.array(line.interpolate(i / n, normalized=True).coords[0]) for i in range(n + 1)]
    for a, b in zip(p, p[1:]):
        d, right = side(a, b)
        o = -right * road_side
        za, zb = g(*a), g(*b)
        quad("granite", [(*a, za - KERB - 0.05), (*b, zb - KERB - 0.05), (*b, zb + 0.012), (*a, za + 0.012)], [(0, 0), (1, 0), (1, 0.19), (0, 0.19)], (0.7, 0.7, 0.66), normal=(*o, 0))
        quad("granite", [(*a, za + 0.012), (*b, zb + 0.012), (*(b - o * 0.16), zb + 0.012), (*(a - o * 0.16), za + 0.012)], [(0, 0), (1, 0), (1, 0.16), (0, 0.16)], (0.85, 0.85, 0.82), normal=(0, 0, 1))
        c, e = a + o * 0.4, b + o * 0.4
        for t in ([(*a, za), (*b, zb), (*e, zb - KERB)], [(*a, za), (*e, zb - KERB), (*c, za - KERB)]):
            for q in t:
                solid.extend(shapes.world(q))


# --- 큰길 ------------------------------------------------------------------------
WORN, YELLOW = (0.50, 0.50, 0.47), (0.48, 0.33, 0.05)
for r in (road_w, road_n):
    cover(r, "asphalt", lift=-KERB, step=3.0)
curb(LineString(west_n), 1)
curb(LineString([p for p in kerb if p[1] < SEAM] + [(187.2, SEAM)]), 1)
curb(LineString([p for p in west_w if p[1] >= 212]), -1)
n_west, n_east = (LineString(conf["북쪽_큰길"][k]).intersection(box(100, SEAM, 400, NORTH)) for k in ("서쪽_턱", "동쪽_턱"))
curb(n_west, -1)
curb(n_east, 1)
across = lambda a, b, u, n: LineString([(np.array(a.interpolate(t, normalized=True).coords[0]) * (1 - u) + np.array(b.interpolate(b.project(a.interpolate(t, normalized=True))).coords[0]) * u) for t in np.linspace(0, 1, n)])
ribbon(across(n_west, n_east, 0.5, 30), -0.06, 0.06, 0.014 - KERB, "paint", WORN, (3.0, 4.5))
tung = LineString([p for p in west_n if p[1] < 201][::-1])
tung_s = LineString([p for p in west_s if p[0] > -153])
ribbon(across(tung, tung_s, 0.5, 40), -0.06, 0.06, 0.014 - KERB, "paint", WORN, (3.0, 4.5))
junc_e = LineString([p for p in west_n if p[1] > 212])
junc_w = LineString([p for p in west_w if p[1] > 217])
for u, dash in ((0.27, (3.0, 4.5)), (0.5, None), (0.73, (3.0, 4.5))):
    ribbon(across(junc_e, junc_w, u, 40), -0.06, 0.06, 0.014 - KERB, "paint", WORN, dash)
ribbon(tung.offset_curve(-0.35), 0, 0.09, 0.014 - KERB, "paint", YELLOW)

# --- 단지 뒤 -----------------------------------------------------------------------
mei = street["아파트"]["美東樓"]
mei_shape = unary_union([Polygon(q) for q in mei["동"] + mei["계단탑"]] + [Polygon(mei["낮은_단"])])
podium_w = poly(conf["낮은_단_서쪽"])
po = {k: poly(v) for k, v in conf["美寶樓"].items() if isinstance(v, list)}
rows = []  # 집 한 줄: 네 모서리
for r in conf["培民村"]:
    (a, b), c = (np.array(q, float) for q in r["앞"]), np.array(r["뒤"], float)
    rows.append({**r, "a": a, "b": b, "c": c, "d": a + c - b, "땅": "培民村"})
for r in conf["서쪽_집"]:
    (a, b), c = (np.array(q, float) for q in r["앞"]), np.array(r["뒤"], float)
    rows.append({**r, "a": a, "b": b, "c": c, "d": a + c - b, "땅": "서쪽", "종류": "집"})
new_lane = yard_new.buffer(0.8)
rows = [r for r in rows if not Polygon([r["a"], r["b"], r["c"], r["d"]]).intersection(new_lane).area > 3]
homes = unary_union([Polygon([r["a"], r["b"], r["c"], r["d"]]).buffer(0) for r in rows])
built = unary_union([mei_shape, podium_w, *po.values()])

village = unary_union([homes.buffer(3.2), lane_area.buffer(1.5)]).buffer(2).buffer(-2)
village = village.intersection(block).difference(unary_union([slope, play, estate_road, yard_new, grave_land, lane_area]))
pave_estate = unary_union([poly([*kerb[:14], (173, 279), (182, 306), (150, 312), (120, 286), (70, 246), (35, 240), (0, 236), (-14, 240), (-50, 246), (-86, 246), (-86, 190)]), LineString(kerb).buffer(4.0), LineString(west_n).buffer(3.0)])
pave_estate = pave_estate.intersection(block).difference(unary_union([estate_road, play, slope, yard_new, dig, village, lane_area, grave_land]))
used = unary_union([slope, play, estate_road, yard_new, dig, village, pave_estate, lane_area, grave_land])
wild = block.difference(used)
bank = [q for q in getattr(pave_estate.intersection(play.buffer(17)), "geoms", [pave_estate]) if q.distance(play) < 0.1]
bank = unary_union([q for q in bank if q.area > 4]).intersection(box(-30, 200, 125, 300))  # 측량도의 짧은 빗금과 나무
cover(estate_road, "asphalt", (0.62, 0.62, 0.62))
cover(pave_estate.difference(bank), "footway")
cover(bank, "grass", (0.75, 0.75, 0.7), tilt=True)
cover(play, "footway", (1.05, 1.0, 0.92))
cover(village, "soil", (1.7, 1.75, 1.8))
cover(lane_area, "paving", step=2.0)
cover(yard_new, "asphalt", (0.62, 0.62, 0.64))
cover(dig.difference(unary_union([slope, yard_new, play])), "clay", CLAY)
cover(wild, "grass", (0.62, 0.66, 0.55), step=3.0, tilt=True)
cover(slope.difference(yard_new), "render", (1.0, 1.0, 1.0), step=1.0, tilt=True)

# 절개면의 물길, 가로 단, 위 가장자리 배수로
DARK = (0.10, 0.10, 0.09)
for q in conf["절개면"]["물길"]:
    line = LineString(q)
    ribbon(line, -0.55, 0.55, 0.06, "render", DARK, step=1.0)
    for e in (-0.7, 0.55):
        ribbon(line, e, e + 0.15, 0.22, "render", GREY, step=1.0)
for f in (0.34, 0.67):
    berm = LineString([np.array(lower.interpolate(t, normalized=True).coords[0]) * (1 - f) + np.array(upper.interpolate(t, normalized=True).coords[0]) * f for t in np.linspace(0.02, 0.98, 80)])
    ribbon(berm, -0.22, 0.22, 0.10, "render", (0.52, 0.51, 0.47))
ribbon(upper, -0.3, 0.3, 0.12, "render", (0.62, 0.61, 0.57))
ribbon(lower, -0.35, 0.35, 0.05, "render", (0.45, 0.44, 0.41))
for _ in range(420):  # 물이 빠지는 짧은 관
    t, f = rng.uniform(0.03, 0.97), rng.uniform(0.06, 0.92)
    x, y = np.array(lower.interpolate(t, normalized=True).coords[0]) * (1 - f) + np.array(upper.interpolate(t, normalized=True).coords[0]) * f
    pole((x, y, g(x, y) - 0.05), (x + 0.06, y - 0.28, g(x, y) + 0.05), 0.08, (0.12, 0.12, 0.12))

# 놀이터: 아래 길과의 비탈은 측량도에 짧은 빗금으로 있다. 담과 난간을 두른다
edge = LineString([p for p in conf["평지"]["놀이터"][12:]])


def railing(line, gaps=(), high=1.05, color=(0.10, 0.22, 0.16), base=0.25):
    n = max(1, round(line.length / 2.0))
    p = [np.array(line.interpolate(i / n, normalized=True).coords[0]) for i in range(n + 1)]
    for a, b in zip(p, p[1:]):
        if any(math.dist((a + b) / 2, q) < 2.0 for q in gaps):
            continue
        za, zb = g(*a), g(*b)
        d, o = side(a, b)
        slab("render", (*(a - o * 0.08), min(za, zb) - 0.4), (*(b - a), 0), (*(o * 0.16), 0), UP * (0.4 + base + abs(za - zb)), (0.75, 0.73, 0.68), True)
        for h in (0.55, high):
            pole((*a, za + h), (*b, zb + h), 0.04, color)
        pole((*a, za + 0.1), (*a, za + high), 0.05, color)
        solid.extend(q for v in ((*a, za), (*b, zb), (*b, zb + high), (*a, za), (*b, zb + high), (*a, za + high)) for q in shapes.world(v))


bridge_tops = [q[1] for q in conf["육교"]]
stair_foot, stair_head = (45.5, 249.2), (45.5, 254.2)  # 측량도의 계단 표시
railing(edge, [*bridge_tops, stair_head, (115, 290), (111, 290)])


def steps(a, b, width, za, zb, rise=0.16):
    """a(위)에서 b(아래)로 내려가는 돌계단. 걷는 면은 비탈"""
    a, b = np.array(a, float), np.array(b, float)
    d, o = side(a, b)
    n = max(2, round((za - zb) / rise))
    long = np.linalg.norm(b - a)
    for i in range(n):
        p = a + d * long * i / n
        z = za - (za - zb) * i / n
        slab("render", (*(p - o * width / 2), zb - 0.6 if z - zb < 2 else z - 1.6), (*(d * long / n), 0), (*(o * width), 0), UP * (z - (zb - 0.6 if z - zb < 2 else z - 1.6)), (0.66, 0.65, 0.6) if i % 2 else (0.6, 0.59, 0.55))
    c = [(*(a - o * width / 2), za), (*(a + o * width / 2), za), (*(b + o * width / 2), zb), (*(b - o * width / 2), zb)]
    for i in (0, 1, 2, 0, 2, 3):
        solid.extend(shapes.world(c[i]))
    for e in (-1, 1):
        for h in (0.5, 0.95):
            pole((*(a + o * e * width / 2), za + h), (*(b + o * e * width / 2), zb + h), 0.045, (0.10, 0.22, 0.16))
        for t in (0, 0.5, 1):
            q = a + d * long * t + o * e * width / 2
            pole((*q, za + (zb - za) * t - 0.1), (*q, za + (zb - za) * t + 0.95), 0.05, (0.10, 0.22, 0.16))


steps(stair_head, stair_foot, 3.0, g(*stair_head), g(*stair_foot))

for (a, b) in conf["육교"]:  # 단지와 놀이터를 잇는 육교
    a, b = np.array(a, float), np.array(b, float)
    d, o = side(a, b)
    z, w = g(*(b + d * 1.0)), conf["육교_폭"]
    a, b = a - d * 0.5, b + d * 0.8
    slab("render", (*(a - o * w / 2), z - 0.55), (*(b - a), 0), (*(o * w), 0), UP * 0.55, FIN, True)
    for e in (-1, 1):
        slab("render", (*(a + o * (e * (w / 2 - 0.06) - 0.06)), z), (*(b - a - d * 0.8), 0), (*(o * 0.12), 0), UP * 1.05, FIN, True)
        pole((*(a + o * e * (w / 2 - 0.06)), z + 1.18), (*(b - d * 0.8 + o * e * (w / 2 - 0.06)), z + 1.18), 0.05, STEEL)
    m = (a + b) / 2
    base = g(*m)
    slab("render", (*(m - d * 0.25 - o * 0.9), base - 0.3), (*(d * 0.5), 0), (*(o * 1.8), 0), UP * (z - 0.55 - base + 0.3), GREY, True)

# 놀이터 물건(놀이 기구의 모양과 자리는 추정)
BLUE, REDP, YEL = (0.06, 0.14, 0.30), (0.42, 0.05, 0.03), (0.55, 0.36, 0.04)
x, y = 14, 243
z = g(x, y)
for e in (-1.6, 1.6):  # 그네
    for s in (-0.9, 0.9):
        pole((x + e, y + s, z), (x + e, y, z + 2.3), 0.07, BLUE, hard=True)
pole((x - 1.6, y, z + 2.3), (x + 1.6, y, z + 2.3), 0.07, BLUE)
for e in (-0.75, 0.75):
    for s in (-0.2, 0.2):
        pole((x + e + s, y, z + 2.3), (x + e + s, y, z + 0.5), 0.015, STEEL)
    slab("boards", (x + e - 0.24, y - 0.09, z + 0.46), (0.48, 0, 0), (0, 0.18, 0), UP * 0.04, (0.6, 0.4, 0.3))
x, y = 24, 246  # 미끄럼틀
z = g(x, y)
for s in (-0.35, 0.35):
    pole((x + 0.9, y + s, z), (x, y + s, z + 1.7), 0.06, REDP)
    pole((x, y + s, z), (x, y + s, z + 2.5), 0.06, REDP)
for k in range(6):
    pole((x + 0.9 - 0.15 * k, y - 0.35, z + 0.28 * k + 0.2), (x + 0.9 - 0.15 * k, y + 0.35, z + 0.28 * k + 0.2), 0.04, REDP)
quad("iron", [(x, y - 0.3, z + 1.7), (x, y + 0.3, z + 1.7), (x - 2.8, y + 0.3, z + 0.3), (x - 2.8, y - 0.3, z + 0.3)], [(0, 0), (0, 0.6), (3, 0.6), (3, 0)], (0.45, 0.46, 0.46), True, (-0.4, 0, 1))
for x, y in ((8, 240), (31, 251), (60, 253.5), (84, 268), (96, 283), (106, 294)):  # 콘크리트 의자
    z = g(x, y)
    for e in (-0.6, 0.6):
        slab("render", (x + e - 0.08, y - 0.18, z - 0.1), (0.16, 0, 0), (0, 0.36, 0), UP * 0.48, GREY, True)
    slab("render", (x - 0.85, y - 0.21, z + 0.38), (1.7, 0, 0), (0, 0.42, 0), UP * 0.08, GREY, True)
for x, y in ((37, 241.2), (41, 243), (46, 244), (50.5, 245), (55, 246), (62.5, 244.5), (32, 235.5), (5, 246), (18, 249), (88, 276), (76, 262), (100, 291)):  # 측량도의 나무 표시와 정사영상
    put(["tree_hill_b", "tree_hill_a"][int(rng.integers(2))], x, y, g(x, y), (math.cos(x), math.sin(x)))


# --- 아파트 -----------------------------------------------------------------------
def parapet(shape, z, high=0.9, color=FIN, kind="painted"):
    for a, b in ring(shape):
        d, o = side(a, b)
        slab(kind, (*(a - o * 0.15), z), (*(b - a), 0), (*(o * 0.15), 0), UP * high, color)


def plain_block(shape, base, top, color, kind="painted", roof=("footway", (0.8, 0.78, 0.72))):
    for a, b in ring(shape):
        wall(kind, a, b, base, top, color)
    lid(shape, top, *roof)
    parapet(shape, top, 0.8, color, kind)


def grid_front(a, b, base, top, floors, bay, deep, sill, frame, panel, wash=0.0):
    """층마다 깊게 파인 발코니와 난간벽, 칸 사이 세로 벽"""
    d, o = side(a, b)
    long = np.linalg.norm(b - a)
    n = max(1, round(long / bay))
    w = long / n
    quad("estate", [(*(a - o * deep), base), (*(b - o * deep), base), (*(b - o * deep), top), (*(a - o * deep), top)], [(0, base - top), (n * 3.2, base - top), (n * 3.2, 0), (0, 0)], CREAM, normal=(*o, 0))
    for i in range(floors + 1):
        z = top - i * STOREY
        slab("painted", (*(a - o * deep), z - 0.18), (*(d * long), 0), (*(o * deep), 0), UP * 0.18, frame)
        if i:
            slab("painted", (*(a - o * 0.09), z), (*(d * long), 0), (*(o * 0.09), 0), UP * sill, panel)
    for k in range(n + 1):
        p = a + d * min(max(w * k - 0.11, 0), long - 0.22)
        slab("painted", (*(p - o * deep), base), (*(d * 0.22), 0), (*(o * (deep + 0.05)), 0), UP * (top - base), frame)
    for i in range(1, floors + 1):
        for k in range(n):
            if rng.random() < wash:
                p, c = a + d * (w * k + rng.uniform(0.3, w - 1.2)) + o * 0.05, rng.uniform(0.45, 0.8)
                h, z = rng.uniform(0.5, 0.9), top - i * STOREY + sill + 0.05
                quad("canvas", [(*p, z - h), (*(p + d * c), z - h), (*(p + d * c), z), (*p, z)], [(0, 0), (c, 0), (c, h), (0, h)], WASH[int(rng.integers(6))], normal=(*o, 0))
    solid.extend(v for p in ((*a, base), (*b, base), (*b, top), (*a, base), (*b, top), (*a, top)) for v in shapes.world(p))
    wall("painted", a, b, base, top - floors * STOREY + 0.05, frame)  # 1층 바닥 아래의 축대


# 美東樓 뒷면: 거리 스크립트가 세운 벽 앞에 층 바닥과 세로 벽을 덧대 깊은 창 자리를 만든다(fl_96a7a83c)
for part in mei["동"]:
    top = max(shared(*q) for q in part) + 0.6 + mei["층수"] * STOREY
    for a, b in ring(Polygon(part)):
        d, o = side(a, b)
        long = np.linalg.norm(b - a)
        if long < 14 or o[1] < 0:
            continue
        low = min(g(*(a + d * t + o * 0.6)) for t in np.linspace(0, long, 9)) - 0.3
        wall("render", a + o * 0.62, b + o * 0.62, low, top - 8 * STOREY + 0.9, FIN)
        for i in range(mei["층수"] + 1):
            z = top - i * STOREY
            slab("render", (*(a + o * 0.02), z - 0.3), (*(d * long), 0), (*(o * 0.6), 0), UP * 0.36, FIN)
            if i:
                slab("render", (*(a + o * 0.55), z), (*(d * long), 0), (*(o * 0.07), 0), UP * 0.82, FIN)
        n = round(long / 3.2)
        for k in range(n + 1):
            p = a + d * min(max(3.2 * k - 0.25, 0), long - 0.5)
            slab("render", (*(p + o * 0.02), low), (*(d * 0.5), 0), (*(o * 0.62), 0), UP * (top + 0.9 - low), FIN)

# 서쪽으로 이어진 2층짜리 낮은 단
z = max(g(*p) for p in conf["낮은_단_서쪽"]) + 2 * STOREY + 0.6
low = min(g(*p) for p in conf["낮은_단_서쪽"]) - 0.6
for a, b in ring(podium_w):
    d, o = side(a, b)
    if np.linalg.norm(b - a) > 12:
        grid_front(a, b, low, z, 2, 3.4, 1.3 if o[1] < 0 else 0.5, 0.9, CREAM, CREAM, 0.1)
    else:
        wall("painted", a, b, low, z, CREAM)
lid(podium_w, z)
parapet(podium_w, z)

# 美寶樓: 서쪽 긴 면은 초록 난간 발코니, 남북 옆벽은 창이 없는 흰 벽(fl_96a7a83c)
q = po["윤곽"]
low = min(g(*p) for a, _ in ring(q) for p in [a]) - 0.8
top = max(g(*a) for a, _ in ring(q)) + 0.6 + conf["美寶樓"]["층수"] * STOREY
MINT = (0.62, 0.92, 0.66)
for a, b in ring(q):
    d, o = side(a, b)
    if np.linalg.norm(b - a) > 25:
        grid_front(a, b, low, top, conf["美寶樓"]["층수"], 3.3, 1.2, 1.0, FIN, MINT if o[0] < 0 else FIN, 0.16)
        wall("painted", a - o * 1.2, b - o * 1.2, top, top + 0.9, FIN)
    else:
        wall("painted", a, b, low, top + 0.9, (0.92, 0.90, 0.83))  # 1983년에 지은 깨끗한 벽
        for i in range(conf["美寶樓"]["층수"] + 1):
            wall("paint", a + o * 0.01, b + o * 0.01, top - i * STOREY - 0.04, top - i * STOREY + 0.02, (0.55, 0.53, 0.48), False)
lid(q, top, "footway", (0.62, 0.61, 0.58))
long = max(ring(q), key=lambda e: np.linalg.norm(e[1] - e[0]))
d, o = side(*long)
for s in (2.5, 11.0):  # 지붕 위의 긴 두 줄
    slab("painted", (*(long[0] - o * (s + 4.5) + d * 3), top), (*(d * 34), 0), (*(o * 4.0), 0), UP * 0.6, (0.6, 0.59, 0.56), True)
plain_block(po["별채"], min(g(*a) for a, _ in ring(po["별채"])) - 0.6, max(g(*a) for a, _ in ring(po["별채"])) + conf["美寶樓"]["별채_층수"] * 3.3, (1.4, 1.32, 1.15))
c = po["별채"].centroid
t = max(g(*a) for a, _ in ring(po["별채"])) + conf["美寶樓"]["별채_층수"] * 3.3
plain_block(box(c.x - 3.5, c.y - 5, c.x + 2.5, c.y + 1), t, t + 2.8, (1.4, 1.32, 1.15))
q = po["낮은_단"]
z = max(g(*a) for a, _ in ring(q)) + 2 * STOREY + 0.3
low = min(g(*a) for a, _ in ring(q)) - 0.6
for a, b in ring(q):
    if np.linalg.norm(b - a) > 15 and side(a, b)[1][1] < 0:
        grid_front(a, b, low, z, 2, 4.0, 1.5, 0.9, CREAM, CREAM)
    else:
        wall("painted", a, b, low, z, CREAM)
lid(q, z)
parapet(q, z)

# --- 새 길: 분리대와 화살표, 붉은 흙을 파낸 자리 ------------------------------------------
for t in (0.02, 0.5, 0.98):
    a, b = (np.array([x, y0 + (y1 - y0) * t]) for x, y0, y1 in ((-91.5, 256.3, 272.7), (-37, 254.3, 270.7)))
    n = 14
    for i in range(n):
        p, r = a + (b - a) * i / n, a + (b - a) * (i + 1) / n
        slab("render", (*p, g(*p) - 0.1), (*(r - p), g(*r) - g(*p)), (0, 0.55, 0), UP * 0.32, (0.85, 0.80, 0.70), True)
for x, y, s in ((-60, 260, 1), (-62, 267.5, 1), (-80, 260.5, 1)):
    for shape in ([(-2, -0.09), (0.6, -0.09), (0.6, 0.09), (-2, 0.09)], [(0.6, -0.4), (1.8, 0.0), (1.8, 0.0), (0.6, 0.4)]):
        quad("paint", [(x + u * s, y + v, g(x + u * s, y + v) + 0.02) for u, v in shape], [(0, 0)] * 4, WORN, normal=(0, 0, 1))
hoard = (0.42, 0.47, 0.50)


def boarding(points, high=2.3, color=hoard, gap=()):
    line = LineString(points)
    n = max(1, round(line.length / 2.4))
    p = [np.array(line.interpolate(i / n, normalized=True).coords[0]) for i in range(n + 1)]
    for a, b in zip(p, p[1:]):
        if any(math.dist((a + b) / 2, q) < 2.6 for q in gap):
            continue
        tone = rng.uniform(0.8, 1.15)
        for e in (0, 1):
            wall("hoarding", *((a, b) if e else (b, a)), (g(*(a if e else b)) - 0.15, g(*(b if e else a)) - 0.15), (g(*(a if e else b)) + high, g(*(b if e else a)) + high), [c * tone for c in color], bool(e))
        pole((*a, g(*a) - 0.2), (*a, g(*a) + high + 0.05), 0.07, (0.25, 0.18, 0.12), "boards")


boarding([(-93, 255), (-93, 274)])
boarding([(-93, 255), (-60, 252), (-37, 249)])
boarding([(-30, 244), (-16, 244.5), (-8, 240)])
for _ in range(26):  # 파낸 흙더미
    t = rng.uniform(0.02, 0.42)
    x, y = np.array(lower.interpolate(t, normalized=True).coords[0]) + np.array([0, -rng.uniform(1.0, 2.4)])
    if dig.buffer(1).contains(Point(x, y)):
        r, h = rng.uniform(0.7, 1.9), rng.uniform(0.3, 0.9)
        ang = np.linspace(0, math.tau, 9)
        for u, v in zip(ang, ang[1:]):
            c = [(x + r * math.cos(k), y + r * math.sin(k)) for k in (u, v)]
            shapes.tri("clay", [(*c[0], g(*c[0]) - 0.1), (*c[1], g(*c[1]) - 0.1), (x, y, g(x, y) + h)], [c[0], c[1], (x, y)], CLAY, True, (math.cos((u + v) / 2), math.sin((u + v) / 2), 1.2))

# --- 培民村과 서쪽 마을 ----------------------------------------------------------------
LIME = [(0.86, 0.84, 0.77), (0.74, 0.73, 0.68), (0.80, 0.76, 0.64), (0.66, 0.70, 0.66), (0.60, 0.58, 0.54), (0.82, 0.72, 0.62)]
SHEET = [(0.62, 0.62, 0.60), (0.50, 0.49, 0.47), (0.72, 0.70, 0.66), (0.42, 0.40, 0.38), (0.60, 0.50, 0.42), (0.80, 0.80, 0.78)]
DOORS = ["home_door_wood", "home_door_iron", "home_door_teal", "home_door_bars", "home_door_planks", "home_door_perf", "home_door_paper",
         "home_door_poles", "home_door_double", "home_door_half", "home_door_panels", "home_door_broken", "home_door_expanded", "home_door_porthole", "home_door_office", "home_door_circles", "home_door_pipes", "home_door_folding", "home_door_cloth", "home_door_sheet", "home_door_bolted", "home_door_news", "home_door_transom", "home_door_rail", "home_door_sunray", "home_door_slats"]
WINDOWS = ["window_steel", "win_cream", "win_board", "win_rust", "win_floral", "win_lattice", "win_louvre", "win_teal_open", "win_ac", "cage_window"]
YARD = ["plant_pot", "tub_blue", "barrel_red", "water_cans", "carton_stack", "bicycle", "gas_cylinder", "crates_basins", "bags_pile", "handcart", "basket_pile"]
clear = unary_union([lane.buffer(1.35), *(q.buffer(1.3) for q in stairs)])
trod = unary_union([homes, built])
last = [None]


def pick(names):
    q = [n for n in names if n != last[0]]
    last[0] = q[int(rng.integers(len(q)))]
    return last[0]


def cottage(a, b, c, d, deep_wall, tone, floors=1):
    """한 칸 집. a-b가 앞, 용마루는 앞벽과 나란하다."""
    ground = [g(*p) for p in (a, b, c, d)]
    floor, low = max(ground) + 0.12, min(ground) - 0.5
    eave = floor + 2.55 * floors + rng.uniform(0.0, 0.25)
    u, o = side(a, b)
    if np.dot(o, a - d) < 0:
        o = -o
    long, deep = np.linalg.norm(b - a), np.linalg.norm(c - b)
    ridge = eave + deep * rng.uniform(0.17, 0.23)
    roof = SHEET[int(rng.integers(len(SHEET)))]
    kind = "cement_sheet" if rng.random() < 0.72 else "rust_sheet"
    for p, q, n in ((a, b, o), (c, d, -o)):
        wall("brick" if rng.random() < 0.10 else "render", p, q, low, eave, tone, normal=n)
    for p, q, n in ((a, d, -u), (b, c, u)):
        m = (p + q) / 2
        wall("render", p, q, low, eave, tone, normal=n)
        shapes.tri("render", [(*p, eave), (*q, eave), (*m, ridge)], [(0, 0), (deep, 0), (deep / 2, ridge - eave)], tone, True, (*n, 0))
    over, tip = 0.38, 0.12
    for p, q, n in ((a, b, o), (d, c, -o)):
        m0, m1 = (a + d) / 2, (b + c) / 2
        drop = (ridge - eave) / (deep / 2) * over
        e0, e1 = p + n * over - u * tip, q + n * over + u * tip
        r = [(*e0, eave - drop + 0.05), (*e1, eave - drop + 0.05), (*(m1 + u * tip), ridge + 0.05), (*(m0 - u * tip), ridge + 0.05)]
        w, h = long + 2 * tip, math.hypot(deep / 2 + over, ridge - eave + drop)
        quad(kind, r, [(0, 0), (w, 0), (w, h), (0, h)], roof, True, (*n, 2.5))
        quad(kind, [(x, y, z - 0.05) for x, y, z in r], [(0, 0), (w, 0), (w, h), (0, h)], [k * 0.4 for k in roof], normal=(*-n, -2.5))
    pole((*((a + d) / 2 - u * tip), ridge + 0.07), (*((b + c) / 2 + u * tip), ridge + 0.07), 0.16, [k * 0.8 for k in roof], "render")
    for p, q, n in ((a, b, o), (c, d, -o)):  # 문과 창은 막히지 않은 쪽에만
        t = side(p, q)[0]
        if trod.buffer(-0.3).intersects(LineString([p + t * 0.4 + n * 1.0, q - t * 0.4 + n * 1.0])):
            continue
        flip = rng.random() < 0.5
        s = 0.75 if flip else long - 0.75
        door = p + t * s + n * 0.01
        put(pick(DOORS), *door, floor, n)
        drop = floor - g(*(door + n * 0.5))
        if drop > 0.12:  # 문 앞 디딤돌
            slab("render", (*(door - t * 0.55), floor - drop - 0.3), (*(t * 1.1), 0), (*(n * 0.55), 0), UP * (drop + 0.3 - 0.02 - (0.14 if drop > 0.3 else 0)), (0.6, 0.59, 0.55), not clear.intersects(Point(door + n * 0.4).buffer(0.5)))
        if long > 3.0:
            put(pick(WINDOWS), *(p + t * (long - 1.15 if flip else 1.15) + n * 0.01), floor + 0.85, n)
        if floors > 1:
            for k in (0.28, 0.72):
                put(pick(WINDOWS), *(p + t * long * k + n * 0.01), floor + 3.4, n)
        if rng.random() < 0.22:
            put(["awning_zinc", "awning_canvas", "awning_long", "awning_bent"][int(rng.integers(4))], *(door + t * (0.2 if flip else -0.2)), floor + 2.12, n)
        if rng.random() < 0.5:
            spot = door + t * (1.0 if flip else -1.0) + n * 0.45
            if not clear.intersects(Point(spot).buffer(0.55)) and not trod.contains(Point(spot + n * 0.4)):
                place(YARD[int(rng.integers(len(YARD)))], *spot, g(*spot) + 0.02, n)
        if rng.random() < 0.18:
            put("rack_shirts" if rng.random() < 0.6 else "laundry_poles", *(p + t * long * 0.5 + n * 0.02), floor + 1.75, n)
    if rng.random() < 0.38:
        m = (a + b + c + d) / 4
        put("antenna", *m, ridge - 0.05, (math.cos(long * 9), math.sin(long * 9)))


def works(r):
    """공장, 학교처럼 상자 모양 건물"""
    a, b, c, d = (r[k] for k in "abcd")
    shape = shapely.geometry.polygon.orient(Polygon([a, b, c, d]), 1)
    ground = [g(*p) for p in (a, b, c, d)]
    floor, low = max(ground) + 0.05, min(ground) - 0.6
    high = 3.4
    top = floor + r["층"] * high
    tone = {"흰_공장": (1.05, 1.05, 1.02), "학교": (0.98, 0.94, 0.80), "교회": (0.95, 0.92, 0.84)}.get(r["종류"], LIME[int(rng.integers(len(LIME)))])
    tone = lit(tone)
    for p, q in ring(shape):
        t, n = side(p, q)
        long = np.linalg.norm(q - p)
        wall("render", p, q, low, top, tone)
        w = 2.3 if long > 9 else 1.7
        k = max(1, int((long - 0.6) / w))
        for f in range(r["층"]):
            z = floor + f * high
            for i in range(k):
                m = p + t * (long * (i + 0.5) / k)
                if f == 0 and (i == k // 2) and long > 6 and not trod.intersects(Point(m + n * 1.5)):
                    put(["shutter", "gate_scissor", "shutter_brown", "gate_white"][int(rng.integers(4))], *(m + n * 0.01), floor, n)
                    continue
                if not trod.intersects(Point(m + n * 0.6)):
                    put("win_wide_teal" if w > 2 and r["종류"] in ("흰_공장", "학교") else "window_steel", *(m + n * 0.01), z + 1.15, n)
        if r["층"] > 1:
            for f in range(1, r["층"]):
                slab("render", (*p, floor + f * high - 0.1), (*(t * long), 0), (*(n * 0.12), 0), UP * 0.2, [q2 * 0.9 for q2 in tone])
    if r["종류"] in ("긴_지붕", "교회"):
        if np.linalg.norm(b - a) < np.linalg.norm(c - b):
            a, b, c, d = b, c, d, a
        deep = np.linalg.norm(c - b)
        rise = deep * (0.42 if r["종류"] == "교회" else 0.2)
        m0, m1 = (a + d) / 2, (b + c) / 2
        for p, q in ((a, b), (d, c)):
            n = (p - (d if p is a else a)) / deep
            r4 = [(*(p + n * 0.35), top - 0.1), (*(q + n * 0.35), top - 0.1), (*m1, top + rise), (*m0, top + rise)]
            w, h = np.linalg.norm(b - a), math.hypot(deep / 2, rise)
            quad("cement_sheet", r4, [(0, 0), (w, 0), (w, h), (0, h)], (0.55, 0.53, 0.50), True, (*n, 2.2))
            quad("cement_sheet", [(x, y, z - 0.06) for x, y, z in r4], [(0, 0), (w, 0), (w, h), (0, h)], (0.25,) * 3, normal=(*-n, -2.2))
        for p, q, m in ((a, d, m0), (b, c, m1)):
            shapes.tri("render", [(*p, top - 0.05), (*q, top - 0.05), (*m, top + rise)], [(0, 0), (deep, 0), (deep / 2, rise)], tone, True, (*(m - (m1 if m is m0 else m0)), 0))
        if r["종류"] == "교회":
            tip = m1 * 0.98 + m0 * 0.02
            pole((*tip, top + rise), (*tip, top + rise + 1.8), 0.12, FIN, "render")
            t = side(b, c)[0] * 0.55
            pole((*(tip - t), top + rise + 1.25), (*(tip + t), top + rise + 1.25), 0.12, FIN, "render")
    else:
        lid(shape, top)
        parapet(shape, top, 0.7, tone, "render")
        m = np.array(shape.centroid.coords[0])
        for _ in range(max(1, int(shape.area / 90))):
            q = m + rng.uniform(-0.25, 0.25, 2) * math.sqrt(shape.area)
            if shape.buffer(-1.5).contains(Point(q)):
                put(["tank_round", "roof_junk", "antenna_cluster", "tank_steel"][int(rng.integers(4))], *q, top + 0.02, (1, 0))


count = 0
for r in rows:
    if r["종류"] != "집":
        works(r)
        continue
    a, b, c, d = (r[k] for k in "abcd")
    n = r["칸"]
    tone = LIME[int(rng.integers(len(LIME)))]
    for i in range(n):
        e = lambda p, q, t: p + (q - p) * t
        if rng.random() < 0.55:
            tone = LIME[int(rng.integers(len(LIME)))]
        cottage(e(a, b, i / n), e(a, b, (i + 1) / n), e(d, c, (i + 1) / n), e(d, c, i / n), None, [k * rng.uniform(1.2, 1.55) for k in tone], r["층"])
        count += 1
print("집", count, "공장과 학교", sum(r["종류"] != "집" for r in rows))

# 골목 계단
for q in conf["골목"]:
    for a, b in zip(q, q[1:]):
        (lo, hi) = (a, b) if g(*a[:2]) < g(*b[:2]) else (b, a)
        steps(hi[:2], lo[:2], 1.7, g(*hi[:2]) + 0.05, g(*lo[:2]) + 0.05)

# 培民街의 전봇대와 전선, 가로등
last_top = None
for i, t in enumerate(np.arange(4, lane.length - 2, 17.0)):
    p = np.array(lane.interpolate(t).coords[0])
    d = np.array(lane.interpolate(t + 0.5).coords[0]) - p
    d /= np.linalg.norm(d)
    p = p + np.array([-d[1], d[0]]) * 1.75
    z = g(*p)
    pole((*p, z - 0.3), (*p, z + 7.0), 0.2, (0.42, 0.36, 0.30), "bark", True)
    o = np.array([-d[1], d[0]])
    pole((*(p - o * 0.7), z + 6.5), (*(p + o * 0.7), z + 6.5), 0.09, (0.35, 0.3, 0.25), "bark")
    tops = [(*(p + o * e), z + 6.62) for e in (-0.6, 0.0, 0.6)]
    if last_top:
        for u, v in zip(last_top, tops):
            c = [np.array(u) * (1 - k) + np.array(v) * k - UP * 1.6 * k * (1 - k) for k in np.linspace(0, 1, 7)]
            for m, n in zip(c, c[1:]):
                pole(m, n, 0.022, (0.02, 0.02, 0.02))
    last_top = tops
    if i % 2:
        pole((*p, z + 5.2), (*(p - o * 1.3), z + 5.6), 0.05, STEEL)
        slab("paint", (*(p - o * 1.6), z + 5.5), (*(o * 0.4), 0), (*(d * 0.16), 0), UP * 0.1, (0.75, 0.72, 0.6))

# --- 공동묘지: 등고선을 따라 돈 단 -------------------------------------------------------
RISE = 1.9
fine = 0.5
x0, y0, x1, y1 = grave_land.bounds
gx, gy = np.arange(x0 - 4, x1 + 4, fine), np.arange(y0 - 4, y1 + 4, fine)
zz = gaussian_filter(hz(*np.meshgrid(gx, gy, indexing="ij")), 3)
inside = grave_land.buffer(0)


def above(level):
    """높이가 level을 넘는 땅"""
    pad = np.pad(zz, 1, constant_values=-1e3)
    loops = [Polygon(np.c_[gx[0] + (c[:, 0] - 1) * fine, gy[0] + (c[:, 1] - 1) * fine]).buffer(0) for c in find_contours(pad, level) if len(c) > 12]
    out = Polygon()
    for q in sorted(loops, key=lambda q: -q.area):
        out = out.symmetric_difference(q) if q.area > 6 else out
    return out.simplify(0.25).buffer(0).intersection(inside).buffer(-0.4).buffer(0.4)


levels = np.arange(math.floor(zz.min() / RISE) * RISE, zz.max(), RISE)
regions = [above(v) if i else inside for i, v in enumerate(levels)] + [Polygon()]
graves, plots = 0, []
stair_lines = [LineString(q) for q in conf["묘지_계단"]]
stair_area = unary_union([q.buffer(1.5) for q in stair_lines])
sheds = [poly(q) for q in conf["묘지_건물"]]
ledge = lambda i: levels[i] + RISE * 0.5
for i in range(len(levels)):
    shelf = regions[i].difference(regions[i + 1])
    z = ledge(i)
    for part in getattr(shelf, "geoms", [shelf]):
        if part.geom_type == "Polygon" and part.area > 1:
            lid(part, z, "paving", (0.95, 0.96, 0.88))
    up = regions[i + 1]
    for part in getattr(up, "geoms", [up]):
        if part.is_empty or part.geom_type != "Polygon":
            continue
        for k, hole in enumerate((part.exterior, *part.interiors)):
            c = np.array(hole.coords)
            if (k == 0) != hole.is_ccw:
                c = c[::-1]
            for a, b in zip(c, c[1:]):
                if math.dist(a, b) < 0.05 or inside.exterior.distance(Point((a + b) / 2)) < 0.3:
                    continue
                wall("render", a, b, z - 0.05, z + RISE + 0.06, (0.50, 0.50, 0.45))
                o = side(a, b)[1]
                quad("render", [(*a, z + RISE + 0.06), (*b, z + RISE + 0.06), (*(b - o * 0.3), z + RISE + 0.06), (*(a - o * 0.3), z + RISE + 0.06)], [(0, 0), (1, 0), (1, 0.3), (0, 0.3)], (0.66, 0.65, 0.60), normal=(0, 0, 1))
            line = LineString(c)
            for off in (0.05, 3.3, 6.5, 9.7, 12.9, 16.1, 19.3):  # 벽을 등지고 아래를 보는 무덤 줄
                t = rng.uniform(0.6, 1.6)
                while t < line.length - 0.6:
                    p = np.array(line.interpolate(t).coords[0])
                    q = np.array(line.interpolate(min(t + 0.4, line.length)).coords[0])
                    t += 1.32
                    if math.dist(p, q) < 0.05:
                        continue
                    o = side(p, q)[1]
                    m = p + o * (off + 1.05)
                    if shelf.contains(LineString([p + o * (off + 0.12), p + o * (off + 2.2)]).buffer(0.5, cap_style="flat")) and (off < 1 or up.distance(Point(m)) > off + 0.6):
                        plots.append((*(p + o * off), z, o))
kept = shapely.STRtree([Point(0, 0)])
seen = {}
for x, y, z, o in plots:
    m = (x + o[0], y + o[1])
    key = (int(m[0] // 2), int(m[1] // 2))
    if any(math.dist(m, q) < 1.15 for i in (-1, 0, 1) for j in (-1, 0, 1) for q in seen.get((key[0] + i, key[1] + j), ())):
        continue
    if stair_area.contains(Point(m)) or any(s.distance(Point(m)) < 2 for s in sheds) or rng.random() < 0.05:
        continue
    seen.setdefault(key, []).append(m)
    put(["grave_a", "grave_a", "grave_b", "grave_c", "grave_c", "grave_d"][int(rng.integers(6))], x, y, z, o)
    graves += 1
print("무덤", graves, "단", len(levels))


def terrace_z(x, y):
    p = Point(x, y)
    return ledge(max(i for i in range(len(levels)) if regions[i].covers(p)))


for a, b in ring(inside.simplify(0.1).segmentize(2.0)):  # 둘레 축대와 난간
    m = (a + b) / 2
    o = side(a, b)[1]
    try:
        z = terrace_z(*(m - o * 0.3))
    except ValueError:
        continue
    out = g(*(m + o * 0.5))
    lo, hi = min(z, out) - 0.5, max(z, out) + 0.25
    slab("render", (*(a - o * 0.2), lo), (*(b - a), 0), (*(o * 0.4), 0), UP * (hi - lo), (0.60, 0.59, 0.54), True)
    quad("mesh", [(*a, hi), (*b, hi), (*b, hi + 1.7), (*a, hi + 1.7)], [(0, 0), (2, 0), (2, 1.7), (0, 1.7)], WHITE, True, (*o, 0))
    pole((*a, hi), (*a, hi + 1.75), 0.06, STEEL)
for q in stair_lines:  # 단을 가로지르는 계단
    n = int(q.length / 0.42)
    a, b = map(np.array, q.coords)
    d, o = side(a, b)
    hs = gaussian_filter(np.array([terrace_z(*(a + d * q.length * (i + 0.5) / n)) if inside.contains(Point(a + d * q.length * (i + 0.5) / n)) else g(*(a + d * q.length * (i + 0.5) / n)) for i in range(n)]), 5)
    for i, h in enumerate(hs):
        p = a + d * q.length * i / n
        slab("render", (*(p - o * 1.0), h - 2.2), (*(d * q.length / n), 0), (*(o * 2.0), 0), UP * 2.3, (0.70, 0.69, 0.64) if i % 2 else (0.62, 0.61, 0.57), True)
for s in sheds:
    h = terrace_z(*s.centroid.coords[0])
    plain_block(s, h - 1.5, h + 3.6, (0.9, 0.86, 0.74))

# --- 나무 ------------------------------------------------------------------------
bare = unary_union([homes.buffer(1.0), built.buffer(4), slope.buffer(1.0), play, estate_road.buffer(1), yard_new.buffer(3), dig.buffer(1), lane_area.buffer(1.0), *(q.buffer(1.8) for q in stairs), grave_land.buffer(0.8)])
forest = wild.difference(bare).intersection(box(-136, 200, 240, NORTH)).buffer(-0.8)
shapely.prepare(forest)
spots = []
kinds = ["tree_hill_a", "tree_hill_b", "tree_hill_c", "tree_hill_a"]
for _ in range(40000):
    x, y = rng.uniform(-136, 236), rng.uniform(200, NORTH)
    hill = y > 262 and x > -76 or y > 300
    if forest.contains(Point(x, y)) and all(math.dist((x, y), q) > (3.7 if hill else 6.5) for q in spots if abs(q[0] - x) < 8):
        spots.append((x, y))
        put(kinds[int(rng.integers(4))], x, y, g(x, y) - 0.1, (math.cos(x * 7), math.sin(x * 7)))
        if rng.random() < 0.7:
            bx, by = x + rng.uniform(-2.5, 2.5), y + rng.uniform(-2.5, 2.5)
            if forest.contains(Point(bx, by)):
                put("bush_hill", bx, by, g(bx, by) - 0.1, (math.cos(y), math.sin(y)))
tree_n = len(spots)
for _ in range(900):  # 묘지 안의 나무(1982년 정사영상)
    x, y = rng.uniform(x0, x1), rng.uniform(y0, y1)
    if tree_n + 46 > len(spots) and inside.buffer(-2).contains(Point(x, y)) and all(math.dist((x, y), q) > (7 if x < -50 else 17) for q in spots) and not stair_area.contains(Point(x, y)):
        spots.append((x, y))
        put(kinds[int(rng.integers(2))], x, y, terrace_z(x, y) - 0.1, (math.cos(x), math.sin(x)))
print("나무", len(spots))

# --- 교차로 동쪽: 빈 흙 터와 초록 가림막 동 --------------------------------------------------
cover(far_w, "soil", (1.8, 1.7, 1.6), step=4.0)
cover(yard.difference(site), "footway", step=4.0)
cover(site, "clay", CLAY, step=4.0)
boarding([(222, 340), (237, 372), (244, 398), (250, 420)], 2.4, (0.40, 0.13, 0.10))
boarding([(335, 301), (335, 420), (250, 420)], 2.4, (0.40, 0.42, 0.40))
q = conf["초록_가림막"]
shape, base = poly(q["윤곽"]), 10.5
for a, b in ring(shape):
    wall("canvas", a, b, base, base + q["높이"], (0.10, 0.20, 0.15), True)
    d, o = side(a, b)
    long = np.linalg.norm(b - a)
    for t in np.arange(0, long, 2.4):  # 대나무 비계
        pole((*(a + d * t + o * 0.15), base), (*(a + d * t + o * 0.15), base + q["높이"] + 1.5), 0.09, (0.42, 0.33, 0.16), "bark")
    for h in np.arange(2, q["높이"], 2.75):
        pole((*(a + o * 0.18), base + h), (*(b + o * 0.18), base + h), 0.08, (0.42, 0.33, 0.16), "bark")
lid(shape, base + q["높이"])
for pts4, floors, tone in (([(225, 315), (236, 311), (241, 325), (230, 329)], 3, (0.98, 0.93, 0.82)), ([(229, 338), (237, 335), (240, 343), (232, 346)], 1, (0.85, 0.83, 0.76))):  # 변소와 변전소(1974년 측량도, 1982년 정사영상)
    a, b, c, d = (np.array(p, float) for p in pts4)
    works({"a": a, "b": b, "c": c, "d": d, "층": floors, "종류": "상자"})

# 서쪽 큰길 건너의 판잣집: 지붕이 빽빽한 것은 정사영상에서 보이고 자리는 고르게 채운 추정
school = shapely.geometry.polygon.orient(poly([(-203, 418), (-160, 416), (-160, 433), (-203, 435)]), 1)
plain_block(school, g(-180, 425) - 1, g(-180, 425) + 10.5, (0.92, 0.88, 0.76), "estate")
line = LineString([p for p in west_w if p[1] > 214])
for t in np.arange(3, 172, 5.2):
    p = np.array(line.interpolate(t).coords[0])
    d = np.array(line.interpolate(t + 1).coords[0]) - p
    o = np.array([-d[1], d[0]])
    for k in range(3):
        w, deep = 4.7, rng.uniform(5.0, 6.5)
        a = p + o * (4.2 + k * 8.2) + d * rng.uniform(0, 0.4)
        b = a + d * w
        if (p[0] + o[0] * 12, p[1])[1] > 408:
            continue
        cottage(a, b, b + o * deep, a + o * deep, None, [q * rng.uniform(0.7, 1.0) for q in LIME[int(rng.integers(len(LIME)))]])

# --- 가로등 -----------------------------------------------------------------------
lamps = [(12, 227), (40, 226.6), (68, 234.8), (91, 247.5), (114, 278), (137, 299), (199, 318), (206, 342.5), (214, 368), (222, 395), (231, 430)]
lamps += [(x, y) for x, y in ((-60, 186.8), (-92, 193.2), (-124, 198.55), (-157.5, 232), (-150.5, 268), (-145, 304), (-138.6, 342), (-136, 380), (-135.8, 420), (-184, 214), (-177, 246), (-166, 284), (-158.6, 326), (-156, 370), (-155.6, 414))]
road_all = unary_union([road_w, road_n, estate_road, north_road]) if (north_road := poly(kerb_n[-6:] + kerb[-3:])) else road_w
for x, y in lamps:
    if estate_road.buffer(0.3).contains(Point(x, y)):  # 읽은 자리가 길 안이면 길 가장자리로 옮긴다
        q = estate_road.buffer(0.35).exterior
        x, y = q.interpolate(q.project(Point(x, y))).coords[0]
    z = g(x, y)
    e = road_all.boundary.interpolate(road_all.boundary.project(Point(x, y)))
    v = np.array([e.x - x, e.y - y])
    v = v / (np.linalg.norm(v) or 1)
    pole((x, y, z - 0.1), (x, y, z + 1.1), 0.2, STEEL, hard=True)
    pole((x, y, z + 1.1), (x, y, z + 8.2), 0.12, STEEL)
    tip = np.array([x, y, z + 8.6]) + np.array([*(v * 1.7), 0])
    pole((x, y, z + 8.2), tip, 0.06, STEEL)
    slab("paint", tip - np.array([-v[1], v[0], 0]) * 0.12, np.array([*(v * 0.6), 0]), np.array([-v[1], v[0], 0]) * 0.24, UP * 0.1, (0.7, 0.68, 0.58))

# --- 걷는 길 ----------------------------------------------------------------------
line3 = lambda q, lift=0.0: [[round(x, 3), round(y, 3), round(g(x, y) + lift, 3)] for x, y in LineString(q).segmentize(1.0).coords]
back = [p for p in LineString(conf["차로"]["단지 뒷길"]).offset_curve(-1.2).coords if -5 < p[0] < 158][::-1]  # 세워 둔 차의 건너편
walks = [
    line3([(178, 294), (186, 306), (195, 320.5), *lane.coords[1:-1]]),  # 교차로에서 培民街 끝까지
    line3([(178, 294), (170, 304.5), *back, (-30, 212), (-49, 209), (-53, 200), (-54, 188.5), (-61, 187.8), (-84, 192.2), (-92, 194.0), (-110, 197.6), (-130, 200.0), (-140, 200.7)]),  # 단지 뒷길
    line3([(38, 234), (42, 240), (45.5, 246.5), stair_foot, stair_head, (45.5, 256.5), (62, 255.4), (74, 262), (90, 281), (104, 293)]),  # 놀이터
]
route = json.load(open("game/data/route.json"))
route["routes"] = [r for r in route["routes"] if not (r["kind"] == "around" and r["id"].startswith("N"))] + [{"id": f"N{i + 1:02d}", "kind": "around", "pts": p} for i, p in enumerate(walks)]
json.dump(route, open("game/data/route.json", "w"), ensure_ascii=False)
print("북쪽", save("around_north", many=many), "충돌", len(solid) // 9, "되풀이 물건", sum(map(len, many.values())))
