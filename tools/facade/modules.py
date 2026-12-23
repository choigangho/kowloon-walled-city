"""외벽 한 칸(폭 W, 높이 H)의 모양을 종류마다 여러 벌 만든다. tools/facade/build.py 가 쓴다.

칸의 원점은 벽면의 바닥 가운데, x는 벽을 따라, y는 위, z는 바깥쪽이다(m).
생김새의 근거는 docs/facade.md 에 있다. 종류 글자:
C 철창 발코니, P 아래를 막은 발코니, E 내밀어 막은 방, A 아치 발코니, W 벽의 여닫이창, S 작은 창,
B 창 없는 벽, V 구멍 벽돌 계단실, T 트인 계단실, M 함석과 판자로 막은 칸, L 옥상 처마
꼭짓점 색은 바탕색, UV2는 (재질, 칠하는 색 자리)다. 가는 쇠막대는 따로 모으고 색 자리에 굵기의 10배를 더해 둔다.
"""
import math

import numpy as np

W, H = 3.2, 2.6
PLASTER, METAL, GLASS, CLOTH, LEAF, ZINC, DARK = range(7)
FIX, WALL, PAINT, CLOTHES = range(4)  # 색 자리: 고정, 벽 색, 철물 색, 자리마다 다른 옷 색
THIN = 0.03  # 이보다 가는 막대는 멀리서 물결무늬가 생기지 않게 따로 그린다(facade_bars.gdshader)
BEHIND = 0.006  # 창의 뒤판은 벽면(z=0)보다 이만큼 앞에 둔다. 벽 뒤가 바로 방이라 안쪽으로 들어가면 방 안에서 보인다
OUT = 0.92  # 발코니가 나온 길이(추정. 사진에서 층 높이의 1/3쯤)
GREY, DIRTY, BLACK, RUST = (0.36, 0.35, 0.31), (0.20, 0.19, 0.17), (0.02, 0.022, 0.025), (0.22, 0.10, 0.05)
WHITE = (1.0, 1.0, 1.0)


class Part:
    def __init__(self, seed):
        self.v, self.i, self.rng = [], [], np.random.default_rng(seed)
        self.bar_v, self.bar_i = [], []

    def face(self, points, uv, mat, slot=FIX, color=WHITE, normal=None):
        """points는 바깥에서 볼 때 반시계 방향인 볼록한 면"""
        p = np.array(points, float)
        n = np.cross(p[1] - p[0], p[2] - p[0]) if normal is None else np.array(normal, float)
        n = n / (np.linalg.norm(n) or 1)
        b = len(self.v)
        self.v += [(*q, *n, *t, *color, mat, slot) for q, t in zip(p, uv)]
        self.i += [t for k in range(1, len(p) - 1) for t in (b, b + k + 1, b + k)]  # Godot은 시계 방향이 앞면

    def box(self, x0, x1, y0, y1, z0, z1, mat, slot=FIX, color=WHITE, skip=""):
        c = lambda x, y, z: (x, y, z)
        if "f" not in skip:
            self.face([c(x0, y0, z1), c(x1, y0, z1), c(x1, y1, z1), c(x0, y1, z1)], [(x0, -y0), (x1, -y0), (x1, -y1), (x0, -y1)], mat, slot, color)
        if "k" not in skip:
            self.face([c(x1, y0, z0), c(x0, y0, z0), c(x0, y1, z0), c(x1, y1, z0)], [(x1, -y0), (x0, -y0), (x0, -y1), (x1, -y1)], mat, slot, color)
        if "l" not in skip:
            self.face([c(x0, y0, z0), c(x0, y0, z1), c(x0, y1, z1), c(x0, y1, z0)], [(z0, -y0), (z1, -y0), (z1, -y1), (z0, -y1)], mat, slot, color)
        if "r" not in skip:
            self.face([c(x1, y0, z1), c(x1, y0, z0), c(x1, y1, z0), c(x1, y1, z1)], [(z1, -y0), (z0, -y0), (z0, -y1), (z1, -y1)], mat, slot, color)
        if "t" not in skip:
            self.face([c(x0, y1, z1), c(x1, y1, z1), c(x1, y1, z0), c(x0, y1, z0)], [(x0, z1), (x1, z1), (x1, z0), (x0, z0)], mat, slot, color)
        if "b" not in skip:
            self.face([c(x0, y0, z0), c(x1, y0, z0), c(x1, y0, z1), c(x0, y0, z1)], [(x0, z0), (x1, z0), (x1, z1), (x0, z1)], mat, slot, color)

    def rod(self, a, b, r=0.008, mat=METAL, slot=PAINT, color=WHITE, sides=4):
        a, b = np.array(a, float), np.array(b, float)
        d = (b - a) / (np.linalg.norm(b - a) or 1)
        s = np.cross(d, (0, 1, 0) if abs(d[1]) < 0.9 else (1, 0, 0))
        s /= np.linalg.norm(s)
        thin = r <= THIN
        v, i, slot = (self.bar_v, self.bar_i, slot + r * 10) if thin else (self.v, self.i, slot)
        u, b0 = np.cross(d, s), len(v)
        for k in range(sides):
            t = 2 * math.pi * k / sides + math.pi / 4
            n = s * math.cos(t) + u * math.sin(t)
            for q in (a, b):
                v.append((*(q + n * r), *n, 0.02 * k, float(q.sum()), *color, mat, slot))
        for k in range(sides):
            p, q = b0 + 2 * k, b0 + 2 * ((k + 1) % sides)
            i += [p, p + 1, q, q, p + 1, q + 1]

    def path(self, points, r=0.006, **k):
        for a, b in zip(points, points[1:]):
            self.rod(a, b, r, **k)


