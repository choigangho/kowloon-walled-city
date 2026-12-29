"""옥상에만 놓는 물건. 안테나, 물탱크, 관, 장대 빨래, 풀, 버린 물건, 건너는 널.

python3 tools/props/roof.py [이름 ...]  →  game/props/*.gltf 와 data/props_roof.csv

근거: 사진(항공사진에서 모양 확인), 기록(있었다는 글은 있고 모양은 추정), 추정. 치수는 모두 추정이다.
기준점은 바닥 가운데다. 난간에 묶는 안테나만 난간 안쪽 면이 z=0이고 +z가 옥상 안쪽이다. 난간 높이는 1m로 본다.
"""
import csv
import sys
import zlib

import numpy as np

from indoor import TAU, bits, sack, shrub, yagi
from mesh import Mesh, V, fillet, sag
from props import OUT, ROOT, bag, corrugated, valve, wire

PROPS = {}
CLOTHS = [(0.86, 0.85, 0.82), (0.84, 0.83, 0.80), (0.80, 0.52, 0.56), (0.62, 0.14, 0.14), (0.40, 0.52, 0.68), (0.82, 0.78, 0.66), (0.20, 0.28, 0.44)]


def prop(name, mount, solid, basis, note, press=False):
    def wrap(fn):
        PROPS[name] = dict(fn=fn, mount=mount, solid=solid, basis=basis, note=note, press=press)
        return fn
    return wrap


# --- 안테나 -------------------------------------------------------------------
def clamp(m, x, y):
    """난간에 수도관을 묶은 철사."""
    for dy in (-0.012, 0, 0.012):
        m.tube("rust", [V(x + 0.03 * np.cos(a), y + dy, 0.035 + 0.032 * np.sin(a)) for a in np.linspace(0, TAU, 11)], 0.0022, 4, False)
    m.box("rust", (0.1, 0.03, 0.012), (x, y, 0.006), 0.002)


@prop("antenna_parapet", "난간", False, "기록", "난간에 수도관으로 묶어 세운 어골 안테나 셋. 陳文龍의 회고(SOURCES.md)")
def _(m):
    for x, h, turn in ((-0.75, 2.7, 20), (0.05, 3.5, -12), (0.7, 2.2, 48)):
        for y in (0.42, 0.86):
            clamp(m, x, y)
        top = yagi(m, (x, 0.12, 0.035), h, turn, int(m.rng.integers(7, 11)), m.rng.uniform(-0.04, 0.04))
        wire(m, [top + V(0, -0.05, 0.02), V(x + 0.03, 1.5, 0.07), V(x - 0.02, 0.7, 0.08), V(x + 0.05, 0.012, 0.12), V(x + 0.3, 0.01, 0.42)], 0.0035)


@prop("antenna_blown", "난간", False, "기록", "태풍에 기울고 살이 빠진 난간 안테나. 陳文龍의 회고(SOURCES.md)")
def _(m):
    clamp(m, 0, 0.8)
    top = V(0.75, 2.2, 0.35)
    m.tube("rust", fillet([(0, 0.15, 0.035), (0.02, 1.25, 0.05), top], 0.12), 0.014, 7)
    with m.at(top, (24, 35, -28)):
        m.tube("zinc", [(0, 0, -0.65), (0.03, 0.02, 0.1), (0.0, -0.1, 0.62)], 0.009, 6)
        for i, z in enumerate(np.linspace(-0.6, 0.55, 9)):
            if i in (2, 6):
                continue
            half, bend = 0.42 - 0.022 * i, m.rng.uniform(-0.16, 0.1)
            m.tube("zinc", [(-half, bend, z), (0, 0.008, z), (half * m.rng.uniform(0.5, 1), m.rng.uniform(-0.12, 0.05), z)], 0.004, 5)
    wire(m, [top, V(0.5, 1.2, 0.3), V(0.35, 0.4, 0.28), V(0.4, 0.012, 0.45)], 0.0035)


