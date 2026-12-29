"""주변 동네 길가의 물건: 표지판, 건널목 등, 소화전, 우체통, 노점, 드럼통, 쓰레기 더미.

python3 tools/props/roadside.py [이름 ...]  →  game/props/*.gltf 와 data/props_roadside.csv
그림은 roadside_art.py가 먼저 만든다. 치수는 모두 추정이다. 원점은 바닥이고 앞(+z)이 찻길이나 손님 쪽이다.
"근거"의 사진은 모양을 철거 전 사진에서 본 것, 기록은 있었다는 글만 본 것이다.
"""
import csv
import json
import sys
import zlib
from pathlib import Path

import numpy as np

from mesh import Mesh, V, fillet, sag
from north import crown
from parts import TAU, ball, cbox, clathe, cup, ctube, flywheel, pillow
from props import OUT, ROOT

ART = json.loads((Path(__file__).parent / "roadside.json").read_text())
PROPS = {}
GALV, DARK, RED, CREAM = (0.56, 0.58, 0.57), (0.10, 0.11, 0.11), (0.62, 0.10, 0.07), (0.78, 0.75, 0.64)
STRAW, GREEN, BLUE = (0.66, 0.50, 0.28), (0.14, 0.34, 0.24), (0.16, 0.30, 0.52)


def prop(name, solid, basis, note):
    def wrap(fn):
        PROPS[name] = (fn, solid, basis, note)
        return fn
    return wrap


def art(m, name, w, h, at, turn=0, tilt=0, shape="box"):
    """그림 한 장. shape가 disc나 give면 그 모양으로 오린다. +z를 본다."""
    u0, v0, u1, v1 = ART[name]
    if shape == "disc":
        q = np.linspace(0, TAU, 29)[:-1]
        p = np.c_[np.cos(q), np.sin(q)] * 0.985
    else:
        p = np.array([(-1, 1), (0, -0.94), (1, 1)] if shape == "give" else [(-1, -1), (1, -1), (1, 1), (-1, 1)], float)
    with m.at(at, (tilt, turn, 0)):
        m.color()
        m.add("roadside", np.c_[p * (w / 2, h / 2), np.zeros(len(p))], [(0, 0, 1)] * len(p), np.c_[u0 + (p[:, 0] + 1) / 2 * (u1 - u0), v1 - (p[:, 1] + 1) / 2 * (v1 - v0)], [(0, i, i + 1) for i in range(1, len(p) - 1)])


def plate(m, name, r, at, turn=0, shape="disc"):
    """표지판: 그림과 회색 뒷판"""
    art(m, name, 2 * r, 2 * r, np.array(at) + (0, 0, 0.012) if not turn else at, turn, shape=shape)
    m.color(0.42, 0.43, 0.43)
    q = np.linspace(0, TAU, 29)[:-1] if shape == "disc" else None
    p = np.c_[np.cos(q), np.sin(q)] * r if shape == "disc" else np.array([(-1, 1), (0, -1), (1, 1)] if shape == "give" else [(-1, -1), (1, -1), (1, 1), (-1, 1)], float) * r
    with m.at(at, (0, turn, 0)):
        m.add("plain", np.c_[p, np.full(len(p), 0.004)], [(0, 0, -1)] * len(p), np.zeros((len(p), 2)), [(0, i, i + 1) for i in range(1, len(p) - 1)])
    m.color()


def post(m, high, r=0.038, x=0, z=0, rgb=GALV):
    clathe(m, rgb, [(r, -0.15), (r, high), (r * 0.6, high + 0.02), (0, high + 0.02)], 12, (x, 0, z))
    clathe(m, (0.42, 0.42, 0.40), [(r * 2.6, -0.1), (r * 2.6, 0.015), (r, 0.03)], 12, (x, 0, z))


def banded(m, high, r, step=0.3, x=0, z=0):
    """검정과 흰색 띠를 칠한 기둥"""
    y, k = -0.1, 0
    while y < high - 0.01:
        t = min(high, (k + 1) * step)
        clathe(m, DARK if k % 2 == 0 else (0.74, 0.73, 0.68), [(r, y), (r, t)], 14, (x, 0, z))
        y, k = t, k + 1


def carton(m, i, size, at, turn=0):
    """글씨가 찍힌 종이 상자"""
    w, h, d = size
    with m.at(at, (0, turn, 0)):
        m.box("carton", size, (0, h / 2, 0), 0.006)
        for a, n in ((0, d), (180, d), (90, w), (-90, w)):
            s = w if a in (0, 180) else d
            c = np.radians(a)
            art(m, f"carton_{i % 8}", s * 0.94, h * 0.9, (np.sin(c) * (n / 2 + 0.002), h / 2, np.cos(c) * (n / 2 + 0.002)), a)
        cbox(m, (0.62, 0.52, 0.34), (w * 0.99, 0.003, 0.06), (0, h + 0.001, 0), 0)


def basket(m, r, h, at, open_top=True, squeeze=0.82):
    """대나무 광주리: 몸통, 테두리, 세로 살"""
    with m.at(at):
        m.color(*(0.95, 0.86, 0.68))
        m.lathe("wicker", [(r * squeeze, 0.0), (r * 0.95, h * 0.5), (r, h)], 20, double=True)
        m.lathe("wicker", [(0, 0.02), (r * squeeze, 0.02)], 20)
        m.color(*STRAW)
        for y, q in ((h, 1.0), (h * 0.52, 0.965)):
            m.tube("plain", [V(np.cos(a) * r * q, y, np.sin(a) * r * q) for a in np.linspace(0, TAU, 21)], 0.012, 6, False)
        m.color()


def heap(m, colors, r, y, count, size, at=(0, 0), squash=0.8, flat=1.0):
    """과일이나 채소를 쌓은 더미"""
    for _ in range(count):
        a, q = m.rng.uniform(0, TAU), np.sqrt(m.rng.random())
        s = size * m.rng.uniform(0.85, 1.1)
        clathe(m, colors[int(m.rng.integers(len(colors)))], [(np.sin(t) * s, -np.cos(t) * s * squash) for t in np.linspace(0.35, np.pi - 0.15, 5)], 7, (at[0] + np.cos(a) * q * r, y + (1 - q * q) * r * 0.45 * flat, at[1] + np.sin(a) * q * r))


def sheet(m, corners, rgb, droop=0.0, n=6, mat="cloth"):
    """네 귀(왼뒤, 오른뒤, 오른앞, 왼앞)에 맨 천"""
    a, b, c, d = (np.array(q, float) for q in corners)
    u, v = np.meshgrid(np.linspace(0, 1, n + 1), np.linspace(0, 1, n + 1))
    p = (a * ((1 - u) * (1 - v))[..., None] + b * (u * (1 - v))[..., None] + c * (u * v)[..., None] + d * ((1 - u) * v)[..., None])
    p[..., 1] -= droop * 16 * u * (1 - u) * v * (1 - v) * m.rng.uniform(0.9, 1.1, u.shape)
    m.color(*rgb)
    m.grid(mat, p, thick=0.004)
    m.color()


def cloth(m, x, y, z, w, h, rgb, turn=0, wave=0.02):
    """걸린 천이나 옷감"""
    u, v = np.meshgrid(np.linspace(-0.5, 0.5, 9), np.linspace(0, 1, 6))
    with m.at((x, y, z), (0, turn, 0)):
        m.color(*rgb)
        m.grid("cloth", np.dstack([u * w * (1 - 0.06 * v), -v * h, wave * np.sin(u * 14 + m.rng.uniform(0, 6)) * (0.3 + v)]), thick=0.003)
        m.color()


def shirt(m, x, y, z, rgb, turn=0, s=1.0):
    """줄에 건 윗옷. 소매가 옆으로 처진다."""
    out = [(-.10, 0), (.10, 0), (.24, -.05), (.40, -.24), (.31, -.32), (.22, -.20), (.21, -.66), (-.21, -.66), (-.22, -.20), (-.31, -.32), (-.40, -.24), (-.24, -.05)]
    with m.at((x, y, z), (0, turn, 0), s):
        m.color(*rgb)
        for side in (1, -1):
            p = [(0, -0.3, 0)] + [(a, b, side * 0.004 + 0.02 * np.sin(a * 11)) for a, b in out]
            m.add("cloth", p, [(0, 0, side)] * len(p), np.zeros((len(p), 2)), [(0, i, i % len(out) + 1) for i in range(1, len(out) + 1)])
        m.color()


def wheel(m, x, y, z, r, w=0.035, axis="x"):
    with m.at((x, y, z), (0, 0, -90) if axis == "x" else (90, 0, 0)):
        clathe(m, DARK, [(0, -w / 2), (r, -w / 2), (r, w / 2), (0, w / 2)], 14, mat="rubber")
        clathe(m, GALV, [(0, -w / 2 - 0.004), (r * 0.45, -w / 2 - 0.004), (r * 0.45, w / 2 + 0.004), (0, w / 2 + 0.004)], 10)


# --- 사진에서 모양을 본 것 -------------------------------------------------------
@prop("beacon", True, "사진", "건널목 옆의 노란 공 등과 검정·흰 띠 기둥. GW44692 왼쪽에 둘")
def _(m):
    banded(m, 2.35, 0.045)
    clathe(m, (0.2, 0.2, 0.2), [(0.05, 2.33), (0.075, 2.36), (0.05, 2.40)], 14)
    ball(m, (0.93, 0.62, 0.10), 0.165, (0, 2.55, 0), sides=20)