# --- 자잘한 것 -------------------------------------------------------------
def wall_with_holes(m, holes, z, y0=0.0, y1=H, depth=0.08, x0=-W / 2, x1=W / 2, slot=WALL):
    """구멍 난 앞벽. holes는 (x0, x1, y0, y1)이고 서로 x가 겹치지 않는다"""
    x = x0
    for a, b, c, d in sorted(holes):
        q = lambda p0, p1, r0, r1: m.face([(p0, r0, z), (p1, r0, z), (p1, r1, z), (p0, r1, z)], [(p0, -r0), (p1, -r0), (p1, -r1), (p0, -r1)], PLASTER, slot)
        q(x, a, y0, y1)
        q(a, b, y0, c)
        q(a, b, d, y1)
        e = z - depth
        m.face([(a, c, z), (b, c, z), (b, c, e), (a, c, e)], [(a, 0), (b, 0), (b, depth), (a, depth)], PLASTER, slot, (0.8, 0.8, 0.8))
        m.face([(a, d, e), (b, d, e), (b, d, z), (a, d, z)], [(a, 0), (b, 0), (b, depth), (a, depth)], PLASTER, slot, (0.5, 0.5, 0.5))
        m.face([(a, c, e), (a, d, e), (a, d, z), (a, c, z)][::-1], [(0, -c), (0, -d), (depth, -d), (depth, -c)][::-1], PLASTER, slot, (0.7, 0.7, 0.7), (1, 0, 0))
        m.face([(b, c, e), (b, d, e), (b, d, z), (b, c, z)], [(0, -c), (0, -d), (depth, -d), (depth, -c)], PLASTER, slot, (0.7, 0.7, 0.7), (-1, 0, 0))
        x = b
    m.face([(x, y0, z), (x1, y0, z), (x1, y1, z), (x, y1, z)], [(x, -y0), (x1, -y0), (x1, -y1), (x, -y1)], PLASTER, slot)


def casement(m, x0, x1, y0, y1, z, panes, grille=False):
    """강철 여닫이창. 몇 짝은 밖으로 열려 있다(WM019)"""
    r, t = m.rng, 0.022
    w = (x1 - x0) / panes
    dark, cloth, e = max(BEHIND, z - 0.3), max(2 * BEHIND, z - 0.06), 0.05  # 뒤판은 옆에서 들여다봐도 틈이 없게 조금 넓다
    m.face([(x0 - e, y0 - e, dark), (x1 + e, y0 - e, dark), (x1 + e, y1 + e, dark), (x0 - e, y1 + e, dark)], [(x0, -y0), (x1, -y0), (x1, -y1), (x0, -y1)], DARK, FIX, BLACK)
    for a in (x0, x1):
        m.box(a - t, a + t, y0, y1, z - 0.02, z + 0.02, METAL, PAINT, skip="ktb")
    for a in (y0, y1, y0 + (y1 - y0) * 0.72):
        m.box(x0, x1, a - t, a + t, z - 0.02, z + 0.02, METAL, PAINT, skip="klr")
    shown = r.random() < 0.4
    tone = [(0.55, 0.52, 0.44), (0.42, 0.50, 0.52), (0.60, 0.42, 0.40), (0.50, 0.50, 0.50)][int(r.integers(4))]
    for k in range(panes):
        a, b = x0 + w * k, x0 + w * (k + 1)
        if shown or r.random() < 0.25:  # 커튼
            m.face([(a, y0, cloth), (b, y0, cloth), (b, y1, cloth), (a, y1, cloth)], [(a, 0), (b, 0), (b, 2), (a, 2)], CLOTH, FIX, tone)
        opened = r.random() < 0.28 and not grille
        turn = r.uniform(0.7, 1.45) if opened else 0.0
        left = k % 2 == 0
        hinge, s = (a, 1) if left else (b, -1)
        at = lambda u, y, out=0.0: (hinge + s * (u * math.cos(turn)), y, z + u * math.sin(turn) + out)
        top = y0 + (y1 - y0) * 0.72
        quad = [at(0, y0), at(w, y0), at(w, top), at(0, top)]
        m.face(quad if left else quad[::-1], [(0, 0), (w, 0), (w, 1), (0, 1)], GLASS, FIX, (0.10, 0.13, 0.14))
        m.face([(a, top, z), (b, top, z), (b, y1, z), (a, y1, z)], [(0, 0), (w, 0), (w, 1), (0, 1)], GLASS, FIX, (0.10, 0.13, 0.14))
        for u0, v0, u1, v1 in ((0.02, y0, 0.02, top), (w - 0.02, y0, w - 0.02, top), (0, y0 + 0.02, w, y0 + 0.02), (0, (y0 + top) / 2, w, (y0 + top) / 2), (0, top - 0.02, w, top - 0.02)):
            m.rod(at(u0, v0, 0.006), at(u1, v1, 0.006), 0.014)
    if grille:
        for x in np.arange(x0, x1 + 0.01, 0.11):
            m.rod((x, y0, z + 0.05), (x, y1, z + 0.05), 0.006)
        for y in np.linspace(y0, y1, 4):
            m.rod((x0, y, z + 0.05), (x1, y, z + 0.05), 0.007)


