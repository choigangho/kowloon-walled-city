"""높이가 같은 옥상 사이의 좁은 틈에 널을 걸칠 자리와, 한 층 높은 옥상에 사다리를 세울 자리를 고른다. tools/graybox/plan.py가 불러 쓴다.

옥상에서 한 걸음에, 또는 사다리로 옆 건물로 넘어갔다는 것은 글로 확인(docs/research.md), 자리와 모양은 추정이다.
"""
import math

import numpy as np
import shapely
from shapely.geometry import Point, Polygon

GAP = 1.8  # 널을 걸치는 틈의 가장 긴 길이(m)
WIDE = 0.98  # tools/props/roof.py의 plank_bridge 폭
REST = 0.4  # 널이 옥상 바닥에 얹히는 길이. 난간 두께 0.12m를 지난다


def strip(p, q, before, after, wide):
    """p에서 q로 가는 곧은 띠. 앞뒤로 before, after만큼 더 나간다."""
    n = math.dist(p, q)
    a = ((q[0] - p[0]) / n, (q[1] - p[1]) / n)
    at = lambda u, v: (p[0] + a[0] * u - a[1] * v, p[1] + a[1] * u + a[0] * v)
    return Polygon([at(-before, -wide / 2), at(n + after, -wide / 2), at(n + after, wide / 2), at(-before, wide / 2)])


def crossings(roofs, stairs, higher):
    """roofs는 rooms.json의 옥상 목록에 모양(shape)을 더한 것, stairs는 계단실과 나온 자리, higher(층)은 그보다 높은 건물 전부."""
    out = []
    tree = shapely.STRtree([r["shape"] for r in roofs])
    for i, one in enumerate(roofs):
        for j in sorted(tree.query(one["shape"], predicate="dwithin", distance=GAP)):
            two = roofs[j]
            if j <= i or one["level"] != two["level"]:
                continue
            ring = one["shape"].exterior
            best = None
            for s in np.arange(0, ring.length, 0.25):
                p = ring.interpolate(s)
                q = shapely.shortest_line(p, two["shape"]).coords[1]
                p = p.coords[0]
                gap = math.dist(p, q)
                if not 0.15 < gap <= GAP or best and gap >= best[0]:
                    continue
                here, there = strip(q, p, -gap, 1.0, 1.1), strip(p, q, -gap, 1.0, 1.1)
                if one["shape"].intersection(here).area < here.area * 0.97 or two["shape"].intersection(there).area < there.area * 0.97:
                    continue
                if strip(p, q, 1.0, 1.0, 1.3).intersects(stairs) or strip(p, q, 0, 0, 1.2).intersects(higher(one["level"])):
                    continue
                best = (gap, p, q)
            if best:
                gap, p, q = best
                out.append({"a": i, "b": int(j), "z": one["z"], "from": [round(v, 3) for v in p], "to": [round(v, 3) for v in q], "gap": round(gap, 3)})
    return out


def ladders(roofs, stairs):
    """맞붙은 옥상 가운데 한 층 높은 쪽 벽에 사다리를 세울 자리. from은 아래 옥상 쪽 벽 밑, to는 벽 안쪽으로 1m 들어간 점이다."""
    out = []
    tree = shapely.STRtree([r["shape"] for r in roofs])
    for i, low in enumerate(roofs):
        for j in sorted(tree.query(low["shape"], predicate="dwithin", distance=0.13)):
            high = roofs[j]
            if high["level"] - low["level"] != 1:
                continue
            ring = high["shape"].exterior
            spots = []
            for a, b in zip(ring.coords, ring.coords[1:]):
                n = math.dist(a, b)
                if n < 1.2:
                    continue
                side = (-(b[1] - a[1]) / n, (b[0] - a[0]) / n)
                if not high["shape"].contains(Point((a[0] + b[0]) / 2 + side[0] * 0.05, (a[1] + b[1]) / 2 + side[1] * 0.05)):
                    side = (-side[0], -side[1])
                for s in np.arange(0.6, n - 0.59, 0.4):
                    p = (a[0] + (b[0] - a[0]) * s / n, a[1] + (b[1] - a[1]) * s / n)
                    q = (p[0] + side[0], p[1] + side[1])
                    here, there = strip(p, q, 1.1, -1.13, 1.1), strip(p, q, -0.01, 0.1, 1.1)
                    if low["shape"].intersection(here).area < here.area * 0.99 or high["shape"].intersection(there).area < there.area * 0.99:
                        continue
                    if strip(p, q, 1.1, 0.1, 1.2).intersects(stairs):
                        continue
                    spots.append((abs(s - n / 2), p, q))
            if spots:
                _, p, q = min(spots)
                out.append({"a": i, "b": int(j), "z": low["z"], "top": high["z"], "from": [round(v, 3) for v in p], "to": [round(v, 3) for v in q]})
    return out


def gate(c):
    """난간을 틀 자리."""
    return strip(c["from"], c["to"], 0.3, -0.7, 0.8) if "top" in c else strip(c["from"], c["to"], 0.3, 0.3, WIDE)
