"""건물 안에 계단실이 들어갈 자리를 찾는다. plan.py와 assign.py가 같이 쓴다."""
import math

import numpy as np
import shapely

LENGTH = 3.0  # 계단실 길이. plan.py의 SL


def fit(shape, near, width, spare=False):
    """계단실(길이 3m)과 그 앞 층계참이 들어가는 자리 가운데 near에서 가장 가까운 곳. 없으면 None.

    spare가 참이면 near에서 2.5m 안쪽 차이까지는 남는 방이 넓은 자리를 고른다."""
    inside = shape.buffer(-0.15)
    if inside.is_empty:
        return None
    c = list(shape.minimum_rotated_rectangle.exterior.coords)
    first = math.degrees(math.atan2(c[1][1] - c[0][1], c[1][0] - c[0][0]))
    x0, y0, x1, y1 = shape.bounds
    xs, ys = [v.ravel() for v in np.meshgrid(np.arange(x0, x1, 0.3), np.arange(y0, y1, 0.3), indexing="ij")]
    far = np.hypot(xs - near[0], ys - near[1])
    shapely.prepare(inside)
    best, found = None, []
    for angle in (first, first + 90, first + 180, first + 270):
        ca, sa = math.cos(math.radians(angle)), math.sin(math.radians(angle))
        sx, sy = xs - ca * (LENGTH / 2 + 0.55), ys - sa * (LENGTH / 2 + 0.55)
        corners = [(-LENGTH / 2, -width / 2), (LENGTH / 2, -width / 2), (LENGTH / 2, width / 2), (-LENGTH / 2, width / 2), (-LENGTH / 2, -width / 2)]
        ring = np.stack([np.stack([xs + u * ca - v * sa, ys + u * sa + v * ca], -1) for u, v in corners], 1)
        ok = shapely.contains(inside, shapely.polygons(ring)) & shapely.contains(inside, shapely.buffer(shapely.points(sx, sy), 0.5))
        if not ok.any():
            continue
        if spare:
            for i in np.flatnonzero(ok):
                found.append((far[i], angle, xs[i], ys[i], sx[i], sy[i]))
            continue
        i = int(np.argmin(np.where(ok, far, 1e9)))
        if best is None or far[i] < best[0]:
            best = (float(far[i]), angle, float(xs[i]), float(ys[i]), np.array([sx[i], sy[i]]))
    if found:
        table = np.array(found)
        table = table[table[:, 0] <= table[:, 0].min() + 2.5]
        turn = np.radians(table[:, 1])
        ca, sa = np.cos(turn), np.sin(turn)
        front = -LENGTH / 2 - 1.12  # 층계참까지
        taken = np.stack([np.stack([table[:, 2] + u * ca - v * sa, table[:, 3] + u * sa + v * ca], -1) for u, v in ((front, -width / 2), (LENGTH / 2, -width / 2), (LENGTH / 2, width / 2), (front, width / 2), (front, -width / 2))], 1)
        left = shapely.buffer(shapely.difference(inside, shapely.buffer(shapely.polygons(taken), 0.12, join_style="mitre")), -0.55)
        i = int(np.argmin(table[:, 0] - 0.5 * shapely.area(left)))
        far, angle, x, y, sx, sy = map(float, table[i])
        best = (far, angle, x, y, np.array([sx, sy]))
    return best
