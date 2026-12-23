"""건물 안에 계단실이 들어갈 자리를 찾는다. plan.py와 assign.py가 같이 쓴다."""
import math

import numpy as np
import shapely

LENGTH = 3.0  # 계단실 길이. plan.py의 SL


def fit(shape, near, width, spare=False, street=None):
    """계단실(길이 3m)과 그 앞 층계참이 들어가는 자리 가운데 near에서 가장 가까운 곳. 없으면 None.

    spare가 참이면 near에서 2.5m(없으면 4.5m) 안쪽 차이까지는, 층계참에서 바로 문을 낼 수 있고 남는 방이 넓은 자리를 고른다."""
    inside = shape.buffer(-0.15)
    # street(골목에 닿은 벽)가 있으면 층계참이 거기서 1.3m 넘게 들어간 자리를 먼저 고른다. 문 앞 경사로를 놓을 길이가 생긴다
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
        if street is not None:
            deep = np.minimum(shapely.distance(street, shapely.points(table[:, 4], table[:, 5])), 1.3)
            table = table[deep >= deep.max() - 0.05]
        table = table[table[:, 0] <= table[:, 0].min() + 4.5]
        turn = np.radians(table[:, 1])
        ca, sa = np.cos(turn), np.sin(turn)
        front, back = -LENGTH / 2 - 1.12, -LENGTH / 2 + 0.75  # 층계참의 앞과 뒤
        box = lambda u0, u1: shapely.polygons(np.stack([np.stack([table[:, 2] + u * ca - v * sa, table[:, 3] + u * sa + v * ca], -1) for u, v in ((u0, -width / 2), (u1, -width / 2), (u1, width / 2), (u0, width / 2), (u0, -width / 2))], 1))
        left = shapely.buffer(shapely.difference(inside, shapely.buffer(box(front, LENGTH / 2), 0.12, join_style="mitre")), -0.5, join_style="mitre")
        landing = box(front, back)
        score = table[:, 0] - 0.5 * shapely.area(left) + 100 * (table[:, 0] > table[:, 0].min() + 2.5)
        i = None
        for j in np.argsort(score):  # 층계참에서 남은 방으로 문을 낼 수 있는 자리. 없으면 남는 방만 본다
            for g in getattr(left[j], "geoms", [left[j]]):
                if g.area > 0.3 and landing[j].exterior.intersection(g.buffer(0.68, join_style="mitre")).length > 1.1:
                    i = int(j)
                    break
            if i is not None:
                break
        if i is None:
            i = int(np.argmin(score))
        far, angle, x, y, sx, sy = map(float, table[i])
        best = (far, angle, x, y, np.array([sx, sy]))
    return best