def canopy(m, x0, x1, y, z, reach, color=(0.30, 0.29, 0.27), drop=0.13):
    """골함석 차양"""
    n = max(4, int((x1 - x0) / 0.1))
    for k in range(n):
        a, b = x0 + (x1 - x0) * k / n, x0 + (x1 - x0) * (k + 1) / n
        u, v = (0.012 if k % 2 else -0.012), (-0.012 if k % 2 else 0.012)
        p = [(a, y - drop + u, z + reach), (b, y - drop + v, z + reach), (b, y + v, z), (a, y + u, z)]
        uv = [(a, reach), (b, reach), (b, 0), (a, 0)]
        m.face(p, uv, ZINC, FIX, color)
        m.face(p[::-1], uv[::-1], ZINC, FIX, tuple(c * 0.5 for c in color))


def garment(m, x, y, z, w, h, kind=None):
    """옷걸이에 건 옷 한 벌"""
    kind = kind or m.rng.choice(["shirt", "shirt", "trousers", "sheet"])
    mat, slot, lean = CLOTH, CLOTHES, float(m.rng.uniform(-0.05, 0.05))
    shade = float(m.rng.uniform(0.0, 1.0))  # 색을 고르는 번호
    col = (shade, 1.0, 1.0)
    q = lambda pts: m.face([(x + a * w, y - b * h, z + lean * b + 0.02 * math.sin(9 * a)) for a, b in pts], [(a * w, b * h) for a, b in pts], mat, slot, col, (0, 0.1, 1))
    if kind == "shirt":
        q([(-0.3, 1), (0.3, 1), (0.28, 0.05), (-0.28, 0.05)])
        q([(-0.62, 0.42), (-0.28, 0.42), (-0.28, 0.03), (-0.36, 0.06)])
        q([(0.28, 0.42), (0.62, 0.42), (0.36, 0.06), (0.28, 0.03)])
    elif kind == "trousers":
        q([(-0.28, 1), (-0.04, 1), (0.02, 0), (-0.25, 0)])
        q([(0.04, 1), (0.28, 1), (0.25, 0), (-0.02, 0)])
    else:
        n = 6
        for k in range(n):
            a, b = -0.5 + k / n, -0.5 + (k + 1) / n
            m.face([(x + a * w, y - h, z + 0.03 * (k % 2)), (x + b * w, y - h, z + 0.03 * ((k + 1) % 2)), (x + b * w, y, z), (x + a * w, y, z)], [(a, 1), (b, 1), (b, 0), (a, 0)], mat, slot, col)


def laundry(m, x0, x1, y, z, fill=0.8):
    m.rod((x0, y + 0.03, z), (x1, y + 0.03, z), 0.012, METAL, FIX, (0.45, 0.38, 0.22))
    x = x0 + 0.15
    while x < x1 - 0.15:
        w = m.rng.uniform(0.3, 0.55)
        if m.rng.random() < fill:
            garment(m, x + w / 2, y, z, w, m.rng.uniform(0.45, 0.85))
        x += w * m.rng.uniform(0.75, 1.2)


