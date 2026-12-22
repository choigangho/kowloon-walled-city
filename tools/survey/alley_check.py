"""골목마다 두 도면(1987년 5월판, 1974년 4월판)에서 벽 선 사이의 폭을 재고 모형의 폭과 나란히 적는다.

먼저 centre.py를 돌린 뒤 저장소 맨 위에서 실행한다. 결과: data/alley_check.csv.
폭은 골목을 따라 0.3m마다 잰 값의 중앙값이다. 글자나 계단 선에 걸린 자리는 모형 폭과 0.7m 넘게 달라 빼고, 쓴 자리의 비율을 함께 적는다.
"""
import csv
import json
import math
import sys

import numpy as np
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import unary_union

sys.path[:0] = ["tools/graybox", "tools/survey"]
from sheets import lines, sheet
from zone import buildings, city

inner = unary_union([Polygon(b["poly"]).buffer(0) for b in buildings()])
rest = [Polygon(b["poly"], b["holes"]).buffer(0) for b in city()]
solid = unary_union([inner] + [q for q in rest if q.intersection(inner).area < 0.5 * q.area])
new, old = sheet("survey.png"), sheet("s1974.png")
OLD_SHIFT = (0.05, 0.21)  # centre.py가 구역에서 잰 도면 사이 밀림(동, 북)


def free(at, n):
    cut = LineString([(at[0] - n[0] * 4, at[1] - n[1] * 4), (at[0] + n[0] * 4, at[1] + n[1] * 4)]).difference(solid)
    part = min(getattr(cut, "geoms", [cut]), key=lambda g: g.distance(Point(at)))
    side = [(x - at[0]) * n[0] + (y - at[1]) * n[1] for x, y in part.coords]
    return min(side), max(side)


def width(sample, at, n, lo, hi):
    """모형의 두 벽 가까이에서 선을 하나씩 찾아 그 가운데 사이를 잰다."""
    found = [c for c, w in lines(sample, at, n, lo - 0.9, hi + 0.9) if 0.1 < w < 0.95]
    a = [c for c in found if abs(c - lo) < 0.7]
    b = [c for c in found if abs(c - hi) < 0.7]
    if not a or not b:
        return None
    return min(b, key=lambda c: abs(c - hi)) - min(a, key=lambda c: abs(c - lo))


def ways():
    """처음 구역의 골목 23구간(직선)과 뒤에 넓힌 구역의 골목 가운데 선."""
    for r in csv.DictReader(open("data/alleys.csv", encoding="utf-8-sig")):
        yield r["id"], r["설명"].replace(",", ""), r["폭_중앙값_m"], [(float(r[k + "_x"]), float(r[k + "_y"])) for k in ("시작", "끝")]
    for name, zone in json.load(open("data/alley.json")).items():
        if "첫_번호" in zone:
            for i, (lane, points) in enumerate(zone["lanes"].items()):
                yield f"A{zone['첫_번호'] + i:02d}", f"{name}: {lane}", "", points


rows = []
for key, title, first, points in ways():
    line = LineString(points)
    model, a87, a74, count = [], [], [], 0
    for t in np.arange(0.6, line.length - 0.5, 0.3):
        here, before, after = (line.interpolate(v) for v in (t, max(0, t - 0.6), min(line.length, t + 0.6)))
        at, step = (here.x, here.y), math.dist(before.coords[0], after.coords[0])
        n = (-(after.y - before.y) / step, (after.x - before.x) / step)
        if solid.contains(Point(at)):
            continue
        lo, hi = free(at, n)
        if hi - lo > 5:
            continue
        count += 1
        model.append(hi - lo)
        for out, sample, shift in ((a87, new, (0, 0)), (a74, old, OLD_SHIFT)):
            w = width(sample, (at[0] + shift[0], at[1] + shift[1]), n, lo, hi)
            if w:
                out.append(w)
    mid = lambda v: f"{np.median(v):.2f}" if len(v) >= max(3, count * 0.3) else ""
    rows.append([key, title, first, mid(model), f"{min(model):.2f}" if model else "", mid(a87), mid(a74), count, f"{len(a87) / max(count, 1):.0%}", f"{len(a74) / max(count, 1):.0%}"])
    print(*rows[-1])
with open("data/alley_check.csv", "w", encoding="utf-8") as f:
    f.write("골목,설명,처음_잰_폭_m,모형_폭_m,모형_가장_좁은_곳_m,1987년_폭_m,1974년_폭_m,잰_자리,1987년_쓴_비율,1974년_쓴_비율\n")
    f.writelines(",".join(map(str, r)) + "\n" for r in rows)