@prop("hydrant", True, "사진", "빨간 기둥 소화전. 굵은 몸통 위에 옆으로 나온 큰 머리와 뚜껑. GW22835 오른쪽")
def _(m):
    m.color(0.68, 0.13, 0.08)
    m.lathe("plain", [(0.17, -0.08), (0.17, 0.05), (0.15, 0.07), (0.115, 0.12), (0.10, 0.18), (0.10, 0.28), (0.125, 0.30), (0.125, 0.345), (0.10, 0.365), (0.105, 0.6), (0.15, 0.66), (0.165, 0.76), (0.15, 0.86), (0.09, 0.92), (0.05, 0.94), (0.05, 0.99), (0, 0.99)], 20)
    m.tube("plain", [(0, 0.76, 0), (0, 0.755, 0.17), (0, 0.72, 0.235)], [0.10, 0.09, 0.085], 14)
    m.tube("plain", [(0, 0.722, 0.225), (0, 0.69, 0.285)], 0.105, 14)
    for a in np.linspace(0, TAU, 7)[:-1]:
        m.tube("plain", [(np.cos(a) * 0.14, 0.05, np.sin(a) * 0.14), (np.cos(a) * 0.14, 0.075, np.sin(a) * 0.14)], 0.014, 6)
    m.box("plain", (0.05, 0.05, 0.05), (0, 1.0, 0), 0.006)
    m.tube("iron", sag((0.1, 0.78, 0.1), (0.05, 0.66, 0.28), 0.08), 0.006, 5)
    m.color()


@prop("pillar_power", True, "사진", "콘크리트 받침 위의 좁고 높은 하늘색 배전 기둥. GW22836 왼쪽")
def _(m):
    cbox(m, (0.66, 0.65, 0.60), (0.62, 0.24, 0.5), (0, 0.06, 0), 0.012, "plaster")
    cbox(m, (0.50, 0.62, 0.68), (0.46, 1.42, 0.34), (0, 0.89, 0), 0.02, "enamel")
    cbox(m, (0.46, 0.58, 0.64), (0.52, 0.05, 0.40), (0, 1.62, 0), 0.015, "enamel")
    cbox(m, (0.44, 0.55, 0.61), (0.38, 1.24, 0.012), (0, 0.88, 0.172), 0.004, "enamel")
    for y in (0.42, 1.34):
        m.tube("iron", [(-0.2, y - 0.04, 0.18), (-0.2, y + 0.04, 0.18)], 0.01, 6)
        for k in range(4):
            cbox(m, DARK, (0.2, 0.01, 0.004), (0, y + 0.025 * k, 0.179), 0)
    cbox(m, (0.62, 0.52, 0.14), (0.12, 0.10, 0.004), (0.05, 1.1, 0.179), 0)
    m.box("iron", (0.02, 0.12, 0.03), (0.15, 0.88, 0.19), 0.004)


@prop("sign_keepleft", True, "사진", "섬과 갈림길의 파란 화살표 원판. 낮은 기둥. GW44692 왼쪽 끝")
def _(m):
    post(m, 1.25)
    plate(m, "keepleft", 0.30, (0, 1.02, 0.05))


@prop("stop_minibus", True, "사진", "초록 틀에 노란 판을 단 소형버스 정류장 기둥. 색과 크기는 fl_bc1fcfc1, 글자는 추정")
def _(m):
    post(m, 2.75)
    with m.at((0.26, 2.42, 0)):
        cbox(m, GREEN, (0.5, 0.52, 0.03), (0, 0, 0), 0.006)
        for turn in (0, 180):
            art(m, "minibus", 0.48, 0.5, (0, 0, 0.017 if not turn else -0.017), turn)
    m.box("iron", (0.07, 0.04, 0.05), (0.02, 2.6, 0), 0.004)
    m.box("iron", (0.07, 0.04, 0.05), (0.02, 2.24, 0), 0.004)
    art(m, "timetable", 0.3, 0.42, (0, 1.45, 0.044))


def drum(m, mat, r, h, at, lid=False):
    with m.at(at):
        m.lathe(mat, [(0, 0.01), (r, 0.0), (r, h * 0.31), (r + 0.014, h * 0.33), (r, h * 0.35), (r, h * 0.64), (r + 0.014, h * 0.66), (r, h * 0.68), (r, h), (r + 0.01, h + 0.008), (r - 0.012, h)], 22)
        m.lathe(mat, [(r - 0.012, h), (r - 0.012, h - (0.02 if lid else 0.3)), (0, h - (0.02 if lid else 0.3))], 22)


@prop("drums_basket", True, "사진", "길가에 세운 찌그러진 쇠 드럼통 둘. 하나에는 초록 잎이 든 광주리를 얹음. GW22836 가운데")
def _(m):
    drum(m, "zinc", 0.29, 0.87, (-0.36, 0, 0), True)
    basket(m, 0.27, 0.36, (-0.36, 0.86, 0))
    crown(m, (-0.36, 1.22, 0), (0.24, 0.16, 0.24), 110, 0.07, (0.24, 0.40, 0.17))
    drum(m, "zinc", 0.28, 0.84, (0.36, 0, -0.04))
    m.color(0.46, 0.36, 0.24)
    for _ in range(5):
        p = V(0.36 + m.rng.uniform(-0.15, 0.15), 0.5, -0.04 + m.rng.uniform(-0.15, 0.15))
        m.tube("wood", [p, p + V(m.rng.uniform(-0.12, 0.12), m.rng.uniform(0.45, 0.8), m.rng.uniform(-0.12, 0.12))], 0.013, 5)
    m.color()


def bag(m, at, s, rgb):
    """묶은 비닐봉지"""
    q, h = np.linspace(0, TAU, 13), [(0.62, 0.0), (0.98, 0.18), (1.0, 0.42), (0.82, 0.68), (0.4, 0.88), (0.10, 0.97), (0.16, 1.10), (0.05, 1.16)]
    wob = 1 + m.rng.uniform(-0.13, 0.13, (len(h), 12))
    wob = np.c_[wob, wob[:, 0]]
    p = np.array([[(np.cos(a) * r * wob[i, k] * s * 0.62, y * s, np.sin(a) * r * wob[i, k] * s * 0.62) for k, a in enumerate(q)] for i, (r, y) in enumerate(h)])
    with m.at(at, (m.rng.uniform(-16, 16), m.rng.uniform(0, 360), m.rng.uniform(-16, 16))):
        m.color(*rgb)
        m.grid("plain", p[::-1], double=False)
        m.color()


@prop("bags_white", True, "사진", "길가에 무더기로 내놓은 흰 비닐 쓰레기봉지와 흩어진 종이. GW44692 아래")
def _(m):
    tones = [(0.80, 0.80, 0.77), (0.74, 0.75, 0.74), (0.82, 0.77, 0.72), (0.66, 0.70, 0.74), (0.80, 0.62, 0.58)]
    for k in range(17):
        a, r = m.rng.uniform(0, TAU), 0.62 * np.sqrt(m.rng.random())
        up = max(0, 0.34 - r * 0.42) * (k % 2)
        bag(m, (np.cos(a) * r * 1.25, up, np.sin(a) * r * 0.66), m.rng.uniform(0.27, 0.42), tones[int(m.rng.integers(5))])
    for _ in range(12):
        with m.at((m.rng.uniform(-1.0, 1.0), 0.012, m.rng.uniform(-0.6, 0.65)), (m.rng.uniform(-7, 7), m.rng.uniform(0, 360), 0)):
            cbox(m, [(0.72, 0.70, 0.62), (0.55, 0.45, 0.30), (0.7, 0.3, 0.24)][int(m.rng.integers(3))], (m.rng.uniform(0.08, 0.2), 0.004, m.rng.uniform(0.06, 0.15)), (0, 0, 0), 0)
    m.press()


