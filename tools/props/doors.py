"""골목에서 되풀이되던 문, 창, 계량기 판을 사진을 보고 새로 만든 묶음.

python3 tools/props/doors.py [이름 ...]  →  game/props/*.gltf 와 data/props_doors.csv
"바꿀 것" 칸의 소품과 같은 자리에 놓는다. tools/alley/build.py가 가까운 곳에 같은 모양이 다시 나오지 않게 고른다. 치수는 모두 추정이다.
"""
import csv
import sys

import numpy as np

import facade
from facade import bars, curtain, dark, hood, pane, perforated, sash, sill
from mesh import Mesh, V, fillet, sag
from props import OUT, ROOT, gate_frame, wire

facade.PROPS.clear()
prop, PROPS = facade.prop, facade.PROPS


def handle(m, x, y, z=0.05, mat="iron"):
    m.tube(mat, fillet([(x, y - 0.08, z), (x, y - 0.08, z + 0.05), (x, y + 0.08, z + 0.05), (x, y + 0.08, z)], 0.02), 0.007, 6)


def padlock(m, x, y, z):
    m.color(0.42, 0.33, 0.12)
    m.box("plain", (0.045, 0.04, 0.018), (x, y, z), 0.005)
    m.color()
    m.tube("steel", fillet([(x - 0.013, y + 0.015, z), (x - 0.013, y + 0.05, z), (x + 0.013, y + 0.05, z), (x + 0.013, y + 0.015, z)], 0.012), 0.004, 6)


def note(m, x, y, z, w, h, rgb, lift=0.012):
    """붙였다가 한쪽이 들뜬 종이."""
    m.color(*rgb)
    m.grid("cloth", [[(x, y, z), (x + w, y + 0.004, z)], [(x + 0.004, y - h, z), (x + w - 0.01, y - h * 0.94, z + lift)]])
    m.color()


# --- 문 --------------------------------------------------------------------
@prop("gate_slat_top", "gate_slat", 0, True, "사진", "세로 골 철판을 이어 붙인 넓은 접이문. 맨 위에만 꽃무늬 구멍 세 줄, 가운데 걸쇠와 자물쇠. WM031 왼쪽")
def _(m):
    w, h, n = 1.9, 2.25, 10
    gate_frame(m, w, h)
    dark(m, w, h)
    p = w / n
    for i in range(n):
        x, half = -w / 2 + p * (i + 0.5), p / 2 - 0.004
        sect = [(-half, 0.03), (-half + 0.03, 0.052), (half - 0.03, 0.052), (half, 0.03)]
        for (x0, z0), (x1, z1), u0, u1 in zip(sect, sect[1:], (0, .12, .88), (.12, .88, 1)):
            nrm = V(-(z1 - z0), 0, x1 - x0)
            for mat, y0, y1, v0, v1 in (("zinc", 0.02, h - 0.62, 0, 1.6), ("gate", h - 0.62, h, 0.28, 0.0)):
                m.add(mat, [(x + x0, y0, z0), (x + x1, y0, z1), (x + x1, y1, z1), (x + x0, y1, z0)], [nrm] * 4, [[u0, v0], [u1, v0], [u1, v1], [u0, v1]], [[0, 1, 2], [0, 2, 3]])
        m.tube("iron", [(x + p / 2, 0.02, 0.034), (x + p / 2, h, 0.034)], 0.007, 6)
    m.box("iron", (w, 0.03, 0.02), (0, h - 0.63, 0.06), 0.003)
    m.box("iron", (0.2, 0.035, 0.012), (-w / 2 + 0.13, 1.08, 0.062), 0.003)
    padlock(m, -w / 2 + 0.17, 1.03, 0.078)


