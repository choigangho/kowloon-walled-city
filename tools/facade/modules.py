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
        self.deck = seed * 7 % 41  # 칸마다 다른 데서 시작해 창, 창살, 에어컨의 종류를 차례로 돌려 쓴다
        self.flat = False  # 앞에 창살이나 발이 있어 창짝을 내밀 수 없는 창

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
        sides = max(sides, 10) if sides > 4 and not thin else sides  # 굵은 관은 거리에서도 각이 보인다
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


def steel_casement(m, x0, x1, y0, y1, z, panes, grille=False):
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


# --- 창의 종류. 모두 (x0, x1, y0, y1) 구멍을 메우고 창 면은 z에 있다. 생김새는 tools/props의 낱개 창과 짝이 맞고 비율은 추정이다 ---
ALUMINIUM, WOOD, PANE, FROST = (0.46, 0.47, 0.47), (0.20, 0.12, 0.07), (0.10, 0.13, 0.14), (0.30, 0.36, 0.35)


def turn_deck(m, kinds):
    m.deck += 1
    return kinds[m.deck % len(kinds)]


def backing(m, x0, x1, y0, y1, z, curtain=0.4):
    """창 뒤의 어둠과 커튼"""
    e, dark, cloth = 0.05, max(BEHIND, z - 0.3), max(2 * BEHIND, z - 0.06)
    m.face([(x0 - e, y0 - e, dark), (x1 + e, y0 - e, dark), (x1 + e, y1 + e, dark), (x0 - e, y1 + e, dark)], [(x0, -y0), (x1, -y0), (x1, -y1), (x0, -y1)], DARK, FIX, BLACK)
    if m.rng.random() < curtain:
        tone = [(0.55, 0.52, 0.44), (0.42, 0.50, 0.52), (0.60, 0.42, 0.40), (0.46, 0.52, 0.36), (0.30, 0.34, 0.46)][int(m.rng.integers(5))]
        a, b = sorted(m.rng.uniform(x0, x1, 2)) if m.rng.random() < 0.6 else (x0, x1)
        low = y0 if m.rng.random() < 0.6 else (y0 + y1) / 2
        n = max(2, int((b - a) / 0.09))
        for k in range(n):
            u, v = a + (b - a) * k / n, a + (b - a) * (k + 1) / n
            p, q = cloth + 0.012 * (k % 2), cloth + 0.012 * ((k + 1) % 2)
            m.face([(u, low, p), (v, low, q), (v, y1, q), (u, y1, p)], [(u, 0), (v, 0), (v, 2), (u, 2)], CLOTH, FIX, tone)


def pane(m, x0, x1, y0, y1, z, color=PANE, mat=GLASS):
    m.face([(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)], [(0, 0), (x1 - x0, 0), (x1 - x0, 1), (0, 1)], mat, FIX, color)


def edge(m, x0, x1, y0, y1, z, t=0.022, slot=PAINT, color=WHITE, deep=0.02):
    for a in (x0, x1):
        m.box(a - t, a + t, y0 - t, y1 + t, z - deep, z + deep, METAL, slot, color, "ktb")
    for a in (y0, y1):
        m.box(x0, x1, a - t, a + t, z - deep, z + deep, METAL, slot, color, "klr")


def slot_panes(m, x0, x1, y0, y1, z, nx, ny, r=0.012, slot=PAINT, color=WHITE, mix=(PANE, FROST)):
    """가는 살로 나눈 유리. 칸마다 맑은 유리, 물결 유리, 종이나 합판으로 때운 것이 섞인다"""
    for i in range(nx):
        for j in range(ny):
            roll = m.rng.random()
            c, mat = (mix[0], GLASS) if roll < 0.5 else (mix[1], GLASS) if roll < 0.9 else ((0.46, 0.43, 0.34) if roll < 0.96 else WOOD, PLASTER)
            pane(m, x0 + (x1 - x0) * i / nx, x0 + (x1 - x0) * (i + 1) / nx, y0 + (y1 - y0) * j / ny, y0 + (y1 - y0) * (j + 1) / ny, z, c, mat)
    for i in range(1, nx):
        x = x0 + (x1 - x0) * i / nx
        m.rod((x, y0, z + 0.006), (x, y1, z + 0.006), r, METAL, slot, color)
    for j in range(1, ny):
        y = y0 + (y1 - y0) * j / ny
        m.rod((x0, y, z + 0.006), (x1, y, z + 0.006), r, METAL, slot, color)


def w_slide(m, x0, x1, y0, y1, z):
    """알루미늄 미닫이. 짝이 겹치고 한 짝쯤 열려 있다"""
    backing(m, x0, x1, y0, y1, z, 0.55)
    edge(m, x0, x1, y0, y1, z, 0.025, FIX, ALUMINIUM)
    n = max(2, round((x1 - x0) / 0.62))
    w = (x1 - x0) / n
    top = y1 if (y1 - y0) < 1.05 or m.rng.random() < 0.4 else y1 - 0.3
    if top < y1:
        slot_panes(m, x0, x1, top, y1, z - 0.01, n, 1, 0.012, FIX, ALUMINIUM)
        m.box(x0, x1, top - 0.02, top + 0.02, z - 0.02, z + 0.022, METAL, FIX, ALUMINIUM, "klr")
    for k in range(n):
        a = x0 + w * k
        if m.rng.random() < 0.3:
            a += (-1 if k else 1) * w * m.rng.uniform(0.4, 0.85)
        o = z + (0.012 if k % 2 else -0.008)
        pane(m, a, a + w + 0.03, y0, top, o - 0.004, FROST if m.rng.random() < 0.35 else PANE)
        edge(m, a + 0.018, a + w + 0.012, y0 + 0.018, top - 0.018, o, 0.018, FIX, ALUMINIUM, 0.008)