def wear(m, kind, x, y, z, rgb, turn=0, s=1.0, pattern=None, trim=None):
    """옷걸이에 걸어 앞을 보이게 한 옷. kind는 shirt, tee, dress, trousers. pattern은 stripe, check, band"""
    k, trim = m.rng.uniform(0, 6), trim or tuple(0.55 * c for c in rgb)
    long = {"shirt": 0.68, "tee": 0.58, "dress": 0.96, "trousers": 0.84}[kind]

    def tone(u, v):
        t = 0.80 + 0.16 * np.cos(u * 6 + k) * (0.3 + 0.7 * v) + 0.05 * np.sin(u * 15 + 2 * k) * v
        stripe = lambda q, n: np.where(np.floor(q * n) % 2 == 0, 1.0, 0.55)
        return t * {"stripe": lambda: stripe(u + 1, 7), "band": lambda: stripe(v, 9), "check": lambda: 0.5 * (stripe(u + 1, 5) + stripe(v, 9))}.get(pattern, lambda: 1.0)()

    def panel(half, y0, y1, thick, cx=0.0, tilt=0.0, cols=29 if pattern in ("stripe", "check") else 13, rows=19 if pattern in ("band", "check") else 8):
        """앞뒤가 부푼 천. half와 y0은 u나 v의 함수"""
        v = np.linspace(0, 1, rows)
        for side in (1, -1):  # 앞판은 거꾸로 이어 바깥을 보게 한다
            u, v2 = np.meshgrid(np.linspace(side, -side, cols), v)
            w, top = half(v2), y0(u)
            fold = 0.013 * np.sin(u * 6 + k) * v2 + 0.005 * np.sin(u * 15 + 2 * k) * v2
            m.grid("cloth", np.dstack([cx + tilt * v2 + u * w, top * (1 - v2) + y1 * v2, side * thick * np.sqrt(np.clip(1 - u ** 4, 0, 1)) + fold]), double=False, shade=tone(u, v2))

    with m.at((x, y, z), (0, turn, m.rng.uniform(-2, 2)), s):
        m.tube("chrome", [(-0.17, -0.075, 0), (0, -0.01, 0), (0.17, -0.075, 0)], 0.003, 5)
        m.tube("chrome", fillet([(0, -0.01, 0), (0, 0.03, 0), (0.022, 0.045, 0), (0.026, 0.02, 0)], 0.01), 0.002, 4)
        m.color(*rgb)
        if kind == "trousers":
            for side in (-1, 1):
                panel(lambda v: 0.098 - 0.022 * v, lambda u: -0.10 + 0 * u, -long, 0.02, side * 0.092, side * 0.018)
            m.color(*trim)
            m.box("cloth", (0.37, 0.035, 0.046), (0, -0.095, 0), 0.006)
            m.color()
            return
        neck = lambda u: -0.02 - 0.085 * np.abs(u) ** 1.25 - 0.05 * np.clip(1 - (u / 0.34) ** 2, 0, 1)
        panel((lambda v: 0.20 - 0.045 * np.exp(-((v - 0.36) / 0.13) ** 2) + 0.12 * np.clip(v - 0.36, 0, 1)) if kind == "dress" else (lambda v: 0.205 + 0.02 * v), neck, -long, 0.032)
        reach = 0.44 if kind == "shirt" else 0.2
        for side in (-1, 1):  # 소매는 어깨에서 비스듬히 처진다
            u, v = np.meshgrid(np.linspace(0, TAU, 9), np.linspace(0, 1, 5))
            r = 0.072 - 0.024 * v if kind == "shirt" else 0.076 + 0.004 * v
            cx, cy = 0.185 + (0.10 if kind == "shirt" else 0.12) * v ** 0.7, -0.135 - reach * v
            m.grid("cloth", np.dstack([side * (cx + np.cos(u) * r * 0.9), cy + np.cos(u) * r * 0.55 * (1 - v), np.sin(u) * 0.026 + 0.006 * np.sin(v * 9 + k)]), shade=0.78 + 0.16 * np.sin(u + v * 3 + k))
        m.color(*trim)
        rim = [V(0.076 * np.cos(q), -0.034 - 0.045 * max(0.0, np.sin(q)) if np.sin(q) > 0 else -0.026, 0.036 * np.sin(q)) for q in np.linspace(0, TAU, 11)]
        m.tube("cloth", rim, 0.009, 4, False)
        if kind == "shirt":  # 깃, 앞단, 단추, 주머니
            for side in (-1, 1):
                m.add("cloth", [(side * 0.004, -0.09, 0.043), (side * 0.075, -0.03, 0.030), (side * 0.098, -0.075, 0.040), (side * 0.045, -0.125, 0.045)], [(0, 0, 1)] * 4, np.zeros((4, 2)), [(0, 1, 2), (0, 2, 3)] if side < 0 else [(0, 2, 1), (0, 3, 2)])
            m.box("cloth", (0.028, long - 0.12, 0.004), (0, -0.09 - (long - 0.12) / 2, 0.047), 0.001)
            m.color(*(min(1, 0.85 * c + 0.1) for c in rgb))
            m.box("cloth", (0.075, 0.085, 0.004), (0.10, -0.26, 0.044), 0.001)
            m.color(0.80, 0.78, 0.70)
            for i in range(6):
                m.box("plain", (0.009, 0.009, 0.004), (0, -0.13 - i * 0.09, 0.051), 0.001)
        if kind == "dress":
            m.box("cloth", (0.325, 0.024, 0.078), (0, -0.40, 0), 0.006)
        m.color()


def curtain(m, w, top, high, bands, z=0.0, folds=5, deep=0.035):
    """막대에 고리로 건 천. 고리 사이가 처지고 아래로 갈수록 주름이 벌어진다. bands는 (너비, 색)을 되풀이한다"""
    turns, span, x = m.rng.uniform(0, 6), sum(q for q, _ in bands), 0.0
    edges = [0.0]
    colors = []
    while x < 1 - 1e-6:
        for q, rgb in bands:
            if x < 1 - 1e-6:
                x = min(1.0, x + q / span / max(1, round(w / span)))
                edges.append(x)
                colors.append(rgb)
    for a, b, rgb in zip(edges, edges[1:], colors):
        u, v = np.meshgrid(np.linspace(a, b, max(3, int((b - a) * 70) + 1)), np.linspace(0, 1, 16))
        q = u * TAU * folds
        relief = np.sin(q + 0.5 * np.sin(q * 0.4 + turns) + 0.5 * v) + 0.3 * np.sin(q * 2.2 + turns + v * 2)
        m.color(*rgb)
        m.grid("cloth", np.dstack([(u - 0.5) * w * (1 - 0.05 * v), top - 0.02 * np.sin(q / 2) ** 2 * (1 - v) - (high + 0.018 * np.sin(q * 0.7 + turns)) * v, z + deep * relief * (0.35 + 0.65 * v)]), shade=0.76 + 0.18 * relief / 1.3)
    m.color()


COATS = [(0.62, 0.17, 0.15), (0.74, 0.72, 0.64), (0.20, 0.33, 0.52), (0.68, 0.53, 0.24), (0.28, 0.44, 0.34), (0.70, 0.44, 0.48), (0.16, 0.19, 0.28), (0.52, 0.34, 0.22)]


@prop("rack_cloth", True, "사진", "바퀴 달린 쇠 옷걸이 틀. 앞은 주름진 검은 천으로 가리고 오른쪽 끝에 옷이 드러남. fl_2680fdaa 가운데")
def _(m):
    for x in (-0.62, 0.62):
        m.tube("steel", [(x, 0.09, 0), (x, 1.52, 0)], 0.014, 8)
        m.tube("steel", [(x, 0.1, -0.24), (x, 0.1, 0.24)], 0.014, 8)
        for z in (-0.24, 0.24):
            wheel(m, x, 0.045, z, 0.045, 0.025)
    m.tube("steel", [(-0.7, 1.52, 0), (0.7, 1.52, 0)], 0.015, 8)
    m.tube("steel", [(-0.62, 0.14, 0), (0.62, 0.14, 0)], 0.012, 8)
    with m.at((-0.2, 0, 0)):
        curtain(m, 0.86, 1.545, 1.27, [(1, (0.10, 0.11, 0.15))], 0.25, 4, 0.03)
    with m.at((-0.2, 0, 0)):  # 천이 막대 위로 넘어간 윗단
        m.color(0.09, 0.10, 0.14)
        u, v = np.meshgrid(np.linspace(-0.43, 0.43, 9), np.linspace(0, 1, 6))
        m.grid("cloth", np.dstack([u, 1.545 + 0.02 * np.sin(v * np.pi), -0.03 + 0.28 * v]), shade=0.8 + 0 * u)
        m.color()
    kinds = ["shirt", "dress", "tee"]
    for k in range(12):
        x = -0.55 + k * 0.1
        wear(m, kinds[k % 3], x, 1.49, 0, COATS[k * 3 % 8], 82 + m.rng.uniform(-9, 9), 0.92 if k > 6 else 0.66,  # 천 뒤의 옷은 소매가 천을 뚫지 않게 작게
             [None, "check", "band", "stripe"][k % 4])


def stall_frame(m, rails):
    """시장 자리 사이에 세운 쇠막대 틀. 너비 0.9m"""
    for x in (-0.44, 0.44):
        m.tube("steel", [(x, 0, 0), (x, 2.02, 0)], 0.013, 8)
        cbox(m, (0.34, 0.34, 0.32), (0.05, 0.02, 0.34), (x, 0.01, 0))
    for y in rails:
        m.tube("steel", [(-0.46, y, 0), (0.46, y, 0)], 0.011, 8)


@prop("stall_clothes", False, "추정", "시장 자리 사이의 옷 진열 틀. 앞뒤로 셔츠, 원피스, 바지가 두 단으로 걸림")
def _(m):
    stall_frame(m, (1.96, 1.16))
    top = [("shirt", 0, "check"), ("dress", 5, "band"), ("shirt", 1, None), ("tee", 3, "band"), ("shirt", 2, "stripe"), ("dress", 4, None)]
    low = [("trousers", 6, None), ("trousers", 7, "stripe")]
    for side in (0, 1):
        z, turn = (0.045, 0) if side == 0 else (-0.045, 180)
        for i, (kind, c, pat) in enumerate(top[side * 3:side * 3 + 3]):
            wear(m, kind, (i - 1) * 0.29, 1.91, z * (1 + 0.8 * (i % 2)), COATS[c], turn + m.rng.uniform(-9, 9), 0.92, pat)
        for i, x in enumerate((-0.25, 0.22)):
            kind, c, pat = low[(i + side) % 2]
            wear(m, kind, x, 1.11, z, COATS[c], turn + m.rng.uniform(-8, 8), 0.98, pat)