@prop("gate_pleated", "gate_slat", 0, True, "사진", "좁고 하얀 주름 접이문과 양옆의 흰 기둥판. 한쪽으로 조금 열려 어두운 안이 보인다. WM019 가운데 치과")
def _(m):
    w, h = 1.72, 2.2
    gate_frame(m, w, h, "paint_white")
    dark(m, w, h)
    m.box("paint_white", (0.2, h, 0.05), (-w / 2 + 0.1, h / 2, 0.04), 0.004)
    m.box("paint_white", (0.2, h, 0.05), (w / 2 - 0.1, h / 2, 0.04), 0.004)
    x, n, step = -w / 2 + 0.21, 17, 0.058
    for i in range(n):
        z0, z1 = (0.035, 0.08) if i % 2 else (0.08, 0.035)
        m.grid("paint_white", [[(x, 0.03, z0), (x + step, 0.03, z1)], [(x, h - 0.03, z0), (x + step, h - 0.03, z1)]], uv_scale=(0.02, 0.04))
        x += step
    m.box("steel", (0.03, h - 0.06, 0.05), (x + 0.012, h / 2, 0.055), 0.004)
    handle(m, x + 0.012, 1.0, 0.078, "steel")
    m.box("steel", (w - 0.4, 0.025, 0.06), (0, h - 0.015, 0.058), 0.003)


@prop("gate_timber", "gate_slat", 0, True, "추정", "가게를 닫을 때 끼우는 세로 널판 여덟 장과 가로 빗장. 널마다 색과 닳은 정도가 다르다. 옛 가게의 널문을 본뜸")
def _(m):
    w, h, n = 1.84, 2.2, 8
    gate_frame(m, w, h, "wood")
    dark(m, w, h)
    for i in range(n):
        k = m.rng.uniform(0.6, 1.0)
        m.color(*(np.array([(1, .92, .8), (.72, .86, .8), (.9, .7, .6)][int(m.rng.integers(3))]) * k))
        with m.at((-w / 2 + w / n * (i + 0.5), h / 2, 0.036 + m.rng.uniform(0, 0.012)), (0, 0, m.rng.uniform(-0.25, 0.25))):
            m.box("wood", (w / n - 0.008, h - m.rng.uniform(0.02, 0.07), 0.026), (0, 0, 0), 0.004)
    m.color(0.7, 0.62, 0.5)
    for y in (0.62, 1.58):
        m.box("wood", (w - 0.06, 0.075, 0.035), (0, y, 0.074), 0.006)
    m.color()
    m.box("iron", (0.05, 0.16, 0.05), (0.0, 1.58, 0.085), 0.004)
    padlock(m, 0.0, 1.47, 0.1)
    note(m, 0.32, 1.42, 0.066, 0.2, 0.28, (0.5, 0.14, 0.1))


@prop("door_batten", "door_sheet", 0, True, "사진", "폭 넓은 한 짝 철판 문. 가로 살 셋이 판을 셋으로 나누고, 분필 글씨 자국과 찢긴 종이가 있다. GW17592 왼쪽")
def _(m):
    w, h = 1.15, 2.14
    gate_frame(m, w, h)
    m.box("rust", (w - 0.01, h, 0.028), (0, h / 2 + 0.01, 0.028), 0.003)
    for y in (0.06, 0.78, 1.46, h - 0.05):
        m.box("iron", (w - 0.03, 0.055, 0.022), (0, y, 0.052), 0.004)
    for x in (-w / 2 + 0.035, w / 2 - 0.035):
        m.box("iron", (0.05, h - 0.03, 0.02), (x, h / 2, 0.051), 0.004)
    for y in (0.4, 1.12, 1.8):
        m.lathe("iron", [(0.0, 0), (0.016, 0), (0.016, 0.1), (0, 0.1)], 8, (-w / 2 + 0.005, y, 0.06))
    m.color(0.42, 0.42, 0.4)
    for pts in ([(-0.4, 1.36), (-0.3, 1.38)], [(-0.36, 1.4), (-0.35, 1.24), (-0.4, 1.2)], [(-0.24, 1.36), (-0.24, 1.22), (-0.14, 1.23)], [(-0.4, 1.08), (-0.18, 1.1)], [(-0.33, 1.02), (-0.24, 0.92)]):
        m.tube("plain", [(x, y, 0.0425) for x, y in pts], 0.004, 4)
    note(m, 0.12, 1.36, 0.044, 0.18, 0.24, (0.6, 0.56, 0.45), 0.03)
    handle(m, 0.46, 1.06, 0.062)
    m.box("iron", (0.22, 0.035, 0.014), (0.42, 0.9, 0.068), 0.003)
    padlock(m, 0.47, 0.86, 0.082)
    m.box("plaster", (w + 0.3, 0.13, 0.3), (0, 0.0, 0.15), 0.012)