def w_louvre(m, x0, x1, y0, y1, z):
    """유리 살창. 비스듬한 유리 살이 층층이 있고 몇 장은 빠졌다"""
    backing(m, x0, x1, y0, y1, z, 0.3)
    n = max(1, round((x1 - x0) / 0.6))
    w, rows = (x1 - x0) / n, int((y1 - y0) / 0.105)
    edge(m, x0, x1, y0, y1, z)
    for i in range(n):
        a, b, lean = x0 + w * i + 0.02, x0 + w * (i + 1) - 0.02, m.rng.uniform(0.02, 0.055)
        if i:
            m.box(a - 0.035, a - 0.005, y0, y1, z - 0.02, z + 0.02, METAL, PAINT, skip="ktb")
        for k in range(rows):
            if m.rng.random() < 0.06:
                continue
            y = y0 + (y1 - y0) * k / rows
            m.face([(a, y, z + lean), (b, y, z + lean), (b, y + 0.112, z - 0.015), (a, y + 0.112, z - 0.015)], [(0, 0), (w, 0), (w, .1), (0, .1)], GLASS, FIX, FROST if k % 9 else PANE)


def w_shutters(m, x0, x1, y0, y1, z):
    """나무 살 덧문 두 짝. 활짝 젖혔거나 반쯤 닫았다"""
    backing(m, x0, x1, y0, y1, z, 0.3)
    slot_panes(m, x0, x1, y0, y1, z - 0.015, 2 if x1 - x0 < 1.6 else 4, 3)
    edge(m, x0, x1, y0, y1, z)
    leaf = min(0.62, (x1 - x0) / 2)
    for hinge, s in ((x0, 1), (x1, -1)):
        turn = m.rng.choice([0.0, 0.5, 1.35, 1.9])
        c, d = s * math.cos(turn), math.sin(turn)
        at = lambda u, y, o=0.0: (hinge + c * u, y, z + 0.03 + d * u + o)
        for u, v in ((0.0, 0.05), (leaf - 0.05, leaf)):
            q = [at(u, y0), at(v, y0), at(v, y1), at(u, y1)]
            for p in (q, q[::-1]):
                m.face(p, [(0, 0), (1, 0), (1, 1), (0, 1)], METAL, PAINT, (0.85, 0.85, 0.85))
        for y in np.arange(y0 + 0.02, y1 - 0.05, 0.075):
            q = [at(0.05, y, 0.012), at(leaf - 0.05, y, 0.012), at(leaf - 0.05, y + 0.062, -0.012), at(0.05, y + 0.062, -0.012)]
            for p, g in ((q, 0.8), (q[::-1], 0.55)):
                m.face(p, [(0, 0), (1, 0), (1, .1), (0, .1)], METAL, PAINT, (g, g, g))


def w_factory(m, x0, x1, y0, y1, z):
    """잔살이 많은 붙박이 철창. 가운데 한 판이 들려 열린다"""
    backing(m, x0, x1, y0, y1, z, 0.2)
    nx, ny = max(2, round((x1 - x0) / 0.32)), 4
    slot_panes(m, x0, x1, y0, y1, z, nx, ny, 0.011)
    edge(m, x0, x1, y0, y1, z)
    w, h = (x1 - x0) / nx, (y1 - y0) / ny
    i, wide = int(m.rng.integers(0, max(1, nx - 1))), min(2, nx)
    a, b, top, lean = x0 + w * i, x0 + w * (i + wide), y0 + 3 * h, 0.0 if m.flat else m.rng.uniform(0.25, 0.6)
    pane(m, a, b, y0 + h, top, z + 0.004, BLACK, DARK)
    low, o = top - 2 * h * math.cos(lean), z + 0.02 + 2 * h * math.sin(lean)
    q = [(a, low, o), (b, low, o), (b, top, z + 0.02), (a, top, z + 0.02)]
    for p in (q, q[::-1]):
        m.face(p, [(0, 0), (1, 0), (1, 1), (0, 1)], GLASS, FIX, FROST)
    for x in np.linspace(a, b, wide + 1):
        m.rod((x, low, o), (x, top, z + 0.02), 0.013)
    for t in (0, 0.5, 1):
        m.rod((a, low + (top - low) * t, o + (z + 0.02 - o) * t), (b, low + (top - low) * t, o + (z + 0.02 - o) * t), 0.013)


def w_blocks(m, x0, x1, y0, y1, z):
    """유리 벽돌. 푸른 네모 유리가 시멘트 줄눈에 박혔다"""
    m.face([(x0, y0, z - 0.02), (x1, y0, z - 0.02), (x1, y1, z - 0.02), (x0, y1, z - 0.02)], [(x0, -y0), (x1, -y0), (x1, -y1), (x0, -y1)], PLASTER, FIX, (0.40, 0.40, 0.37))
    nx, ny = max(2, round((x1 - x0) / 0.2)), max(2, round((y1 - y0) / 0.2))
    w, h, hole = (x1 - x0) / nx, (y1 - y0) / ny, (int(m.rng.integers(nx)), ny - 2)
    for i in range(nx):
        for j in range(ny):
            g = m.rng.uniform(0.75, 1.15)
            c = BLACK if (i, j) == hole else (0.16 * g, 0.29 * g, 0.26 * g)
            m.box(x0 + w * i + 0.01, x0 + w * (i + 1) - 0.01, y0 + h * j + 0.01, y0 + h * (j + 1) - 0.01, z - 0.02, z + 0.004, DARK if (i, j) == hole else GLASS, FIX, c, "kb")