def plant(m, x, y, z, size=0.3):
    """화분과 풀"""
    m.box(x - 0.09, x + 0.09, y, y + 0.15, z - 0.09, z + 0.09, PLASTER, FIX, (0.34, 0.13, 0.07), "kb")
    green = m.rng.uniform(0.7, 1.2)
    for _ in range(int(16 * size / 0.3)):
        a, tilt, l = m.rng.uniform(0, 6.28), m.rng.uniform(0.2, 1.3), size * m.rng.uniform(0.6, 1.4)
        d = np.array([math.cos(a) * math.sin(tilt), math.cos(tilt), math.sin(a) * math.sin(tilt)])
        s = np.cross(d, (0, 1, 0.1))
        s = s / (np.linalg.norm(s) or 1) * 0.045
        o = np.array([x, y + 0.14, z]) + m.rng.uniform(-0.05, 0.05, 3)
        tip = o + d * l
        mid = o + d * l * 0.55
        tip[2], mid[2] = max(tip[2], BEHIND), max(mid[2], BEHIND)  # 잎이 벽 속으로 들어가지 않게
        s[2] = 0.0 if mid[2] < 0.06 else s[2]
        m.face([o, mid + s, tip, mid - s], [(0, 0), (1, 0), (1, 1), (0, 1)], LEAF, FIX, (0.07 * green, 0.15 * green, 0.035), (d[0] * 0.3, 0.7, 0.6))


def clutter(m, z0, z1):
    """발코니 바닥의 상자, 통, 궤짝"""
    x = -W / 2 + 0.15
    while x < W / 2 - 0.5:
        w, h = m.rng.uniform(0.25, 0.6), m.rng.uniform(0.25, 0.95)
        if m.rng.random() < 0.65:
            c = [(0.45, 0.32, 0.18), (0.50, 0.48, 0.42), (0.10, 0.20, 0.35), (0.35, 0.06, 0.05), (0.30, 0.22, 0.14), (0.55, 0.55, 0.55)][int(m.rng.integers(6))]
            m.box(x, x + w, 0.12, 0.12 + h, z0, z1, PLASTER, FIX, c, "kb")
        x += w + m.rng.uniform(0.02, 0.3)


def aircon(m, x, y, z):
    m.box(x - 0.3, x + 0.3, y, y + 0.38, z - 0.1, z + 0.38, METAL, FIX, (0.42, 0.41, 0.36), "k")
    for k in range(6):
        m.box(x - 0.26, x + 0.26, y + 0.04 + 0.055 * k, y + 0.07 + 0.055 * k, z + 0.38, z + 0.392, METAL, FIX, (0.16, 0.16, 0.14), "klr")
    for s in (-0.25, 0.25):
        m.rod((x + s, y - 0.02, z), (x + s, y - 0.02, z + 0.4), 0.012, METAL, FIX, RUST)
        m.rod((x + s, y - 0.35, z), (x + s, y - 0.02, z + 0.36), 0.01, METAL, FIX, RUST)


def poles(m, z, y=1.95):
    """벽에서 내민 빨래 받침 쇠"""
    for x in (-W / 2 + 0.3, W / 2 - 0.3):
        m.rod((x, y, z), (x, y + 0.05, z + 0.9), 0.011, METAL, FIX, RUST)


def belt(m, z, out=0.05):
    """층 사이의 띠. 위는 때가 앉아 검다"""
    m.box(-W / 2, W / 2, -0.06, 0.08, 0.0, z + out, PLASTER, WALL, (0.62, 0.60, 0.56), "k")


def back(m, deep=0.04):
    """발코니 안쪽 벽: 문 하나와 창 하나"""
    s = 1 if m.rng.random() < 0.5 else -1
    door = sorted((s * 0.5, s * 1.35))
    window = sorted((-s * 0.1, -s * 1.3))
    holes = [(door[0], door[1], 0.12, 2.1), (window[0], window[1], 0.95, 2.05)]
    wall_with_holes(m, holes, deep, 0.0, H, 0.03)
    m.face([(door[0], 0.12, 0.01), (door[1], 0.12, 0.01), (door[1], 2.1, 0.01), (door[0], 2.1, 0.01)], [(0, 0), (1, 0), (1, 2), (0, 2)], METAL, *((PAINT, (0.7, 0.7, 0.7)) if m.rng.random() < 0.6 else (FIX, BLACK)))
    casement(m, *holes[1], deep, 3)