@prop("door_grille", "door_sheet", 0, True, "추정", "나무 문 앞에 덧단 쇠창살 문. 아래는 철판, 위는 세로 살과 가운데 고리 무늬. 홍콩 옛 살림집의 덧문을 본뜸")
def _(m):
    w, h = 0.95, 2.1
    gate_frame(m, w, h, "paint_green")
    m.color(0.75, 0.62, 0.5)
    m.box("wood", (w, h, 0.02), (0, h / 2, 0.014), 0.002)
    m.color()
    note(m, -0.12, 1.75, 0.026, 0.24, 0.3, (0.55, 0.1, 0.07))
    m.box("paint_green", (w - 0.03, 0.62, 0.012), (0, 0.33, 0.07), 0.002)
    for y in (0.03, 0.65, 1.3, h - 0.04):
        m.box("paint_green", (w - 0.02, 0.032, 0.024), (0, y, 0.072), 0.003)
    for x in (-w / 2 + 0.025, w / 2 - 0.025):
        m.box("paint_green", (0.034, h - 0.03, 0.024), (x, h / 2, 0.072), 0.003)
    bars(m, "paint_green", -0.36, 0.36, 0.66, h - 0.05, 0.072, 8, 0.0065)
    a = np.linspace(0, 2 * np.pi, 19)
    for x in (-0.255, -0.05, 0.155):
        m.tube("paint_green", [V(x + 0.05 + 0.048 * np.cos(t), 1.4 + 0.048 * np.sin(t), 0.08) for t in a], 0.005, 5, False)
    m.box("iron", (0.11, 0.14, 0.035), (0.39, 1.0, 0.085), 0.004)
    m.box("plaster", (w + 0.3, 0.1, 0.24), (0, 0.0, 0.12), 0.01)


@prop("door_patched", "door_sheet", 0, True, "추정", "함석과 널을 덧대어 고친 문. 위쪽 창은 판자로 막았다. 사진 속 골목 문들의 덧댄 자국을 본뜸")
def _(m):
    w, h = 1.0, 2.08
    gate_frame(m, w, h, "wood")
    for i in range(6):
        m.color(*(np.array((0.8, 0.86, 0.78)) * m.rng.uniform(0.55, 0.95)))
        m.box("wood", (w / 6 - 0.006, h, 0.024), (-w / 2 + w / 6 * (i + 0.5), h / 2 + 0.01, 0.026), 0.003)
    m.color()
    with m.at((0.06, 0.42, 0.042), (0, 0, 1.6)):
        m.box("zinc", (0.82, 0.68, 0.004), (0, 0, 0), 0)
        for x in np.linspace(-0.38, 0.38, 6):
            for y in (-0.31, 0.31):
                m.box("iron", (0.012, 0.012, 0.005), (x, y, 0.003), 0.001)
    with m.at((-0.2, 1.2, 0.043), (0, 0, -3)):
        m.box("rust", (0.44, 0.34, 0.004), (0, 0, 0), 0)
    for k, y in enumerate((1.6, 1.72, 1.84)):
        with m.at((0.03, y, 0.048), (0, 0, (2, -3, 1)[k])):
            m.color(0.8, 0.66, 0.48)
            m.box("wood", (0.78, 0.085, 0.016), (0, 0, 0), 0.002)
    m.color()
    handle(m, 0.42, 1.04, 0.04)
    m.tube("iron", [(0.3, 0.93, 0.05), (0.5, 0.93, 0.05)], 0.009, 7)


