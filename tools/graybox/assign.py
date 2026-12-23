"""겉모습만 있는 건물마다 계단실 자리를 정해 data/promote.json에 더한다. 이미 있는 건물(손으로 정한 것)은 건드리지 않는다.

자리의 근거는 1980년대 골목 지도의 표시(data/map_marks.csv)다.
  지도 점     건물 안에 계단 점이 있다
  지도 입구   점은 없고 입구 세모가 붙어 있다. 입구에서 가까운 곳에 둔다
  추정        표시가 없다. 골목이나 도로에 가까운 곳에 둔다
계단실이 들어가지 않는 작은 건물은 옆 건물의 계단을 같이 쓴다(함께). 그런 건물이 있었다는 것은 docs/research.md 3절에 있다.
"""
import csv
import json
import sys

from shapely.geometry import Point, Polygon
from shapely.ops import unary_union

sys.path.insert(0, "tools/graybox")
from shaft import fit  # noqa: E402
from zone import buildings, city, special  # noqa: E402

FIRST = 200  # 이 번호부터 자동으로 정한 건물
NARROW, NORMAL = 1.35, 1.7
# 4.5㎡보다 작은 칸은 방이 들어가지 않아 그대로 둔다
SKIP = {"H5-03", "H6-16", "F6-03", "E7-07W"}  # 공중변소 두 곳, 한 층짜리 띠, 담

# 땅과 층 높이가 어긋나 문 앞 경사로가 길어야 하는 건물. 계단을 골목에서 더 들여 놓는다
DEEP = {"B37", "B38", "B46", "G9-16", "H9-02", "E8-01", "G7-09", "A6-01", "H6-11", "G5-14", "H5-04", "C4-08", "D4-03", "D4-05", "F4-08", "F4-15", "G4-06", "A6-06"}

path = "data/promote.json"


def save():
    """건물 하나를 한 줄에 적는다."""
    lines = ",\n".join("  " + json.dumps(r, ensure_ascii=False) for r in data["건물"])
    open(path, "w").write('{\n "설명": ' + json.dumps(data["설명"], ensure_ascii=False) + ',\n "건물": [\n' + lines + "\n ]\n}\n")


data = json.load(open(path))
keep = [r for r in data["건물"] if int(r["id"][1:]) < FIRST and not r.get("자동")]
data["건물"] = keep
save()
used = {r["칸"] for r in keep if "칸" in r}
site, _ = special()
marks = {}
for r in csv.DictReader(open("data/map_marks.csv", encoding="utf-8-sig")):
    marks.setdefault(r["종류"], []).append((float(r["x"]), float(r["y"])))
shapes = {b["id"]: Polygon(b["poly"]).buffer(0) for b in buildings()}
stairs = {r["id"] for r in keep if "계단" in r} | ({k.split(":")[1] for k in json.load(open("data/stair_dots.json"))} - {"B22"} | {"B24"}) & set(shapes)
todo = [(k, None, p) for k, p in shapes.items() if k not in stairs]
number = FIRST
for b in city():
    p = Polygon(b["poly"], b["holes"]).buffer(0)
    p = max(getattr(p, "geoms", [p]), key=lambda g: g.area)
    if b["id"] in site | used | SKIP or b["floors"][1] < 2 or p.area < 4.5 or p.intersection(unary_union(list(shapes.values()))).area > 0.5 * p.area:
        continue
    todo.append((f"B{number}", b["id"], p))
    number += 1
every = {**shapes, **{k: p for k, _, p in todo}}
owner = {m: min(every, key=lambda k: every[k].distance(Point(m))) for m in marks["세모"]}
new, small = [], []
cell_of = {k: cell for k, cell, _ in todo}
for k, cell, p in todo:
    row = {"id": k, **({"칸": cell} if cell else {}), "이름": cell or k, "자동": True, "높이": "칸"}
    dots = [m for m in marks["점"] if p.contains(Point(m))]
    doors = [m for m in marks["세모"] if owner[m] == k]
    if dots:
        near, why = max(dots, key=lambda m: p.exterior.distance(Point(m))), "지도 점"
    elif doors:
        near, why = min(doors, key=lambda m: p.distance(Point(m))), "지도 입구"
    else:
        open_side = p.exterior.difference(unary_union([q for j, q in every.items() if j != k and q.distance(p) < 0.5]).buffer(0.45))
        sides = [g for g in getattr(open_side, "geoms", [open_side]) if g.length > 0.5]
        near = max(sides, key=lambda g: g.length).interpolate(0.5, normalized=True) if sides else p.representative_point()
        near, why = near.coords[0], "추정"
    width = next((w for w in ((NORMAL, NARROW) if p.area >= 45 else (NARROW,)) if p.area >= 16 and fit(p, near, w, True)), None)
    if width is None:
        small.append((k, row, p, why))
        continue
    row |= {"계단": [round(v, 1) for v in near], "폭": width, "근거": why}
    if (cell or k) in DEEP:
        row["깊게"] = True
    if p.area >= 55:
        row["복도"] = True
    if not cell:
        row.pop("높이")
    new.append(row)
    stairs.add(k)
joined = set(stairs)
while small:  # 계단이 있는 건물에 붙은 것부터 잇고, 이어진 건물에 다시 그 옆 건물을 잇는다
    again = []
    for k, row, p, _ in small:
        touch = {h: every[h].buffer(0.5).intersection(p).area for h in joined if every[h].distance(p) < 0.45}
        hosts = sorted((h for h in touch if touch[h] > 0.5), key=lambda h: (h not in stairs, -touch[h]))
        if not cell_of[k]:
            row.pop("높이", None)
        if hosts:
            new.append(row | {"함께": hosts[:4], "근거": "추정: 옆 건물 계단을 같이 씀"})
        else:
            again.append((k, row, p, _))
    joined |= {r["id"] for r in new}
    if len(again) == len(small):
        break
    small = again
new += [row | {"근거": "이어질 건물이 없음"} for _, row, _, _ in small]
data["건물"] = keep + [r for r in new if "계단" in r or r.get("함께")]
save()
left = [r for r in new if "계단" not in r and not r.get("함께")]
count = {}
for r in new:
    count[r["근거"]] = count.get(r["근거"], 0) + 1
print("더한 건물", len(new), count, "좁은 계단", sum(r.get("폭") == NARROW for r in new), "못 넣음", [(r["이름"]) for r in left])