def frame(m, party=True):
    """바닥판과 양옆 벽"""
    m.box(-W / 2, W / 2, 0.0, 0.12, 0.0, OUT, PLASTER, WALL, (0.55, 0.53, 0.49), "k")
    if party:
        for a in (-W / 2, W / 2 - 0.07):
            m.box(a, a + 0.07, 0.12, H, 0.0, OUT - 0.04, PLASTER, WALL, (0.85, 0.85, 0.85), "ktb")
    m.face([(-W / 2, H - 0.01, 0), (W / 2, H - 0.01, 0), (W / 2, H - 0.01, OUT), (-W / 2, H - 0.01, OUT)], [(0, 0), (3, 0), (3, 1), (0, 1)], PLASTER, WALL, (0.35, 0.34, 0.32))


def bars(m, y0, y1, z, step=0.115, rails=3, scroll=False, sides=True):
    for x in np.arange(-W / 2 + 0.03, W / 2, step):
        m.rod((x, y0, z), (x, y1, z), 0.0075)
    for y in np.linspace(y0, y1, rails):
        m.rod((-W / 2, y, z), (W / 2, y, z), 0.013)
    for x in (-W / 2 + 0.02, -W / 6, W / 6, W / 2 - 0.02):
        m.rod((x, y0, z), (x, y1, z), 0.018)
    if sides:
        for x in (-W / 2 + 0.01, W / 2 - 0.01):
            for q in np.arange(0.12, z, 0.13):
                m.rod((x, y0, q), (x, y1, q), 0.0075)
            for y in np.linspace(y0, y1, rails):
                m.rod((x, y, 0), (x, y, z), 0.011)
    if scroll:  # 소용돌이 무늬(LOC pmru06591)
        for x in np.arange(-W / 2 + 0.3, W / 2 - 0.1, 0.46):
            y = y0 + (y1 - y0) * 0.72
            for s in (-1, 1):
                t = np.linspace(0, 1.6 * math.pi, 9)
                r = 0.10 * (1 - t / 9)
                m.path([(x + s * (0.10 - r[k] * math.cos(t[k])), y + r[k] * math.sin(t[k]) * 1.3, z + 0.01) for k in range(9)], 0.006)
                m.rod((x + s * 0.01, y, z + 0.01), (x + s * 0.09, y - 0.28, z + 0.01), 0.006)


def life(m, z=OUT):
    """사는 흔적: 빨래, 화분, 짐"""
    r = m.rng
    clutter(m, 0.45, 0.8)
    if r.random() < 0.85:
        laundry(m, -W / 2 + 0.2, W / 2 - 0.2, 2.2, z - 0.25, 0.75)
    if r.random() < 0.45:
        laundry(m, -W / 2 + 0.2, r.uniform(-0.2, 1.3), 2.0, z + 0.3, 0.7)
    if r.random() < 0.45:
        a, b = (-W / 2 + 0.1, r.uniform(-0.2, W / 2 - 0.1))
        y = r.choice([0.95, 1.2])
        m.box(a, b, y - 0.03, y, z, z + 0.3, METAL, FIX, RUST, "k")
        m.rod((a, y + 0.16, z + 0.3), (b, y + 0.16, z + 0.3), 0.009)
        for x in np.arange(a + 0.15, b - 0.05, 0.27):
            if r.random() < 0.85:
                plant(m, x, y, z + 0.15, r.uniform(0.18, 0.42))
    if r.random() < 0.08:  # 햇빛을 막은 천
        a = r.uniform(-1.4, 0.0)
        garment(m, a + 0.7, 2.35, z + 0.03, r.uniform(0.9, 1.5), r.uniform(0.7, 1.3), "sheet")


# --- 칸 -------------------------------------------------------------------
def cage(m, k):
    back(m)
    frame(m)
    z = OUT
    bars(m, 0.12, 2.42, z, rails=4, scroll=k % 3 == 0)
    if k % 4 == 1:  # 아래를 철판으로 막은 것
        m.box(-W / 2, W / 2, 0.12, 0.85, z - 0.03, z - 0.015, METAL, PAINT, (0.8, 0.8, 0.8))
    if k % 4 == 2:
        for x in np.arange(-W / 2 + 0.12, W / 2 - 0.05, 0.24):  # 마름모 난간
            m.rod((x - 0.12, 0.12, z + 0.01), (x + 0.12, 0.95, z + 0.01), 0.006)
            m.rod((x + 0.12, 0.12, z + 0.01), (x - 0.12, 0.95, z + 0.01), 0.006)
    m.face([(-W / 2, 2.42, z), (W / 2, 2.42, z), (W / 2, H, z), (-W / 2, H, z)], [(0, 0), (3, 0), (3, .2), (0, .2)], PLASTER, WALL, (0.45, 0.43, 0.40))
    if m.rng.random() < 0.6:
        canopy(m, -W / 2, W / 2, 2.52, z, m.rng.uniform(0.25, 0.5))
    life(m)