def w_breeze(m, x0, x1, y0, y1, z):
    """무늬 시멘트 블록으로 막은 창. 동그라미나 마름모"""
    backing(m, x0, x1, y0, y1, z, 0)
    nx, ny, round_ = max(1, round((x1 - x0) / 0.36)), max(2, round((y1 - y0) / 0.36)), m.rng.random() < 0.5
    w, h, c = (x1 - x0) / nx, (y1 - y0) / ny, (0.82, 0.80, 0.76)
    for i in range(nx + 1):
        m.box(x0 + w * i - 0.022, x0 + w * i + 0.022, y0, y1, max(BEHIND, z - 0.07), z, PLASTER, WALL, c, "ktb")
    for j in range(ny + 1):
        m.box(x0, x1, y0 + h * j - 0.022, y0 + h * j + 0.022, max(BEHIND, z - 0.07), z, PLASTER, WALL, c, "klr")
    for i in range(nx):
        for j in range(ny):
            cx, cy = x0 + w * (i + 0.5), y0 + h * (j + 0.5)
            t = np.linspace(0, 2 * math.pi, 21 if round_ else 5)
            r = 0.72 if round_ else 1.0
            ring = [(cx + math.cos(a) * w / 2 * r, cy + math.sin(a) * h / 2 * r, z - 0.03) for a in t]
            for a, b in zip(ring, ring[1:]):
                m.rod(a, b, 0.031, PLASTER, WALL, c)


def w_half(m, x0, x1, y0, y1, z):
    """아래를 벽돌이나 널로 막고 위에만 낮은 창을 남긴 것"""
    cut = y0 + (y1 - y0) * m.rng.uniform(0.4, 0.6)
    turn_deck(m, [w_slide, w_louvre, w_factory])(m, x0, x1, cut + 0.03, y1, z)
    c = [(0.30, 0.15, 0.10), (0.42, 0.40, 0.36), WOOD, (0.34, 0.35, 0.34)][int(m.rng.integers(4))]
    if c == WOOD:
        for y in np.arange(y0, cut - 0.02, 0.15):
            g = m.rng.uniform(0.7, 1.5)
            m.box(x0, x1, y, min(cut, y + 0.142), z - 0.03, z + m.rng.uniform(0, 0.012), PLASTER, FIX, tuple(v * g for v in c), "klr")
    else:
        m.box(x0, x1, y0, cut, z - 0.04, z - 0.005, ZINC if c[0] == 0.34 else PLASTER, FIX, c, "klr")
        if c[0] == 0.30:
            for j, y in enumerate(np.arange(y0 + 0.07, cut, 0.075)):
                m.box(x0, x1, y, y + 0.009, z - 0.005, z - 0.003, PLASTER, FIX, GREY, "klrtb")
                for x in np.arange(x0 + 0.1 * (j % 2) + 0.06, x1, 0.21):
                    m.box(x, x + 0.009, y - 0.066, y, z - 0.005, z - 0.003, PLASTER, FIX, GREY, "klrtb")
    m.box(x0 - 0.03, x1 + 0.03, cut - 0.01, cut + 0.035, z - 0.04, z + 0.05, PLASTER, WALL, (0.7, 0.7, 0.7), "k")


def w_boarded(m, x0, x1, y0, y1, z):
    """널판과 합판, 함석 조각으로 못 박아 막은 창"""
    backing(m, x0, x1, y0, y1, z, 0)
    edge(m, x0, x1, y0, y1, z - 0.01)
    y = y0
    while y < y1 - 0.06:
        h, g = m.rng.uniform(0.1, 0.3), m.rng.uniform(0.6, 1.6)
        c, mat = [(WOOD, PLASTER), ((0.30, 0.19, 0.10), PLASTER), ((0.32, 0.33, 0.32), ZINC), ((0.22, 0.24, 0.22), PLASTER)][int(m.rng.integers(4))]
        t = [m.rng.uniform(-0.025, 0.025) for _ in range(2)]
        a, b, u, v = x0 - m.rng.uniform(0, 0.07), x1 + m.rng.uniform(0, 0.07), y, min(y1 + 0.03, y + h)
        m.face([(a, u + t[0], z + 0.016), (b, u + t[1], z + 0.016), (b, v + t[1], z + 0.016), (a, v + t[0], z + 0.016)], [(a, -u), (b, -u), (b, -v), (a, -v)], mat, FIX, tuple(q * g for q in c))
        y += h + (m.rng.uniform(0.04, 0.12) if m.rng.random() < 0.3 else 0.006)


def w_aircon(m, x0, x1, y0, y1, z):
    """창 아래쪽을 막고 에어컨을 끼운 창"""
    x = (x0 + x1) / 2 + m.rng.uniform(-0.15, 0.15) * (x1 - x0 - 0.7)
    mid = y0 + 0.47
    turn_deck(m, [w_slide, w_factory, w_louvre])(m, x0, x1, mid, y1, z)
    m.box(x0, x1, y0, mid - 0.02, z - 0.03, z, PLASTER, FIX, WOOD if m.rng.random() < 0.5 else (0.45, 0.44, 0.40), "klr")
    aircon(m, x, y0 + 0.03, z, False)