@prop("gate_scissor_rust", "gate_scissor", 0, True, "추정", "녹이 슬고 살이 성긴 마름모 철문. 뒤에는 유리 끼운 나무 가게문과 가림천")
def _(m):
    w, h, n = 1.6, 2.2, 8
    gate_frame(m, w, h, "rust")
    dark(m, w, h)
    for s in (-1, 1):
        x = s * w / 4
        m.color(0.62, 0.7, 0.66)
        m.box("wood", (w / 2 - 0.02, 0.8, 0.024), (x, 0.41, 0.018), 0.003)
        m.color()
        sash(m, "wood", w / 2 - 0.02, 1.36, 2, 3, lambda i, j: "paper" if (i + j + (s > 0)) % 4 == 0 else "clear", x, 0.82, 0.02, 0.05)
    curtain(m, "cloth", w - 0.16, 0.7, 0, 2.1, 0.009, (0.46, 0.4, 0.3))
    xs = np.linspace(-w / 2 + 0.03, w / 2 - 0.03, n + 1)
    for x in xs:
        for z in (0.062, 0.086):
            m.box("rust", (0.02, h - 0.05, 0.01), (x, h / 2, z), 0.002)
    for i in range(n):
        for y in (0.2, 1.0, 1.72):
            m.bar("rust", (xs[i], y, 0.072), (xs[i + 1], y + 0.3, 0.072), 0.009)
            m.bar("rust", (xs[i + 1], y, 0.079), (xs[i], y + 0.3, 0.079), 0.009)
    m.box("iron", (0.05, 0.15, 0.05), (w / 2 - 0.06, 1.08, 0.095), 0.004)


@prop("shutter_ajar", "shutter", 0, True, "추정", "무릎 높이까지 올려 둔 감는 철문. 밑으로 문턱과 슬리퍼, 안쪽 상자가 보인다")
def _(m):
    w, h, up = 2.2, 2.3, 0.52
    gate_frame(m, w, h, "iron")
    dark(m, w, h)
    n = 24
    y = np.linspace(up, h, n * 6 + 1)
    z = 0.035 + 0.012 * np.abs(np.sin(np.linspace(0, n * np.pi, n * 6 + 1))) ** 0.6
    m.color(0.62, 0.72, 0.68)
    m.grid("zinc", [[(x, yy, zz) for x in (-w / 2, 0, w / 2)] for yy, zz in zip(y, z)], double=False)
    m.color()
    m.box("rust", (w, 0.05, 0.05), (0, up, 0.045), 0.004)
    m.box("iron", (w + 0.12, 0.34, 0.30), (0, h + 0.24, 0.15), 0.01)
    for x, c in ((-0.6, (0.5, 0.42, 0.28)), (-0.18, (0.42, 0.36, 0.25)), (0.7, (0.5, 0.1, 0.08))):
        m.color(*c)
        m.box("plain", (0.34, 0.34, 0.012), (x, 0.2, 0.012), 0.004)
    for s in (0, 0.12):
        m.color(0.1, 0.2, 0.42)
        with m.at((0.22 + s, 0.028, 0.11), (0, 14 - s * 90, 0)):
            m.box("plain", (0.085, 0.018, 0.2), (0, 0, 0), 0.008)
    m.color()


# --- 창 --------------------------------------------------------------------
@prop("win_bricked", "window_steel", 1.1, False, "추정", "벽돌로 막고 환기 구멍만 남긴 옛 창. 틀은 그대로 남았다")
def _(m):
    w, h = 1.0, 1.12
    sash(m, "wood", w, h, 1, 1, "open", t=0.055)
    dark(m, w, h)
    for r in range(13):
        for k in range(6):
            left = max(-w / 2 + 0.04, -w / 2 + 0.04 + (k - (0.5 if r % 2 else 0)) * 0.205)
            right = min(w / 2 - 0.04, -w / 2 + 0.04 + (k + (0.5 if r % 2 else 1)) * 0.205 - 0.012)
            if right - left < 0.03 or (r in (10, 11) and k in (1, 2)):
                continue
            m.color(*(np.array((0.36, 0.2, 0.14)) * m.rng.uniform(0.6, 1.2)))
            m.box("plaster", (right - left, 0.07, 0.03), ((left + right) / 2, 0.07 + r * 0.081, 0.018 + m.rng.uniform(0, 0.006)), 0.004)
    m.color()
    sill(m, w + 0.12)