def parapet(m, k):
    back(m)
    frame(m)
    m.box(-W / 2, W / 2, 0.0, 1.0, OUT - 0.08, OUT, PLASTER, PAINT, WHITE)
    m.box(-W / 2, W / 2, 0.98, 1.04, OUT - 0.1, OUT + 0.03, PLASTER, PAINT, (0.75, 0.75, 0.75))
    if k % 3:
        bars(m, 1.04, 2.42, OUT - 0.02, rails=3, sides=False)
    m.box(-W / 2, W / 2, 2.42, H, OUT - 0.08, OUT, PLASTER, WALL, (0.6, 0.58, 0.55), "kt")
    if m.rng.random() < 0.4:
        canopy(m, -W / 2, W / 2, 2.5, OUT, 0.4)
    life(m)


def shell(m, holes, z=OUT):
    """내민 방: 앞벽, 옆벽, 바닥, 천장"""
    wall_with_holes(m, holes, z)
    for x, n in ((-W / 2, -1), (W / 2, 1)):
        p = [(x, 0, 0), (x, 0, z), (x, H, z), (x, H, 0)]
        m.face(p if n < 0 else p[::-1], [(q[2], -q[1]) for q in (p if n < 0 else p[::-1])], PLASTER, WALL)
    m.face([(-W / 2, 0, 0), (W / 2, 0, 0), (W / 2, 0, z), (-W / 2, 0, z)], [(0, 0), (3, 0), (3, 1), (0, 1)], PLASTER, WALL, (0.5, 0.5, 0.5))
    m.face([(-W / 2, H, z), (W / 2, H, z), (W / 2, H, 0), (-W / 2, H, 0)], [(0, 0), (3, 0), (3, 1), (0, 1)], PLASTER, WALL, (0.6, 0.6, 0.6))


def enclosed(m, k):
    wide = k % 3 != 2
    holes = [(-1.3, 1.3, 1.02, 2.2)] if wide else [(-1.3, -0.2, 1.0, 2.15), (0.2, 1.3, 1.0, 2.15)]
    shell(m, holes)
    for h in holes:
        casement(m, *h, OUT - 0.03, 6 if wide else 3, k % 4 == 3)
    belt(m, OUT, 0.03)
    if m.rng.random() < 0.5:
        m.box(-W / 2, W / 2, 2.32, 2.38, OUT, OUT + 0.22, PLASTER, WALL, (0.6, 0.6, 0.6), "k")
    extras(m, OUT)


def extras(m, z):
    r = m.rng
    if r.random() < 0.5:
        aircon(m, float(r.choice([-0.95, 0.95])), 0.52, z)
    if r.random() < 0.6:
        poles(m, z, 0.9)
        if r.random() < 0.75:
            laundry(m, -1.3, 1.3, 0.92, z + r.uniform(0.4, 0.75), 0.65)
    if r.random() < 0.2:
        a = r.uniform(-1.2, 0.2)
        m.box(a, a + 1.0, 0.72, 0.75, z, z + 0.32, METAL, FIX, RUST, "k")
        for x in (0.15, 0.5, 0.85):
            plant(m, a + x, 0.75, z + 0.16, r.uniform(0.2, 0.4))
    if r.random() < 0.6:  # 빗물관
        x = float(r.choice([-1.5, 1.5]))
        m.rod((x, 0, z + 0.07), (x, H, z + 0.07), 0.045, METAL, FIX, DIRTY, 6)


def arches(m, k):
    """작은 아치가 이어진 발코니(운동장 쪽 정면 사진)"""
    back(m)
    frame(m)
    z, n = OUT, 3
    m.box(-W / 2, W / 2, 0.0, 0.95, z - 0.1, z, PLASTER, WALL)
    w = W / n
    for a in range(n):
        x0 = -W / 2 + a * w
        t = np.linspace(math.pi, 0, 11)
        c = [(x0 + w / 2 + math.cos(q) * (w / 2 - 0.09), 1.75 + math.sin(q) * 0.5) for q in t]
        for (p, q), (r, s) in zip(c, c[1:]):
            m.face([(p, q, z), (r, s, z), (r, H, z), (p, H, z)], [(p, -q), (r, -s), (r, -H), (p, -H)], PLASTER, WALL)
        for p in (x0, x0 + w - 0.09):
            m.box(p, p + 0.09, 0.95, H, z - 0.1, z, PLASTER, WALL, WHITE, "tb")
    life(m)