@prop("stall_clothes_small", False, "추정", "시장 자리 사이의 옷 진열 틀. 아이 옷과 티셔츠가 세 단으로 걸림")
def _(m):
    stall_frame(m, (1.96, 1.38, 0.80))
    kinds, pats = ["tee", "shirt", "tee", "dress"], ["band", None, "stripe", "check", None]
    n = 0
    for side in (0, 1):
        z, turn = (0.04, 0) if side == 0 else (-0.04, 180)
        for r, y in enumerate((1.91, 1.33, 0.75)):
            for i in range(3):
                kind = kinds[(n + r) % 4]
                wear(m, kind, (i - 1) * 0.28, y, z * (1 + 0.7 * (i % 2)), COATS[n * 3 % 8], turn + m.rng.uniform(-12, 12), 0.55 if kind == "dress" else 0.72, pats[n % 5], trim=(0.72, 0.70, 0.62) if n % 3 == 0 else None)
                n += 1


@prop("stall_curtain", False, "사진", "시장 자리 사이에 친 빨강·하양·파랑 줄무늬 천. 천의 무늬는 fl_2680fdaa 가운데 위, 시장에 친 것은 추정")
def _(m):
    stall_frame(m, (1.98,))
    red, white, blue = (0.60, 0.16, 0.14), (0.74, 0.73, 0.68), (0.17, 0.30, 0.52)
    curtain(m, 0.84, 1.98, 1.66, [(0.05, blue), (0.03, white), (0.05, red), (0.03, white), (0.02, blue), (0.03, white)], folds=5)


@prop("stall_curtain_canvas", False, "추정", "시장 자리 사이에 친 빛바랜 풀빛 천막 천. 아래에 덧댄 조각과 해진 단")
def _(m):
    stall_frame(m, (1.98,))
    curtain(m, 0.84, 1.98, 1.58, [(1, (0.26, 0.36, 0.29))], folds=4, deep=0.03)
    with m.at((0.14, 0, 0)):
        curtain(m, 0.26, 0.98, 0.3, [(1, (0.42, 0.42, 0.34))], 0.028, 1, 0.012)


@prop("buckets_sacks", True, "사진", "턱 옆의 흰 통과 구겨진 누런 종이 자루 둘, 엎질러진 종이. GW22835 가운데")
def _(m):
    def bucket(x, z, r, h, rgb):
        clathe(m, rgb, [(0, 0.004), (r * 0.8, 0), (r, h), (r + 0.012, h), (r + 0.012, h - 0.025), (r, h - 0.025)], 18, (x, 0, z))
        clathe(m, tuple(0.45 * v for v in rgb), [(r - 0.006, h), (r * 0.9, h * 0.6), (0, h * 0.6)], 18, (x, 0, z))
    bucket(-0.42, 0.04, 0.16, 0.36, (0.78, 0.77, 0.72))
    for x, z, s in ((-0.02, 0, 1.0), (0.36, 0.07, 0.9)):
        q = np.linspace(0, TAU, 15)
        p = np.array([[((0.17 + 0.05 * y) * s * np.sign(np.cos(a)) * abs(np.cos(a)) ** 0.6 * (1 + 0.05 * np.sin(3 * a + y * 9)), y * 0.42 * s + (0.05 * np.sin(4 * a) if y == 1 else 0), (0.12 + 0.04 * y) * s * np.sign(np.sin(a)) * abs(np.sin(a)) ** 0.6) for a in q] for y in (0, 0.25, 0.5, 0.75, 1)])
        with m.at((x, 0, z), (0, m.rng.uniform(-20, 20), 0)):
            m.color(1, 0.9, 0.72)
            m.grid("carton", p)
            m.color()
            crown(m, (0, 0.36 * s, 0), (0.15, 0.09, 0.11), 40, 0.06, (0.42, 0.40, 0.18))
    for x, z in ((-0.1, 0.32), (0.18, 0.34), (-0.5, 0.33)):
        with m.at((x, 0.02, z), (12, m.rng.uniform(0, 360), 8)):
            pillow(m, "cloth", (0.17, 0.04, 0.12), (0, 0, 0), (0.76, 0.75, 0.70))
    m.press()


def crate(m, size, at, turn=0, slats=3):
    """널로 짠 나무 상자"""
    w, h, d = size
    with m.at(at, (0, turn, 0)):
        for y in (np.arange(slats) + 0.5) * h / slats:
            for s in (-1, 1):
                m.box("wood", (w, h / slats * 0.78, 0.011), (0, y, s * (d / 2 - 0.006)), 0.001)
                m.box("wood", (0.011, h / slats * 0.78, d - 0.03), (s * (w / 2 - 0.006), y, 0), 0.001)
        for sx in (-1, 1):
            for sz in (-1, 1):
                m.box("wood", (0.03, h, 0.03), (sx * (w / 2 - 0.026), h / 2, sz * (d / 2 - 0.026)), 0.002)
        for x in np.linspace(-w / 2 + 0.05, w / 2 - 0.05, 5):
            m.box("wood", (w / 6, 0.01, d - 0.02), (x * 0.92, 0.008, 0), 0)


@prop("crates_market", True, "사진", "채소 가게 앞에 부려 둔 나무 상자와 종이 상자, 넓은 광주리, 시든 잎. GW22836 오른쪽 아래")
def _(m):
    crate(m, (0.56, 0.30, 0.38), (-0.52, 0, 0), 5)
    crate(m, (0.56, 0.30, 0.38), (-0.50, 0.31, 0.01), -7)
    crown(m, (-0.50, 0.60, 0), (0.25, 0.09, 0.16), 120, 0.08, (0.32, 0.48, 0.20))
    crate(m, (0.52, 0.28, 0.36), (0.13, 0, 0.10), 14)
    heap(m, [(0.76, 0.40, 0.08), (0.80, 0.46, 0.12)], 0.17, 0.2, 34, 0.042, (0.13, 0.10))
    basket(m, 0.31, 0.27, (0.62, 0, -0.10))
    heap(m, [(0.74, 0.72, 0.62), (0.66, 0.66, 0.54)], 0.24, 0.18, 26, 0.06, (0.62, -0.10))
    carton(m, 1, (0.4, 0.26, 0.3), (0.05, 0, -0.33), -8)
    for _ in range(16):
        with m.at((m.rng.uniform(-0.9, 0.9), 0.012, m.rng.uniform(0.25, 0.55)), (0, m.rng.uniform(0, 360), 0)):
            cbox(m, (0.30, 0.38, 0.16), (0.12, 0.006, 0.05), (0, 0, 0), 0)


@prop("table_display", True, "사진", "보도에 내놓은 낮은 분홍빛 나무 진열대 두 단과 작은 물건. fl_2680fdaa 가운데")
def _(m):
    pink = (0.56, 0.40, 0.32)
    cbox(m, pink, (1.15, 0.40, 0.55), (0, 0.24, 0.02), 0.006)
    cbox(m, DARK, (0.85, 0.17, 0.006), (0, 0.24, 0.297), 0)
    cbox(m, pink, (1.05, 0.28, 0.32), (0, 0.58, -0.10), 0.006)
    for x in (-0.5, 0.5):
        cbox(m, (0.3, 0.2, 0.14), (0.06, 0.05, 0.5), (x, 0.02, 0.02), 0.003)
    for k in range(9):
        x = -0.46 + k * 0.115
        clathe(m, [RED, BLUE, (0.72, 0.6, 0.2), GREEN][k % 4], [(0, 0), (0.035, 0), (0.035, 0.11), (0.012, 0.14), (0.012, 0.17), (0, 0.17)], 10, (x, 0.72, -0.14))
        cbox(m, [(0.7, 0.68, 0.6), (0.6, 0.22, 0.16), (0.24, 0.36, 0.5)][k % 3], (0.09, 0.05, 0.13), (x, 0.465, 0.17), 0.004)
    art(m, "price_b", 0.16, 0.1, (0.3, 0.8, -0.02), 0, -14)


@prop("baskets_tall", True, "사진", "턱 끝에 놓은 키 큰 대나무 광주리와 어깨 멜대, 파란 천 자루. fl_bc1fcfc1 가운데")
def _(m):
    basket(m, 0.27, 0.62, (-0.36, 0, 0), squeeze=0.9)
    basket(m, 0.30, 0.44, (0.26, 0, 0.03))
    heap(m, [(0.44, 0.54, 0.22), (0.52, 0.58, 0.26)], 0.22, 0.32, 24, 0.055, (0.26, 0.03), 1.3)
    with m.at((0.70, 0, -0.06), (0, 20, 0)):
        pillow(m, "cloth", (0.32, 0.56, 0.26), (0, 0.27, 0), (0.18, 0.28, 0.46), 0.5)
        m.tube("cloth", [(0, 0.5, 0), (0.02, 0.62, 0.01)], [0.04, 0.06], 8)
    m.color(0.60, 0.46, 0.26)
    m.tube("plain", sag((-0.62, 0.62, 0.30), (0.62, 0.05, 0.36), -0.03), 0.02, 8)
    m.color()