def w_tophung(m, x0, x1, y0, y1, z):
    """위에 경첩을 달아 아래가 들리는 유리문 여러 짝"""
    backing(m, x0, x1, y0, y1, z, 0.35)
    n = max(1, round((x1 - x0) / 0.6))
    w = (x1 - x0) / n
    edge(m, x0, x1, y0, y1, z)
    for k in range(n):
        a, b, lean = x0 + w * k + 0.015, x0 + w * (k + 1) - 0.015, float(m.rng.choice([0.0, 0.12, 0.35, 0.6]))
        h = (y1 - y0) - 0.03
        low, o = y1 - 0.015 - h * math.cos(lean), z + 0.012 + h * math.sin(lean)
        q = [(a, low, o), (b, low, o), (b, y1 - 0.015, z + 0.012), (a, y1 - 0.015, z + 0.012)]
        for p in (q, q[::-1]):
            m.face(p, [(0, 0), (w, 0), (w, 1), (0, 1)], GLASS, FIX, PANE if k % 2 else FROST)
        for p, r in zip(q, q[1:] + q[:1]):
            m.rod(p, r, 0.016)


def w_blind(m, x0, x1, y0, y1, z):
    """창 앞에 대나무 발이나 천, 비닐을 늘어뜨린 것"""
    m.flat = True
    turn_deck(m, [w_slide, w_factory, w_louvre])(m, x0, x1, y0, y1, z)
    low, kind = y0 + (y1 - y0) * m.rng.uniform(-0.05, 0.6), int(m.rng.integers(3))
    o = z + 0.07
    if kind == 0:
        for y in np.arange(low, y1 + 0.04, 0.045):
            g = m.rng.uniform(0.75, 1.15)
            m.box(x0 - 0.04, x1 + 0.04, y, y + 0.036, o, o + 0.012, PLASTER, FIX, (0.34 * g, 0.26 * g, 0.14 * g), "klr")
        m.rod((x0 - 0.05, low - 0.02, o + 0.02), (x1 + 0.05, low - 0.02, o + 0.02), 0.035, PLASTER, FIX, (0.36, 0.28, 0.15), 6)
    else:
        n = 9
        c = [(0.20, 0.34, 0.50), (0.46, 0.44, 0.38), (0.42, 0.16, 0.13), (0.24, 0.34, 0.26)][int(m.rng.integers(4))]
        for k in range(n):
            a, b = x0 - 0.05 + (x1 - x0 + 0.1) * k / n, x0 - 0.05 + (x1 - x0 + 0.1) * (k + 1) / n
            q = [(a, low - 0.03 * (k % 3), o + 0.035 * (k % 2)), (b, low - 0.03 * ((k + 1) % 3), o + 0.035 * ((k + 1) % 2)), (b, y1 + 0.06, o), (a, y1 + 0.06, o)]
            shade = c if kind == 2 or k % 2 else (0.60, 0.59, 0.55)
            m.face(q, [(a, 1), (b, 1), (b, 0), (a, 0)], CLOTH, FIX, shade)


def w_vent(m, x0, x1, y0, y1, z):
    """부엌 창. 환풍기 판과 기름때, 양철 굴뚝"""
    n = max(2, round((x1 - x0) / 0.5))
    backing(m, x0, x1, y0, y1, z, 0.1)
    slot_panes(m, x0, x1, y0, y1, z, n, 2)
    edge(m, x0, x1, y0, y1, z)
    w, h = (x1 - x0) / n, (y1 - y0) / 2
    cx, cy, r = x0 + w * (int(m.rng.integers(n)) + 0.5), y0 + h * 1.5, min(w, h) * 0.42
    m.box(cx - w / 2 + 0.01, cx + w / 2 - 0.01, y0 + h, y1, z - 0.01, z + 0.02, METAL, FIX, (0.30, 0.29, 0.25), "k")
    t = np.linspace(0, 2 * math.pi, 13)
    m.face([(cx + math.cos(a) * r, cy + math.sin(a) * r, z + 0.024) for a in t[:-1]], [(math.cos(a), math.sin(a)) for a in t[:-1]], DARK, FIX, BLACK)
    for q in (1.0, 0.6):
        m.path([(cx + math.cos(a) * r * q, cy + math.sin(a) * r * q, z + 0.035) for a in t], 0.007, slot=FIX, color=RUST)
    for a in np.arange(4) * math.pi / 2 + 0.4:
        m.rod((cx, cy, z + 0.035), (cx + math.cos(a) * r, cy + math.sin(a) * r, z + 0.035), 0.012, METAL, FIX, RUST)
    for k in range(5):  # 흘러내린 기름
        x = cx + m.rng.uniform(-0.8, 0.8) * r
        m.box(x, x + m.rng.uniform(0.01, 0.035), y0 + h - m.rng.uniform(0.1, h), y0 + h, z + 0.014, z + 0.016, DARK, FIX, (0.05, 0.04, 0.03), "klrtb")
    if m.rng.random() < 0.5:
        x = x0 + w * 0.3
        c = (0.36, 0.36, 0.34)
        for a, b in (((x, y0 + 0.2, z), (x, y0 + 0.2, z + 0.16)), ((x, y0 + 0.2, z + 0.16), (x, y1 + 0.25, z + 0.16))):
            m.rod(a, b, 0.055, ZINC, FIX, c, 8)


# 창 앞에 덧대는 납작한 창살의 무늬
def g_plain(m, x0, x1, y0, y1, z):
    for x in np.arange(x0, x1 + 0.01, 0.11):
        m.rod((x, y0, z), (x, y1, z), 0.006)
    for y in np.linspace(y0, y1, 4):
        m.rod((x0, y, z), (x1, y, z), 0.007)