def windows(m, k):
    kinds = [[(-1.35, -0.15, 0.95, 2.15), (0.25, 1.3, 0.95, 2.15)], [(-1.2, 1.2, 0.95, 2.15)], [(-0.7, 0.7, 0.95, 2.2)]]
    holes = kinds[k % 3]
    z = 0.12
    wall_with_holes(m, holes, z)
    sides(m, z)
    for h in holes:
        casement(m, *h, z - 0.04, 6 if h[1] - h[0] > 2 else 4 if k % 3 == 2 else 3, k % 5 == 4)
        if k % 2:
            m.box(h[0] - 0.1, h[1] + 0.1, h[3] + 0.07, h[3] + 0.13, z, z + 0.32, PLASTER, WALL, (0.7, 0.7, 0.7), "k")
    belt(m, z)
    for x in (-W / 2, W / 2 - 0.12):  # 기둥
        m.box(x, x + 0.12, 0, H, z, z + 0.07, PLASTER, WALL, (0.95, 0.95, 0.95), "ktb")
    extras(m, z)


def sides(m, z):
    for x, n in ((-W / 2, -1), (W / 2, 1)):
        p = [(x, 0, 0), (x, 0, z), (x, H, z), (x, H, 0)]
        m.face(p if n < 0 else p[::-1], [(q[2], -q[1]) for q in (p if n < 0 else p[::-1])], PLASTER, WALL)


def small(m, k):
    holes = [[(-0.9, -0.35, 1.0, 2.05), (0.35, 1.0, 1.0, 2.05)], [(-0.4, 0.35, 1.0, 2.0)], [(-1.0, -0.65, 0.9, 2.05), (0.0, 0.8, 0.9, 2.05)]][k % 3]
    z = 0.10
    wall_with_holes(m, holes, z)
    sides(m, z)
    for h in holes:
        casement(m, *h, z - 0.05, 2 if h[1] - h[0] > 0.4 else 1, k % 4 == 3)
        if k % 2:
            m.box(h[0] - 0.08, h[1] + 0.08, h[3] + 0.05, h[3] + 0.10, z, z + 0.25, PLASTER, WALL, (0.7, 0.7, 0.7), "k")
    m.box(-W / 2, W / 2, -0.03, 0.05, 0, z + 0.03, PLASTER, WALL, (0.7, 0.68, 0.64), "k")
    if m.rng.random() < 0.15:
        aircon(m, 1.2, 0.8, z)
    if m.rng.random() < 0.35:
        m.rod((1.45, 0, z + 0.06), (1.45, H, z + 0.06), 0.045, METAL, FIX, DIRTY, 6)


def blank(m, k):
    wall_with_holes(m, [], 0.10)
    sides(m, 0.10)
    m.box(-W / 2, W / 2, -0.03, 0.05, 0, 0.13, PLASTER, WALL, (0.7, 0.68, 0.64), "k")
    for x in (-0.6, 0.1, 0.5)[:k]:
        m.rod((x, 0, 0.17), (x, H, 0.17), 0.05, METAL, FIX, DIRTY, 6)


def vents(m, k):
    """구멍 벽돌로 막은 계단실(WM019의 흰 건물)"""
    z = 0.14
    m.face([(-W / 2, 0, 0.02), (W / 2, 0, 0.02), (W / 2, H, 0.02), (-W / 2, H, 0.02)], [(0, 0), (3, 0), (3, 2), (0, 2)], DARK, FIX, BLACK)
    for y in np.arange(0.1, H - 0.05, 0.16):
        m.box(-W / 2 + 0.2, W / 2 - 0.2, y - 0.022, y + 0.022, 0.04, z, PLASTER, WALL, (0.8, 0.78, 0.74), "klr")
    for j, x in enumerate(np.linspace(-W / 2 + 0.25, W / 2 - 0.25, 7)):
        m.box(x - 0.05, x + 0.05, 0, H, 0.04, z - 0.01, PLASTER, WALL, (0.8, 0.78, 0.74), "ktb")
    for x in (-W / 2, W / 2 - 0.22):
        m.box(x, x + 0.22, 0, H, 0, z + 0.08, PLASTER, WALL, WHITE, "ktb")
    belt(m, z, 0.02)