@prop("antenna_mast", "바닥", True, "추정", "철사로 당겨 세운 높은 안테나 기둥. 안테나 숲은 기록, 기둥 모양은 추정")
def _(m):
    m.box("plaster", (0.36, 0.16, 0.36), (0, 0.08, 0), 0.015)
    m.tube("rust", [(0, 0.1, 0), (0.03, 4.4, 0.02)], [0.024, 0.017], 9)
    for y, turn, n in ((4.3, 15, 11), (3.55, -40, 9), (2.85, 70, 7)):
        with m.at((0.025, y, 0.015), (m.rng.uniform(-4, 4), turn, m.rng.uniform(-4, 4))):
            m.tube("zinc", [(0, 0, -0.7), (0, 0, 0.7)], 0.01, 6)
            for i, z in enumerate(np.linspace(-0.66, 0.66, n)):
                half = 0.45 - 0.022 * i
                m.tube("zinc", [(-half, m.rng.uniform(-0.02, 0.02), z), (0, 0.009, z), (half, m.rng.uniform(-0.03, 0.02), z)], 0.0045, 5)
        wire(m, [V(0.02, y, 0.03), V(0.06, y * 0.6, 0.03), V(0.04, 0.2, 0.05), V(0.25, 0.012, 0.3)], 0.0035)
    for a in np.arange(3) * TAU / 3 + 0.4:
        foot = V(np.cos(a) * 0.62, 0.05, np.sin(a) * 0.62)
        m.box("plaster", (0.14, 0.1, 0.14), foot, 0.01)
        m.tube("rust", [foot, (0.02, 2.6, 0.01)], 0.0025, 4)


# --- 물 -----------------------------------------------------------------------
def ladder(m, x, z, y0, y1):
    for s in (-1, 1):
        m.bar("rust", (x, y0, z + s * 0.16), (x, y1, z + s * 0.16), 0.02)
    for y in np.arange(y0 + 0.2, y1, 0.27):
        m.rod("rust", (x, y, z - 0.16), (x, y, z + 0.16), 0.009)


@prop("tank_brick", "바닥", True, "추정", "벽돌을 쌓고 시멘트를 바른 옥상 물탱크. 옥상 탱크는 기록, 모양은 추정")
def _(m):
    w, h, d = 1.9, 1.25, 1.4
    m.box("brick", (w, 0.3, d), (0, 0.15, 0), 0.008)
    m.box("plaster", (w + 0.02, h - 0.3, d + 0.02), (0, 0.3 + (h - 0.3) / 2, 0), 0.02)
    m.box("plaster", (w + 0.14, 0.09, d + 0.14), (0, h + 0.045, 0), 0.015)
    m.box("zinc", (0.62, 0.03, 0.62), (0.45, h + 0.115, 0.2), 0.004)
    for at in ((0.25, 0.4), (0.68, 0.05)):
        m.box("brick", (0.21, 0.07, 0.1), (at[0], h + 0.165, at[1]), 0.006)
    ladder(m, -w / 2 - 0.05, 0.2, 0.02, h + 0.4)
    m.tube("zinc", fillet([(0.75, 0, -0.78), (0.75, 1.55, -0.78), (0.55, 1.55, -0.5), (0.55, h + 0.06, -0.5)], 0.06), 0.02, 9)
    for x, pipe in ((-0.5, "zinc"), (-0.32, "pvc"), (-0.14, "zinc"), (0.04, "pvc")):
        m.tube(pipe, fillet([(x, 0.42, d / 2), (x, 0.42, d / 2 + 0.14), (x, 0.04, d / 2 + 0.14), (x, 0.04, d / 2 + 0.3)], 0.04), 0.016, 8)
    valve(m, (-0.5, 0.24, d / 2 + 0.14))
    valve(m, (-0.14, 0.24, d / 2 + 0.14))