@prop("win_wired", "window_steel", 1.1, False, "추정", "안쪽에 불투명 유리, 바깥에 마름모 철망을 못 박은 나무창. 전선 두 가닥이 틀 사이로 들어간다")
def _(m):
    w, h = 1.02, 1.1
    dark(m, w, h)
    sash(m, "wood", w, h, 2, 2, lambda i, j: "paper" if (i, j) == (0, 1) else "frost", t=0.05)
    for k in np.arange(-h, w, 0.085):
        for s in (1, -1):
            x0, x1 = max(k, 0), min(k + h, w)
            if x1 - x0 > 0.02:
                y0, y1 = x0 - k, x1 - k
                m.rod("rust", (s * (x0 - w / 2), y0, 0.05), (s * (x1 - w / 2), y1, 0.05), 0.0025, 4)
    for x in (0.2, 0.26):
        wire(m, sag((x, h + 0.25, 0.012), (x + 0.12, h - 0.06, 0.05), 0.03, 7), 0.006)
    sill(m, w + 0.1)
    hood(m, w + 0.2, h + 0.06)


@prop("win_slot", "window_steel", 1.1, False, "추정", "벽 높이 뚫은 옆으로 긴 창. 유리 미는 창 셋과 굵은 세로 창살")
def _(m):
    w, h, y = 1.1, 0.62, 0.5
    dark(m, w, h, y)
    for k in range(3):
        sash(m, "steel", w / 3 + 0.01, h, 1, 1, ("clear", "frost", "clear")[k], -w / 3 + k * w / 3, y, 0.02 + 0.012 * (k % 2), 0.024)
    bars(m, "iron", -w / 2 + 0.05, w / 2 - 0.05, y + 0.02, y + h - 0.02, 0.066, 9, 0.008)
    for q in (y + 0.02, y + h - 0.02):
        m.box("iron", (w, 0.025, 0.02), (0, q, 0.06), 0.002)
    sill(m, w + 0.1, y - 0.045)


# --- 계량기 ------------------------------------------------------------------
def meter(m, x, y, z=0.03, s=1.0, body=(0.07, 0.07, 0.075)):
    m.color(*body)
    m.box("plain", (0.13 * s, 0.17 * s, 0.05), (x, y, z + 0.025), 0.012)
    with m.at((x, y + 0.02 * s, z + 0.05), (90, 0, 0)):
        m.lathe("plain", [(0.056 * s, 0), (0.054 * s, 0.035), (0.046 * s, 0.04)], 16)
        m.color(0.72, 0.71, 0.64)
        m.lathe("plain", [(0.046 * s, 0.034), (0, 0.034)], 16)
    m.color(0.12, 0.05, 0.04)
    m.box("plain", (0.05 * s, 0.026 * s, 0.004), (x, y + 0.026 * s, z + 0.086), 0)
    m.color()


@prop("meter_column", "meter_board", 1.35, False, "추정", "좁은 널 하나에 위아래로 이은 계량기 넷과 두꺼비집. 아래로 전선이 쏟아진다")
def _(m):
    m.box("wood", (0.4, 1.2, 0.022), (0, 0.45, 0.015), 0.003)
    for k in range(4):
        y = 0.94 - k * 0.27
        meter(m, -0.07 + 0.012 * (k % 2), y, 0.027)
        m.color(0.58, 0.56, 0.48)
        m.box("plain", (0.06, 0.09, 0.04), (0.1, y - 0.02, 0.047), 0.006)
        m.color()
        for j in range(3):
            wire(m, sag((-0.09 + j * 0.02, y - 0.09, 0.05), (0.14 + j * 0.012, y - 0.2, 0.03), 0.04, 6), 0.0035, tone=(0.04, 0.3, 0.12)[j])
    for j in range(5):
        wire(m, sag((0.15 - j * 0.02, 0.0, 0.03), (0.12 - j * 0.05, -0.5 - 0.06 * (j % 3), 0.02), 0.02, 6), 0.005)


