"""건물 윤곽을 읽는다. 측량도에서 처음 뽑은 값은 data/zone.json과 city.json에 그대로 두고 두 단계로 고친다.

1. data/edge_offsets.csv, city_offsets.csv: 벽을 도면 선의 가운데로 옮긴다(tools/survey/centre.py가 잼).
2. data/corrections.csv: 다른 자료와 비교해 손으로 고친 꼭짓점. 1번보다 먼저다. 좌표가 빈 줄은 건물이 아니어서 뺀 칸이다.
"""
import csv
import json
import math

from shapely.geometry import LineString, Polygon
from shapely.ops import unary_union


def _shift(poly, moves):
    """변마다 바깥으로 옮기고 이웃한 변이 만나는 곳을 새 꼭짓점으로 삼는다."""
    n = len(poly)
    area = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(poly, poly[1:] + poly[:1]))
    side = 1 if area > 0 else -1
    lines = []
    for i, (p, q) in enumerate(zip(poly, poly[1:] + poly[:1])):
        length = math.dist(p, q) or 1
        d = ((q[0] - p[0]) / length, (q[1] - p[1]) / length)
        m = moves.get(i, 0.0)
        lines.append(((p[0] + d[1] * side * m, p[1] - d[0] * side * m), d, (d[1] * side * m, -d[0] * side * m)))
    out = []
    for i in range(n):
        (a, d, u), (b, e, v) = lines[i - 1], lines[i]
        cross = d[0] * e[1] - d[1] * e[0]
        if abs(cross) < 0.3:  # 거의 나란한 두 변
            out.append([poly[i][0] + (u[0] + v[0]) / 2, poly[i][1] + (u[1] + v[1]) / 2])
            continue
        t = ((b[0] - a[0]) * e[1] - (b[1] - a[1]) * e[0]) / cross
        out.append([a[0] + d[0] * t, a[1] + d[1] * t])
    return out


def _moves(path):
    moves = {}
    for r in csv.DictReader(open(path, encoding="utf-8")):
        moves.setdefault(r["건물"], {})[int(r["변"])] = float(r["옮길_거리_m"])
    return moves


def _corrections():
    return list(csv.DictReader(open("data/corrections.csv", encoding="utf-8")))


def _correct(first, shapes, rows):
    """손으로 고친 꼭짓점을 넣는다. first는 처음 윤곽, shapes는 벽을 옮긴 윤곽이고 꼭짓점 순서가 같다."""
    for r in rows:
        if r["건물"] not in first or not r["원래_x"]:
            continue
        old, new = (float(r["원래_x"]), float(r["원래_y"])), [float(r["고친_x"]), float(r["고친_y"])]
        near = [i for i, p in enumerate(first[r["건물"]]) if math.dist(p, old) < 0.15]
        assert near, ("고칠 꼭짓점을 찾지 못함", r)
        for i in near:
            shapes[r["건물"]][i] = new


def city():
    """구역 밖까지 포함한 성채 전체 건물. 짧은 변이 뒤집히는 등 모양이 망가지면 처음 윤곽을 쓴다."""
    out = json.load(open("data/city.json"))["buildings"]
    moves = _moves("data/city_offsets.csv")
    before = {b["id"]: b["poly"] for b in out}
    for b in out:
        poly = _shift(b["poly"], moves.get(b["id"], {}))
        shape, first = Polygon(poly), Polygon(b["poly"]).buffer(0)
        if shape.is_valid and shape.symmetric_difference(first).area < 0.25 * first.length:
            b["poly"] = poly
        else:
            print("처음 윤곽을 그대로 씀", b["id"])
            b["poly"] = list(b["poly"])
    _correct(before, {b["id"]: b["poly"] for b in out}, _corrections())
    return _passages(out)


def _passages(cells):
    """건물 밑을 지나는 통로를 도려낸다. 잘려 나간 조각은 맨 뒤에 붙여 앞 건물의 순서(높이 추정에 씀)를 지킨다."""
    extra = []
    for zone in json.load(open("data/alley.json")).values():
        for way in zone.get("passages", []):
            hole = LineString(way["선"]).buffer(way["폭"] / 2, cap_style="flat")
            for b in cells:
                if b["id"] not in way["건물"]:
                    continue
                shape = Polygon(b["poly"], b["holes"]).buffer(0).difference(hole)
                pieces = sorted((g for g in getattr(shape, "geoms", [shape]) if g.area > 1.5), key=lambda g: -g.area)
                b["poly"] = [list(p) for p in pieces[0].exterior.coords[:-1]]
                for i, g in enumerate(pieces[1:]):
                    extra.append({**b, "id": f"{b['id']}{'abc'[i]}", "area": g.area, "x": g.centroid.x, "y": g.centroid.y, "poly": [list(p) for p in g.exterior.coords[:-1]]})
    return cells + extra


def buildings():
    zone = json.load(open("data/zone.json"))["buildings"]
    first = {b["id"]: b["poly"] for b in zone}
    moves = _moves("data/edge_offsets.csv")
    shapes = {k: _shift(p, moves.get(k, {})) for k, p in first.items()}
    _correct(first, shapes, _corrections())
    for b in zone:
        b["poly"] = shapes[b["id"]]
    return zone + promoted()


def promoted():
    """계단실까지 만드는 구역 밖 건물(data/promote.json)."""
    cells = {b["id"]: b for b in city()}
    out = []
    for r in json.load(open("data/promote.json"))["건물"]:
        if "칸" not in r:
            continue
        cell = cells[r["칸"]]
        shape = Polygon(cell["poly"], cell["holes"]).buffer(0)
        if "자르기" in r:
            shape = shape.intersection(Polygon(r["자르기"]))
        if "빼기" in r:
            shape = shape.difference(Polygon(r["빼기"]))
        shape = max(getattr(shape, "geoms", [shape]), key=lambda g: g.area)
        out.append({"id": r["id"], "no": r["이름"], "floors": cell["floors"], "poly": [list(p) for p in shape.exterior.coords[:-1]]})
    return out


def dropped():
    """건물이 아니어서 뺀 칸의 이름. 그 자리는 길이 된다."""
    return {r["건물"] for r in _corrections() if not r["원래_x"]}


def special():
    """tools/yamen이 따로 만드는 곳(옛 관아와 학교, 天后廟)과 건물이 아니어서 뺀 칸의 이름, 따로 만드는 터."""
    names, yards = dropped(), []
    for name in ("yamen", "temple"):
        c = json.load(open(f"data/{name}.json"))
        (x, y), (e, n) = c["원점"], c["동쪽_방향"]
        names |= set(c["대신하는_칸"])
        yards.append(Polygon([(x + e * u - n * v, y + n * u + e * v) for u, v in c["터"]]).buffer(0))
    return names, unary_union(yards)
