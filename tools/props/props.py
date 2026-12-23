"""골목 소품 모델을 만든다.

python3 tools/props/textures.py   재질 그림(처음 한 번)
python3 tools/props/props.py      game/props/*.gltf 와 data/props.csv

기준점: 벽에 붙는 물건은 벽면이 z=0이고 +z로 튀어나온다. 바닥 물건은 가운데 바닥이 원점이다.
"""
import csv
import json
import sys
from pathlib import Path

import numpy as np

from mesh import Mesh, V, fillet, sag

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "game/props"
RECT = json.loads((Path(__file__).parent / "signs.json").read_text())
FLOOR = 2.7  # 층 높이. 2단계 모형과 같다(추정).
PROPS = {}


def prop(name, mount, y, solid, basis, note):
    """mount: 벽·바닥·천장, y: 놓는 높이(m), solid: 몸이 부딪히는지, basis: 사진·기록·추정"""
    def wrap(fn):
        PROPS[name] = dict(fn=fn, mount=mount, y=y, solid=solid, basis=basis, note=note)
        return fn
    return wrap


def strap(m, x, y, z, r, mat="iron"):
    """벽에 관을 잡아 주는 띠."""
    a = np.linspace(-np.pi / 2, np.pi * 1.5, 13)[1:-1]
    m.box(mat, (r * 2 + 0.05, 0.022, 0.004), (x, y, 0.003), 0.001)
    m.tube(mat, [V(x + np.cos(t) * (r + 0.003), y, z + np.sin(t) * (r + 0.003)) for t in a], 0.004, 4)
    m.box(mat, (0.012, 0.02, max(z - r, 0.01)), (x, y, max(z - r, 0.01) / 2), 0.001)


# --- 배관 ----------------------------------------------------------------
def soil(m, a, b, r=0.055):
    """소켓 이음이 있는 주철 오수관. 약 0.9m마다 이음."""
    a, b = V(*a), V(*b)
    length = np.linalg.norm(b - a)
    d = (b - a) / length
    m.tube("iron", [a, b], r, 14)
    for t in np.arange(0.14, length - 0.05, 0.9):
        p = a + d * t
        m.tube("iron", [p - d * 0.05, p - d * 0.045, p + d * 0.035, p + d * 0.05], [r, r + 0.014, r + 0.014, r + 0.019], 14)
        m.tube("iron", [p + d * 0.05, p + d * 0.062], [r + 0.019, r + 0.004], 14)


@prop("pipe_soil", "벽", 0, True, "사진", "굵은 오수관 한 층. 이음과 굵기는 fl_7fd654cb, 지름 110mm는 추정")
def _(m):
    soil(m, (0, 0, 0.09), (0, FLOOR, 0.09))
    for y in (0.75, 2.1):
        strap(m, 0, y, 0.09, 0.055)


@prop("pipe_soil_branch", "벽", 0, True, "사진", "비스듬히 합쳐지는 오수관. fl_7fd654cb의 대각선 관")
def _(m):
    soil(m, (0, 0, 0.09), (0, FLOOR, 0.09))
    path = fillet([(0, 1.05, 0.09), (0.42, 1.75, 0.09), (0.42, 2.7, 0.09)], 0.12)
    m.tube("iron", path, 0.05, 12)
    m.tube("iron", [(0.02, 1.08, 0.09), (0.09, 1.2, 0.09)], [0.066, 0.064], 12)
    m.tube("iron", [(0.42, 1.98, 0.09), (0.42, 2.09, 0.09)], 0.066, 12)
    m.lathe("iron", [(0.0, 0.0), (0.04, 0.0), (0.04, 0.03), (0.0, 0.03)], 10, (0, 1.55, 0.15))
    for x, y in ((0, 0.6), (0, 2.2), (0.42, 2.35)):
        strap(m, x, y, 0.09, 0.055)


@prop("pipe_bundle", "벽", 0, True, "사진", "나란히 올라가는 가는 수도관 여섯. GW17592 왼쪽 벽, 굵기는 추정")
def _(m):
    x = -0.24
    for i, (r, mat) in enumerate([(0.017, "zinc"), (0.013, "rust"), (0.021, "zinc"), (0.013, "pvc"), (0.017, "iron"), (0.011, "pvc")]):
        z, bend = 0.04 + 0.01 * (i % 2), m.rng.uniform(-0.012, 0.012)
        m.tube(mat, [(x, 0, z), (x + bend, 0.9, z + 0.004), (x - bend, 1.8, z), (x, FLOOR, z)], r, 8)
        for y in m.rng.uniform(0.3, 2.4, 2):
            m.tube(mat, [(x, y, z), (x, y + 0.045, z)], r + 0.006, 8)
        for y in (0.5, 1.45, 2.35):
            strap(m, x, y, z, r)
        x += 0.075 + r
    # 중간에서 갈라져 옆으로 나가는 관과 꼭지
    m.tube("zinc", fillet([(0.02, 1.2, 0.05), (0.02, 1.2, 0.10), (0.34, 1.2, 0.10), (0.34, 1.02, 0.10)], 0.03), 0.011, 8)
    valve(m, (0.34, 1.0, 0.10))


def valve(m, at):
    with m.at(at):
        m.lathe("zinc", [(0.0, -0.05), (0.013, -0.05), (0.013, -0.02), (0.02, -0.015), (0.02, 0.02), (0.012, 0.03), (0.0, 0.03)], 10)
        m.tube("zinc", [(0, 0, 0), (0, 0, 0.045)], 0.008, 6)
        m.tube("paint_red", [(0, 0, 0.045), (0, 0, 0.055)], 0.024, 10)


@prop("pipe_meters", "벽", 0.5, False, "추정", "수도 계량기와 밸브 묶음. 사진 근거 없음")
def _(m):
    m.tube("zinc", [(-0.5, 0.0, 0.07), (0.5, 0.0, 0.07)], 0.021, 10)
    for i, x in enumerate((-0.36, -0.12, 0.12, 0.36)):
        m.tube("zinc", [(x, 0, 0.07), (x, 0.75, 0.07)], 0.011, 8)
        valve(m, (x, 0.12, 0.07))
        with m.at((x, 0.32, 0.075), (90, 0, 0)):
            m.lathe("paint_blue" if i % 2 else "iron", [(0, -0.05), (0.042, -0.05), (0.048, -0.02), (0.048, 0.03), (0.04, 0.045), (0.04, 0.052), (0, 0.052)], 14)
            m.color(0.75, 0.74, 0.66)
            m.lathe("plain", [(0.034, 0.0535), (0, 0.0535)], 14)
            m.color()
        strap(m, x, 0.62, 0.07, 0.011)


# --- 전기 ----------------------------------------------------------------
def wire(m, points, r=0.004, mat="rubber", tone=0.05):
    m.color(tone, tone, tone * 1.05)
    m.tube(mat, points, r, 5)
    m.color()


@prop("lamp_tube", "벽", 2.35, False, "사진", "갓 없는 형광등 1.2m. WM031, GW17592. 비스듬히 달아도 된다")
def _(m):
    m.box("enamel", (1.22, 0.05, 0.045), (0, 0, 0.055))
    for x in (-0.4, 0.4):
        m.box("iron", (0.03, 0.03, 0.035), (x, 0, 0.017))
    for s in (-1, 1):
        m.box("enamel", (0.022, 0.045, 0.06), (s * 0.602, -0.005, 0.10), 0.004)
    m.tube("tube", [(-0.592, -0.005, 0.108), (0.592, -0.005, 0.108)], 0.0165, 12)
    wire(m, fillet([(0.45, 0.02, 0.05), (0.62, 0.12, 0.03), (0.66, 0.42, 0.012)], 0.08))


