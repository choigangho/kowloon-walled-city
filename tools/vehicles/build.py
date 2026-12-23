"""차를 길바닥에 세운다.

tools/street/build.py 다음에 실행한다(주변 동네를 굽는 단계가 있으면 그 뒤).
입력: data/street.json 과 data/around/*.json 의 "차_자리"([x, y, 방향, 종류]), "차로"({이름: [[x, y], ...]}), "달리는_차"([차로, 처음부터의 거리, 종류])
결과: game/data/vehicles.json
네 바퀴 밑의 길바닥 높이를 충돌 자료(*_collide.bin)에서 찾아 차를 기울인다. 다른 차와 겹치거나 물건에 닿거나 보행 검사가 걷는 길을 막으면 앞뒤로 조금 옮겨 보고, 그래도 안 되면 놓지 않고 알린다.
"""
import json
import math
import sys
from pathlib import Path

import numpy as np
import shapely
from shapely.geometry import LineString, Polygon

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "game/data"
MODELS = json.load(open(ROOT / "game/vehicles/models.json"))
ALIAS = {"car": ["sedan", "hatch", "taxi", "sedan", "taxi_small", "sedan", "hatch"], "lorry": ["lorry_canvas", "lorry_open", "lorry_canvas", "lorry_paper"], "covered": ["lorry_canvas"]}


def ground():
    tris = [np.fromfile(f, "<f4").reshape(-1, 3, 3) for f in sorted(DATA.glob("*_collide.bin")) if f.name not in ("collide.bin", "around_dress_collide.bin")]  # 길가 물건은 차를 놓은 뒤에 놓으므로 지난번 것을 보지 않는다
    t = np.concatenate(tris).astype(float)
    t = np.stack([t[..., 0] + 90, 150 - t[..., 2], t[..., 1]], -1)  # (x, y, 해발)
    shapes = shapely.polygons(t[..., :2])
    return t, shapes, shapely.STRtree(shapes)


T, SHAPES, TREE = ground()
_routes = json.load(open(DATA / "route.json"))["routes"]
PATHS = shapely.union_all([LineString([p[:2] for p in r["pts"]]) for r in _routes if r["kind"] in ("street", "around")]).buffer(0.45)  # 보행 검사가 걷는 길은 비운다


def floor(x, y):
    """그 자리에서 가장 낮은 면의 높이. 길 위의 턱 비탈, 차양, 짐보다 길바닥이 아래에 있다."""
    best = None
    for i in TREE.query(shapely.Point(x, y), "intersects"):
        a, b, c = T[i]
        det = (b[1] - c[1]) * (a[0] - c[0]) + (c[0] - b[0]) * (a[1] - c[1])
        if abs(det) < 1e-9:
            continue
        u = ((b[1] - c[1]) * (x - c[0]) + (c[0] - b[0]) * (y - c[1])) / det
        v = ((c[1] - a[1]) * (x - c[0]) + (a[0] - c[0]) * (y - c[1])) / det
        z = u * a[2] + v * b[2] + (1 - u - v) * c[2]
        best = z if best is None else min(best, z)
    return best


def stand(kind, x, y, turned):
    """네 바퀴가 바닥에 닿게 한 (원점, 앞, 위, 오른쪽)"""
    m = MODELS[kind]
    a = math.radians(turned)
    f, r = np.array([math.cos(a), math.sin(a)]), np.array([math.sin(a), -math.cos(a)])
    o = np.array([x, y]) - f * (m["front"] + m["rear"]) / 2  # 자리는 차의 가운데, 원점은 두 축의 가운데
    z = {}
    for e in (1, -1):
        for s in (1, -1):
            p = o + f * e * m["base"] / 2 + r * s * m["track"] / 2
            z[e, s] = floor(*p)
    if None in z.values():
        return None
    rise = (z[1, 1] + z[1, -1] - z[-1, 1] - z[-1, -1]) / 2 / m["base"]
    lean = (z[1, 1] + z[-1, 1] - z[1, -1] - z[-1, -1]) / 2 / m["track"]
    ahead = np.array([*f, rise])
    ahead /= np.linalg.norm(ahead)
    right = np.array([*r, lean])
    right -= ahead * right.dot(ahead)
    right /= np.linalg.norm(right)
    return np.array([*o, sum(z.values()) / 4]), ahead, np.cross(right, ahead), right