@prop("tub_stand", True, "사진", "쇠 받침에 얹은 빨간 물통, 그 밑의 양철통과 널어 둔 수건. GW44692 오른쪽")
def _(m):
    for sx in (-1, 1):
        for sz in (-1, 1):
            m.tube("iron", [(sx * 0.27, 0, sz * 0.22), (sx * 0.22, 0.86, sz * 0.18)], 0.012, 6)
        m.tube("iron", [(sx * 0.22, 0.86, -0.2), (sx * 0.22, 0.86, 0.2)], 0.012, 6)
    for sz in (-1, 1):
        m.tube("iron", [(-0.25, 0.4, sz * 0.2), (0.25, 0.4, sz * 0.2)], 0.01, 6)
        m.tube("iron", [(-0.24, 0.86, sz * 0.18), (0.24, 0.86, sz * 0.18)], 0.01, 6)
    clathe(m, (0.62, 0.10, 0.08), [(0.23, 0.87), (0.32, 1.10), (0.345, 1.11), (0.345, 1.09)], 22)
    clathe(m, (0.36, 0.06, 0.05), [(0.31, 1.10), (0.24, 0.93), (0, 0.93)], 22)
    clathe(m, (0.20, 0.25, 0.24), [(0.285, 1.02), (0, 1.021)], 22)
    m.lathe("zinc", [(0, 0.01), (0.15, 0), (0.17, 0.36), (0.18, 0.365), (0.165, 0.36), (0.15, 0.1), (0, 0.1)], 18, (0.52, 0, 0.05))
    cloth(m, -0.27, 0.84, 0.02, 0.36, 0.62, (0.74, 0.62, 0.60), 90, 0.014)


@prop("poles_bamboo", True, "사진", "처마를 버티는 대나무 장대와 접은 천막 천, 묶음 줄. GW44692 오른쪽")
def _(m):
    m.color(0.62, 0.52, 0.32)
    for k in range(6):
        x = -0.22 + k * 0.085
        m.tube("plain", [(x + m.rng.uniform(-0.05, 0.05), 0, 0.30 + m.rng.uniform(-0.05, 0.08)), (x * 0.5, 2.55 + m.rng.uniform(-0.3, 0.2), 0.05)], [0.024, 0.018], 8)
    m.color(0.24, 0.32, 0.24)
    m.tube("cloth", [(-0.36, 0.09, 0.2), (0.0, 0.12, 0.24), (0.5, 0.08, 0.18)], [0.08, 0.10, 0.075], 10)
    m.color(0.5, 0.12, 0.1)
    m.tube("cloth", [(np.cos(a) * 0.2, 1.3 + 0.01 * a, 0.17 + np.sin(a) * 0.07) for a in np.linspace(0, TAU * 2, 25)], 0.008, 5)
    m.color()


@prop("palm_pot", True, "사진", "가게 앞 화분에서 자란 키 큰 넓은잎 나무. fl_2680fdaa 오른쪽")
def _(m):
    clathe(m, (0.46, 0.24, 0.15), [(0, 0.01), (0.20, 0), (0.27, 0.36), (0.30, 0.37), (0.30, 0.42), (0.26, 0.42), (0.25, 0.36), (0, 0.36)], 20)
    m.color(0.40, 0.34, 0.24)
    for a, h in ((0.3, 1.65), (2.4, 1.35), (4.4, 1.05)):
        top = V(np.cos(a) * 0.18, h, np.sin(a) * 0.18)
        m.color(0.40, 0.34, 0.24)
        m.tube("plain", [(np.cos(a) * 0.07, 0.34, np.sin(a) * 0.07), top], [0.03, 0.02], 7)
        for k in range(15):
            q, e = k * 2.4, m.rng.uniform(0.1, 1.0)
            d, w = V(np.cos(q), 0, np.sin(q)), V(-np.sin(q), 0, np.cos(q))
            line = [top + d * 0.5 * t + V(0, e * 0.45 * t - 0.75 * t * t * 0.6, 0) for t in np.linspace(0, 1, 6)]
            m.color(*(np.array((0.20, 0.38, 0.15)) * m.rng.uniform(0.75, 1.2)))
            m.grid("leaf", [[p - w * b, p + V(0, 0.012, 0), p + w * b] for p, b in zip(line, (0.012, 0.04, 0.05, 0.045, 0.028, 0.002))])
    m.color()


@prop("trolley_shop", False, "사진", "바퀴 둘 달린 빨간 장보기 손수레. fl_bc1fcfc1 가운데")
def _(m):
    m.tube("steel", fillet([(-0.15, 0.10, -0.08), (-0.15, 0.98, -0.20), (0.15, 0.98, -0.20), (0.15, 0.10, -0.08)], 0.05), 0.010, 7)
    for x in (-0.19, 0.19):
        wheel(m, x, 0.08, -0.08, 0.08, 0.03)
    m.tube("steel", [(-0.19, 0.08, -0.08), (0.19, 0.08, -0.08)], 0.008, 6)
    pillow(m, "cloth", (0.34, 0.56, 0.24), (0, 0.42, 0.04), (0.66, 0.15, 0.10), 0.35)
    m.color(0.70, 0.42, 0.14)
    m.box("cloth", (0.33, 0.03, 0.25), (0, 0.66, 0.045), 0.012)
    m.color()


# --- 글로만 확인했거나 추정한 것 -----------------------------------------------------
@prop("bin_litter", True, "기록", "네 다리로 선 네모난 쇠 휴지통. 1950~80년대에 쓴 모양이라는 글(香港01), 노란색과 글자는 추정")
def _(m):
    y = (0.72, 0.58, 0.16)
    for sx in (-1, 1):
        for sz in (-1, 1):
            cbox(m, DARK, (0.03, 0.9, 0.03), (sx * 0.2, 0.44, sz * 0.15), 0.003)
    cbox(m, y, (0.42, 0.60, 0.32), (0, 0.52, 0), 0.012, "enamel")
    cbox(m, y, (0.42, 0.03, 0.32), (0, 1.0, 0), 0.012, "enamel")
    cbox(m, y, (0.42, 0.18, 0.012), (0, 0.91, -0.154), 0.003, "enamel")
    cbox(m, (0.03, 0.03, 0.03), (0.38, 0.004, 0.28), (0, 0.825, 0), 0)
    art(m, "litter", 0.32, 0.22, (0, 0.55, 0.162))
    art(m, "litter", 0.32, 0.22, (0, 0.55, -0.162), 180)
    for x, h in ((-0.08, 0.10), (0.07, 0.14)):
        cbox(m, (0.74, 0.72, 0.66), (0.12, h, 0.08), (x, 0.84 + h / 2, 0.02), 0.02)


@prop("postbox", True, "기록", "빨간 둥근 기둥 우체통. 홍콩에서 1997년까지 쓴 색(글). 왕관 문장은 넣지 않음")
def _(m):
    clathe(m, DARK, [(0.27, -0.05), (0.27, 0.14), (0.24, 0.16)], 26)
    clathe(m, RED, [(0.235, 0.15), (0.235, 1.30), (0.28, 1.34), (0.28, 1.40), (0.25, 1.44), (0.14, 1.52), (0, 1.55)], 28, mat="enamel")
    cbox(m, (0.03, 0.03, 0.03), (0.26, 0.04, 0.05), (0, 1.20, 0.215), 0.002)
    cbox(m, RED, (0.32, 0.03, 0.09), (0, 1.245, 0.225), 0.006, "enamel")
    cbox(m, (0.56, 0.08, 0.06), (0.30, 0.62, 0.02), (0, 0.62, 0.232), 0.006, "enamel")
    art(m, "post", 0.24, 0.165, (0, 1.05, 0.247))
    m.box("chrome", (0.02, 0.05, 0.012), (0.11, 0.62, 0.246), 0.003)


@prop("meter_parking", True, "기록", "동전을 넣는 외기둥 주차 요금기. 있었다는 것은 글(1964년 주차 규칙), 모양은 추정")
def _(m):
    post(m, 1.10, 0.03)
    m.color(0.44, 0.47, 0.48)
    m.lathe("plain", [(0.03, 1.08), (0.075, 1.12), (0.085, 1.16), (0.085, 1.20), (0.0, 1.20)], 16)
    with m.at((0, 1.30, 0)):
        m.tube("plain", [(0, 0, -0.06), (0, 0, 0.06)], 0.115, 22)
        m.box("plain", (0.2, 0.12, 0.13), (0, -0.05, 0), 0.02)
        for turn, z in ((0, 0.067), (180, -0.067)):
            art(m, "meter", 0.17, 0.17, (0, -0.005, z), turn)
    m.color()
    m.box("chrome", (0.03, 0.05, 0.03), (0.115, 1.24, 0.0), 0.005)


@prop("stop_bus", True, "추정", "버스 정류장 기둥: 붉은 머리판, 시간표, 노선 칸. 회사 표지와 실제 노선은 쓰지 않음")
def _(m):
    post(m, 2.85, 0.042, rgb=(0.60, 0.13, 0.09))
    with m.at((0, 2.52, 0)):
        cbox(m, RED, (0.62, 0.62, 0.10), (0, 0, 0), 0.02)
        for turn, z in ((0, 0.052), (180, -0.052)):
            art(m, "busstop", 0.58, 0.58, (0, 0, z), turn)
    for k in range(3):
        cbox(m, (0.76, 0.75, 0.69), (0.34, 0.15, 0.10), (0, 2.08 - k * 0.17, 0), 0.004)
        for z in (0.051, -0.051):
            cbox(m, [(0.5, 0.1, 0.08), (0.12, 0.2, 0.42), (0.1, 0.1, 0.1)][k], (0.09 + 0.04 * k, 0.08, 0.002), (-0.07, 2.08 - k * 0.17, z), 0)
    cbox(m, (0.5, 0.5, 0.48), (0.38, 0.5, 0.03), (0, 1.38, 0.05), 0.005)
    art(m, "timetable", 0.34, 0.46, (0, 1.38, 0.067))