@prop("tank_stand", "바닥", True, "추정", "앵글 받침 위에 올린 함석 물탱크 둘. 옥상 탱크는 기록, 모양은 추정")
def _(m):
    top = 1.05
    for x in (-0.95, 0, 0.95):
        for z in (-0.42, 0.42):
            m.bar("rust", (x, 0, z), (x, top, z), 0.045)
            m.box("plaster", (0.16, 0.05, 0.16), (x, 0.025, z), 0.006)
        m.bar("rust", (x, 0.12, -0.42), (x, top - 0.08, 0.42), 0.022)
    for z in (-0.42, 0.42):
        m.box("rust", (2.0, 0.06, 0.05), (0, top, z), 0.004)
        m.bar("rust", (-0.95, 0.12, z), (0, top - 0.08, z), 0.022)
    for k in range(7):
        m.box("wood", (0.24, 0.03, 0.98), (-0.87 + k * 0.29, top + 0.045, 0), 0.003)
    for x, r, h in ((-0.5, 0.42, 0.95), (0.5, 0.4, 0.8)):
        prof = [(0, 0), (r, 0)]
        for y in np.linspace(0.14, h - 0.14, 4):
            prof += [(r, y - 0.02), (r + 0.012, y), (r, y + 0.02)]
        m.lathe("zinc", prof + [(r, h), (r * 0.5, h + 0.07), (0, h + 0.09)], 26, (x, top + 0.06, 0))
        m.tube("zinc", fillet([(x, top + 0.14, r), (x, top + 0.14, 0.55), (x, 0.05, 0.55), (x + 0.3, 0.05, 0.55)], 0.05), 0.017, 8)
        valve(m, (x, 0.6, 0.55))
    m.tube("pvc", fillet([(1.1, 0, -0.2), (1.1, top + 1.05, -0.2), (0.6, top + 1.05, -0.1), (0.6, top + 0.85, -0.1)], 0.06), 0.018, 8)
    ladder(m, -1.03, 0, 0, top + 0.5)


@prop("tank_drums", "바닥", True, "추정", "물을 받아 두는 드럼통 넷과 고무관")
def _(m):
    for x, z, key, lid in ((-0.62, 0.02, "paint_blue", True), (0.0, -0.06, "rust", False), (0.61, 0.03, "paint_blue", False), (0.3, 0.52, "zinc", True)):
        r, h = 0.285, 0.88
        prof = [(0, 0.01), (r, 0.01)]
        for y in (0.29, 0.58):
            prof += [(r, y - 0.018), (r + 0.012, y), (r, y + 0.018)]
        m.lathe(key, prof + [(r, h), (r + 0.008, h + 0.008), (r - 0.012, h + 0.008), (r - 0.014, h - 0.14)], 24, (x, 0, z))
        if lid:
            with m.at((x + 0.02, h + 0.02, z), (1.5, 20, 1)):
                m.box("wood", (0.6, 0.02, 0.56), (0, 0, 0), 0.003)
                m.box("brick", (0.21, 0.07, 0.1), (0.05, 0.045, 0.02), 0.006)
        else:
            m.color(0.06, 0.09, 0.09)
            m.lathe("glass", [(r - 0.014, h - 0.14), (0, h - 0.14)], 24, (x, 0, z))
            m.color()
    m.color(0.16, 0.30, 0.22)
    m.tube("rubber", fillet([(-1.0, 0.012, 0.6), (-0.6, 0.014, 0.75), (-0.2, 0.013, 0.55), (-0.2, 0.96, 0.24), (0.0, 0.94, 0.05), (0.02, 0.6, 0.0)], 0.16, 6), 0.012, 7)
    m.color()


@prop("pipe_run", "바닥", False, "기록", "옥상 탱크에서 집집으로 내려가는 수도관 다발. 관이 있었다는 글은 있고 모양은 추정")
def _(m):
    for k, (z, key, r) in enumerate(((-0.17, "zinc", 0.017), (-0.11, "pvc", 0.014), (-0.05, "zinc", 0.021), (0.03, "zinc", 0.014), (0.08, "pvc", 0.017), (0.15, "rust", 0.017))):
        m.tube(key, [(x, 0.075 + r + m.rng.uniform(-0.006, 0.006), z + m.rng.uniform(-0.012, 0.012)) for x in np.linspace(-1.2, 1.2, 6)], r, 7)
        x = -0.9 + k * 0.33
        m.tube(key, [(x - 0.03, 0.075 + r, z), (x + 0.03, 0.075 + r, z)], r + 0.007, 8)
    for x in (-0.95, 0.05, 0.98):
        with m.at((x, 0, 0), (0, m.rng.uniform(-7, 7), 0)):
            m.box("brick" if x else "wood", (0.1, 0.07, 0.44), (0, 0.035, 0), 0.006)