def stairs(m, k):
    """앞이 트인 계단실(녹색 발코니 건물의 오른쪽 끝)"""
    z = OUT
    m.face([(-W / 2, 0, 0.03), (W / 2, 0, 0.03), (W / 2, H, 0.03), (-W / 2, H, 0.03)], [(0, 0), (3, 0), (3, 2), (0, 2)], PLASTER, WALL, (0.3, 0.29, 0.27))
    frame(m)
    s = 1 if k % 2 else -1
    p = [(-1.2 * s, 0.12), (1.0 * s, H)]
    for d, e in ((0.0, 0.0), (0.0, 0.9)):
        m.rod((p[0][0], p[0][1] + e, 0.5), (p[1][0], min(H, p[1][1] + e - 0.3), 0.5), 0.02, METAL, FIX, RUST)
    q = [(p[0][0], 0.0, 0.1), (p[1][0], H - 0.12, 0.1), (p[1][0], H - 0.12, 0.7), (p[0][0], 0.0, 0.7)]
    m.face(q if s > 0 else q[::-1], [(0, 0), (3, 0), (3, 1), (0, 1)], PLASTER, WALL, (0.45, 0.44, 0.40))
    for y in (0.55, 1.0):
        m.rod((-W / 2, y, z - 0.03), (W / 2, y, z - 0.03), 0.02)
    for x in np.linspace(-W / 2 + 0.1, W / 2 - 0.1, 8):
        m.rod((x, 0.12, z - 0.03), (x, 1.0, z - 0.03), 0.01)
    if m.rng.random() < 0.6:
        laundry(m, -1.3, 1.3, 1.95, z + 0.1, 0.7)


def patch(m, k):
    """함석, 판자, 합판으로 막은 칸"""
    z = OUT + 0.02
    x = -W / 2
    shell(m, [(-1.0, 0.9, 1.1, 2.1)], OUT)
    casement(m, -1.0, 0.9, 1.1, 2.1, OUT - 0.03, 4)
    while x < W / 2 - 0.05:
        w = min(m.rng.uniform(0.35, 0.9), W / 2 - x)
        c = [(0.34, 0.35, 0.34), (0.30, 0.17, 0.10), (0.20, 0.27, 0.25), (0.42, 0.38, 0.30)][int(m.rng.integers(4))]
        m.box(x, x + w - 0.01, 0.0, m.rng.uniform(0.95, 1.08), z, z + 0.02, ZINC, FIX, c)
        x += w
    m.box(-W / 2, W / 2, 2.15, 2.55, z, z + 0.02, ZINC, FIX, (0.32, 0.30, 0.27))
    canopy(m, -W / 2 - 0.05, W / 2 + 0.05, 2.6, OUT, 0.5, (0.30, 0.22, 0.17))


def lid(m, k):
    """옥상 끝의 처마. y=0이 옥상 바닥"""
    if k == 0:  # 내민 발코니 위의 시멘트 지붕
        m.box(-W / 2, W / 2, -0.02, 0.12, 0.0, OUT + 0.15, PLASTER, WALL, (0.55, 0.53, 0.5), "k")
        m.box(-W / 2, W / 2, 0.12, 0.95, OUT - 0.1, OUT, PLASTER, WALL, (0.75, 0.73, 0.68))
    elif k == 1:  # 함석을 덧댄 것
        m.box(-W / 2, W / 2, -0.02, 0.10, 0.0, OUT, PLASTER, WALL, (0.55, 0.53, 0.5), "k")
        canopy(m, -W / 2, W / 2, 0.55, 0.0, OUT + 0.55, (0.28, 0.27, 0.25), 0.35)
        for x in (-1.4, 0, 1.4):
            m.rod((x, 0.1, OUT - 0.1), (x, 0.4, OUT - 0.1), 0.02, METAL, FIX, RUST)
    else:  # 벽면과 나란한 난간
        m.box(-W / 2, W / 2, -0.02, 1.0, 0.0, 0.12, PLASTER, WALL, (0.8, 0.78, 0.74), "k")
        m.box(-W / 2, W / 2, 0.98, 1.05, 0.0, 0.2, PLASTER, WALL, (0.6, 0.58, 0.55), "k")


KINDS = {"C": (cage, 16), "P": (parapet, 12), "E": (enclosed, 12), "A": (arches, 3), "W": (windows, 15), "S": (small, 12),
         "B": (blank, 4), "V": (vents, 1), "T": (stairs, 4), "M": (patch, 5), "L": (lid, 3)}


def build():
    """(이름, 번호) → 꼭짓점(N,13)과 번호 목록, 가는 막대의 꼭짓점과 번호 목록"""
    out = {}
    for name, (make, count) in KINDS.items():
        for k in range(count):
            m = Part(ord(name) * 100 + k)
            make(m, k)
            out[name, k] = (np.array(m.v, "<f4"), np.array(m.i, "<i4"), np.array(m.bar_v, "<f4").reshape(-1, 13), np.array(m.bar_i, "<i4"))
    return out


if __name__ == "__main__":
    for key, (v, i, bar_v, bar_i) in build().items():
        print(key, len(v), len(i) // 3, len(bar_v), len(bar_i) // 3)