for key, note in (("nostop", "정차 금지 원판. 1984년까지 새 규격으로 바뀐 표지(香港01)"), ("noentry", "진입 금지 원판. 1984년까지 새 규격으로 바뀐 표지(香港01)"), ("giveway", "양보 삼각판. 1974년부터 먼저 바뀐 표지(香港01)")):
    @prop(f"sign_{key}", True, "기록", note + ". 기둥과 크기는 추정")
    def _(m, key=key):
        post(m, 2.75)
        plate(m, key, 0.42 if key == "giveway" else 0.30, (0, 2.38, 0.05), shape="give" if key == "giveway" else "disc")
        if key == "nostop":
            cbox(m, (0.74, 0.73, 0.68), (0.42, 0.16, 0.012), (0, 1.96, 0.05), 0.003)
            for y in (1.99, 1.935):
                cbox(m, DARK, (0.32, 0.022, 0.002), (0, y, 0.057), 0)


@prop("signal_post", True, "추정", "세 칸 신호등과 걷는 사람용 두 칸 등. 검정·흰 띠 기둥과 등 모양은 추정, 불은 꺼진 듯 어둡게 둠")
def _(m):
    banded(m, 3.5, 0.057, 0.45)
    m.color(*DARK)
    m.box("plain", (0.33, 0.98, 0.16), (0, 2.95, 0.15), 0.03)
    m.box("plain", (0.56, 1.22, 0.012), (0, 2.95, 0.075), 0.004)
    m.box("plain", (0.24, 0.50, 0.14), (0.24, 2.05, 0), 0.02)
    m.color()
    for y, c in ((3.26, (0.75, 0.08, 0.05)), (2.95, (0.42, 0.25, 0.04)), (2.64, (0.04, 0.26, 0.15))):
        with m.at((0, y, 0.225), (90, 0, 0)):
            clathe(m, c, [(0, 0.012), (0.07, 0.008), (0.102, 0)], 20)
        m.color(*DARK)
        q = np.linspace(-0.35, np.pi + 0.35, 13)
        m.grid("plain", [[(np.cos(a) * 0.112, y + np.sin(a) * 0.112, z) for a in q] for z in (0.225, 0.40)])
        m.color()
    for y, c in ((2.17, (0.70, 0.10, 0.06)), (1.94, (0.05, 0.24, 0.14))):
        with m.at((0.362, y, 0), (0, 90, 0)):
            cbox(m, (0.03, 0.03, 0.03), (0.19, 0.19, 0.004), (0, 0, 0), 0)
            cbox(m, c, (0.035, 0.10, 0.004), (0, -0.01, 0.003), 0)
            ball(m, c, 0.018, (0, 0.06, 0.002), sides=8)
    cbox(m, (0.68, 0.52, 0.12), (0.10, 0.16, 0.07), (0, 1.12, 0.08), 0.01)


