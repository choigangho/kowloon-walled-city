"""바퀴, 등, 의자, 번호판처럼 여러 차가 함께 쓰는 부품"""
import numpy as np
import shapely
from shapely.geometry import LineString, Point, box
from shell import BLACK, BOTH, DARK, V, rrect

WARM, AMBER, STOP, CLEAR = (0.86, 0.87, 0.82), (0.88, 0.42, 0.05), (0.62, 0.05, 0.04), (0.80, 0.80, 0.78)
STEEL = (0.62, 0.62, 0.60)


def wheel(m, name, x, z, r, w, rim, kind="cap", twin=False, color=STEEL):
    """kind: cap(도금 뚜껑), cover(바퀴 덮개), front·rear(짐차의 볼트 바퀴). 바퀴 가운데가 축이다."""
    s = 1 if z > 0 else -1
    with m.node(name, (x, r, z)), m.at(rot=(90 * s, 0, 0)):
        def tyre(o):
            m.color(0.075, 0.075, 0.078)
            h = w / 2
            wall = r - rim
            m.lathe("rubber", [(rim, o - h + 0.012), (rim + wall * 0.5, o - h - 0.004), (r - 0.022, o - h + 0.008), (r, o - h + 0.03), (r, o - 0.03), (r - 0.008, o - 0.026), (r - 0.008, o - 0.020), (r, o - 0.016),
                               (r, o + 0.016), (r - 0.008, o + 0.020), (r - 0.008, o + 0.026), (r, o + 0.03), (r, o + h - 0.03), (r - 0.022, o + h - 0.008), (rim + wall * 0.5, o + h + 0.004), (rim, o + h - 0.012)], 36)
        tyre(0)
        o = w / 2
        m.color(*DARK)
        m.lathe("matt", [(0.0, -o + 0.02), (rim, -o + 0.02)], 24)
        if twin:
            tyre(-w - 0.03)
            m.color(*DARK)
            m.lathe("matt", [(0.0, -w - 0.03 - o + 0.02), (rim, -w - 0.03 - o + 0.02)], 24)
        m.color(*color)
        hub = lambda n, ring, size, h, mat, c: [(m.color(*c), m.lathe(mat, [(size, h), (0.0, h)], 8, (np.cos(a) * ring, 0, np.sin(a) * ring))) for a in np.arange(n) * 2 * np.pi / n]
        if kind == "cover":
            m.lathe("chrome", [(rim, o - 0.012), (rim * 0.96, o + 0.002), (rim * 0.80, o - 0.004), (rim * 0.76, o - 0.014), (rim * 0.40, o - 0.002), (rim * 0.34, o + 0.008), (0.0, o + 0.012)], 32)
            hub(14, rim * 0.68, rim * 0.07, o - 0.007, "matt", DARK)
        elif kind == "cap":
            m.lathe("matt", [(rim, o - 0.012), (rim * 0.94, o - 0.016), (rim * 0.88, o - 0.05), (rim * 0.62, o - 0.030), (rim * 0.42, o - 0.040), (rim * 0.40, o - 0.040)], 32)
            hub(10, rim * 0.74, rim * 0.075, o - 0.034, "matt", DARK)
            m.color(0.7, 0.7, 0.7)
            m.lathe("chrome", [(rim * 0.42, o - 0.040), (rim * 0.40, o - 0.012), (rim * 0.30, o + 0.004), (0.0, o + 0.010)], 20)
        else:
            deep = 0.11 if kind == "rear" else 0.02
            m.lathe("matt", [(rim, o - 0.012), (rim * 0.95, o - 0.018), (rim * 0.88, o - deep), (rim * 0.55, o - deep + 0.01)] + ([(0.0, o - deep + 0.01)] if kind == "rear" else [(rim * 0.5, o - deep + 0.02), (0.0, o - deep + 0.02)]), 32)
            hub(8, rim * 0.72, rim * 0.09, o - deep + 0.009, "matt", DARK)
            m.color(0.45, 0.45, 0.45)
            for a in np.arange(6) * np.pi / 3:
                m.lathe("matt", [(0.014, o - deep), (0.014, o - deep + 0.035), (0.0, o - deep + 0.035)], 6, (np.cos(a) * rim * 0.42, 0, np.sin(a) * rim * 0.42))
            m.lathe("matt", [(rim * 0.27, o - deep), (rim * 0.24, o - deep + (0.10 if kind == "rear" else 0.05)), (0.0, o - deep + (0.11 if kind == "rear" else 0.055))], 16)


def wheels(m, base, track, r, w, rim, front="cap", rear=None, twin=False, color=STEEL, rear_track=None):
    for tag, x, kind, t in (("f", base / 2, front, track), ("r", -base / 2, rear or front, rear_track or track)):
        for side, s in (("l", -1), ("r", 1)):
            wheel(m, f"wheel_{tag}{side}", x, s * t / 2, r, w, rim, kind, twin and tag == "r", color)


def well(m, x, y, r, half, deep=0.28, low=0.18):
    """바퀴 집의 어두운 안쪽"""
    a = np.linspace(-0.25, np.pi + 0.25, 15)
    m.color(*DARK)
    for s in BOTH:
        p = np.array([[(x + r * np.cos(q), max(y + r * np.sin(q), low), s * z) for q in a] for z in (half - 0.012, half - deep)])
        m.grid("matt", p)
        m.box("matt", (r * 2, r + y - low, 0.02), (x, (low + y + r) / 2, s * (half - deep)), 0)


def arches(ring, base, y, r):
    return shapely.union_all([Point(ring.side(x), y).buffer(r, quad_segs=14) for x in (base / 2, -base / 2)])