# --- 빨래와 장대 -----------------------------------------------------------------
@prop("poles_laundry", "바닥", True, "사진", "나란히 걸친 긴 장대에 넌 이불과 옷. 항공사진 fl_7c52766f와 WM017에서 옥상마다 희고 붉은 긴 줄로 보임. 걸이의 모양은 추정")
def _(m):
    L, H = 3.2, 1.75
    for x in (-1.35, 1.35):
        for z in (-0.62, 0.62):
            m.tube("bamboo", [(x, 0, z), (x + m.rng.uniform(-0.03, 0.03), H + 0.1, z)], 0.024, 8)
        m.tube("bamboo", [(x, H, -0.78), (x, H, 0.78)], 0.022, 8)
        m.tube("bamboo", [(x, 0.1, -0.62), (x, H * 0.8, 0.62)], 0.017, 7)
    for k, z in enumerate((-0.6, -0.3, 0.0, 0.3, 0.6)):
        dy = m.rng.uniform(-0.02, 0.02)
        m.tube("bamboo", [(-L / 2, H + 0.04 + dy, z), (L / 2, H + 0.04 - dy, z + m.rng.uniform(-0.05, 0.05))], 0.016, 7)
        x = -1.25 + m.rng.uniform(0, 0.3)
        while x < 1.0:
            big = m.rng.random() < 0.4
            w = m.rng.uniform(0.95, 1.4) if big else m.rng.uniform(0.4, 0.62)
            h = m.rng.uniform(0.95, 1.35) if big else m.rng.uniform(0.5, 0.85)
            w = min(w, 1.35 - x)
            if w < 0.3:
                break
            u, v = np.meshgrid(np.linspace(0, 1, 13), np.linspace(0, 1, 9))
            phase = m.rng.uniform(0, 6)
            fold = 0.028 * np.sin(u * w * 13 + phase) * v
            m.color(*CLOTHS[int(m.rng.integers(len(CLOTHS)))])
            m.grid("cloth", np.dstack([x + u * w, H + 0.055 - v * h, z + 0.018 + fold]), shade=0.8 + 0.2 * np.cos(u * w * 13 + phase))
            m.grid("cloth", np.dstack([x + u * w, H + 0.055 - v * h * 0.55, z - 0.018 + fold * 0.6]))
            m.color()
            x += w + m.rng.uniform(0.05, 0.35)


