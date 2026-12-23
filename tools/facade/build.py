"""성채 바깥으로 보이는 외벽의 2층 이상을 만든다. tools/graybox/plan.py 다음에 실행한다.

입력: tools/graybox/work/rooms.json(건물 모양과 높이), data/facade.csv(사진에서 읽은 칸)
결과: game/data/facade_mesh.bin, facade.bin, facade.json, data/facade_walls.csv(벽마다 쓴 근거)
칸 글자는 modules.py, 색 글자는 아래 COLORS. 사진이 없는 벽은 건물마다 성격을 하나 정해 지어낸다(추정).
x는 동쪽, y는 북쪽(m).
"""
import csv
import json
import math

import numpy as np
from shapely import from_wkt
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import unary_union

import modules

SHOP = 3.2  # 이 높이 아래는 1층 가게라 비워 둔다
STOREY = 2.6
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
ROW = {"I6-05": "흰 창", "I6-03": "흰 창", "I6-01": "흰 창", "B147": "초록 철창", "B148": "초록 철창", "B149": "갈색 철창", "B151": "갈색 철창", "B67": "초록 철창", "B68": "초록 철창", "B69": "초록 철창", "B156": "크림 창"}
# 東頭村道에서 꼭대기에 초록 철창이 있는 흰 건물(GW22836). 자리는 추정
NORTH = {"B122": "흰 창", "D7-04": "흰 창"}
items, notes = [], []


def seeded(key):
    return np.random.default_rng(sum((i + 3) * ord(c) * 37 for i, c in enumerate(key)))


def put(kind, color, wall, a, u, v, z0, h, rng):
    """벽 a→의 u~v 구간, 바닥 해발 z0, 높이 h 에 칸 하나"""
    count = modules.KINDS[kind][1]
    k = int(rng.integers(count))
    paint = color
    if kind in "WESBVAM":  # 이 칸들의 글자는 벽 색이고 창틀 색은 따로 고른다
        wall, paint = color, str(rng.choice(list("gtkbn"), p=[0.34, 0.22, 0.2, 0.12, 0.12]))
    (x, y), (dx, dy) = a
    m = (u + v) / 2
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


ex = outer if outer.geom_type == "Polygon" else max(outer.geoms, key=lambda g: g.area)
hull = whole if whole.geom_type == "Polygon" else max(whole.geoms, key=lambda g: g.area)
for k in B:
    rng = seeded(k)
    style = {**ROW, **NORTH}.get(k) or str(rng.choice(list(STYLE), p=[0.27, 0.23, 0.2, 0.15, 0.15]))
    ring = ex if k in tall else hull
    near = B[k]["poly"].distance(ring.exterior)
    if near > 18:
        continue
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
                notes.append((k, mid, n, "추정: WM019, WM039의 건물 차례를 옮김. 번지는 맞춰 보지 못함" if k in ROW else "추정: GW22836의 흰 건물로 보고 옮김" if k in NORTH else f"추정: 칸마다 맞춰 볼 사진이 없음. 거리 사진에서 고른 '{style}' 성격으로 지어냄"))
            if n < 1.5:  # 좁게 꺾인 벽에는 내민 발코니를 두지 않는다
                bays = [(u, v, [("W" if v - u > 1.1 and c[0] in "WE" else "B") + (c[1] if c[1] in "wcykp" else w) for c in codes], w) for u, v, codes, w in bays]
            for u, v, codes, wall in bays:
                column(codes, wall, at, u, v, z0, top, rng)
        elif k in tall:  # 옆 건물보다 높이 솟은 벽: 작은 창이 드문드문 난 민벽(fl_d987365f의 옆면)
            beside = -99.0
            for t in (0.2, 0.5, 0.8):
                for s in (0.4, 1.5, 2.8):
                    p = Point(a[0] + along[0] * n * t + out[0] * s, a[1] + along[1] * n * t + out[1] * s)
                    beside = max([beside] + [B[o]["top"] for o in B if o != k and B[o]["poly"].distance(p) < 0.05])
            if beside < 0:
                continue  # 골목 쪽은 tools/alley 와 그림 외벽이 맡는다
            rows = int((top - beside - 0.6) / STOREY)
            if rows < 1 or n < 1.0:
                continue
            wall = {"흰 창": "w", "크림 창": "c"}.get(style, "c" if rng.random() < 0.5 else "k")
            for q in photo:
                if q["mid"].distance(B[k]["poly"]) < 1.2:
                    wall = q["wall"] if q["wall"] != "w" else "c"
            m = max(1, round(n / 3.2))
            for i in range(m):
                codes = [str(rng.choice(["S", "S", "B"])) + wall] * rows
                column(codes, wall, at, n * i / m, n * (i + 1) / m, top - rows * STOREY, top, rng)

meshes = modules.build()
index, blob, start = [], [], 0
for (kind, k), (v, i) in meshes.items():
    index.append({"kind": kind, "k": k, "vertices": len(v), "indices": len(i)})
    assert len(v) < 65536
    blob += [v.astype("<f2").tobytes(), i.astype("<u2").tobytes()]
open("game/data/facade_mesh.bin", "wb").write(b"".join(blob))
number = {key: i for i, key in enumerate(meshes)}
rows = np.array([(number[t[0], t[1]], t[2] - 90, t[4], -(t[3] - 150), t[5], -t[6], t[7] / modules.W, t[8] / modules.H, *t[9:]) for t in items], "<f4")
rows[np.lexsort((rows[:, 0],))].tofile("game/data/facade.bin")
json.dump({"meshes": index, "items": len(rows)}, open("game/data/facade.json", "w"), separators=(",", ":"))
with open("data/facade_walls.csv", "w", encoding="utf-8-sig", newline="") as f:
    w = csv.writer(f, lineterminator="\n")
    w.writerow(["건물", "가운데_x", "가운데_y", "벽_길이_m", "근거"])
    w.writerows([(k, round(m[0], 1), round(m[1], 1), round(n, 1), why) for k, m, n, why in notes])
total = sum(len(meshes[t[0], t[1]][1]) // 3 for t in items)
share = lambda s: sum(n for _, _, n, why in notes if why.startswith(s)) / sum(n for _, _, n, _ in notes)
print("칸", len(items), "삼각형", total, "바깥벽", round(sum(n for _, _, n, _ in notes)), "m, 사진에서 읽은 길이", round(share("확인") * 100), "%, 항공사진 추정과 지어낸 것", round(share("추정") * 100), "%")