@prop("news_stand", True, "추정", "보도의 신문 가판: 접이 상 위의 신문 더미와 집게로 매단 잡지, 천막")
def _(m):
    m.box("wood", (1.7, 0.03, 0.72), (0, 0.55, 0.05), 0.004)
    for x in (-0.75, 0.75):
        for s in (-1, 1):
            m.bar("wood", (x, 0, 0.05 - s * 0.3), (x, 0.54, 0.05 + s * 0.3), 0.03)
    for i in range(8):
        x, z = -0.62 + (i % 4) * 0.41, 0.23 - (i // 4) * 0.33
        h = m.rng.uniform(0.04, 0.16)
        cbox(m, (0.72, 0.70, 0.63), (0.37, h, 0.27), (x, 0.565 + h / 2, z), 0.004, "cloth")
        art(m, f"paper_{i}", 0.365, 0.265, (x, 0.567 + h, z), 0, -90)
    m.box("wood", (1.7, 1.0, 0.02), (0, 1.25, -0.33), 0.003)
    for i in range(16):
        art(m, f"mag_{i:02d}", 0.185, 0.255, (-0.735 + (i % 8) * 0.21, 1.56 - (i // 8) * 0.34, -0.312), m.rng.uniform(-3, 3), -4)
    for x in (-0.83, 0.83):
        m.tube("iron", [(x, 0, -0.34), (x, 2.2, -0.34)], 0.014, 7)
        m.tube("iron", [(x, 0, 0.44), (x, 2.02, 0.44)], 0.014, 7)
    sheet(m, [(-0.95, 2.24, -0.42), (0.95, 2.24, -0.42), (0.95, 2.02, 0.62), (-0.95, 2.02, 0.62)], (0.20, 0.36, 0.28), 0.08)
    art(m, "news", 1.0, 0.30, (0, 1.88, 0.63), 0, 0)
    cbox(m, (0.5, 0.36, 0.2), (0.3, 0.26, 0.26), (1.1, 0.13, 0.0), 0.006, "wood_paint")


@prop("fruit_stall", True, "추정", "과일 노점: 비스듬한 단에 쌓은 귤, 사과, 바나나와 값 적은 종이, 전구, 양산")
def _(m):
    for k in range(3):
        y, z = 0.42 + 0.2 * k, 0.36 - 0.34 * k
        m.box("wood", (1.7, 0.02, 0.33), (0, y, z), 0.003)
        m.box("wood", (1.7, 0.09, 0.015), (0, y + 0.03, z + 0.165), 0.002)
        for x in (-0.8, 0.8):
            m.bar("wood", (x, 0, z), (x, y, z), 0.04)
        for i in range(4):
            kinds = [[(0.80, 0.42, 0.08)], [(0.62, 0.13, 0.09), (0.66, 0.22, 0.10)], [(0.50, 0.60, 0.20)], [(0.78, 0.58, 0.16)], [(0.55, 0.20, 0.26)]][(i + k * 2) % 5]
            heap(m, kinds, 0.17, y + 0.045, 21, 0.045, (-0.63 + i * 0.42, z), 0.95)
            if (i + k) % 2:
                art(m, f"price_{'abcd'[(i + k) % 4]}", 0.17, 0.106, (-0.63 + i * 0.42, y + 0.19, z + 0.06), 0, -10)
    for x in (-0.86, 0.86):
        m.tube("iron", [(x, 0, -0.45), (x, 2.15, -0.45)], 0.014, 7)
    m.tube("iron", [(-0.86, 1.62, -0.45), (0.86, 1.62, -0.45)], 0.012, 7)
    m.color(0.80, 0.64, 0.16)
    for x in (-0.5, 0.1, 0.55):  # 매단 바나나
        for k in range(9):
            a = k * 0.7
            m.tube("plain", [(x, 1.60, -0.42), (x + np.cos(a) * 0.05, 1.50, -0.42 + np.sin(a) * 0.05), (x + np.cos(a) * 0.075, 1.38, -0.42 + np.sin(a) * 0.075), (x + np.cos(a) * 0.05, 1.32, -0.42 + np.sin(a) * 0.05)], [0.008, 0.018, 0.017, 0.006], 6)
    m.color(0.5, 0.52, 0.5)
    m.tube("plain", [(0.0, 0, -0.62), (0.0, 2.45, -0.62)], 0.018, 8)
    for k in range(8):  # 양산
        a, b = k * TAU / 8, (k + 1) * TAU / 8
        c = [(0.0, 2.50, -0.42), (np.cos(a) * 1.12, 2.10, np.sin(a) * 1.12 - 0.42), (np.cos(b) * 1.12, 2.10, np.sin(b) * 1.12 - 0.42)]
        m.color(*((0.60, 0.16, 0.11) if k % 2 else (0.74, 0.70, 0.60)))
        for s in (1, -1):
            m.add("cloth", c, [(np.cos((a + b) / 2) * 0.3 * s, s, np.sin((a + b) / 2) * 0.3 * s)] * 3, np.zeros((3, 2)), [(0, 1, 2)])
    m.color()
    carton(m, 0, (0.42, 0.3, 0.32), (1.08, 0, -0.2), 12)
    crate(m, (0.46, 0.28, 0.34), (-1.1, 0, -0.15), -9)


@prop("cook_stall", True, "추정", "길가 음식 수레(大排檔): 초록 칠한 나무 몸통, 솥과 화덕, 그릇 선반, 함석 지붕. 접이 상과 걸상 넷")
def _(m):
    g = (0.36, 0.62, 0.48)
    cbox(m, g, (1.9, 0.78, 0.72), (0, 0.50, -0.35), 0.008, "wood_paint")
    m.box("steel", (1.98, 0.025, 0.80), (0, 0.90, -0.35), 0.004)
    for x in (-0.6, 0.0, 0.6):
        cbox(m, (0.28, 0.5, 0.39), (0.5, 0.5, 0.012), (x, 0.5, 0.012), 0.004, "wood_paint")
    for x in (-0.7, 0.7):
        wheel(m, x, 0.11, -0.05, 0.11, 0.05)
        wheel(m, x, 0.11, -0.65, 0.11, 0.05)
    for x, r in ((-0.62, 0.22), (-0.1, 0.19)):  # 솥 둘
        m.lathe("steel", [(r, 0.91), (r, 1.20), (r + 0.012, 1.205), (r - 0.01, 1.20)], 22, (x, 0, -0.38))
        m.lathe("steel", [(r + 0.012, 1.205), (r * 0.6, 1.25), (0.02, 1.27), (0.02, 1.30), (0, 1.30)], 22, (x, 0, -0.38))
    for k in range(5):  # 그릇과 양념통
        for i in range(4):
            cup(m, (0.32 + (k % 3) * 0.14, 0.915 + i * 0.022, -0.25 - (k // 3) * 0.16), 0.06, 0.05, (0.74, 0.74, 0.70))
        clathe(m, [RED, (0.3, 0.16, 0.08), (0.7, 0.66, 0.56)][k % 3], [(0, 0), (0.028, 0), (0.028, 0.12), (0.012, 0.15), (0.012, 0.17), (0, 0.17)], 10, (0.86, 0.915, -0.1 - k * 0.1))
    for x in (-0.92, 0.92):
        m.bar("wood", (x, 0.9, -0.68), (x, 2.12, -0.68), 0.045)
        m.bar("wood", (x, 0.9, -0.04), (x, 2.02, -0.04), 0.045)
    m.box("wood", (1.84, 0.02, 0.22), (0, 1.62, -0.58), 0.003)
    for k in range(9):
        cup(m, (-0.78 + k * 0.19, 1.63, -0.57), 0.065, 0.09 + 0.05 * (k % 3), (0.72, 0.72, 0.67))
    with m.at((0, 2.12, -0.32), (10, 0, 0)):
        m.box("zinc", (2.2, 0.012, 1.25), (0, 0, 0), 0.002)
    art(m, "cook", 1.45, 0.42, (0, 1.80, 0.02))
    # 접이 상과 걸상
    with m.at((0, 0, 0.98)):
        m.lathe("formica", [(0, 0.72), (0.42, 0.72), (0.42, 0.745), (0, 0.745)], 24)
        for a in (0.78, 2.35, 3.93, 5.5):
            m.tube("iron", [(np.cos(a) * 0.36, 0, np.sin(a) * 0.36), (-np.cos(a) * 0.1, 0.72, -np.sin(a) * 0.1)], 0.012, 6)
            x, z = np.cos(a) * 0.66, np.sin(a) * 0.52
            clathe(m, RED, [(0, 0.44), (0.135, 0.44), (0.14, 0.42), (0.14, 0.40)], 16, (x, 0, z))
            for b in (0.4, 2.0, 3.5, 5.1):
                m.tube("iron", [(x + np.cos(b) * 0.15, 0, z + np.sin(b) * 0.15), (x + np.cos(b) * 0.09, 0.42, z + np.sin(b) * 0.09)], 0.009, 5)
        cup(m, (0.12, 0.745, 0.1), 0.07, 0.06, (0.74, 0.74, 0.7))
        clathe(m, (0.62, 0.42, 0.2), [(0, 0), (0.04, 0), (0.045, 0.12), (0.03, 0.12)], 12, (-0.1, 0.745, -0.1))
        for k in range(9):
            m.tube("wood", [(-0.1, 0.76, -0.1), (-0.1 + m.rng.uniform(-0.03, 0.03), 0.98, -0.1 + m.rng.uniform(-0.03, 0.03))], 0.003, 4)


@prop("cobbler_stand", True, "추정", "구두 수선 자리: 연장 상자, 쇠 발틀, 낮은 걸상, 고친 구두와 우산")
def _(m):
    cbox(m, (0.42, 0.52, 0.46), (0.75, 0.62, 0.34), (0, 0.31, -0.16), 0.006, "wood_paint")
    for y in (0.16, 0.34, 0.5):
        cbox(m, (0.34, 0.44, 0.38), (0.33, 0.13, 0.01), (-0.18, y, 0.014), 0.003, "wood_paint")
        m.box("chrome", (0.05, 0.012, 0.015), (-0.18, y, 0.024), 0.002)
    art(m, "cobbler", 0.42, 0.29, (0.0, 0.82, -0.02), 0, -8)
    m.bar("wood", (-0.15, 0.6, -0.05), (-0.15, 0.95, -0.05), 0.02)
    m.tube("iron", [(0.55, 0, 0.12), (0.55, 0.42, 0.12)], [0.05, 0.02], 8)
    m.tube("iron", [(0.55, 0.42, 0.02), (0.55, 0.45, 0.12), (0.55, 0.43, 0.25)], [0.022, 0.035, 0.028], 8)
    m.box("wood", (0.34, 0.03, 0.24), (0.55, 0.26, -0.22), 0.006)
    for x in (0.41, 0.69):
        m.box("wood", (0.03, 0.25, 0.22), (x, 0.125, -0.22), 0.003)
    for k in range(6):
        c = [(0.12, 0.08, 0.06), (0.30, 0.16, 0.09), (0.08, 0.08, 0.09)][k % 3]
        with m.at((-0.55 + (k // 2) * 0.13 + (k % 2) * 0.05, 0, 0.18), (0, m.rng.uniform(-14, 14), 0)):
            pillow(m, "plain", (0.055, 0.07, 0.25), (0, 0.035, 0), c, 0.6)
            pillow(m, "plain", (0.055, 0.09, 0.11), (0, 0.075, -0.06), c, 0.6)
    for k in range(3):
        cone = [(0.004, 0.0), (0.035, 0.45), (0.02, 0.62), (0.008, 0.68), (0.008, 0.8)]
        with m.at((-0.46 + k * 0.08, 0.02, -0.12), (-10, 0, 6 - 4 * k)):
            clathe(m, [(0.14, 0.18, 0.30), (0.5, 0.14, 0.14), (0.12, 0.12, 0.12)][k], cone, 9, mat="cloth")
    m.press()


@prop("tree_guard", True, "추정", "보도에 심은 어린 나무와 나무 버팀틀, 흙 네모")
def _(m):
    cbox(m, (0.24, 0.17, 0.11), (0.9, 0.03, 0.9), (0, 0.005, 0), 0.004, "cloth")
    m.color(0.44, 0.38, 0.30)
    m.tube("cloth", [(0, 0, 0), (0.03, 1.2, 0.01), (0.0, 2.35, 0.03)], [0.04, 0.032, 0.022], 8)
    for a, h in ((0.4, 2.9), (2.5, 3.1), (4.5, 2.8)):
        m.tube("cloth", [(0.0, 2.1, 0.02), (np.cos(a) * 0.5, h, np.sin(a) * 0.5)], [0.018, 0.006], 5)
    m.color()
    for p, r, n in (((0, 2.95, 0), (0.85, 0.62, 0.8), 420), ((0.45, 2.75, 0.25), (0.5, 0.4, 0.5), 170), ((-0.45, 3.05, -0.2), (0.5, 0.4, 0.5), 170)):
        crown(m, p, r, n, 0.11, (0.27, 0.40, 0.17))
    for sx in (-1, 1):
        m.bar("wood", (sx * 0.3, 0, 0.3), (sx * 0.3, 1.35, 0.3), 0.045)
        m.bar("wood", (sx * 0.3, 0, -0.3), (sx * 0.3, 1.35, -0.3), 0.045)
        for y in (0.6, 1.25):
            m.bar("wood", (sx * 0.3, y, -0.32), (sx * 0.3, y, 0.32), 0.032)
            m.bar("wood", (-0.32, y, sx * 0.3), (0.32, y, sx * 0.3), 0.032)


@prop("laundry_stand", True, "추정", "보도에 세운 대나무 빨래대. 두 받침에 장대를 걸고 옷과 이불을 넒")
def _(m):
    m.color(0.60, 0.50, 0.30)
    for x in (-1.05, 1.05):
        m.tube("plain", [(x, 0, -0.28), (x, 1.78, 0.03)], 0.018, 7)
        m.tube("plain", [(x, 0, 0.28), (x, 1.78, -0.03)], 0.018, 7)
        m.tube("plain", [(x, 0.6, -0.18), (x, 0.6, 0.18)], 0.013, 6)
    for z in (-0.02, 0.10):
        m.tube("plain", sag((-1.3, 1.72 + z * 0.3, z), (1.3, 1.72 + z * 0.3, z), 0.02), 0.016, 7)
    m.color()
    tones = [(0.72, 0.72, 0.68), (0.24, 0.36, 0.52), (0.62, 0.22, 0.20), (0.66, 0.60, 0.38), (0.36, 0.48, 0.42)]
    for k in range(5):
        shirt(m, -0.92 + k * 0.33 - (0.05 if k > 2 else 0), 1.70, -0.02, tones[k], m.rng.uniform(-6, 6), 0.42 / 0.5 * 0.9)
    for x, w, h, c in ((-0.55, 0.62, 0.95, (0.66, 0.44, 0.44)), (0.62, 0.72, 1.10, (0.46, 0.56, 0.62))):
        cloth(m, x, 1.75, 0.13, w, h, c, wave=0.018)
    for x in (0.86, 1.0):
        cloth(m, x, 1.70, -0.02, 0.12, 0.72, (0.18, 0.22, 0.30))


@prop("flatcart_load", True, "추정", "작은 바퀴 넷 달린 나무 밀차(木頭車)에 높이 쌓아 줄로 묶은 종이 상자")
def _(m):
    m.box("wood", (0.72, 0.05, 1.25), (0, 0.24, 0), 0.006)
    for x in (-0.28, 0.28):
        m.box("wood", (0.06, 0.06, 1.2), (x, 0.19, 0), 0.004)
        for z in (-0.45, 0.45):
            wheel(m, x, 0.09, z, 0.09, 0.04)
    m.tube("steel", fillet([(-0.32, 0.26, -0.6), (-0.32, 1.02, -0.68), (0.32, 1.02, -0.68), (0.32, 0.26, -0.6)], 0.08), 0.014, 8)
    y, k = 0.267, 0
    for level in range(4):
        h = m.rng.uniform(0.26, 0.34)
        for z in (-0.28, 0.28):
            if level == 3 and z > 0:
                continue
            carton(m, k * 3 + 2, (m.rng.uniform(0.54, 0.64), h, 0.52), (m.rng.uniform(-0.03, 0.03), y, z), m.rng.uniform(-4, 4))
            k += 1
        y += h + 0.003
    m.color(0.66, 0.62, 0.5)
    for z in (-0.3, 0.26):
        top = y + 0.01 if z < 0 else y - 0.30
        m.tube("cloth", [(-0.345, 0.25, z), (-0.34, top, z), (0.34, top, z), (0.345, 0.25, z)], 0.007, 5)
    m.color()


@prop("bollards", True, "추정", "보도 모퉁이의 콘크리트 말뚝 셋. 위쪽은 닳은 흰 칠")
def _(m):
    for x in (-0.95, 0, 0.95):
        clathe(m, (0.62, 0.61, 0.56), [(0.11, -0.1), (0.105, 0.62)], 14, (x, 0, 0), "plaster")
        clathe(m, (0.80, 0.79, 0.74), [(0.106, 0.62), (0.104, 0.82), (0.07, 0.89), (0, 0.91)], 14, (x, 0, 0), "plaster")


@prop("burner_tin", True, "추정", "지전을 태우는 구멍 뚫린 양철통, 재, 접시의 귤과 향")
def _(m):
    m.lathe("rust", [(0.17, 0.03), (0.18, 0.45), (0.19, 0.455), (0.17, 0.45), (0.16, 0.24)], 18)
    clathe(m, (0.13, 0.12, 0.12), [(0.165, 0.25), (0, 0.30)], 14, mat="cloth")
    for k in range(18):
        a = k * TAU / 9 + (k // 9) * 0.35
        with m.at((np.cos(a) * 0.178, 0.12 + (k // 9) * 0.14, np.sin(a) * 0.178), (0, 90 - np.degrees(a), 0)):
            cbox(m, (0.02, 0.02, 0.02), (0.022, 0.03, 0.004), (0, 0, 0), 0)
    for k in range(7):
        with m.at((m.rng.uniform(-0.1, 0.1), 0.30, m.rng.uniform(-0.1, 0.1)), tuple(m.rng.uniform(-50, 50, 3))):
            cbox(m, (0.66, 0.50, 0.20), (0.09, 0.003, 0.07), (0, 0, 0), 0)
    clathe(m, (0.6, 0.62, 0.62), [(0, 0.012), (0.08, 0.012), (0.11, 0.03)], 16, (0.34, 0, 0.05))
    for x, z in ((0.31, 0.03), (0.37, 0.04), (0.34, 0.09)):
        ball(m, (0.78, 0.40, 0.08), 0.034, (x, 0.05, z), sides=10)
    m.lathe("steel", [(0, 0), (0.045, 0), (0.05, 0.09), (0.04, 0.09)], 12, (0.36, 0, -0.14))
    m.color(0.5, 0.12, 0.08)
    for _ in range(7):
        m.tube("cloth", [(0.36, 0.05, -0.14), (0.36 + m.rng.uniform(-0.03, 0.03), 0.33, -0.14 + m.rng.uniform(-0.03, 0.03))], 0.0022, 4)
    m.color()


@prop("cardboard_bale", True, "추정", "펴서 묶어 세운 종이 상자 다발과 신문 묶음")
def _(m):
    for k in range(13):
        with m.at((m.rng.uniform(-0.05, 0.05), 0, -0.13 + k * 0.024), (-6, m.rng.uniform(-2, 2), m.rng.uniform(-2, 2))):
            h = m.rng.uniform(0.62, 0.95)
            m.color(*(np.array((1.0, 0.95, 0.88)) * m.rng.uniform(0.75, 1.0)))
            m.box("carton", (m.rng.uniform(0.75, 1.05), h, 0.012), (0, h / 2, 0), 0.001)
    m.color(0.68, 0.66, 0.6)
    for x in (-0.22, 0.24):
        m.tube("cloth", [(x, 0.01, -0.17), (x, 0.70, -0.24), (x, 0.70, 0.15), (x, 0.01, 0.20), (x, 0.01, -0.17)], 0.006, 5)
    for k in range(2):
        cbox(m, (0.68, 0.66, 0.58), (0.36, 0.22, 0.27), (0.62, 0.11 + 0.225 * k, 0.05), 0.008, "cloth")
        art(m, f"paper_{k + 2}", 0.35, 0.26, (0.62, 0.223 + 0.225 * k, 0.05), 0, -90)
    m.color()
    m.press()


@prop("bike_delivery", True, "추정", "짐받이가 큰 배달 자전거와 가스통 둘. 받침대를 세워 둠. 옆(x)으로 길다")
def _(m):
    for x in (-0.58, 0.58):
        with m.at((x, 0.33, 0), (90, 0, 0)):
            m.color(*DARK)
            m.tube("rubber", [V(np.cos(a) * 0.31, 0, np.sin(a) * 0.31) for a in np.linspace(0, TAU, 33)], 0.022, 7, False)
            m.color()
            m.tube("chrome", [V(np.cos(a) * 0.285, 0, np.sin(a) * 0.285) for a in np.linspace(0, TAU, 33)], 0.010, 5, False)
            for k in range(14):
                a = k * TAU / 14
                m.tube("chrome", [(0, 0.02 * (-1) ** k, 0), (np.cos(a) * 0.285, 0, np.sin(a) * 0.285)], 0.0018, 3, False)
            m.lathe("steel", [(0, -0.04), (0.03, -0.04), (0.03, 0.04), (0, 0.04)], 10)
    frame = (0.10, 0.22, 0.17)
    rear, front, seat, head, crank = V(-0.58, 0.33, 0), V(0.58, 0.33, 0), V(-0.16, 0.86, 0), V(0.42, 0.90, 0), V(-0.05, 0.30, 0)
    for a, b, r in ((rear, seat, 0.012), (rear, crank, 0.014), (crank, seat, 0.017), (seat, head, 0.017), (crank, head, 0.018), (head, front, 0.015)):
        ctube(m, frame, [a, b], r, 8, "enamel")
    m.tube("chrome", fillet([(0.30, 1.08, -0.28), (0.42, 1.06, -0.2), (0.41, 1.02, 0), (0.42, 1.06, 0.2), (0.30, 1.08, 0.28)], 0.06), 0.011, 7)
    m.tube("steel", [head, (0.41, 1.03, 0)], 0.012, 7)
    pillow(m, "plain", (0.27, 0.07, 0.18), (-0.19, 0.93, 0), (0.13, 0.09, 0.07), 0.6)
    flywheel(m, "steel", (-0.05, 0.30, 0.04), 0.09, "z", 5, 0.006, 0.02, 0.02)
    cbox(m, (0.5, 0.42, 0.3), (0.66, 0.03, 0.44), (-0.60, 0.70, 0), 0.004, "wood")
    for x in (-0.86, -0.36):
        m.tube("iron", [(x, 0.69, 0.1), rear + V(0, 0, 0.05)], 0.008, 5)
        m.tube("iron", [(x, 0.69, -0.1), rear + V(0, 0, -0.05)], 0.008, 5)
    for x in (-0.76, -0.45):  # 가스통
        clathe(m, (0.62, 0.62, 0.60) if x < -0.6 else (0.56, 0.20, 0.13), [(0, 0.72), (0.13, 0.72), (0.148, 0.76), (0.148, 1.10), (0.12, 1.17), (0.05, 1.20), (0.05, 1.23), (0, 1.23)], 18, (x, 0, 0))
        m.lathe("steel", [(0.085, 1.17), (0.09, 1.29), (0.08, 1.29)], 14, (x, 0, 0))
    for z in (-0.13, 0.13):
        m.tube("iron", [rear, (-0.66, 0.01, z)], 0.009, 5)


def namesign(key):
    def draw(m):
        for x in (-0.42, 0.42):
            post(m, 0.84, 0.026, x)
        cbox(m, (0.46, 0.47, 0.46), (1.12, 0.36, 0.025), (0, 0.98, 0), 0.004)
        for turn, z in ((0, 0.014), (180, -0.014)):
            art(m, f"name_{key}", 1.10, 0.344, (0, 0.98, z), turn)
    return draw


for key in [k.removeprefix("name_") for k in ART if k.startswith("name_")]:
    PROPS[f"name_{key}"] = (namesign(key), True, "추정", "두 기둥에 단 거리 이름판. 이름은 1987년 측량도, 흰 바탕에 검은 글씨는 글(香港01), 틀과 크기는 추정")


def main():
    only, rows = sys.argv[1:], []
    for name, (fn, solid, basis, note) in PROPS.items():
        m = Mesh(zlib.crc32(name.encode()), fine=True)
        fn(m)
        lo, hi = m.bounds()
        if not only or name in only:
            m.save(OUT, name)
        rows.append([name, "바닥", 0, *(f"{v:.2f}" for v in hi - lo), "예" if solid else "아니오", m.triangles(), basis, note])
    with open(ROOT / "data/props_roadside.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["이름", "붙는 곳", "놓는 높이_m", "폭_m", "높이_m", "깊이_m", "부딪힘", "삼각형", "근거", "설명"])
        w.writerows(rows)
    for r in rows:
        print(*r[:9])


if __name__ == "__main__":
    main()