def g_sun(m, x0, x1, y0, y1, z):
    """귀퉁이에서 퍼지는 햇살"""
    edge_rods(m, x0, x1, y0, y1, z)
    left = m.rng.random() < 0.5
    cx, s = (x0, 1) if left else (x1, -1)
    w, h = x1 - x0, y1 - y0
    for a in np.linspace(0.12, math.pi / 2 - 0.12, max(5, int(w / 0.2))):
        t = min(w / math.cos(a), h / math.sin(a))
        m.rod((cx + s * math.cos(a) * 0.15, y0 + math.sin(a) * 0.15, z), (cx + s * math.cos(a) * t, y0 + math.sin(a) * t, z), 0.007)
    for r in (0.15, min(w, h) * 0.55):
        m.path([(cx + s * math.cos(a) * r, y0 + math.sin(a) * r, z) for a in np.linspace(0, math.pi / 2, 8)], 0.008)


def g_diamond(m, x0, x1, y0, y1, z):
    edge_rods(m, x0, x1, y0, y1, z)
    w, h = x1 - x0, y1 - y0
    n, k = max(2, round(w / 0.24)), max(3, round(h / 0.34))
    for i in range(n):
        for j in range(k):
            a, b, c, d = x0 + w * i / n, x0 + w * (i + 1) / n, y0 + h * j / k, y0 + h * (j + 1) / k
            m.rod((a, c, z), (b, d, z), 0.006)
            m.rod((b, c, z), (a, d, z), 0.006)


def g_wave(m, x0, x1, y0, y1, z):
    edge_rods(m, x0, x1, y0, y1, z)
    n = max(2, round((x1 - x0) / 0.15))
    for i in range(1, n):
        x = x0 + (x1 - x0) * i / n
        m.path([(x + 0.045 * math.sin(t * 2.2 * math.pi) * (-1) ** i, y0 + (y1 - y0) * t, z) for t in np.linspace(0, 1, 11)], 0.007)


def g_squares(m, x0, x1, y0, y1, z):
    """겹친 네모"""
    edge_rods(m, x0, x1, y0, y1, z)
    n = max(1, round((x1 - x0) / 0.62))
    w, h = (x1 - x0) / n, y1 - y0
    for i in range(n):
        for a, b, c, d in ((0.1, 0.62, 0.38, 0.9), (0.4, 0.92, 0.12, 0.58), (0.24, 0.48, 0.52, 0.76)):
            edge_rods(m, x0 + w * (i + a), x0 + w * (i + b), y0 + h * c, y0 + h * d, z)
        m.rod((x0 + w * (i + 0.5), y0, z), (x0 + w * (i + 0.5), y0 + h * 0.12, z), 0.007)
        m.rod((x0 + w * (i + 0.36), y0 + h * 0.9, z), (x0 + w * (i + 0.36), y1, z), 0.007)
        m.rod((x0 + w * (i + 1), y0, z), (x0 + w * (i + 1), y1, z), 0.007)


def edge_rods(m, x0, x1, y0, y1, z, r=0.008):
    m.path([(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z), (x0, y0, z)], r)


def g_box(m, x0, x1, y0, y1, z):
    """한 뼘쯤 나온 창살 상자. 바닥에 화분과 그릇"""
    o, y0 = z + m.rng.uniform(0.18, 0.34), y0 - 0.06
    for y in (y0, (y0 + y1) / 2, y1):
        m.path([(x0, y, z - 0.03), (x0, y, o), (x1, y, o), (x1, y, z - 0.03)], 0.01)
    for x in np.arange(x0, x1 + 0.01, 0.12):
        m.rod((x, y0, o), (x, y1, o), 0.006)
        m.rod((x, y0, z), (x, y0, o), 0.006)
    for x in np.arange(x0 + 0.15, x1 - 0.1, 0.3):
        roll = m.rng.random()
        if roll < 0.35:
            plant(m, x, y0, (z + o) / 2, 0.2)
        elif roll < 0.6:
            c = [(0.45, 0.10, 0.08), (0.14, 0.26, 0.40), (0.50, 0.48, 0.42)][int(m.rng.integers(3))]
            m.box(x - 0.08, x + 0.08, y0, y0 + m.rng.uniform(0.06, 0.2), (z + o) / 2 - 0.05, (z + o) / 2 + 0.05, PLASTER, FIX, c, "kb")


WINDOWS = [None, w_slide, w_shutters, w_factory, w_louvre, None, w_slide, w_half, w_aircon, w_tophung, None, w_blocks, w_blind, w_slide, w_vent, w_breeze, None, w_boarded, w_factory]  # None은 강철 여닫이. 사진에 가장 많다
NARROW = [None, w_louvre, w_tophung, w_breeze, w_factory, w_boarded, None, w_shutters, w_blocks, w_slide]
GRILLES = [g_plain, g_sun, g_diamond, g_box, g_wave, g_squares, g_box]


def casement(m, x0, x1, y0, y1, z, panes, grille=False):
    """구멍 하나에 창을 단다. 종류는 차례로 돌아가고, grille이면 앞에 창살을 덧댄다"""
    kind = turn_deck(m, WINDOWS if x1 - x0 > 0.7 else NARROW)
    if grille and kind in (w_shutters, w_tophung, w_aircon, w_blind, w_breeze, w_boarded):  # 창살과 부딪히는 창
        kind = w_slide
    m.flat = grille
    if kind:
        kind(m, x0, x1, y0, y1, z)
    else:
        steel_casement(m, x0, x1, y0, y1, z, panes, grille)
    if grille:
        turn_deck(m, GRILLES)(m, x0, x1, y0, y1, z + 0.05)