@prop("meter_cage", "meter_board", 1.35, False, "추정", "쇠 앵글 틀과 철망 문으로 감싼 계량기 여섯. 훔쳐 쓰지 못하게 잠근 것으로 꾸몄다")
def _(m):
    w, h = 0.98, 0.86
    m.box("veneer", (w, h, 0.016), (0, h / 2, 0.01), 0.002)
    for i in range(6):
        meter(m, -0.31 + (i % 3) * 0.31, 0.62 - (i // 3) * 0.38, 0.02, 0.95, [(0.07, 0.07, 0.075), (0.2, 0.2, 0.19)][i % 2])
    for s in (-1, 1):
        m.box("rust", (0.03, h, 0.15), (s * w / 2, h / 2, 0.075), 0.003)
        m.box("rust", (w, 0.03, 0.15), (0, h / 2 + s * h / 2, 0.075), 0.003)
    for k in range(1, 15):
        m.rod("iron", (-w / 2 + k * w / 15, 0, 0.145), (-w / 2 + k * w / 15, h, 0.145), 0.0028, 4)
    for k in range(1, 13):
        m.rod("iron", (-w / 2, k * h / 13, 0.148), (w / 2, k * h / 13, 0.148), 0.0028, 4)
    padlock(m, w / 2 - 0.05, h / 2, 0.165)
    for x in (-0.3, -0.24, 0.2, 0.28):
        wire(m, [(x, h, 0.05), (x + 0.02, h + 0.2, 0.03), (x, h + 0.42, 0.012)], 0.006)


@prop("meter_scatter", "meter_board", 1.35, False, "추정", "벽에 하나씩 따로 덧붙인 계량기 다섯과 나무 조각, 서로 얽힌 전선")
def _(m):
    spots = [(-0.36, 0.7, 4), (-0.08, 0.52, -3), (0.27, 0.74, 2), (0.36, 0.3, -5), (-0.27, 0.2, 3)]
    for x, y, t in spots:
        with m.at((x, y, 0), (0, 0, t)):
            m.color(*(np.array((1, .9, .75)) * m.rng.uniform(0.6, 1)))
            m.box("wood", (0.23, 0.31, 0.02), (0, 0, 0.012), 0.003)
            m.color()
            meter(m, 0, 0.03, 0.022)
            m.color(0.55, 0.53, 0.46)
            m.box("plain", (0.09, 0.05, 0.035), (0, -0.11, 0.04), 0.006)
            m.color()
    for (x0, y0, _t), (x1, y1, _u) in zip(spots, spots[1:]):
        for j in range(3):
            wire(m, sag((x0 + 0.02 * j, y0 - 0.14, 0.04), (x1 - 0.02 * j, y1 + 0.16, 0.03), 0.09 + 0.03 * j, 9), 0.0045, tone=(0.04, 0.2, 0.1)[j])
    for x, y, _t in spots[::2]:
        wire(m, [(x, y + 0.1, 0.03), (x + 0.03, 1.0, 0.025), (x + 0.01, 1.25, 0.012)], 0.006)


def main():
    only, rows = sys.argv[1:], []
    for i, (name, p) in enumerate(PROPS.items()):
        m = Mesh(700 + i, fine=True)
        p["fn"](m)
        lo, hi = m.bounds()
        if not only or name in only:
            m.save(OUT, name)
        assert lo[2] > -0.03, f"{name}: 벽 속으로 들어감 {lo[2]:.3f}"
        rows.append([name, p["swap"], p["mount"], p["y"], *(f"{v:.2f}" for v in hi - lo), "예" if p["solid"] else "아니오", m.triangles(), p["basis"], p["note"]])
    with open(ROOT / "data/props_doors.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["이름", "바꿀 것", "붙는 곳", "놓는 높이_m", "폭_m", "높이_m", "깊이_m", "부딪힘", "삼각형", "근거", "설명"])
        w.writerows(rows)
    for r in rows:
        print(*r[:2], *r[4:7], r[8])


if __name__ == "__main__":
    main()