@prop("lamp_bulb", "천장", 2.5, False, "추정", "소켓과 백열전구. 사진 근거 없음")
def _(m):
    wire(m, [(0, 0, 0), (0.008, -0.14, 0.004), (0, -0.3, 0)], 0.0035)
    m.color(0.06, 0.055, 0.05)
    m.lathe("plain", [(0.0, -0.29), (0.012, -0.29), (0.02, -0.31), (0.021, -0.35), (0.0, -0.35)], 12)
    m.color()
    m.lathe("bulb", [(0.013, -0.35), (0.016, -0.37), (0.029, -0.4), (0.031, -0.42), (0.024, -0.443), (0.01, -0.452), (0.0, -0.453)], 14)


@prop("meter_board", "벽", 1.35, False, "기록", "전기 계량기 판. 계량 공급은 기록에 있고 모양은 추정")
def _(m):
    m.box("wood", (1.0, 0.85, 0.022), (0, 0.42, 0.02))
    for i in range(6):
        x, y = -0.33 + (i % 3) * 0.33, 0.6 - (i // 3) * 0.4
        m.color(0.07, 0.07, 0.075)
        m.box("plain", (0.13, 0.17, 0.05), (x, y, 0.055), 0.012)
        with m.at((x, y + 0.02, 0.08), (90, 0, 0)):
            m.lathe("plain", [(0.056, 0), (0.054, 0.035), (0.046, 0.04)], 16)
            m.color(0.72, 0.71, 0.64)
            m.lathe("plain", [(0.046, 0.034), (0, 0.034)], 16)
        m.color(0.12, 0.05, 0.04)
        m.box("plain", (0.05, 0.03, 0.004), (x, y + 0.028, 0.115), 0.0)
        m.color(0.6, 0.58, 0.5)
        m.box("plain", (0.05, 0.075, 0.035), (x + 0.115, y - 0.03, 0.048), 0.006)
        m.color()
        for k in (-0.03, -0.01, 0.012, 0.03):
            end = V(x + k * 2.5 + m.rng.uniform(-0.02, 0.02), 0.86 if i < 3 else 0.36, 0.04)
            wire(m, sag((x + k, y - 0.085, 0.05), end if i >= 3 else (x + k + 0.02, y - 0.2, 0.04), 0.05, 5), 0.0035, tone=m.rng.choice([0.04, 0.3, 0.12]))
    for x in (-0.42, -0.38, 0.05, 0.43):
        wire(m, [(x, 0.0, 0.04), (x + 0.01, 0.45, 0.045), (x - 0.01, 0.86, 0.04), (x, 1.15, 0.015)], 0.006)


@prop("switch_boxes", "벽", 1.35, False, "사진", "위아래로 달린 철 상자 둘. WM031 왼쪽 끝")
def _(m):
    m.box("paint_cream", (0.24, 0.30, 0.13), (0, 0.62, 0.065), 0.006)
    m.box("paint_cream", (0.26, 0.018, 0.16), (0, 0.78, 0.075), 0.004)
    m.box("enamel", (0.25, 0.32, 0.10), (0.02, 0.18, 0.05), 0.006)
    m.box("enamel", (0.215, 0.285, 0.008), (0.02, 0.18, 0.103), 0.003)
    m.box("iron", (0.02, 0.05, 0.02), (0.11, 0.18, 0.112))
    m.color(0.55, 0.12, 0.09)
    m.box("plain", (0.07, 0.10, 0.002), (0.0, 0.2, 0.108), 0)
    m.color()
    m.tube("zinc", [(0, 0.34, 0.05), (0, 0.47, 0.05)], 0.012, 8)
    m.tube("zinc", fillet([(-0.06, 0.77, 0.05), (-0.06, 1.1, 0.03), (-0.2, 1.3, 0.03)], 0.05), 0.012, 8)
    for k in range(4):
        wire(m, sag((0.05 + k * 0.012, 0.77, 0.06), (0.25 + 0.1 * k, 1.15 + 0.08 * k, 0.012), 0.05 + 0.03 * k, 7))


@prop("cable_coil", "벽", 2.2, False, "사진", "못에 감아 둔 남은 전선. WM031 왼쪽 위")
def _(m):
    m.rod("rust", (0, 0, 0), (0, 0.01, 0.07), 0.005)
    for k in range(7):
        r, z, tilt = m.rng.uniform(0.09, 0.15), 0.02 + k * 0.006, m.rng.uniform(-0.3, 0.3)
        a = np.linspace(0, 2 * np.pi, 19)
        wire(m, [V(np.sin(t) * r * 0.8 + tilt * 0.03, -r + np.cos(t) * r, z + 0.012 * np.sin(2 * t + k)) for t in a], 0.004)
    wire(m, sag((0, 0, 0.03), (0.55, 0.12, 0.01), 0.16))
    wire(m, sag((-0.05, -0.1, 0.03), (-0.4, 0.3, 0.01), 0.1))


# --- 에어컨 --------------------------------------------------------------
def cooler(m, z0=0.0, depth=0.42):
    """창문형 에어컨의 바깥 몸통. 폭 450, 높이 350mm."""
    w, h = 0.45, 0.35
    m.box("enamel", (w, h, depth), (0, h / 2, z0 + depth / 2), 0.008)
    m.color(0.035, 0.035, 0.035)
    m.box("plain", (w - 0.05, h - 0.06, 0.004), (0, h / 2, z0 + depth + 0.001), 0)
    for s in (-1, 1):
        m.box("plain", (0.003, h * 0.45, depth * 0.5), (s * w / 2, h * 0.55, z0 + depth * 0.6), 0)
    m.color()
    for i in range(24):
        x = -w / 2 + 0.034 + i * (w - 0.068) / 23
        m.box("enamel", (0.0035, h - 0.06, 0.012), (x, h / 2, z0 + depth + 0.006), 0)
    for y in (0.03, h / 2, h - 0.03):
        m.box("enamel", (w - 0.03, 0.01, 0.014), (0, y, z0 + depth + 0.007), 0.002)
    for s in (-1, 1):
        for k in range(8):
            with m.at((s * (w / 2 + 0.003), h * 0.36 + k * 0.018, z0 + depth * 0.6), (0, 0, s * 35)):
                m.box("enamel", (0.012, 0.002, depth * 0.5), (0, 0, 0), 0)


def bracket(m, z=0.44, w=0.40):
    for s in (-1, 1):
        x = s * w / 2
        m.bar("rust", (x, -0.015, 0), (x, -0.015, z), 0.028)
        m.bar("rust", (x, -0.36, 0.01), (x, -0.02, z - 0.03), 0.024)
        m.bar("rust", (x, -0.42, 0.012), (x, 0.03, 0.012), 0.028)
    m.bar("rust", (-w / 2, -0.015, z), (w / 2, -0.015, z), 0.028)


@prop("ac_window", "벽", 2.35, False, "사진", "벽 구멍의 에어컨과 받침. GW17592, fl_2680fdaa. 크기는 홍콩 3/4마력 제품 350x450mm")
def _(m):
    m.box("wood", (0.54, 0.44, 0.03), (0, 0.175, 0.01), 0.004)
    cooler(m)
    bracket(m)
    m.color(0.35, 0.36, 0.33)
    m.tube("plain", [(0.16, 0.0, 0.36), (0.165, -0.12, 0.37), (0.15, -0.5, 0.2), (0.16, -0.75, 0.03)], 0.007, 6)
    m.color()


@prop("ac_caged", "벽", 2.5, False, "추정", "철망에 갇힌 에어컨과 물받이 양철판. 조합은 추정")
def _(m):
    cooler(m, 0.0, 0.38)
    bracket(m, 0.5, 0.56)
    for x in np.linspace(-0.29, 0.29, 8):
        m.rod("paint_green", (x, 0.0, 0.5), (x, 0.46, 0.5))
    for y in (0.0, 0.23, 0.46):
        m.rod("paint_green", (-0.29, y, 0.5), (0.29, y, 0.5), 0.007)
        for s in (-1, 1):
            m.rod("paint_green", (s * 0.29, y, 0), (s * 0.29, y, 0.5), 0.007)
    for z in (0.12, 0.25, 0.38):
        for s in (-1, 1):
            m.rod("paint_green", (s * 0.29, 0, z), (s * 0.29, 0.46, z))
    corrugated(m, 0.76, 0.6, (0, 0.56, 0), 12)


@prop("fan_exhaust", "벽", 2.2, False, "추정", "공장 환풍기와 기름때. 사진 근거 없음")
def _(m):
    m.box("paint_blue", (0.46, 0.46, 0.02), (0, 0.23, 0.01), 0.004)
    with m.at((0, 0.23, 0.0), (90, 0, 0)):
        m.lathe("paint_blue", [(0.2, 0.0), (0.2, 0.13), (0.215, 0.135), (0.19, 0.137), (0.19, 0.01)], 24)
        m.color(0.02, 0.02, 0.02)
        m.lathe("plain", [(0.19, 0.022), (0, 0.022)], 24)
        m.color()
        m.lathe("iron", [(0.045, 0.02), (0.045, 0.09), (0.03, 0.105), (0, 0.105)], 12)
        for k in range(5):
            with m.at((0, 0.065, 0), (0, k * 72, 0)):
                m.grid("iron", [[(0.04, -0.015, -0.03), (0.17, -0.02, -0.06)], [(0.04, 0.0, 0.0), (0.18, 0.0, 0.0)], [(0.04, 0.018, 0.03), (0.17, 0.02, 0.05)]])
        for k in range(4):
            a = k * np.pi / 4
            m.rod("iron", (np.cos(a) * 0.2, 0.14, np.sin(a) * 0.2), (-np.cos(a) * 0.2, 0.14, -np.sin(a) * 0.2), 0.003, 4)
        for r in (0.06, 0.11, 0.16, 0.2):
            m.tube("iron", [V(np.cos(t) * r, 0.142, np.sin(t) * r) for t in np.linspace(0, 2 * np.pi, 21)], 0.0025, 4, False)


# --- 철창·창·난간 ----------------------------------------------------------
def corrugated(m, width, depth, at, waves, slope=0.14, droop=None, mat="zinc", pitch=0.076):
    """골함석. x가 폭, z가 골목 쪽. droop(u, v)만큼 더 처진다."""
    nu, nv = int(width / pitch) * 6 + 1, 9
    u, v = np.meshgrid(np.linspace(0, 1, nu), np.linspace(0, 1, nv))
    y = np.sin(u * width / pitch * 2 * np.pi) * 0.009 - v * depth * slope
    if droop:
        y = y + droop(u, v)
    p = np.dstack([(u - 0.5) * width, y, v * depth]) + np.array(at)
    m.grid(mat, p, thick=0.0015)


def steel_window(m, w, h, cols, rows, z=0.0, open_leaf=False):
    m.color(0.03, 0.04, 0.045)
    m.box("glass", (w, h, 0.006), (0, h / 2, z + 0.012), 0)
    m.color()
    for x in (-w / 2, w / 2):
        m.box("paint_green", (0.035, h + 0.035, 0.05), (x, h / 2, z + 0.025))
    for y in (0, h):
        m.box("paint_green", (w, 0.035, 0.05), (0, y, z + 0.025))
    for i in range(1, cols):
        m.box("paint_green", (0.022, h, 0.035), (-w / 2 + w * i / cols, h / 2, z + 0.025))
    for j in range(1, rows):
        m.box("paint_green", (w, 0.018, 0.03), (0, h * j / rows, z + 0.025))


@prop("window_steel", "벽", 1.1, False, "사진", "칸이 나뉜 철창틀 창. fl_a3224d4c 오른쪽, fl_2680fdaa")
def _(m):
    steel_window(m, 0.95, 1.15, 2, 4)
    m.box("plaster", (1.1, 0.06, 0.09), (0, -0.045, 0.045), 0.006)


@prop("cage_window", "벽", 2.1, False, "사진", "창밖으로 내민 철창과 함석 지붕. fl_2680fdaa. 치수는 추정")
def _(m):
    steel_window(m, 1.25, 1.1, 3, 3)
    w, d, y0, y1 = 0.74, 0.45, -0.12, 1.25
    mat = "paint_green"
    for y in (y0, y0 + 0.42, y1):
        m.bar(mat, (-w, y, d), (w, y, d), 0.022)
        for s in (-1, 1):
            m.bar(mat, (s * w, y, 0), (s * w, y, d), 0.022)
    for s in (-1, 1):
        m.bar(mat, (s * w, y0, d), (s * w, y1, d), 0.025)
        for z in (0.11, 0.22, 0.33):
            m.rod(mat, (s * w, y0, z), (s * w, y1, z), 0.005)
    for x in np.linspace(-w, w, 15)[1:-1]:
        m.rod(mat, (x, y0, d), (x, y1, d), 0.005)
        m.rod(mat, (x, y0, 0), (x, y0, d), 0.005)
    corrugated(m, w * 2 + 0.2, d + 0.16, (0, y1 + 0.09, 0), 20)
    m.box("wood", (0.9, 0.018, 0.3), (-0.2, y0 + 0.02, 0.28), 0.002)
    for x, k in ((-0.45, 0.8), (-0.12, 0.7)):
        with m.at((x, y0 + 0.03, 0.3), scale=k):
            plant(m)


def heart(m, x, y, z, size, mat):
    """발코니 창살 아래쪽의 하트 모양 장식(GW17593)."""
    for s in (-1, 1):
        m.tube(mat, [(x, y, z), (x + s * size * 0.4, y + size * 0.55, z), (x + s * size * 0.42, y + size * 0.95, z), (x + s * size * 0.2, y + size * 1.12, z), (x + s * size * 0.04, y + size * 0.95, z), (x + s * size * 0.1, y + size * 0.8, z)], 0.004, 4)


@prop("cage_balcony", "벽", 0, True, "사진", "발코니 앞면을 덮는 철창 한 칸. GW17593. 폭 3.0m는 추정")
def _(m):
    w, h, mat, z = 1.5, 2.45, "paint_green", 0.03
    for x in (-w, -0.5, 0.5, w):
        m.bar(mat, (x, 0, z), (x, h, z), 0.03)
    for y in (0.03, 0.95, 1.75, h):
        m.bar(mat, (-w, y, z), (w, y, z), 0.025)
    for i, x in enumerate(np.linspace(-w, w, 25)[1:-1]):
        m.rod(mat, (x, 0.03, z), (x, h, z), 0.005)
        if i % 4 == 2:
            for y in (0.42, 1.2):
                heart(m, x, y, z + 0.006, 0.16, mat)
    corrugated(m, 3.15, 0.5, (0, h + 0.1, 0), 40, 0.2)
    m.box("zinc", (0.98, 0.8, 0.004), (-1.0, 0.45, z - 0.02), 0)


@prop("railing", "바닥", 0, True, "사진", "마름모 무늬가 든 초록 난간. fl_a3224d4c. 폭 2.4m는 추정")
def _(m):
    w, h, mat = 1.2, 0.95, "paint_green"
    m.bar(mat, (-w, h, 0), (w, h, 0), 0.032)
    m.bar(mat, (-w, 0.07, 0), (w, 0.07, 0), 0.024)
    for x in (-w, w):
        m.bar(mat, (x, 0, 0), (x, h, 0), 0.032)
    xs = np.linspace(-w, w, 17)
    for i, x in enumerate(xs[1:-1], 1):
        m.rod(mat, (x, 0.07, 0), (x, h, 0), 0.0065)
    for i in (2, 6, 10, 14):
        a, b = xs[i] - 0.15, xs[i] + 0.15
        for y0, y1 in ((0.07, 0.36), (0.36, 0.65), (0.65, h)):
            m.rod(mat, (a, y0, 0.008), (b, y1, 0.008), 0.004, 4)
            m.rod(mat, (b, y0, 0.008), (a, y1, 0.008), 0.004, 4)


# --- 문 ------------------------------------------------------------------
def gate_frame(m, w, h, mat="iron"):
    for s in (-1, 1):
        m.box(mat, (0.06, h + 0.06, 0.10), (s * (w / 2 + 0.03), h / 2 + 0.03, 0.05), 0.004)
    m.box(mat, (w + 0.12, 0.07, 0.11), (0, h + 0.035, 0.055), 0.004)
    m.box(mat, (w, 0.018, 0.09), (0, 0.009, 0.045), 0.003)


@prop("gate_slat", "벽", 0, True, "사진", "꽃무늬 구멍이 난 접이식 철문. WM031 왼쪽. 폭 1.9m는 추정")
def _(m):
    w, h, n = 1.9, 2.25, 15
    gate_frame(m, w, h)
    m.color(0.012, 0.012, 0.012)
    m.box("plain", (w, h, 0.002), (0, h / 2, 0.004), 0)
    m.color()
    pitch = w / n
    for i in range(n):
        x = -w / 2 + pitch * (i + 0.5)
        half, dz = pitch / 2 - 0.004, 0.022
        # 살 한 장은 양옆이 뒤로 접힌 얕은 홈통이다.
        section = [(-half, 0.03), (-half + 0.012, 0.03 + dz), (half - 0.012, 0.03 + dz), (half, 0.03)]
        us = [0, 0.12, 0.88, 1]
        for (x0, z0), (x1, z1), u0, u1 in zip(section, section[1:], us, us[1:]):
            nrm = V(-(z1 - z0), 0, x1 - x0)
            m.add("gate", [(x + x0, 0.02, z0), (x + x1, 0.02, z1), (x + x1, h, z1), (x + x0, h, z0)], [nrm] * 4, [[u0, 1], [u1, 1], [u1, 0], [u0, 0]], [[0, 1, 2], [0, 2, 3]])
        m.tube("iron", [(x + pitch / 2, 0.02, 0.032), (x + pitch / 2, h, 0.032)], 0.006, 6)
    for y in (0.95, 1.25):
        m.box("iron", (0.10, 0.03, 0.02), (w / 2 - 0.09, y, 0.065), 0.003)
    m.box("iron", (0.05, 0.06, 0.03), (w / 2 - 0.09, 1.19, 0.075), 0.006)


@prop("gate_scissor", "벽", 0, True, "사진", "마름모로 접히는 철문. fl_2680fdaa 왼쪽. 폭 1.6m는 추정")
def _(m):
    w, h, n = 1.6, 2.2, 12
    gate_frame(m, w, h, "paint_cream")
    xs = np.linspace(-w / 2 + 0.03, w / 2 - 0.03, n + 1)
    for x in xs:
        m.box("paint_cream", (0.018, h - 0.04, 0.01), (x, h / 2, 0.05), 0.002)
        m.box("paint_cream", (0.018, h - 0.04, 0.01), (x + 0.004, h / 2, 0.072), 0.002)
    for i in range(0, n - 1):
        for y in (0.12, 0.86, 1.6):
            m.bar("paint_cream", (xs[i], y, 0.058), (xs[i + 2], y + 0.46, 0.058), 0.007)
            m.bar("paint_cream", (xs[i + 2], y, 0.065), (xs[i], y + 0.46, 0.065), 0.007)
    m.box("iron", (0.04, 0.12, 0.03), (xs[-1] - 0.02, 1.05, 0.085), 0.004)


@prop("shutter", "벽", 0, True, "사진", "감아올리는 철문. fl_2680fdaa. 폭 2.2m는 추정")
def _(m):
    w, h = 2.2, 2.3
    gate_frame(m, w, h, "paint_cream")
    n = 30
    y = np.repeat(np.linspace(0.03, h, n * 6 + 1), 1)
    z = 0.035 + 0.012 * np.abs(np.sin(np.linspace(0, n * np.pi, n * 6 + 1))) ** 0.6
    m.grid("zinc", [[(x, yy, zz) for x in (-w / 2, 0, w / 2)] for yy, zz in zip(y, z)], double=False)
    m.box("iron", (w, 0.05, 0.05), (0, 0.045, 0.045), 0.004)
    m.box("paint_cream", (w + 0.12, 0.34, 0.30), (0, h + 0.24, 0.15), 0.01)
    for s in (-1, 1):
        m.box("iron", (0.05, 0.02, 0.05), (s * 0.5, 0.05, 0.08), 0.004)


@prop("door_sheet", "벽", 0, True, "사진", "가로 띠를 댄 철판 문. GW17592 왼쪽. 치수는 추정")
def _(m):
    w, h = 0.95, 2.1
    gate_frame(m, w, h)
    m.box("iron", (w, h, 0.03), (0, h / 2 + 0.01, 0.03), 0.003)
    for y in (0.10, 0.55, 1.0, 1.45, 2.0):
        m.box("rust", (w - 0.02, 0.045, 0.014), (0, y, 0.051), 0.004)
    for x in (-w / 2 + 0.03, w / 2 - 0.03):
        m.box("rust", (0.045, h - 0.04, 0.012), (x, h / 2, 0.05), 0.004)
    m.tube("iron", fillet([(0.37, 1.02, 0.05), (0.37, 1.02, 0.10), (0.37, 1.18, 0.10), (0.37, 1.18, 0.05)], 0.02), 0.007, 6)
    m.color(0.7, 0.66, 0.55)
    m.grid("cloth", [[(0.05, 1.62, 0.052), (0.2, 1.63, 0.053)], [(0.055, 1.78, 0.053), (0.205, 1.79, 0.06)]])
    m.color()
    m.box("plaster", (w + 0.35, 0.12, 0.28), (0, 0.0, 0.14), 0.01)


def flat_frame(m, w, h, mat):
    """집 현관의 문틀과 낮은 문턱."""
    for x in (-0.43, 0.43):
        m.box(mat, (0.06, h + 0.06, 0.07), (x, (h + 0.06) / 2, 0.035), 0.004)
    m.box(mat, (w + 0.12, 0.06, 0.07), (0, h + 0.03, 0.035), 0.004)
    m.box("plaster", (w + 0.12, 0.05, 0.09), (0, 0.025, 0.045), 0.006)


def grille(m, w, h, mat, z=0.066):
    """접어서 여닫는 현관 철문."""
    xs = np.linspace(-w / 2 + 0.015, w / 2 - 0.015, 8)
    for x in xs:
        m.box(mat, (0.014, h - 0.07, 0.009), (x, h / 2 + 0.03, z), 0.002)
    for i in range(6):
        for y in (0.2, 0.95, 1.55):
            m.bar(mat, (xs[i], y, z + 0.006), (xs[i + 1], y + 0.24, z + 0.006), 0.006)
            m.bar(mat, (xs[i + 1], y, z + 0.011), (xs[i], y + 0.24, z + 0.011), 0.006)
    m.box("iron", (0.035, 0.1, 0.03), (xs[-1] - 0.02, 1.02, z + 0.012), 0.004)


def door_wood(m, w, h):
    m.color(0.62, 0.50, 0.40)
    m.box("wood", (w, h, 0.03), (0, h / 2 + 0.03, 0.02), 0.002)
    for y in (0.55, 1.45):
        for x in (-0.19, 0.19):
            m.box("wood", (0.27, 0.68, 0.008), (x, y, 0.037), 0.004)
    m.color()
    m.tube("zinc", [(0.33, 1.0, 0.035), (0.33, 1.0, 0.055)], 0.02, 10)
    grille(m, w, h, "paint_cream")


@prop("home_door_wood", "벽", 0, True, "추정", "집 나무 문과 접이 철문. 철문을 겹쳐 다는 방식은 홍콩 관습, 이 건물 안 사진은 없음")
def _(m):
    flat_frame(m, 0.8, 1.98, "paint_green")
    door_wood(m, 0.8, 1.98)


@prop("home_open_wood", "벽", 0, False, "추정", "집 나무 문과 접이 철문. 방 안쪽으로 열어 둔 모습")
def _(m):
    flat_frame(m, 0.8, 1.98, "paint_green")
    with m.at((-0.8 / 2 + 0.02, 0, -0.15 - 0.8 / 2), (0, 86, 0)):
        door_wood(m, 0.8, 1.98)


def door_iron(m, w, h):
    m.box("paint_green", (w, h, 0.035), (0, h / 2 + 0.03, 0.03), 0.003)
    m.color(0.01, 0.01, 0.012)
    m.box("plain", (0.44, 0.3, 0.004), (0, 1.55, 0.05), 0)
    m.color()
    for x in np.linspace(-0.2, 0.2, 7):
        m.rod("iron", (x, 1.39, 0.056), (x, 1.71, 0.056), 0.006, 6)
    for y in (0.12, 1.1, 1.9):
        m.box("paint_green", (w - 0.03, 0.05, 0.012), (0, y, 0.053), 0.003)
    m.box("iron", (0.1, 0.07, 0.03), (0.32, 1.05, 0.062), 0.004)
    m.tube("iron", fillet([(0.27, 0.98, 0.05), (0.27, 0.98, 0.09), (0.27, 0.86, 0.09), (0.27, 0.86, 0.05)], 0.015), 0.006, 6)


@prop("home_door_iron", "벽", 0, True, "추정", "들여다보는 창살이 난 집 철판 문. 사진 근거 없음")
def _(m):
    flat_frame(m, 0.82, 1.98, "rust")
    door_iron(m, 0.82, 1.98)


@prop("home_open_iron", "벽", 0, False, "추정", "들여다보는 창살이 난 집 철판 문. 방 안쪽으로 열어 둔 모습")
def _(m):
    flat_frame(m, 0.82, 1.98, "rust")
    with m.at((-0.82 / 2 + 0.02, 0, -0.15 - 0.82 / 2), (0, 86, 0)):
        door_iron(m, 0.82, 1.98)


def door_paper(m, w, h):
    m.box("paint_blue", (w, h, 0.03), (0, h / 2 + 0.03, 0.02), 0.002)
    for x in (-w / 2 + 0.06, 0, w / 2 - 0.06):
        m.box("paint_blue", (0.09, h - 0.02, 0.01), (x, h / 2 + 0.03, 0.038), 0.003)
    m.color(0.36, 0.045, 0.035)
    with m.at((0, 1.52, 0.046), (0, 0, 45)):
        m.box("plain", (0.24, 0.24, 0.002), (0, 0, 0), 0)
    m.color()
    m.box("zinc", (0.09, 0.13, 0.02), (0.33, 1.02, 0.045), 0.003)
    m.box("iron", (0.05, 0.06, 0.02), (0.33, 0.93, 0.065), 0.005)


@prop("home_door_paper", "벽", 0, True, "추정", "붉은 종이를 붙인 집 나무 문. 새해에 문에 붙이는 관습에 따른 추정")
def _(m):
    flat_frame(m, 0.8, 1.98, "paint_blue")
    m.color(0.36, 0.045, 0.035)
    for x in (-0.43, 0.43):
        m.box("plain", (0.055, 1.1, 0.002), (x, 1.3, 0.072), 0)
    m.color()
    door_paper(m, 0.8, 1.98)


@prop("home_open_paper", "벽", 0, False, "추정", "붉은 종이를 붙인 집 나무 문. 방 안쪽으로 열어 둔 모습")
def _(m):
    flat_frame(m, 0.8, 1.98, "paint_blue")
    m.color(0.36, 0.045, 0.035)
    for x in (-0.43, 0.43):
        m.box("plain", (0.055, 1.1, 0.002), (x, 1.3, 0.072), 0)
    m.color()
    with m.at((-0.8 / 2 + 0.02, 0, -0.15 - 0.8 / 2), (0, 86, 0)):
        door_paper(m, 0.8, 1.98)


# --- 차양 ----------------------------------------------------------------
@prop("awning_zinc", "벽", 2.35, False, "사진", "골함석 차양과 받침대. WM031. 폭 1.8m는 추정")
def _(m):
    corrugated(m, 1.8, 0.8, (0, 0.22, 0), 24, 0.28)
    for x in (-0.75, 0, 0.75):
        m.bar("rust", (x, 0.19, 0), (x, -0.01, 0.74), 0.025)
        m.bar("rust", (x, -0.25, 0.01), (x, 0.03, 0.6), 0.02)
    m.bar("rust", (-0.9, 0.0, 0.72), (0.9, 0.0, 0.72), 0.025)


@prop("awning_bent", "벽", 2.45, False, "사진", "한쪽이 주저앉아 휜 함석. WM031 가운데")
def _(m):
    corrugated(m, 1.5, 0.75, (0, 0.2, 0), 20, 0.25, lambda u, v: -0.42 * v ** 1.6 * u ** 2 + 0.05 * np.sin(v * 5 + u * 3) * v)
    m.bar("rust", (-0.6, 0.17, 0), (-0.6, 0.0, 0.7), 0.025)
    m.bar("rust", (0.6, 0.17, 0), (0.66, -0.25, 0.6), 0.025)
    m.color(0.42, 0.42, 0.36)
    u, v = np.meshgrid(np.linspace(0, 1, 9), np.linspace(0, 1, 7))
    drape = np.dstack([-0.55 + u * 0.7, 0.02 - v * 0.42 - 0.1 * np.sin(u * np.pi), 0.62 + 0.05 * np.sin(u * 9) * v])
    m.grid("cloth", drape)
    m.color()


# --- 간판 ----------------------------------------------------------------
def panel(m, key, w, h, d, center):
    """흰 칠을 한 상자 간판. 앞뒤에 같은 글자, 둘레는 철판."""
    m.box("enamel", (w, h, d), center, 0.004)
    x, y, z = center
    for turn in (0, 180):
        with m.at((x, y, z), (0, turn, 0)):
            m.box("enamel", (w - 0.02, h - 0.02, 0.002), (0, 0, d / 2 + 0.001), 0, RECT[key])


def hook(m, x, y0, y1, z):
    m.rod("rust", (x, y0, z), (x, y1, z), 0.004, 5)


def sign_v(key, w=0.40, h=1.45):
    def build(m):
        # 골목으로 튀어나온 간판: 판이 벽과 직각이라 걷는 방향에서 읽힌다.
        with m.at((0, 0, 0.09 + w / 2), (0, 90, 0)):
            panel(m, key, w, h, 0.07, (0, h / 2, 0))
        for y in (h + 0.10, -0.05):
            m.bar("rust", (0, y, 0), (0, y, w + 0.14), 0.025)
        for z in (0.16, w + 0.02):
            hook(m, 0, h, h + 0.10, z)
            hook(m, 0, -0.05, 0.0, z)
        m.bar("rust", (0, h + 0.42, 0.0), (0, h + 0.11, w * 0.8), 0.018)
    return build


def sign_h(key, w=1.6, h=0.6):
    def build(m):
        panel(m, key, w, h, 0.09, (0, h / 2, 0.06))
        for x in (-w * 0.36, w * 0.36):
            m.bar("rust", (x, h, 0.0), (x, h + 0.02, 0.09), 0.025)
            hook(m, x, h, h + 0.14, 0.05)
    return build


def sign_s(key, w=0.6, h=0.6):
    def build(m):
        panel(m, key, w, h, 0.03, (0, h / 2, 0.02))
        for x in (-w * 0.42, w * 0.42):
            for y in (0.04, h - 0.04):
                m.rod("rust", (x, y, 0.02), (x, y, 0.042), 0.006, 6)
    return build


for _key, _what in (("v_dentist", "치과"), ("v_bones", "접골"), ("v_clinic", "진료소"), ("v_barber", "이발소"), ("v_teeth", "틀니"), ("v_tailor", "양복점"), ("v_noodle", "국수집"), ("v_herbs", "약재상")):
    prop(f"sign_{_key}", "벽", 2.15, False, "사진", f"벽에서 튀어나온 세로 간판({_what}). 모양은 fl_7fd654cb, 상호는 지어냄")(sign_v(_key))
for _key, _what in (("h_dentist", "치과, 오른쪽부터 읽음"), ("h_clinic", "진료소"), ("h_fish", "어묵 공장"), ("h_metal", "철물점"), ("h_flower", "플라스틱 꽃 공장"), ("h_store", "구멍가게"), ("h_roast", "구운 고기, 오른쪽부터 읽음"), ("h_knit", "편직 공장")):
    prop(f"sign_{_key}", "벽", 2.45, False, "사진", f"문 위 가로 간판({_what}). 모양은 fl_2680fdaa, 상호는 지어냄")(sign_h(_key))
for _key, _what in (("s_repair", "수리점"), ("s_candy", "사탕 공장"), ("s_rent", "셋방 광고"), ("s_rubbish", "쓰레기 금지"), ("s_keys", "열쇠와 구두 수선"), ("s_buy", "고물 삽니다")):
    prop(f"sign_{_key}", "벽", 1.45, False, "추정", f"작은 안내판({_what}). 내용은 지어냄")(sign_s(_key))


# --- 바닥과 벽의 살림 ------------------------------------------------------------
def plant(m):
    m.color(0.52, 0.24, 0.14)
    m.lathe("plain", [(0.0, 0.0), (0.065, 0.0), (0.095, 0.15), (0.105, 0.15), (0.105, 0.175), (0.09, 0.175), (0.085, 0.14)], 14)
    m.color(0.07, 0.05, 0.035)
    m.lathe("plain", [(0.088, 0.15), (0, 0.155)], 12)
    for k in range(70):
        a, lean, up = m.rng.uniform(0, 2 * np.pi), m.rng.uniform(0.04, 0.22), m.rng.uniform(0.06, 0.30)
        g = m.rng.uniform(0.6, 1.1)
        m.color(0.13 * g, 0.27 * g, 0.09 * g)
        d, s = V(np.cos(a), 0, np.sin(a)), V(-np.sin(a), 0, np.cos(a)) * m.rng.uniform(0.006, 0.014)
        base = V(0, 0.15, 0) + d * 0.03
        mid, tip = base + d * lean * 0.5 + V(0, up, 0), base + d * lean * 1.25 + V(0, up * 0.85, 0)
        m.grid("leaf", [[base - s * 0.2, base + s * 0.2], [mid - s, mid + s], [tip - s * 0.1, tip + s * 0.1]])
    m.color()


@prop("plant_pot", "바닥", 0, False, "사진", "난간 안쪽 화분. fl_a3224d4c 위층")
def _(m):
    plant(m)


def basket(m, r=0.25, h=0.42):
    m.lathe("wicker", [(0, 0.01), (r * 0.72, 0.01), (r * 0.82, h * 0.3), (r * 0.95, h * 0.75), (r, h)], 20, double=True)
    for y, k in ((h, 1.0), (h * 0.52, 0.89), (0.02, 0.74)):
        m.tube("wicker", [V(np.cos(t) * r * k, y, np.sin(t) * r * k) for t in np.linspace(0, 2 * np.pi, 25)], 0.011, 6, False)


@prop("basket_pile", "바닥", 0, True, "사진", "겹쳐 쌓은 대바구니와 비닐. WM031 가운데")
def _(m):
    basket(m)
    with m.at((0.03, 0.13, 0.0), (4, 40, 6)):
        basket(m)
    with m.at((0.02, 0.27, 0.02), (-5, 10, -8)):
        basket(m)
    with m.at((-0.46, 0.24, 0.12), (0, 20, 78)):
        basket(m, 0.23, 0.38)
    with m.at((0.1, 0, 0.42)):
        bag(m, 0.17, 0.13, (0.62, 0.62, 0.6))
    with m.at((-0.3, 0, 0.45)):
        bag(m, 0.13, 0.08, (0.5, 0.25, 0.24))


def bag(m, r, h, rgb):
    u, v = np.meshgrid(np.linspace(0, 2 * np.pi, 25), np.linspace(0, 1, 9))
    k = m.rng.uniform(0, 6, 4)
    ripple = 1 + 0.13 * np.sin(5 * u + k[0] + 4 * v) + 0.09 * np.sin(9 * u + k[1] - 6 * v)
    ripple[:, -1] = ripple[:, 0]
    prof = np.sin(np.pi * (0.12 + 0.88 * (1 - v))) ** 0.6 * (1 - 0.75 * v ** 3)
    prof[-1] = 0.12
    m.color(*rgb)
    m.grid("plain", np.dstack([np.cos(u) * r * prof * ripple, h * v ** 1.2 * (0.9 + 0.12 * np.sin(3 * u + k[2])), np.sin(u) * r * prof * ripple]))
    m.color()


@prop("tub_blue", "바닥", 0, True, "사진", "파란 플라스틱 통. GW17592. 지름 0.5m는 추정")
def _(m):
    m.color(0.10, 0.23, 0.38)
    m.lathe("plain", [(0, 0.012), (0.19, 0.0), (0.235, 0.34), (0.255, 0.345), (0.255, 0.37), (0.235, 0.37), (0.188, 0.03), (0, 0.03)], 28)
    for y in (0.12, 0.24):
        r = 0.19 + 0.045 * y / 0.34
        m.lathe("plain", [(r, y - 0.006), (r + 0.006, y), (r, y + 0.006)], 28)
    m.color(0.05, 0.055, 0.05)
    m.lathe("glass", [(0.222, 0.27), (0, 0.27)], 28)
    m.color()


@prop("barrel_red", "바닥", 0, True, "사진", "뚜껑 덮은 붉은 통. GW17592 오른쪽. 치수는 추정")
def _(m):
    m.color(0.30, 0.10, 0.07)
    m.lathe("plain", [(0, 0), (0.17, 0), (0.185, 0.02), (0.215, 0.2), (0.222, 0.32), (0.215, 0.46), (0.195, 0.6), (0.205, 0.61), (0.205, 0.635), (0.19, 0.645), (0, 0.655)], 28)
    for y, r in ((0.12, 0.2), (0.5, 0.21)):
        m.lathe("plain", [(r, y - 0.012), (r + 0.01, y), (r - 0.002, y + 0.012)], 28)
    m.color()


@prop("water_cans", "바닥", 0, True, "기록", "공용 수도에서 물을 나르던 등유 깡통. 모양과 크기(23.5x23.5x35cm)는 추정")
def _(m):
    for x, turn in ((-0.15, 6), (0.15, -11)):
        with m.at((x, 0, 0), (0, turn, 0)):
            m.box("zinc", (0.235, 0.35, 0.235), (0, 0.175, 0), 0.008)
            m.color(0.02, 0.025, 0.025)
            m.box("glass", (0.212, 0.002, 0.212), (0, 0.351, 0), 0)
            m.color()
            for s in (-1, 1):
                m.box("zinc", (0.235, 0.012, 0.01), (0, 0.352, s * 0.113), 0.002)
                m.box("zinc", (0.01, 0.012, 0.235), (s * 0.113, 0.352, 0), 0.002)
            m.tube("wood", [(-0.115, 0.36, 0), (0.115, 0.36, 0)], 0.013, 8)
            m.tube("rust", fillet([(-0.04, 0.36, 0), (-0.04, 0.44, 0), (0.04, 0.44, 0), (0.04, 0.36, 0)], 0.03), 0.004, 5)


@prop("mailboxes", "벽", 1.05, False, "추정", "제각각인 우편함 여덟. 사진 근거 없음")
def _(m):
    m.box("wood", (1.02, 0.62, 0.018), (0, 0.31, 0.012), 0.002)
    for i in range(8):
        x, y = -0.375 + (i % 4) * 0.25, 0.44 - (i // 4) * 0.29
        w, h, d = m.rng.uniform(0.18, 0.225), m.rng.uniform(0.2, 0.255), m.rng.uniform(0.07, 0.11)
        mat = ("paint_green", "zinc", "paint_red", "paint_cream", "paint_blue", "paint_green", "enamel", "zinc")[i]
        with m.at((x, y, 0.02), (0, 0, m.rng.uniform(-2.5, 2.5))):
            m.box(mat, (w, h, d), (0, 0, d / 2), 0.004)
            m.color(0.01, 0.01, 0.01)
            m.box("plain", (w * 0.72, 0.014, 0.002), (0, h * 0.32, d + 0.0005), 0)
            m.color()
            m.box(mat, (w * 0.8, 0.006, 0.014), (0, h * 0.32 + 0.014, d + 0.006), 0.001)
            m.tube("iron", [(w * 0.3, -h * 0.2, d), (w * 0.3, -h * 0.2, d + 0.012)], 0.009, 8)
            if i == 1:
                m.box(mat, (w * 0.6, w * 0.36, 0.002), (0, -h * 0.05, d + 0.001), 0, RECT["s_mail"])
            if i in (2, 5):
                m.color(0.75, 0.73, 0.66)
                m.box("cloth", (w * 0.55, 0.09, 0.003), (0.01, h * 0.38, d + 0.004), 0)
                m.color()


@prop("shrine_door", "바닥", 0, False, "추정", "문 옆 토지신 자리와 향로. 홍콩 관습에 따른 추정, 사진 근거 없음")
def _(m):
    m.box("paint_red", (0.30, 0.38, 0.02), (0, 0.23, 0.012), 0.003)
    m.box("paint_red", (0.2, 0.31, 0.003), (0, 0.23, 0.024), 0, RECT["s_shrine"])
    m.box("paint_red", (0.34, 0.03, 0.17), (0, 0.025, 0.09), 0.004)
    m.box("paint_red", (0.34, 0.02, 0.12), (0, 0.43, 0.062), 0.004)
    for s in (-1, 1):
        m.box("paint_red", (0.018, 0.4, 0.09), (s * 0.155, 0.23, 0.045), 0.003)
    m.color(0.45, 0.32, 0.1)
    m.lathe("plain", [(0, 0.04), (0.028, 0.04), (0.038, 0.075), (0.034, 0.095), (0.03, 0.095), (0.03, 0.085), (0, 0.085)], 14, (0, 0, 0.115))
    m.color(0.45, 0.1, 0.07)
    for x, z in ((-0.008, 0.112), (0.006, 0.12), (0.001, 0.106)):
        m.rod("plain", (x, 0.08, z), (x * 1.6, 0.19, z + 0.004), 0.0014, 4)
    m.color()


@prop("laundry_poles", "벽", 3.4, False, "사진", "벽에서 내민 대나무 장대와 빨래. GW17593, fl_a3224d4c")
def _(m):
    m.bar("rust", (-0.7, 0, 0), (-0.7, 0.02, 0.75), 0.022)
    m.bar("rust", (0.7, 0, 0), (0.7, 0.02, 0.75), 0.022)
    m.color(0.50, 0.42, 0.25)
    for z in (0.25, 0.48, 0.7):
        m.tube("plain", [(-1.0, 0.03, z), (0, 0.022, z + 0.01), (1.0, 0.034, z)], 0.014, 7)
        for x in np.arange(-0.85, 0.95, 0.31):
            m.tube("plain", [(x - 0.004, 0.027, z), (x + 0.004, 0.027, z)], 0.017, 7)
    m.color()
    items = [(-0.62, 0.25, 0.5, 0.62, (0.55, 0.57, 0.6)), (0.05, 0.25, 0.42, 0.75, (0.12, 0.2, 0.36)), (-0.25, 0.48, 0.55, 0.5, (0.6, 0.56, 0.46)), (0.5, 0.48, 0.45, 0.66, (0.42, 0.1, 0.09)), (-0.5, 0.7, 0.4, 0.58, (0.32, 0.38, 0.36)), (0.3, 0.7, 0.6, 0.7, (0.62, 0.62, 0.6))]
    for x, z, w, h, rgb in items:
        u, v = np.meshgrid(np.linspace(-0.5, 0.5, 11), np.linspace(0, 1, 9))
        k = m.rng.uniform(0, 6)
        shirt = np.where(v < 0.28, 1.45, 1.0) if h < 0.68 else 1.0
        fold = 0.028 * np.sin(u * 15 + k) * (0.35 + v)
        m.color(*rgb)
        m.grid("cloth", np.dstack([x + u * w * shirt * (1 - 0.08 * v), 0.04 - v * h, z + 0.016 + fold]), shade=0.75 + 0.25 * np.cos(u * 15 + k))
    m.color()


@prop("antenna", "바닥", 0, False, "사진", "옥상 텔레비전 안테나. fl_a3224d4c, 1989년 옥상 사진. 치수는 추정")
def _(m):
    m.tube("zinc", [(0, 0, 0), (0.02, 2.4, 0)], 0.016, 8)
    m.tube("zinc", [(0.02, 2.3, -0.75), (0.02, 2.34, 0.75)], 0.011, 6)
    for i, z in enumerate(np.linspace(-0.7, 0.7, 10)):
        half = 0.42 - 0.022 * i
        m.rod("zinc", (0.02 - half, 2.335 + z * 0.027, z), (0.02 + half, 2.335 + z * 0.027 + m.rng.uniform(-0.03, 0.03), z), 0.005, 5)
    wire(m, [(0.02, 2.3, 0.02), (0.05, 1.6, 0.02), (0.03, 0.8, 0.03), (0.1, 0.02, 0.05)], 0.0035)


for _i in range(14):
    prop(f"plate_{_i}", "벽", 1.75, False, "추정", "층 번호판. 층을 한자로 적는 방식은 간판 사진의 호수 표기를 따름")(sign_s(f"n_{_i}", 0.34, 0.17))


# --- 東頭村道 보도의 물건(GW44692, GW22836) -----------------------------------------
@prop("bags_pile", "바닥", 0, True, "사진", "보도 턱에 내놓은 검고 흰 쓰레기봉투 더미. GW44692 오른쪽 아래. 크기는 추정")
def _(m):
    for x, z, r, h, c, tilt in ((-0.38, 0.05, 0.26, 0.42, (0.03, 0.03, 0.035), 6), (0.02, -0.1, 0.29, 0.5, (0.035, 0.035, 0.04), -4), (0.42, 0.02, 0.25, 0.36, (0.55, 0.55, 0.52), 9), (-0.14, 0.27, 0.22, 0.3, (0.6, 0.6, 0.57), -12), (0.24, 0.3, 0.2, 0.26, (0.04, 0.04, 0.045), 14), (0.12, 0.08, 0.22, 0.34, (0.3, 0.34, 0.42), 20)):
        up = 0.26 if (x, z) == (0.12, 0.08) else 0.0
        with m.at((x, up, z), (tilt, m.rng.uniform(0, 360), tilt * 0.6)):
            bag(m, r, h, c)
    m.color()


@prop("handcart", "바닥", 0, True, "사진", "짐을 나르는 네 바퀴 쇠 손수레. GW44692 가운데 아래. 치수는 추정")
def _(m):
    w, d, y = 0.62, 1.0, 0.2
    for k in range(5):
        m.box("wood", (0.116, 0.022, d), (-w / 2 + 0.062 + k * 0.124, y + 0.013, 0), 0.003)
    for s in (-1, 1):
        m.tube("rust", [(s * w / 2, y - 0.012, -d / 2), (s * w / 2, y - 0.012, d / 2)], 0.016, 8)
        m.tube("rust", [(-w / 2, y - 0.012, s * d / 2), (w / 2, y - 0.012, s * d / 2)], 0.016, 8)
        for e in (-1, 1):
            m.box("iron", (0.03, 0.07, 0.05), (s * (w / 2 - 0.06), y - 0.05, e * (d / 2 - 0.14)), 0.004)
            m.color(0.03, 0.03, 0.03)
            m.tube("plain", [(s * (w / 2 - 0.06) - 0.022, 0.078, e * (d / 2 - 0.14)), (s * (w / 2 - 0.06) + 0.022, 0.078, e * (d / 2 - 0.14))], 0.078, 20)
            m.color()
    m.tube("rust", fillet([(-w / 2 + 0.02, y, -d / 2), (-w / 2 + 0.02, 0.92, -d / 2 - 0.14), (w / 2 - 0.02, 0.92, -d / 2 - 0.14), (w / 2 - 0.02, y, -d / 2)], 0.09, 6), 0.016, 10)
    m.tube("rust", [(-w / 2 + 0.02, 0.55, -d / 2 - 0.068), (w / 2 - 0.02, 0.55, -d / 2 - 0.068)], 0.012, 8)
    m.tube("cloth", [(-0.2, y + 0.03, 0.3), (0.02, y + 0.034, 0.36), (0.16, y + 0.03, 0.22), (-0.04, y + 0.03, 0.14)], 0.012, 7)


@prop("bin_steel", "바닥", 0, True, "사진", "양쪽 손잡이가 달린 둥근 금속 통. GW44692 가운데 아래. 치수는 추정")
def _(m):
    m.lathe("zinc", [(0, 0.02), (0.2, 0.02), (0.205, 0), (0.215, 0.02), (0.222, 0.2), (0.229, 0.21), (0.226, 0.22), (0.236, 0.48), (0.243, 0.49), (0.239, 0.5), (0.247, 0.7), (0.258, 0.71), (0.254, 0.725), (0.24, 0.715), (0.228, 0.3), (0, 0.29)], 32)
    for s in (-1, 1):
        m.tube("iron", fillet([(s * 0.24, 0.6, -0.07), (s * 0.29, 0.58, -0.07), (s * 0.29, 0.58, 0.07), (s * 0.24, 0.6, 0.07)], 0.025, 4), 0.007, 7)
    with m.at((0, 0.3, 0)):
        for x, z, r, h, c in ((-0.05, 0.03, 0.15, 0.3, (0.5, 0.5, 0.47)), (0.08, -0.05, 0.12, 0.34, (0.42, 0.16, 0.12))):
            with m.at((x, 0, z), (8, m.rng.uniform(0, 360), -7)):
                bag(m, r, h, c)
    m.color()


@prop("lamp_globe", "벽", 2.7, False, "사진", "1층 가게 앞 쇠막대 끝의 노랗고 둥근 등. GW44692 왼쪽 아래. 치수는 추정")
def _(m):
    m.box("iron", (0.1, 0.14, 0.012), (0, 0, 0.006), 0.003)
    m.tube("iron", fillet([(0, 0.02, 0.0), (0, 0.02, 0.42), (0, -0.05, 0.42)], 0.05, 6), 0.011, 8)
    m.lathe("iron", [(0, -0.03), (0.05, -0.035), (0.052, -0.07), (0, -0.07)], 18, (0, 0, 0.42))
    m.color(0.86, 0.62, 0.12)
    a = np.linspace(0.12, np.pi, 15)
    m.lathe("plain", [(0.14 * np.sin(v), -0.2 + 0.14 * np.cos(v)) for v in a[::-1]], 24, (0, 0, 0.42))
    m.color()


@prop("pipe_elbow", "벽", 0, False, "추정", "위층에서 내려온 오수관이 벽 속으로 꺾여 들어가는 끝. 원점이 관의 아래 끝")
def _(m):
    m.tube("iron", fillet([(0, 0.06, 0.09), (0, -0.16, 0.09), (0, -0.16, -0.02)], 0.09, 6), 0.055, 14)
    m.tube("iron", [(0, 0.0, 0.09), (0, 0.075, 0.09)], 0.071, 14)
    m.tube("iron", [(0, -0.16, 0.0), (0, -0.16, 0.014)], 0.085, 14)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    only, rows = sys.argv[1:], []
    for i, (name, p) in enumerate(PROPS.items()):
        m = Mesh(i + 1, fine=True)
        p["fn"](m)
        lo, hi = m.bounds()
        if not only or name in only:
            m.save(OUT, name)
        rows.append([name, p["mount"], p["y"], *(f"{v:.2f}" for v in hi - lo), f"{hi[2]:.2f}", "예" if p["solid"] else "아니오", m.triangles(), p["basis"], p["note"]])
        assert p["mount"] != "벽" or lo[2] > -0.03 or name.startswith("home_open"), f"{name}: 벽 속으로 들어감 {lo[2]:.3f}"
        # 폭 1.3m 골목에서도 지나가려면 키 높이 아래로는 0.35m 넘게 나오면 안 된다.
        points = np.vstack([np.vstack(part[0]) for part in m.parts.values()])
        low = points[points[:, 1] + p["y"] < 1.95]
        assert p["mount"] != "벽" or not len(low) or low[:, 2].max() <= 0.35, f"{name}: 낮은 곳에서 {low[:, 2].max():.2f}m 튀어나옴"
    with open(ROOT / "data/props.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["이름", "붙는 곳", "놓는 높이_m", "폭_m", "높이_m", "깊이_m", "벽에서 나온 길이_m", "부딪힘", "삼각형", "근거", "설명"])
        w.writerows(rows)
    print(len(rows), "종, 삼각형", sum(r[8] for r in rows), "가장 많은 것", max(rows, key=lambda r: r[8])[:1], max(r[8] for r in rows))


if __name__ == "__main__":
    main()