def canopy(m, x0, x1, y, z, reach, color=(0.30, 0.29, 0.27), drop=0.13):
    """차양. 골함석이 가장 많고 줄무늬 천, 푸른 비닐, 시멘트 판, 널판이 섞인다"""
    kind = turn_deck(m, ["zinc", "cloth", "zinc", "plastic", "slab", "zinc", "boards"])
    if kind == "slab":
        m.box(x0, x1, y - 0.07, y, z, z + reach, PLASTER, WALL, (0.62, 0.60, 0.56), "k")
        return
    n = max(4, int((x1 - x0) / (0.1 if kind in ("zinc", "plastic") else 0.21)))
    if kind == "plastic":
        color = [(0.10, 0.28, 0.20), (0.14, 0.26, 0.38), (0.40, 0.38, 0.22)][int(m.rng.integers(3))]
    stripe = [(0.13, 0.28, 0.45), (0.45, 0.12, 0.09), (0.13, 0.33, 0.22)][int(m.rng.integers(3))]
    for k in range(n):
        a, b = x0 + (x1 - x0) * k / n, x0 + (x1 - x0) * (k + 1) / n
        u, v = (0.012 if k % 2 else -0.012), (-0.012 if k % 2 else 0.012)
        mat, c = ZINC, color
        if kind == "cloth":
            u = v = 0.0
            mat, c = CLOTH, stripe if k % 2 else (0.56, 0.55, 0.50)
        elif kind == "boards":
            g = m.rng.uniform(0.6, 1.5)
            u = v = m.rng.uniform(0, 0.02)
            mat, c = PLASTER, tuple(q * g for q in WOOD)
        p = [(a, y - drop + u, z + reach), (b, y - drop + v, z + reach), (b, y + v, z), (a, y + u, z)]
        uv = [(a, reach), (b, reach), (b, 0), (a, 0)]
        m.face(p, uv, mat, FIX, c)
        m.face(p[::-1], uv[::-1], mat, FIX, tuple(q * 0.5 for q in c))
        if kind == "cloth":  # 앞에 늘어진 단
            q = [(a, y - drop - 0.14 - 0.03 * (k % 2), z + reach), (b, y - drop - 0.14 - 0.03 * (k % 2), z + reach), (b, y - drop, z + reach), (a, y - drop, z + reach)]
            m.face(q, [(a, .2), (b, .2), (b, 0), (a, 0)], CLOTH, FIX, c)
            m.face(q[::-1], [(a, .2), (b, .2), (b, 0), (a, 0)], CLOTH, FIX, tuple(t * 0.6 for t in c))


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


