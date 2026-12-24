"""성채 바깥으로 보이는 외벽의 2층 이상과 옥상에서 보이는 안쪽 벽을 만든다. tools/alley, tools/yamen 다음에 실행한다.

입력: tools/graybox/work/rooms.json(건물 모양과 높이), data/facade.csv(사진에서 읽은 칸), game/data의 route.json과 골목 소품(비켜 갈 자리)
결과: game/data/facade_mesh.bin, facade.bin, facade.json, data/facade_walls.csv(벽마다 쓴 근거)
칸 글자는 modules.py, 색 글자는 아래 COLORS. 사진이 없는 벽은 건물마다 성격을 하나 정해 지어낸다(추정).
x는 동쪽, y는 북쪽(m).
"""
import csv
import glob
import json
import math

import numpy as np
from shapely import from_wkt
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import unary_union
from shapely.strtree import STRtree

import modules

SHOP = 3.2  # 이 높이 아래는 1층 가게라 비워 둔다
STOREY = 2.6
FLOOR = 2.7  # 안쪽 벽의 층 높이. tools/graybox/plan.py 와 같다
COLORS = "wcykpgtrbun"  # 흰, 크림, 노랑, 회색, 분홍, 진초록, 청록, 빨강, 갈색, 파랑, 검정. game/facade/facade.gdshader 와 순서가 같다
OUT = set("CPEATM")  # 앞으로 내민 칸

d = json.load(open("tools/graybox/work/rooms.json"))
B = {}
for k, h in d["houses"].items():
    B[k] = {"poly": from_wkt(h["shape"]), "top": d["Z0"] + h["top"] * d["H"], "ground": h["floor"]}
for b in d["others"]:
    q = from_wkt(b["poly"])
    p = B.get(b["id"])
    B[b["id"]] = {"poly": q if p is None else unary_union([p["poly"], q]), "top": b["z"], "ground": b["ground"]}

# 땅은 1961년 표고점. plan.py 와 같은 방법으로 읽는다
import sys

sys.path.insert(0, "tools/graybox")
from ground import g1  # noqa: E402

rings = lambda shape: [Polygon(g.exterior) for g in getattr(shape, "geoms", [shape]) if g.geom_type == "Polygon"]


def outline(keys, gap=3.2):
    """골목 입구를 메운 바깥 테두리"""
    u = unary_union([B[k]["poly"] for k in keys])
    return unary_union(rings(u.buffer(gap, join_style="mitre").buffer(-gap, join_style="mitre")))


height = lambda k: B[k]["top"] - B[k]["ground"]
tall = [k for k in B if height(k) > 13]
low = [k for k in B if k not in tall]
outer, whole = outline(tall), outline(list(B))
photo = []
for r in csv.DictReader(open("data/facade.csv", encoding="utf-8-sig")):
    a, b = (float(r["시작_x"]), float(r["시작_y"])), (float(r["끝_x"]), float(r["끝_y"]))
    photo.append({"mid": Point((a[0] + b[0]) / 2, (a[1] + b[1]) / 2), "a": a, "b": b, "wall": r["벽_색"], "codes": r["위에서_아래로"].split(), "why": r["근거"]})

# 건물 성격: 칸 종류와 색의 비율. 東頭村道(GW22835, GW22836, GW44692)와 龍城路(WM019, WM039) 거리 사진에서 고름
STYLE = {
    "흰 창": ("w", {"Ww": 46, "Ew": 22, "Wc": 8, "Cg": 10, "Pw": 6, "Ct": 4, "Mk": 4}),
    "크림 창": ("c", {"Wc": 34, "Ec": 26, "Wy": 8, "Cb": 12, "Cg": 10, "Pc": 6, "Mk": 4}),
    "초록 철창": ("k", {"Cg": 50, "Ct": 16, "Cb": 12, "Pg": 7, "Ek": 7, "Ck": 8}),
    "갈색 철창": ("k", {"Cb": 38, "Cr": 13, "Cg": 20, "Ck": 14, "Pc": 8, "Ec": 7}),
    "회색 방": ("k", {"Ek": 32, "Wk": 24, "Ec": 12, "Cg": 14, "Cb": 10, "Pk": 8}),
}
# 龍城路 서쪽 줄. WM019에서 가까운 쪽(남)부터: 구멍 벽돌 계단이 있는 흰 건물, 초록 철창, 갈색과 빨강 철창, 초록 철창. 몇 번지인지는 추정
ROW = {"I6-05": "흰 창", "I6-03": "흰 창", "I6-01": "흰 창", "B147": "초록 철창", "B148": "흰 창", "B149": "갈색 철창", "B151": "갈색 철창", "B67": "초록 철창", "B68": "초록 철창", "B69": "초록 철창", "B156": "크림 창"}
items, notes = [], []


