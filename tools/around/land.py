"""성채와 주변 동네가 함께 쓰는 땅 높이 g(x, y). 이음매가 맞도록 바깥은 모두 이 함수로 잰다.

성채 둘레(HULL) 안은 tools/graybox/ground.py의 값(1961년 표고점) 그대로다. 밖은 거기에
data/ground_points_around.csv(1987년 측량도의 표고점)를 더해 다시 잇고, 둘레에서 25m에 걸쳐 섞는다.
표고점 사이의 값은 추정이다. 산과 깎은 비탈처럼 가파른 곳은 동네마다 따로 만들고 경계에서만 g에 맞춘다.
"""
import csv
import glob
import json
import sys

import numpy as np
import shapely
from scipy.interpolate import RBFInterpolator
from shapely.geometry import Polygon
from shapely.ops import unary_union

sys.path.insert(0, "tools/graybox")
from ground import _points, g1, gr  # noqa: E402

HULL = Polygon(json.load(open("data/street.json"))["땅_둘레"])
X0, Y0, X1, Y1, STEP = -360, -320, 660, 560, 2.0


def _grid():
    more = [[float(r["x"]), float(r["y"]), float(r["높이_m"])] for r in csv.DictReader(open("data/ground_points_around.csv", encoding="utf-8-sig"))]
    known = np.array([*_points, *more])
    known = known[np.unique(known[:, :2], axis=0, return_index=True)[1]]
    fit = RBFInterpolator(known[:, :2], known[:, 2], kernel="linear", smoothing=2, degree=0)
    x, y = np.arange(X0, X1 + STEP, STEP), np.arange(Y0, Y1 + STEP, STEP)
    p = np.stack(np.meshgrid(x, y, indexing="ij"), -1).reshape(-1, 2)
    spot = shapely.points(p)
    near = shapely.get_coordinates(shapely.shortest_line(HULL, spot)).reshape(-1, 2, 2)[:, 0]
    s = np.clip(shapely.distance(HULL, spot) / 25, 0, 1)
    s = s * s * (3 - 2 * s)
    z = fit(p) + (gr(near) - fit(near)) * (1 - s)
    return z.reshape(len(x), len(y))


_z = _grid()
shapely.prepare(HULL)


def g(x, y):
    """해발 m"""
    if HULL.contains(shapely.Point(x, y)):
        return g1((x, y))
    u, v = (min(max(x, X0), X1 - 1e-6) - X0) / STEP, (min(max(y, Y0), Y1 - 1e-6) - Y0) / STEP
    i, j = int(u), int(v)
    u, v = u - i, v - j
    return float(_z[i, j] * (1 - u) * (1 - v) + _z[i + 1, j] * u * (1 - v) + _z[i, j + 1] * (1 - u) * v + _z[i + 1, j + 1] * u * v)


def given():
    """주변 동네가 땅까지 만들겠다고 적은 자리(data/around/*.json의 "땅")를 모은 것"""
    return unary_union([Polygon(q).buffer(0) for f in sorted(glob.glob("data/around/*.json")) for q in json.load(open(f)).get("땅", [])])