@prop("poles_pile", "바닥", True, "사진", "바닥에 뉘어 쌓은 장대와 각목. 항공사진 fl_7c52766f의 옥상에 놓인 밝고 긴 막대")
def _(m):
    for x in (-0.95, 0.9):
        m.box("wood", (0.09, 0.09, 0.8), (x, 0.045, 0), 0.005)
    for k in range(17):
        z, y = (k % 7 - 3) * 0.095 + m.rng.uniform(-0.02, 0.02), 0.115 + (k // 7) * 0.05
        a, b = m.rng.uniform(-1.75, -1.35), m.rng.uniform(1.3, 1.8)
        skew = m.rng.uniform(-0.07, 0.07)
        if k % 4 == 3:
            m.bar("wood", (a, y, z - skew), (b, y, z + skew), 0.05)
        else:
            m.tube("bamboo", [(a, y, z - skew), (b, y + 0.01, z + skew)], m.rng.uniform(0.016, 0.026), 7)


# --- 풀 -----------------------------------------------------------------------
@prop("roof_weeds", "바닥", False, "사진", "쌓인 흙과 배수구에 저절로 난 풀. 항공사진 두 장의 푸른 옥상. 풀 종류는 추정", press=True)
def _(m):
    m.color(0.14, 0.11, 0.08)
    u, v = np.meshgrid(np.linspace(0, TAU, 19), np.linspace(0, 1, 5))
    r = v * (0.8 + 0.12 * np.sin(u * 3 + 1))
    m.grid("cloth", np.dstack([np.cos(u) * r, 0.045 * (1 - v ** 2) + 0.002, np.sin(u) * r * 0.62]), double=False)
    m.color()
    for k in range(15):
        a, s = m.rng.uniform(0, TAU), m.rng.uniform(0.05, 0.95) ** 0.6
        shrub(m, V(np.cos(a) * s * 0.75, 0.02, np.sin(a) * s * 0.45), m.rng.uniform(0.18, 0.62), 40)
    for k in range(70):  # 길게 휜 풀잎
        a, s, lean = m.rng.uniform(0, TAU), m.rng.random() ** 0.5, m.rng.uniform(0, TAU)
        p, h = V(np.cos(a) * s * 0.85, 0.01, np.sin(a) * s * 0.52), m.rng.uniform(0.15, 0.42)
        d, side = V(np.cos(lean), 0, np.sin(lean)), V(-np.sin(lean), 0, np.cos(lean)) * 0.006
        g = m.rng.uniform(0.7, 1.15)
        m.color(*((0.42 * g, 0.38 * g, 0.18 * g) if k % 4 == 0 else (0.2 * g, 0.34 * g, 0.11 * g)))
        mid, tip = p + d * h * 0.15 + V(0, h * 0.7, 0), p + d * h * 0.5 + V(0, h, 0)
        m.grid("leaf", [[p - side, p + side], [mid - side * 0.8, mid + side * 0.8], [tip - side * 0.1, tip + side * 0.1]])
    m.color()


@prop("planter_long", "바닥", True, "사진", "난간을 따라 벽돌로 쌓은 화단과 키 큰 화초. 항공사진 fl_7c52766f 남쪽 줄 옥상의 길고 푸른 띠. 화초 종류는 추정")
def _(m):
    w, d = 2.4, 0.5
    for z in (-d / 2 + 0.05, d / 2 - 0.05):
        m.box("brick", (w, 0.3, 0.1), (0, 0.15, z), 0.008)
    for x in (-w / 2 + 0.05, w / 2 - 0.05):
        m.box("brick", (0.1, 0.3, d - 0.2), (x, 0.15, 0), 0.008)
    m.color(0.1, 0.075, 0.05)
    m.box("cloth", (w - 0.2, 0.02, d - 0.2), (0, 0.24, 0), 0)
    m.color()
    for k in range(11):
        shrub(m, V(-1.02 + k * 0.204, 0.24, m.rng.uniform(-0.1, 0.1)), m.rng.uniform(0.4, 1.15), 110)


# --- 버린 것 --------------------------------------------------------------------
@prop("junk_furniture", "바닥", True, "추정", "옥상에 버린 침대 틀, 서랍장, 부서진 의자. 옥상 쓰레기는 기록, 물건 종류는 추정", press=True)
def _(m):
    with m.at((-0.55, 0, 0.05), (0, 12, 0)):
        m.box("veneer", (0.75, 0.95, 0.42), (0, 0.475, 0), 0.008)
        for y in (0.2, 0.75):
            m.box("wood", (0.66, 0.24, 0.02), (0, y, 0.215), 0.004)
            m.rod("steel", (-0.06, y, 0.235), (0.06, y, 0.235), 0.006)
        m.color(0.03, 0.028, 0.025)
        m.box("plain", (0.66, 0.24, 0.006), (0, 0.475, 0.212), 0)
        m.color()
    with m.at((0.45, 0.02, -0.18), (-14, -8, 0)):  # 세워 둔 침대 틀
        for s in (-1, 1):
            m.tube("iron", [(s * 0.45, 0, 0), (s * 0.45, 1.75, 0)], 0.016, 8)
        for y in np.linspace(0.08, 1.7, 9):
            m.rod("iron", (-0.45, y, 0), (0.45, y, 0), 0.007)
    with m.at((0.55, 0.22, 0.4), (78, 30, 12)):  # 넘어진 의자
        for x in (-0.17, 0.17):
            for z in (-0.17, 0.17):
                m.bar("wood", (x, 0, z), (x, 0.44 if z > 0 else 0.86, z), 0.028)
        m.box("wood", (0.4, 0.025, 0.4), (0, 0.44, 0), 0.006)
        m.box("wood", (0.36, 0.1, 0.018), (0, 0.78, -0.17), 0.004)
    bits(m, V(0.1, 0, 0.45), 1.6, 0.7, 40, 0.05, [(0.3, 0.26, 0.2), (0.46, 0.42, 0.36), (0.2, 0.2, 0.2)])


@prop("junk_bags", "바닥", True, "기록", "옥상에 쌓인 쓰레기봉투와 자루. 옥상 쓰레기는 글로 확인, 모양은 추정", press=True)
def _(m):
    for x, z, r, h, c, tilt in ((-0.5, 0.1, 0.25, 0.4, (0.03, 0.03, 0.035), 8), (-0.1, -0.14, 0.28, 0.46, (0.5, 0.14, 0.12), -5), (0.36, 0.05, 0.24, 0.36, (0.55, 0.55, 0.52), 12), (0.02, 0.28, 0.2, 0.28, (0.12, 0.2, 0.36), -14), (0.7, -0.12, 0.22, 0.32, (0.04, 0.04, 0.045), 20)):
        with m.at((x, 0, z), (tilt, m.rng.uniform(0, 360), tilt * 0.6)):
            bag(m, r, h, c)
    m.color()
    bits(m, V(0.05, 0, 0.35), 1.8, 0.8, 70, 0.05, [(0.5, 0.48, 0.42), (0.42, 0.16, 0.13), (0.2, 0.3, 0.42), (0.6, 0.58, 0.5)])


@prop("junk_rubble", "바닥", True, "추정", "깨진 벽돌과 시멘트 덩어리, 함석 조각 더미", press=True)
def _(m):
    for k in range(80):
        a, s = m.rng.uniform(0, TAU), m.rng.random() ** 0.5
        x, z = np.cos(a) * s * 0.85, np.sin(a) * s * 0.6
        with m.at((x, 0.02 + 0.3 * (1 - s) * m.rng.random(), z), tuple(m.rng.uniform(-40, 40, 3) * (1, 4, 1))):
            m.box("brick" if k % 3 else "plaster", tuple(m.rng.uniform(0.6, 1.2) * v for v in ((0.2, 0.07, 0.1) if k % 3 else (0.16, 0.09, 0.14))), (0, 0, 0), 0.008)
    with m.at((0.3, 0.2, 0.15), (10, 34, -9)):
        corrugated(m, 0.8, 0.6, (0, 0, -0.3), 11, 0.1)


# --- 건너는 곳 -------------------------------------------------------------------
@prop("plank_bridge", "건너는 곳", False, "추정", "좁은 틈에 걸친 널다리 1m 폭, 길이 1m. 길이는 틈에 맞춰 늘인다. 한 걸음에 건너거나 사다리로 오갔다는 것은 글로 확인, 널의 모양은 추정")
def _(m):
    for k in range(4):
        m.box("wood", (0.235, 0.036, 1.0), (-0.375 + k * 0.25, 0.018, 0), 0.003)
    for z in (-0.38, 0.38):
        m.box("wood", (0.94, 0.02, 0.07), (0, 0.046, z), 0.003)


def main():
    only, rows = sys.argv[1:], []
    for name, p in PROPS.items():
        m = Mesh(zlib.crc32(name.encode()), fine=True)
        p["fn"](m)
        if p["press"]:
            m.press()
        lo, hi = m.bounds()
        if not only or name in only:
            m.save(OUT, name)
        rows.append([name, p["mount"], *(f"{v:.2f}" for v in hi - lo), "예" if p["solid"] else "아니오", m.triangles(), p["basis"], p["note"]])
        assert -0.03 < lo[1] < 0.16, f"{name}: 바닥에서 {lo[1]:.3f}"
    with open(ROOT / "data/props_roof.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["이름", "붙는 곳", "폭_m", "높이_m", "깊이_m", "부딪힘", "삼각형", "근거", "설명"])
        w.writerows(rows)
    for r in rows:
        print(*r[:8])


if __name__ == "__main__":
    main()