def seeded(key):
    return np.random.default_rng(sum((i + 3) * ord(c) * 37 for i, c in enumerate(key)))


REACH = {k: 0.95 for k in OUT} | {"W": 0.45}  # 칸이 벽에서 나오는 길이


def hits(a, u, v, z0, reach):
    (x, y), (dx, dy) = a
    q = Polygon([(x + dx * s + dy * o, y + dy * s - dx * o) for s, o in ((u, 0.05), (v, 0.05), (v, reach), (u, reach))])
    return any(B[names[j]]["top"] > z0 + 0.5 and rooms_in[j].intersection(q).area > 0.01 for j in solid.query(q, "intersects"))


hung_kinds = {}  # 14m 네모마다 놓은 칸: (종류, 번호, x, y, z)


def unlike(kind, x, y, z, first):
    """가까이에 없는 모양을 고른다. first부터 훑어 14m 안에 없는 것이 나오면 그것, 모두 있으면 가장 먼 것"""
    count = modules.KINDS[kind][1]
    near = {}
    cx, cy = int(x // 14), int(y // 14)
    for i in (-1, 0, 1):
        for j in (-1, 0, 1):
            for k, p, q, r in hung_kinds.get((kind, cx + i, cy + j), ()):
                near[k] = min(near.get(k, 99), math.dist((p, q, r), (x, y, z)))
    k = max(range(count), key=lambda i: (min(near.get((first + i * 7) % count, 99), 14), -i))
    k = (first + k * 7) % count
    hung_kinds.setdefault((kind, cx, cy), []).append((k, x, y, z))
    return k


def put(kind, color, wall, a, u, v, z0, h, rng, k=None):
    """벽 a→의 u~v 구간, 바닥 해발 z0, 높이 h 에 칸 하나"""
    count = modules.KINDS[kind][1]
    chosen, k = k is not None, int(rng.integers(count)) if k is None else k
    if REACH.get(kind) and hits(a, u, v, z0, REACH[kind]):  # 모서리에서 옆 건물 방 안으로 들어가는 칸은 민벽으로 바꾼다
        kind, color, k, chosen = "B", wall, 0, True
    paint = color
    if kind in "WESBVAM":  # 이 칸들의 글자는 벽 색이고 창틀 색은 따로 고른다
        wall, paint = color, str(rng.choice(list("gtkbn"), p=[0.34, 0.22, 0.2, 0.12, 0.12]))
    (x, y), (dx, dy) = a
    m = (u + v) / 2
    if not chosen and count > 6:
        k = unlike(kind, x + dx * m, y + dy * m, z0, k)
    items.append((kind, k, x + dx * m, y + dy * m, z0, dx, dy, v - u, h, COLORS.index(wall), COLORS.index(paint), float(rng.random())))


def column(codes, wall, a, u, v, z0, z1, rng, cap=True):
    h = (z1 - z0) / len(codes)
    for i, c in enumerate(codes):
        put(c[0], c[1], wall, a, u, v, z1 - h * (i + 1), h, rng)
    if cap:
        kind = codes[0][0]
        k = 2 if kind not in OUT else int(rng.random() < 0.45)
        (x, y), (dx, dy) = a
        m = (u + v) / 2
        items.append(("L", k, x + dx * m, y + dy * m, z1, dx, dy, v - u, STOREY, COLORS.index(wall), COLORS.index("k"), float(rng.random())))


def edges(k):
    for p in getattr(B[k]["poly"], "geoms", [B[k]["poly"]]):
        p = p.simplify(0.12)
        if p.geom_type != "Polygon" or p.area < 2:
            continue
        c = list(p.exterior.coords)
        c = c if p.exterior.is_ccw else c[::-1]
        for a, b in zip(c, c[1:]):
            n = math.dist(a, b)
            if n > 0.35:
                yield a, b, n, ((b[0] - a[0]) / n, (b[1] - a[1]) / n)


def on(ring, a, b):
    s = LineString([a, b])
    return all(ring.exterior.distance(s.interpolate(t, normalized=True)) < 0.7 for t in (0.15, 0.5, 0.85))


def invented(k, rng, rows, bay, style):
    """성격에 맞춰 한 줄을 지어낸다. 위아래로 같은 색이 이어지는 버릇이 있다(사진의 세로 줄)"""
    wall, mix = STYLE[style]
    names, p = list(mix), np.array(list(mix.values()), float)
    p *= rng.dirichlet(np.ones(len(p)) * 2.2) + 0.03
    p /= p.sum()
    out = [str(rng.choice(names, p=p))]
    while len(out) < rows:
        out.append(out[-1] if rng.random() < 0.3 else str(rng.choice(names, p=p)))
    if rng.random() < 0.6:
        out[0] = "W" + wall if out[0][0] not in "EP" else out[0]
    if rows > 3:
        out[-1] = "W" + str(rng.choice(["c", "k", "w"]))
    return wall, out


names = list(B)
shapes = STRtree([B[k]["poly"] for k in names])
rooms_in = [B[k]["poly"].buffer(-0.12) for k in names]
solid = STRtree(rooms_in)
routes = json.load(open("game/data/route.json"))["routes"]
lanes = STRtree([LineString([p[:2] for p in r["pts"]]) for r in routes if r["kind"] == "alley"])
passes = [(a, b) for r in routes if r["kind"] in ("stair", "link", "hall", "front") or r["kind"] == "roof" and r["b"].endswith("사다리") for a, b in zip(r["pts"], r["pts"][1:])]  # 벽을 지나는 문, 다리, 복도와 옥상 사다리
pass_lines = STRtree([LineString([a[:2], b[:2]]) if a[:2] != b[:2] else Point(a[:2]) for a, b in passes])
yard = json.load(open("data/yamen.json"))
(ox, oy), (ex_, ey_) = yard["원점"], yard["동쪽_방향"]
turned = lambda points: Polygon([(ox + ex_ * u - ey_ * v, oy + ey_ * u + ex_ * v) for u, v in points])
halls = unary_union([turned([(h["u"][i], h["v"][j]) for i, j in ((0, 0), (1, 0), (1, 1), (0, 1))]) for h in yard["건물"].values()])
court = unary_union([halls, turned(yard["터"])])  # 옛 관아 마당
hung = []  # 골목에서 벽에 이미 건 창, 철창, 간판
for f in sorted(glob.glob("game/data/alley*.json")):
    hung += [p["at"] for p in json.load(open(f))["props"]]
hung = np.array([(q[0] + 90, 150 - q[2], q[1]) for q in hung])
hung_at = STRtree([Point(q[:2]) for q in hung])
INNER = {"W": 0.46, "S": 0.36, "B": 0.10, "C": 0.08}
COURT = {"W": 0.24, "S": 0.10, "B": 0.03, "C": 0.63}  # 마당 둘레는 층마다 이어 단 철창에 화분과 빨래가 많다(fl_2575b13f). 비율은 추정


def inner(k, a, n, along, out, style):
    """바깥에서 보이지 않고 옥상과 틈에서 보이는 벽. 1989년 항공사진(WM030)처럼 옅은 벽에 창이 줄지어 있다. 자리는 추정이다"""
    rng = seeded(k + f"{a[0]:.1f}{a[1]:.1f}")
    top, wall = B[k]["top"], {"흰 창": "w", "크림 창": "c"}.get(style, "c" if B[k]["poly"].area % 2 < 1 else "k")
    near = [q["wall"] for q in photo if q["mid"].distance(B[k]["poly"]) < 1.2]
    if near:
        wall = near[0] if near[0] != "w" else "c"
    m = max(1, round(n / 3.1))
    middle = Point(a[0] + along[0] * n / 2 + out[0] * 0.8, a[1] + along[1] * n / 2 + out[1] * 0.8)
    yamen = court.distance(middle) < 1.2
    mix = COURT if yamen else INNER
    line = [str(rng.choice(list(mix), p=list(mix.values()))) for _ in range(m)]
    for i in range(m):
        u, v = n * i / m, n * (i + 1) / m
        at = lambda s, o: (a[0] + along[0] * s + out[0] * o, a[1] + along[1] * s + out[1] * o)
        front = [Point(at(u + (v - u) * t, o)) for t in (0.1, 0.5, 0.9) for o in (0.3, 1.2)]
        beside = max([B[names[j]]["top"] for p in front for j in shapes.query(p, "intersects") if names[j] != k], default=-99.0)
        mid = Point(at((u + v) / 2, 0.3))
        ground = g1(at((u + v) / 2, 0.3))
        if yamen and halls.distance(mid) < 1.0:
            beside = max(beside, ground + 8.4)
        near_lane = len(lanes.query(mid, "dwithin", 3.4)) > 0
        low = max(beside + 0.1, ground + (11.0 if near_lane else SHOP))  # 골목 쪽 아래는 tools/alley 가 맡는다
        rows = int((top - low) / FLOOR + 0.06)
        if top - low < 0.4 or v - u < 0.35:
            continue
        ray = LineString([at((u + v) / 2, 0.2), at((u + v) / 2, 6.0)])
        gap = min([ray.intersection(B[names[j]]["poly"]).distance(Point(at((u + v) / 2, 0))) for j in shapes.query(ray, "intersects") if names[j] != k and B[names[j]]["top"] > low + 1.5], default=9.0)
        strip = LineString([at(u, 0), at(v, 0)])
        crossed = [passes[j] for j in pass_lines.query(strip, "dwithin", 0.25)]
        busy = hung[hung_at.query(strip.buffer(0.55), "intersects")][:, 2] if len(hung) else []
        for r in range(rows):
            z0 = top - FLOOR * (r + 1)
            if any(z0 - 1.2 < h < z0 + FLOOR - 0.2 for h in busy):
                continue
            doors = [LineString([at(0, 0), at(n, 0)]).project(Point(((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)) if p[:2] == q[:2] else LineString([p[:2], q[:2]]).interpolate(LineString([p[:2], q[:2]]).project(Point(at((u + v) / 2, 0))))) for p, q in crossed if min(p[2], q[2]) < z0 + FLOOR and max(p[2], q[2]) + 2.2 > z0]
            if doors:  # 다리나 문이 지나는 층은 드나들 자리의 양옆만 민벽으로 둔다
                for s, e in ((u, min(doors) - 0.75), (max(doors) + 0.75, v)):
                    if e - s > 0.25:
                        put("B", wall, wall, (a, along), s, e, z0, FLOOR, rng, 0)
                continue
            kind = line[i] if rng.random() < 0.75 else str(rng.choice(list(mix), p=list(mix.values())))
            if kind == "C" and (gap < 3.2 or z0 < beside + FLOOR * 2 or v - u < 2):
                kind = "W"
            if kind == "W" and (gap < 2.4 or z0 < beside + FLOOR * 0.8 or v - u < 1.8):  # 옥상 바닥 바로 위에는 내민 것을 두지 않는다
                kind = "S"
            if gap < 1.1 or v - u < 1.3:
                kind = "B" if rng.random() < 0.6 or v - u < 1.3 else "S"
            put(kind, wall if kind != "C" else str(rng.choice(list("gtbk"))), wall, (a, along), u, v, z0, FLOOR, rng)
        rest = top - FLOOR * rows - low  # 한 층이 안 되는 나머지는 민벽
        if rest > 0.25 and not crossed and not any(low - 1.2 < h < low + rest - 0.2 for h in busy):
            put("B", wall, wall, (a, along), u, v, low, rest, rng, 0)


ex = outer if outer.geom_type == "Polygon" else max(outer.geoms, key=lambda g: g.area)
hull = whole if whole.geom_type == "Polygon" else max(whole.geoms, key=lambda g: g.area)
for k in B:
    rng = seeded(k)
    style = ROW.get(k) or str(rng.choice(list(STYLE), p=[0.27, 0.23, 0.2, 0.15, 0.15]))
    ring = ex if k in tall else hull
    near = B[k]["poly"].distance(ring.exterior)
    top = B[k]["top"]
    for a, b, n, along in edges(k):
        out = (along[1], -along[0])
        at = (a, along)
        mid = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
        if near < 1 and on(ring, a, b):
            z0 = g1((mid[0] + out[0], mid[1] + out[1])) + SHOP
            if k in low:
                z0 = min(z0, top - 2.3)
            line = LineString([a[:2], b[:2]])
            here = []
            for q in photo:
                if k in low or line.distance(q["mid"]) > 1.6:
                    continue
                e = math.dist(q["a"], q["b"]) or 1
                if ((q["b"][0] - q["a"][0]) * along[0] + (q["b"][1] - q["a"][1]) * along[1]) / e > 0.5:
                    here.append((line.project(q["mid"]), e, q))
            here = [h for h in sorted(here, key=lambda h: h[0]) if 0.02 * n < h[0] < 0.98 * n or n < 2]
            if not here and photo:  # 짧게 꺾인 벽은 가장 가까운 줄을 따른다
                q = min(photo, key=lambda q: q["mid"].distance(Point(mid)))
                if q["mid"].distance(Point(mid)) < 4.5 and k in tall:
                    here = [(n / 2, n, q)]
            if here:
                cuts = [0.0] + [(p[0] + p[1] / 2 + q[0] - q[1] / 2) / 2 for p, q in zip(here, here[1:])] + [n]
                bays = []
                for (u, v), (_, _, q) in zip(zip(cuts, cuts[1:]), here):  # 줄이 너무 넓으면 나눈다
                    m = max(1, round((v - u) / 3.6))
                    bays += [(u + (v - u) * i / m, u + (v - u) * (i + 1) / m, q["codes"], q["wall"]) for i in range(m)]
                notes.append((k, mid, n, here[0][2]["why"]))
            else:
                m = max(1, round(n / 3.1))
                rows = max(1, round((top - z0) / STOREY))
                bays = []
                for i in range(m):
                    wall, codes = invented(k, rng, rows, i, style)
                    if k in low:
                        codes = [str(rng.choice(["Ww", "Wc", "Wk", "Mk", "Ck", "Sw"])) for _ in codes]
                    bays.append((n * i / m, n * (i + 1) / m, codes, wall))
                if style == "흰 창" and m >= 2 and rows > 5:  # 사이에 낀 구멍 벽돌 계단실
                    i = m // 2
                    s = bays[i][0]
                    bays = [(u * (n - 1.3) / n + (1.3 if j >= i else 0), v * (n - 1.3) / n + (1.3 if j >= i else 0), c, w) for j, (u, v, c, w) in enumerate(bays)]
                    s = bays[i][0] - 1.3
                    bays.append((s, s + 1.3, ["Vw"] * rows, "w"))
                notes.append((k, mid, n, "추정: WM019, WM039의 건물 차례를 옮김. 번지는 맞춰 보지 못함" if k in ROW else f"추정: 칸마다 맞춰 볼 사진이 없음. 거리 사진에서 고른 '{style}' 성격으로 지어냄"))
            if n < 1.5:  # 좁게 꺾인 벽에는 내민 발코니를 두지 않는다
                bays = [(u, v, [("W" if v - u > 1.1 and c[0] in "WE" else "B") + (c[1] if c[1] in "wcykp" else w) for c in codes], w) for u, v, codes, w in bays]
            for u, v, codes, wall in bays:
                column(codes, wall, at, u, v, z0, top, rng)
        else:
            inner(k, a, n, along, out, style)

meshes = modules.build()
index, blob, start = [], [], 0
for (kind, k), (v, i, bar_v, bar_i) in meshes.items():
    index.append({"kind": kind, "k": k, "surfaces": [[len(v), len(i)], [len(bar_v), len(bar_i)]]})
    assert max(len(v), len(bar_v)) < 16384  # facade.gd가 그림으로 바꿔 읽는 한도
    for p, order in ((v, i), (bar_v, bar_i)):  # 자리, 방향, UV, 재질과 색 자리, 색(투명도까지)을 따로 모은다. 게임이 한 번에 읽는다
        blob += [np.concatenate([p[:, 0:3].ravel(), p[:, 3:6].ravel(), p[:, 6:8].ravel(), p[:, 11:13].ravel(), np.c_[p[:, 8:11], np.ones(len(p))].ravel()]).astype("<f2").tobytes(), order.astype("<u2").tobytes()]
open("game/data/facade_mesh.bin", "wb").write(b"".join(blob))
number = {key: i for i, key in enumerate(meshes)}
rows = np.array([(number[t[0], t[1]], t[2] - 90, t[4], -(t[3] - 150), t[5], -t[6], t[7] / modules.W, t[8] / modules.H, *t[9:]) for t in items], "<f4")
rows[np.lexsort((rows[:, 0],))].tofile("game/data/facade.bin")
json.dump({"meshes": index, "items": len(rows)}, open("game/data/facade.json", "w"), separators=(",", ":"))
with open("data/facade_walls.csv", "w", encoding="utf-8-sig", newline="") as f:
    w = csv.writer(f, lineterminator="\n")
    w.writerow(["건물", "가운데_x", "가운데_y", "벽_길이_m", "근거"])
    w.writerows([(k, round(m[0], 1), round(m[1], 1), round(n, 1), why) for k, m, n, why in notes])
total = sum((len(meshes[t[0], t[1]][1]) + len(meshes[t[0], t[1]][3])) // 3 for t in items)
share = lambda s: sum(n for _, _, n, why in notes if why.startswith(s)) / sum(n for _, _, n, _ in notes)
print("칸", len(items), "삼각형", total, "바깥벽", round(sum(n for _, _, n, _ in notes)), "m, 사진에서 읽은 길이", round(share("확인") * 100), "%, 항공사진 추정과 지어낸 것", round(share("추정") * 100), "%")
