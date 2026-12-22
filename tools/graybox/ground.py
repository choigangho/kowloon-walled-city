"""1961년 측량도의 표고점을 이어 땅의 해발 높이를 구한다. 표고점 사이의 값은 추정이다."""
import csv
import numpy as np
from scipy.interpolate import RBFInterpolator

_points = np.array([(float(r["x"]), float(r["y"]), float(r["높이_m"])) for r in csv.DictReader(open("data/ground_points.csv", encoding="utf-8-sig"))])
_x, _y = np.arange(-5, 306.0), np.arange(10, 291.0)
_grid = np.stack(np.meshgrid(_x, _y, indexing="ij"), -1).reshape(-1, 2)
_z = RBFInterpolator(_points[:, :2], _points[:, 2], kernel="linear", smoothing=2, degree=1)(_grid).reshape(len(_x), len(_y))


def gr(points):
    """점 여러 개의 해발. 1m 격자로 옮겨 둔 값을 읽는다."""
    q = np.asarray(points, float).reshape(-1, 2) - (-5, 10)
    i = np.clip(q.astype(int), 0, (len(_x) - 2, len(_y) - 2))
    u, v = (q - i).T
    i, j = i.T
    return _z[i, j] * (1 - u) * (1 - v) + _z[i + 1, j] * u * (1 - v) + _z[i, j + 1] * (1 - u) * v + _z[i + 1, j + 1] * u * v


def g1(point):
    return float(gr([point])[0])