def flare(ring, m, base, y, r, low, mat="tint", color=(1, 1, 1), w=0.022, off=0.008):
    a = arches(ring, base, y, r)
    ring.raised(m, mat, a.buffer(w).difference(a).intersection(box(0, low, ring.end, 9)), off, color=color)


def front(ring, z, v0, v1, r=0.05):
    return rrect(-1, v0, z, v1, r).intersection(box(0, -9, ring.end, 9))


def rear(ring, z, v0, v1, r=0.05):
    return rrect(ring.end - z, v0, ring.end + 1, v1, r).intersection(box(0, -9, ring.end, 9))


def lamp(ring, m, shape, color, off=0.012, frame=True, mat="lens", sides=BOTH):
    if frame:
        ring.raised(m, "chrome", shape.buffer(0.012, join_style="mitre").difference(shape), off + 0.004, sides, (0.6, 0.6, 0.6))
    ring.raised(m, mat, shape, off, sides, color)


def round_lamp(m, x, y, z, r, color=WARM, tilt=0):
    """앞을 보는 둥근 등"""
    for s in BOTH:
        with m.at((x, y, s * z), (0, 0, -90 + tilt)):
            m.color(0.6, 0.6, 0.6)
            m.lathe("chrome", [(r + 0.014, -0.05), (r + 0.014, 0.010), (r, 0.014), (r, 0.004)], 20)
            m.color(*color)
            m.lathe("lens", [(r, 0.004), (r * 0.7, 0.014), (0, 0.020)], 20)


def plates(m, meta):
    """앞뒤 번호판. 어느 줄을 쓸지는 화면에서 정한다."""
    for k, (key, w) in enumerate((("front", 0.44), ("rear", 0.44))):
        x, y, *z = meta[key]
        z, s, h = z[0] if z else 0.0, 1 - 2 * k, w * 0.21
        m.color(*BLACK)
        m.box("matt", (0.012, h + 0.016, w + 0.016), (x, y, z), 0)
        m.color()
        a = x + s * 0.008
        left = w / 2 * s
        m.quad("plate", [(a, y - h / 2, z + left), (a, y - h / 2, z - left), (a, y + h / 2, z - left), (a, y + h / 2, z + left)], (s, 0, 0), ((k / 2, 1 / 32), (k / 2 + 0.5, 1 / 32), (k / 2 + 0.5, 0), (k / 2, 0)))


def seat(m, x, y, z, w, color, back=0.55, deep=0.48, rest=True, lean=12):
    m.color(*color)
    m.box("seat", (deep, 0.15, w), (x, y, z), 0.04)
    with m.at((x - deep / 2 + 0.02, y + 0.05, z), (0, 0, lean)):
        m.box("seat", (0.12, back, w), (0, back / 2, 0), 0.04)
        if rest:
            m.box("seat", (0.08, 0.14, min(w * 0.55, 0.26)), (0, back + 0.09, 0), 0.03)


def steering(m, x, y, z, r=0.19, lean=62):
    m.color(*BLACK)
    with m.at((x, y, z), (0, 0, lean)):
        a = np.linspace(0, 2 * np.pi, 21)
        m.tube("matt", [(np.cos(q) * r, 0, np.sin(q) * r) for q in a], 0.012, 6, False)
        for q in (0.4, np.pi - 0.4, np.pi * 1.5):
            m.rod("matt", (0, -0.03, 0), (np.cos(q) * r, 0, np.sin(q) * r), 0.012, 5)
        m.rod("matt", (0, -0.45, 0), (0, 0, 0), 0.025, 6)


def wiper(ring, m, u0, v0, u1, v1, sides=(1,)):
    """유리 위의 와이퍼. 아래 축에서 날 가운데까지 팔이 뻗는다."""
    m.color(0.05, 0.05, 0.05)
    for s in sides:
        f = np.array([1, 1, s])
        p = [ring.at(u0 + (u1 - u0) * t, v0 + (v1 - v0) * t, 0.022)[0] * f for t in (0, 0.5, 1)]
        q = [ring.at(u1 + (u0 - u1) * t, v1 + (v0 - v1) * t * 0.72, 0.012)[0] * f for t in (0, 0.3, 0.6)]
        m.tube("matt", p, 0.006, 5)
        m.tube("matt", q, 0.008, 4)


def mirror(m, x, y, z, arm=0.12, size=(0.05, 0.12, 0.18), color=BLACK, stay=None):
    for s in BOTH:
        m.color(*color)
        c = V(x, y, s * (z + arm))
        m.box("matt", size, c, 0.02)
        m.rod("matt", (x + 0.03, y - (stay or 0.04), s * (z - 0.02)), c, 0.010, 6)
        if stay:
            m.rod("matt", (x + 0.03, y + stay, s * (z - 0.02)), c, 0.010, 6)
        m.color(0.55, 0.6, 0.65)
        m.box("chrome", (0.004, size[1] - 0.03, size[2] - 0.03), c - V(size[0] / 2 + 0.001, 0, 0), 0)


def lines(m, pts, w=0.008, up=0.0015, color=(0.03, 0.03, 0.032)):
    """윗면의 이음 줄. pts는 (x, y, z) 목록"""
    m.color(*color)
    for a, b in zip(pts, pts[1:]):
        a, b = V(*a), V(*b)
        d = b - a
        n = V(-d[2], 0, d[0]) / max(np.hypot(d[0], d[2]), 1e-9) * w / 2
        h = V(0, up, 0)
        m.quad("matt", [a - n + h, a + n + h, b + n + h, b - n + h], (0, 1, 0))


def under(m, x0, x1, half, y0, y1):
    m.color(*DARK)
    m.box("matt", (x1 - x0, y1 - y0, half * 2), ((x0 + x1) / 2, (y0 + y1) / 2, 0), 0.02)