def aircon(m, x, y, z, bracket=True):
    """창틀형 에어컨 여섯 가지: 가로살, 세로살, 둥근 바람구멍, 나무 상자, 비닐을 씌운 것, 넓적한 것"""
    kind = turn_deck(m, ["rows", "columns", "round", "box", "wrapped", "flat"])
    w, h, d = {"rows": (0.30, 0.38, 0.38), "columns": (0.33, 0.42, 0.34), "round": (0.31, 0.44, 0.30), "box": (0.38, 0.50, 0.44), "wrapped": (0.33, 0.42, 0.40), "flat": (0.42, 0.30, 0.30)}[kind]
    body = {"box": WOOD, "wrapped": (0.10, 0.20, 0.32)}.get(kind) or [(0.42, 0.41, 0.36), (0.30, 0.33, 0.32), (0.46, 0.40, 0.28), (0.24, 0.19, 0.14)][int(m.rng.integers(4))]
    m.box(x - w, x + w, y, y + h, max(BEHIND, z - 0.1), z + d, PLASTER if kind == "box" else CLOTH if kind == "wrapped" else METAL, FIX, body, "k")
    o, slit = z + d, (0.12, 0.12, 0.11)
    if kind in ("rows", "flat"):
        for k in range(int((h - 0.06) / 0.055)):
            m.box(x - w + 0.04, x + w - (0.04 if kind == "rows" else 0.24), y + 0.04 + 0.055 * k, y + 0.07 + 0.055 * k, o, o + 0.012, METAL, FIX, slit, "klr")
        if kind == "flat":
            m.box(x + w - 0.2, x + w - 0.04, y + 0.05, y + h - 0.05, o, o + 0.01, METAL, FIX, (0.20, 0.19, 0.17), "k")
    elif kind == "columns":
        for k in range(9):
            m.box(x - w + 0.05 + 0.065 * k, x - w + 0.085 + 0.065 * k, y + 0.14, y + h - 0.05, o, o + 0.01, METAL, FIX, slit, "ktb")
        m.box(x - w + 0.05, x + w - 0.05, y + 0.04, y + 0.1, o, o + 0.01, METAL, FIX, slit, "klr")
    elif kind == "round":
        t = np.linspace(0, 2 * math.pi, 15)[:-1]
        m.face([(x + math.cos(a) * 0.17, y + h / 2 + math.sin(a) * 0.17, o + 0.004) for a in t], [(math.cos(a), math.sin(a)) for a in t], DARK, FIX, BLACK)
        for q in (0.17, 0.11, 0.05):
            m.path([(x + math.cos(a) * q, y + h / 2 + math.sin(a) * q, o + 0.014) for a in [*t, 0]], 0.006, slot=FIX, color=(0.3, 0.3, 0.28))
    elif kind == "box":
        for k in range(4):
            v = y + 0.05 + 0.11 * k
            m.face([(x - w + 0.03, v, o + 0.05), (x + w - 0.03, v, o + 0.05), (x + w - 0.03, v + 0.09, o + 0.005), (x - w + 0.03, v + 0.09, o + 0.005)], [(0, 0), (w, 0), (w, .1), (0, .1)], PLASTER, FIX, tuple(1.6 * q for q in WOOD))
        m.box(x - w - 0.05, x + w + 0.05, y + h, y + h + 0.02, z, o + 0.08, DARK, FIX, (0.07, 0.07, 0.07), "k")
    else:
        for v in (0.12, 0.3):
            m.path([(x - w - 0.008, y + v, z), (x - w - 0.008, y + v, o + 0.008), (x + w + 0.008, y + v, o + 0.008), (x + w + 0.008, y + v, z)], 0.008, slot=FIX, color=(0.45, 0.10, 0.07))
    if not bracket:
        return
    for s in (-w + 0.05, w - 0.05):
        m.rod((x + s, y - 0.02, z), (x + s, y - 0.02, z + d + 0.02), 0.012, METAL, FIX, RUST)
        m.rod((x + s, y - 0.35, z), (x + s, y - 0.02, z + d - 0.02), 0.01, METAL, FIX, RUST)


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
    pattern = k % 8  # 세로살, 소용돌이, 큰 햇살, 배가 나온 것, 촘촘한 그물, 유리를 끼운 것, 반은 천막, 짝을 갈아 끼운 것
    if pattern == 2:
        for a, b in ((-W / 2 + 0.03, 0.0), (0.0, W / 2 - 0.03)):
            g_sun(m, a, b, 0.12, 2.42, z)
            m.path([(a, 1.2, z), (b, 1.2, z)], 0.013)
        bars(m, 0.12, 2.42, z - 0.02, step=W)
    elif pattern == 3:  # 허리 아래가 둥글게 나온 창살
        for x in np.arange(-W / 2 + 0.05, W / 2, 0.13):
            m.path([(x, 0.12, z), (x, 0.25, z + 0.2), (x, 0.55, z + 0.3), (x, 0.95, z + 0.12), (x, 1.2, z), (x, 2.42, z)], 0.0075)
        for y, o in ((0.12, 0.0), (0.55, 0.3), (1.2, 0.0), (2.42, 0.0)):
            m.rod((-W / 2, y, z + o), (W / 2, y, z + o), 0.013)
        bars(m, 0.12, 2.42, z - 0.02, step=W)
    elif pattern == 4:
        g_diamond(m, -W / 2 + 0.02, W / 2 - 0.02, 0.12, 2.42, z)
        bars(m, 0.12, 2.42, z - 0.01, step=W)
    elif pattern == 5:  # 나중에 유리를 끼워 방으로 쓴다
        bars(m, 0.95, 2.42, z, step=W)
        m.box(-W / 2, W / 2, 0.12, 0.95, z - 0.03, z, METAL, PAINT, (0.85, 0.85, 0.85))
        for a, b in ((-W / 2 + 0.03, -W / 6), (-W / 6, W / 6), (W / 6, W / 2 - 0.03)):
            if m.rng.random() < 0.8:
                slot_panes(m, a, b, 0.97, 2.4, z - 0.012, 2, 3)
    elif pattern == 7:
        bars(m, 0.12, 2.42, z, step=W)
        for a, b in ((-W / 2 + 0.03, -W / 6), (-W / 6, W / 6), (W / 6, W / 2 - 0.03)):
            turn_deck(m, GRILLES[:3] + GRILLES[4:6])(m, a, b, 0.12, 2.42, z)
    else:
        bars(m, 0.12, 2.42, z, rails=(4, 4, 0, 0, 0, 0, 6)[pattern], step=(0.115, 0.13, 0, 0, 0, 0, 0.2)[pattern], scroll=pattern == 1)
    if pattern == 6:
        n, a0, c = 10, -W / 2 + (W / 2 if k % 16 > 8 else 0.05), [(0.13, 0.28, 0.45), (0.38, 0.36, 0.30), (0.12, 0.30, 0.22)][k // 8 % 3]
        for q in range(n):
            a, b = a0 + 1.5 * q / n, a0 + 1.5 * (q + 1) / n
            y = 0.8 + 0.06 * math.sin(q * 1.3 + k)
            m.face([(a, y, z + 0.03 + 0.03 * (q % 2)), (b, y, z + 0.03 + 0.03 * ((q + 1) % 2)), (b, 2.4, z + 0.03), (a, 2.4, z + 0.03)], [(a, 1), (b, 1), (b, 0), (a, 0)], CLOTH, FIX, c if q % 2 else (0.55, 0.54, 0.48))
    if pattern in (0, 1) and k // 8 % 2:  # 아래를 철판으로 막은 것
        m.box(-W / 2, W / 2, 0.12, 0.85, z - 0.03, z - 0.015, METAL, PAINT, (0.8, 0.8, 0.8))
    if pattern == 0 and k // 8 % 3 == 2:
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
    kind = k % 6  # 앞을 막은 모양: 민판, 구멍 블록, 세로 살, 물결 함석, 가로 홈, 타일 띠
    if kind == 1:
        m.box(-W / 2, W / 2, 0.0, 0.25, OUT - 0.08, OUT, PLASTER, PAINT, WHITE)
        w_breeze(m, -W / 2 + 0.05, W / 2 - 0.05, 0.25, 0.98, OUT)
    elif kind == 2:
        m.box(-W / 2, W / 2, 0.0, 0.2, OUT - 0.08, OUT, PLASTER, PAINT, WHITE)
        for x in np.arange(-W / 2 + 0.05, W / 2 - 0.05, 0.17):
            m.box(x, x + 0.08, 0.2, 0.98, OUT - 0.07, OUT - 0.01, PLASTER, PAINT, WHITE, "tb")
    elif kind == 3:
        x = np.linspace(-W / 2, W / 2, 41)
        for a, b, i in zip(x, x[1:], range(40)):
            m.face([(a, 0.0, OUT - 0.03 * (i % 2)), (b, 0.0, OUT - 0.03 * ((i + 1) % 2)), (b, 1.0, OUT - 0.03 * ((i + 1) % 2)), (a, 1.0, OUT - 0.03 * (i % 2))], [(a, 0), (b, 0), (b, 1), (a, 1)], ZINC, PAINT, (0.8, 0.8, 0.8))
        m.box(-W / 2, W / 2, 0.0, 1.0, OUT - 0.08, OUT - 0.04, METAL, FIX, DIRTY, "lrtb")
    else:
        m.box(-W / 2, W / 2, 0.0, 1.0, OUT - 0.08, OUT, PLASTER, PAINT, WHITE)
        if kind == 4:
            for y in (0.22, 0.42, 0.62, 0.82):
                m.box(-W / 2, W / 2, y - 0.03, y + 0.03, OUT, OUT + 0.035, PLASTER, PAINT, (0.88, 0.88, 0.88), "klr")
        elif kind == 5:
            for i in range(20):
                for j in range(2):
                    g = m.rng.uniform(0.8, 1.2)
                    a = -W / 2 + W * i / 20
                    m.box(a + 0.006, a + W / 20 - 0.006, 0.55 + 0.17 * j, 0.71 + 0.17 * j, OUT, OUT + 0.012, GLASS, FIX, [(0.16 * g, 0.30 * g, 0.27 * g), (0.45 * g, 0.42 * g, 0.34 * g)][(i + j) % 2], "k")
    m.box(-W / 2, W / 2, 0.98, 1.04, OUT - 0.1, OUT + 0.03, PLASTER, PAINT, (0.75, 0.75, 0.75))
    if k % 3:
        if k % 3 == 1:
            bars(m, 1.04, 2.42, OUT - 0.02, rails=3, sides=False)
        else:
            for a, b in ((-W / 2 + 0.03, 0.0), (0.0, W / 2 - 0.03)):
                turn_deck(m, GRILLES[:3] + GRILLES[4:6])(m, a, b, 1.04, 2.42, OUT - 0.02)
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
    holes = [[(-1.3, 1.3, 1.02, 2.2)], [(-1.45, 1.45, 0.75, 2.25)], [(-1.3, -0.2, 1.0, 2.15), (0.2, 1.3, 1.0, 2.15)], [(-1.35, 0.2, 1.0, 2.2), (0.55, 1.3, 1.35, 2.2)], [(-1.4, -0.6, 0.9, 2.2), (-0.4, 0.4, 0.9, 2.2), (0.6, 1.4, 0.9, 2.2)]][k % 5]
    wide = len(holes) == 1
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
    kinds = [[(-1.35, -0.15, 0.95, 2.15), (0.25, 1.3, 0.95, 2.15)], [(-1.2, 1.2, 0.95, 2.15)], [(-0.7, 0.7, 0.95, 2.2)],
             [(-1.35, -0.55, 0.95, 2.15), (-0.35, 0.35, 0.95, 2.15), (0.55, 1.35, 0.95, 2.15)], [(-1.3, 0.35, 0.9, 2.2), (0.75, 1.25, 1.4, 2.1)]]
    holes = kinds[k % 5]
    z = 0.12
    wall_with_holes(m, holes, z)
    sides(m, z)
    for h in holes:
        casement(m, *h, z - 0.04, max(2, round((h[1] - h[0]) / 0.38)), k % 4 == 3)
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
    holes = [[(-0.9, -0.35, 1.0, 2.05), (0.35, 1.0, 1.0, 2.05)], [(-0.4, 0.35, 1.0, 2.0)], [(-1.0, -0.65, 0.9, 2.05), (0.0, 0.8, 0.9, 2.05)], [(-0.6, 0.6, 1.0, 2.05)], [(-1.2, -0.75, 1.45, 2.0), (-0.3, 0.6, 0.95, 2.1)]][k % 5]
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


KINDS = {"C": (cage, 48), "P": (parapet, 24), "E": (enclosed, 40), "A": (arches, 6), "W": (windows, 60), "S": (small, 40),
         "B": (blank, 4), "V": (vents, 1), "T": (stairs, 6), "M": (patch, 12), "L": (lid, 3)}


def build():
    """(이름, 번호) → 꼭짓점(N,13)과 번호 목록, 가는 막대의 꼭짓점과 번호 목록"""
    out = {}
    for name, (make, count) in KINDS.items():
        for k in range(count):
            m = Part(ord(name) * 100 + k)
            make(m, k)
            v, bar_v = np.array(m.v, "<f4"), np.array(m.bar_v, "<f4").reshape(-1, 13)
            for p in (v, bar_v):  # 벽 뒤가 바로 방이다. 벽면보다 안쪽으로 들어간 것은 앞으로 당긴다
                p[p[:, 2] < 0, 2] = BEHIND
            out[name, k] = (v, np.array(m.i, "<i4"), bar_v, np.array(m.bar_i, "<i4"))
    return out


if __name__ == "__main__":
    for key, (v, i, bar_v, bar_i) in build().items():
        print(key, len(v), len(i) // 3, len(bar_v), len(bar_i) // 3)