def print_of(kind, o, ahead, right, grow=0.0):
    m = MODELS[kind]
    f, r = ahead[:2], right[:2]
    return Polygon([o[:2] + f * e + r * s * (m["half"] + grow) for e, s in ((m["front"] + grow, 1), (m["front"] + grow, -1), (m["rear"] - grow, -1), (m["rear"] - grow, 1))])


def blocked(kind, o, ahead, up, right):
    """차 상자 안에 길바닥이 아닌 충돌 면(가로등, 턱 위 물건, 벽)이 들어오는지"""
    m = MODELS[kind]
    zone = print_of(kind, o, ahead, right)
    for i in TREE.query(zone.buffer(0.3), "intersects"):
        local = (T[i] - o) @ np.stack([ahead, up, right], 1)
        n = 12
        w = [(p / n, q / n, 1 - (p + q) / n) for p in range(n + 1) for q in range(n + 1 - p)]
        q = np.array(w) @ local
        if ((q[:, 0] > m["rear"]) & (q[:, 0] < m["front"]) & (abs(q[:, 2]) < m["half"]) & (q[:, 1] > 0.35) & (q[:, 1] < 1.8)).any():
            return True
    return False


godot = lambda p: [float(p[0]), float(p[2]), -float(p[1])]
cars, taken, lanes, count, skipped = [], [], {}, {}, []
sources = [ROOT / "data/street.json", *sorted((ROOT / "data/around").glob("*.json"))]


STEPS = [e * k / 4 for k in range(11) for e in ((1, -1) if k else (1,))]  # 겹치거나 막으면 앞뒤로 2.5m까지 옮겨 본다


def put(where, x, y, turned, kind, extra=None):
    n = count[kind] = count.get(kind, -1) + 1
    kind = ALIAS[kind][n % len(ALIAS[kind])] if kind in ALIAS else kind
    spot = f"{where} {kind} ({x:.1f}, {y:.1f})"
    if kind not in MODELS:
        sys.exit(f"모르는 차 종류: {spot}")
    a = math.radians(turned)
    for step in STEPS:
        pose = stand(kind, x + math.cos(a) * step, y + math.sin(a) * step, turned)
        shape = pose and print_of(kind, pose[0], pose[1], pose[3])
        why = "길바닥 없음" if pose is None else "다른 차와 겹침" if any(shape.intersects(q) for q in taken) else "걷는 길을 막음" if shape.intersects(PATHS) else "물건에 닿음" if blocked(kind, *pose) else None
        first = why if step == 0 else first
        if why is None:
            break
    else:
        return skipped.append(f"{first}: {spot}")
    taken.append(shape)
    if extra:
        extra["along"] = round(extra["along"] + step, 2)
    o, ahead, up, right = pose
    at = [*(np.array(godot(o)) + (-90, 0, 150)), *godot(right), *godot(up), *godot(-ahead)]  # x축은 오른쪽, z축은 뒤쪽
    i = len(cars)
    color = sum(c["kind"] == kind for c in cars)
    cars.append({"kind": kind, "color": color, "plate": i * 7, "at": [round(float(v), 5) for v in at], **(extra or {})})


for source in sources:
    conf = json.load(open(source))
    for name, line in conf.get("차로", {}).items():
        q = LineString(line).segmentize(2.0)
        z = [floor(x, y) for x, y in q.coords]
        if None in z:
            skipped.append(f"길바닥이 없는 곳을 지나는 차로: {name}")
        lanes[name] = [[round(v, 3) for v in np.array(godot((x, y, h))) + (-90, 0, 150)] for (x, y), h in zip(q.coords, z) if h is not None]
    for x, y, turned, kind in conf.get("차_자리", []):
        put(source.stem, x, y, turned, kind)
    for name, along, kind in conf.get("달리는_차", []):
        line = LineString(conf["차로"][name])
        a, p, b = (line.interpolate(along + e) for e in (-1.5, 0, 1.5))
        put(source.stem, p.x, p.y, math.degrees(math.atan2(b.y - a.y, b.x - a.x)), kind, {"lane": name, "along": along})
json.dump({"cars": cars, "lanes": lanes}, open(DATA / "vehicles.json", "w"), ensure_ascii=False)
kinds = {k: sum(c["kind"] == k for c in cars) for k in MODELS}
print("차", len(cars), kinds, "차로", len(lanes))
print(*skipped, sep="\n")
