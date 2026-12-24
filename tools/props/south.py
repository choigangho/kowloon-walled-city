"""남쪽 社公街와 大井街에만 있던 가게와 공장의 물건.

python3 tools/props/south.py [이름 ...]  →  game/props/*.gltf 와 data/props_south.csv

가게와 공장의 업종과 번지는 글에서 확인했고(SOURCES.md), 그 안의 물건을 찍은 사진은 찾지 못해 모양과 치수는 모두 추정이다.
기준점은 facade.py 와 같다. 벽이 z=0이고 +z가 골목 쪽이다. 골목이 좁아 깊이는 0.5m를 넘기지 않는다.
"""
import csv
import sys
import zlib

import numpy as np

from indoor import basin, bits, bottle, carton, decal, jar, sack, tray
from mesh import Mesh, V, fillet, sag
from parts import TAU, WHITE, art, cbox, clathe, ctube
from props import OUT, ROOT, valve, wire

PROPS = {}
WOODS = [(0.60, 0.45, 0.26), (0.66, 0.52, 0.32), (0.54, 0.38, 0.21), (0.70, 0.57, 0.37)]


def prop(name, mount, y, solid, note):
    def wrap(fn):
        PROPS[name] = dict(fn=fn, mount=mount, y=y, solid=solid, note=note)
        return fn
    return wrap


@prop("front_barber", "벽", 0, True, "유리문과 진열창으로 거울과 연장이 보이는 이발소 앞. 大井街 10번")
def _(m):
    w, h = 2.2, 2.3
    m.box("tile_white", (w, h, 0.02), (0, h / 2, 0.01), 0)  # 안쪽 벽
    m.box("tile_blue", (w - 0.1, 0.8, 0.012), (0, 0.42, 0.026), 0)
    for x in (-0.68, 0.02):  # 거울 두 장
        m.color(0.5, 0.58, 0.58)
        m.box("chrome", (0.6, 0.78, 0.012), (x, 1.46, 0.032), 0.002)
        m.color()
        for s in (-1, 1):
            m.box("wood", (0.022, 0.82, 0.022), (x + s * 0.31, 1.46, 0.036), 0.003)
            m.box("wood", (0.64, 0.022, 0.022), (x, 1.46 + s * 0.4, 0.036), 0.003)
    m.box("formica", (1.36, 0.03, 0.15), (-0.33, 0.96, 0.1), 0.004)
    for k in range(11):  # 머릿기름과 물약
        c = [(0.2, 0.09, 0.03), (0.12, 0.3, 0.34), (0.5, 0.42, 0.18), (0.42, 0.14, 0.16)][k % 4]
        q = m.rng.uniform(0.1, 0.17)
        clathe(m, c, [(0, 0), (0.022, 0), (0.022, q * 0.7), (0.01, q * 0.85), (0.01, q), (0, q)], 10, (-0.93 + k * 0.115, 0.976, 0.07 + 0.03 * (k % 2)), "glass")
    m.box("enamel", (0.9, 0.04, 0.05), (-0.33, 2.05, 0.05), 0.005)  # 거울 위의 등
    m.tube("tube", [(-0.75, 2.02, 0.09), (0.09, 2.02, 0.09)], 0.015, 10)
    front, sill = 0.24, 0.62
    m.box("tile_white", (1.42, sill, 0.05), (-0.37, sill / 2, front), 0.004)
    for x in (-1.075, 0.34, 1.075):
        m.box("steel", (0.05, h, 0.06), (x, h / 2, front), 0.004)
    m.box("steel", (w, 0.07, 0.07), (0, h - 0.035, front), 0.004)
    m.box("steel", (1.42, 0.04, 0.07), (-0.37, sill + 0.02, front), 0.004)
    m.box("steel", (0.03, h - sill, 0.05), (-0.37, (h + sill) / 2, front), 0.004)
    for s in (-1, 1):
        m.box("plaster", (0.02, h, front), (s * 1.09, h / 2, front / 2), 0)
    m.box("plaster", (w, 0.02, front), (0, h - 0.01, front / 2), 0)
    m.color(0.45, 0.55, 0.53)
    m.box("clear", (1.4, h - sill - 0.08, 0.004), (-0.37, (h + sill) / 2, front), 0)
    m.box("clear", (0.6, 1.1, 0.004), (0.71, 1.6, front + 0.005), 0)
    m.color()
    for s in (-1, 1):  # 문짝
        m.box("paint_green", (0.06, 2.14, 0.035), (0.71 + s * 0.31, 1.1, front + 0.005), 0.004)
    for y in (0.07, 1.02, 2.16):
        m.box("paint_green", (0.62, 0.09, 0.035), (0.71, y, front + 0.005), 0.004)
    m.box("paint_green", (0.58, 0.9, 0.018), (0.71, 0.54, front), 0.002)
    m.tube("chrome", fillet([(0.47, 0.95, front + 0.02), (0.47, 0.97, front + 0.06), (0.47, 1.2, front + 0.06), (0.47, 1.22, front + 0.02)], 0.02), 0.008, 7)
    for k in range(4):  # 문 안쪽에 걸어 말리는 수건
        m.color(*[(0.62, 0.62, 0.56), (0.32, 0.5, 0.5)][k % 2])
        u, v = np.meshgrid(np.linspace(-0.055, 0.055, 7), np.linspace(0, 1, 6))
        m.grid("cloth", np.dstack([0.5 + k * 0.14 + u, 1.95 - v * 0.42, 0.1 + 0.012 * np.sin(u * 90 + k) * v]))
        m.color()
    m.tube("chrome", [(0.4, 1.95, 0.1), (1.02, 1.95, 0.1)], 0.005, 6)


@prop("pole_barber", "벽", 1.45, False, "붉은색, 흰색, 파란색 줄이 감긴 이발소 등")
def _(m):
    r, z, h = 0.075, 0.17, 0.62
    colors = [(0.62, 0.06, 0.05), (0.8, 0.8, 0.76), (0.07, 0.14, 0.46), (0.8, 0.8, 0.76)]
    ys = np.linspace(0, 1, 31)
    for k in range(8):  # 비스듬히 감긴 줄
        a = np.linspace(k, k + 1, 6) * TAU / 8
        q = a[None, :] + ys[:, None] * TAU * 1.5
        m.color(*colors[[0, 1, 2, 1][k % 4]])
        m.grid("plain", np.dstack([np.sin(q) * r, np.broadcast_to(0.12 + h * ys[:, None], q.shape), z + np.cos(q) * r]))
    m.color()
    for y, s in ((0.12, -1), (0.12 + h, 1)):
        m.lathe("chrome", [(0.098, y), (0.098, y + s * 0.03), (0.07, y + s * 0.07), (0.02, y + s * 0.1), (0, y + s * 0.105)][::s], 24, (0, 0, z))
    for y in (0.08, 0.16 + h):
        m.box("iron", (0.03, 0.03, z), (0, y, z / 2), 0.004)
        m.box("iron", (0.09, 0.12, 0.012), (0, y, 0.006), 0.003)
    wire(m, fillet([(0.02, 0.05, z), (0.05, -0.05, 0.05), (0.12, 0.1, 0.012), (0.12, 0.95, 0.012)], 0.05), 0.004)


@prop("standpipe", "벽 앞", 0, True, "꼭지 넷이 달린 공동 수도와 시멘트 물받이, 줄 선 물통. 大井街 우물 옆")
def _(m):
    w = 1.7
    m.box("plaster", (w, 0.12, 0.5), (0, 0.06, 0.25), 0.015)
    for x in (-w / 2 + 0.04, w / 2 - 0.04):
        m.box("plaster", (0.08, 0.26, 0.5), (x, 0.13, 0.25), 0.015)
    m.box("plaster", (w, 0.26, 0.07), (0, 0.13, 0.465), 0.015)
    m.box("plaster", (w, 1.15, 0.09), (0, 0.575, 0.045), 0.012)
    m.color(0.22, 0.26, 0.2)  # 이끼 낀 물때
    m.box("plain", (w - 0.18, 0.004, 0.33), (0, 0.123, 0.26), 0)
    m.color()
    m.tube("zinc", [(-w / 2 - 0.02, 0.92, 0.13), (w / 2 - 0.1, 0.92, 0.13)], 0.024, 10)
    m.tube("zinc", fillet([(-w / 2 - 0.02, 0.92, 0.13), (-w / 2 - 0.02, 1.5, 0.05), (-w / 2 - 0.02, 2.5, 0.05)], 0.05), 0.024, 10)
    for i, x in enumerate((-0.6, -0.22, 0.18, 0.56)):
        m.box("iron", (0.05, 0.03, 0.09), (x + 0.12, 0.92, 0.105), 0.004)
        m.tube("chrome", fillet([(x, 0.92, 0.13), (x, 0.92, 0.25), (x, 0.85, 0.26)], 0.025), 0.013, 9)
        m.tube("chrome", [(x, 0.92, 0.19), (x, 0.965, 0.19)], 0.008, 8)
        m.tube("chrome", [(x - 0.035, 0.968, 0.19), (x + 0.035, 0.968, 0.19)], 0.007, 6)
        if i in (0, 2):  # 꼭지에 끼운 호스
            m.color(*[(0.35, 0.09, 0.07), (0.12, 0.3, 0.2)][i // 2])
            m.tube("rubber", fillet([(x, 0.87, 0.26), (x + 0.02, 0.5, 0.3), (x + 0.1, 0.16, 0.36), (x + 0.3, 0.14, 0.3)], 0.12), 0.013, 8)
            m.color()
    for x, c in ((-0.25, (0.45, 0.12, 0.08)), (0.56, (0.12, 0.25, 0.42))):
        basin(m, V(x, 0.125, 0.27), 0.13, 0.2, c)
        ctube(m, (0.4, 0.4, 0.38), [V(x + np.cos(t) * 0.13, 0.32 - np.sin(t) * 0.02 + 0.1 * np.sin(t), 0.27) for t in np.linspace(0, np.pi, 9)], 0.003, 5)
    for x in (-0.05, 0.35):  # 닳은 턱
        m.box("plaster", (0.24, 0.03, 0.05), (x, 0.265, 0.465), 0.012)


def ruler(m, at, length, turn, rgb):
    """눈금 있는 나무 자."""
    with m.at(at, (0, turn, 0)):
        cbox(m, rgb, (length, 0.005, 0.03), (0, 0.0025, 0), 0.0008)
        m.color(0.08, 0.06, 0.04)
        n = int(length / 0.0254)
        for k in range(1, n):
            q = 0.012 if k % 6 == 0 else 0.007
            m.box("plain", (0.0012, 0.0006, q), (-length / 2 + k * 0.0254, 0.0052, 0.015 - q / 2), 0)
        m.color()


@prop("bench_rulers", "벽 앞", 0, True, "나무 자를 깎는 작업대. 묶어 둔 자, 톱, 대패, 대팻밥. 大井街의 나무 자 공장")
def _(m):
    w, d, h = 1.7, 0.46, 0.78
    for sx in (-1, 1):
        for z in (0.05, d - 0.05):
            m.box("wood", (0.07, h - 0.06, 0.07), (sx * (w / 2 - 0.08), (h - 0.06) / 2, z), 0.006)
        m.box("wood", (0.04, 0.07, d - 0.1), (sx * (w / 2 - 0.08), 0.2, d / 2), 0.004)
    m.box("wood", (w, 0.06, d), (0, h - 0.03, d / 2), 0.006)
    m.box("wood", (w - 0.2, 0.025, d - 0.1), (0, 0.24, d / 2), 0.003)
    sizes = [0.305, 0.457, 0.61, 0.914]  # 12~36인치
    x = -w / 2 + 0.14
    for k in range(3):  # 아래 칸의 자루처럼 묶은 자
        L = sizes[(k + 1) % 4]
        for j in range(5):
            for i in range(4):
                cbox(m, WOODS[m.rng.integers(4)], (L * m.rng.uniform(0.98, 1.0), 0.006, 0.03), (-0.5 + k * 0.5, 0.256 + j * 0.0065, 0.14 + i * 0.033 + 0.02 * (k % 2)), 0.0006)
        for s in (-1, 1):
            cbox(m, (0.45, 0.1, 0.07), (0.012, 0.036, 0.14), (-0.5 + k * 0.5 + s * L * 0.3, 0.27, 0.19 + 0.02 * (k % 2)), 0.001)
    for k in range(9):
        ruler(m, (-0.42 + m.rng.uniform(-0.02, 0.02), h + 0.001 + 0.0055 * (k // 3), 0.1 + 0.036 * (k % 3)), sizes[2], m.rng.uniform(-1.5, 1.5), WOODS[k % 4])
    for k in range(3):
        ruler(m, (0.36, h + 0.001 + k * 0.0055, 0.32 + k * 0.02), sizes[3] * 0.8, 6 - 7 * k, WOODS[k])
    with m.at((0.42, h, 0.13), (0, 8, 0)):  # 대패
        cbox(m, WOODS[2], (0.24, 0.05, 0.06), (0, 0.027, 0), 0.004)
        m.box("steel", (0.006, 0.09, 0.045), (0.01, 0.075, 0), 0.001)
        m.tube("wood", [(-0.05, 0.05, -0.08), (-0.05, 0.05, 0.08)], 0.01, 8)
    with m.at((-0.1, 1.25, 0.012)):  # 벽에 건 톱
        m.color(0.5, 0.5, 0.48)
        m.box("steel", (0.5, 0.09, 0.002), (0, 0, 0), 0)
        m.color()
        m.box("wood", (0.12, 0.13, 0.022), (-0.3, 0.01, 0.002), 0.012)
    for k, L in enumerate((0.305, 0.457, 0.61, 0.76)):  # 벽에 걸어 둔 길이별 본보기
        cbox(m, WOODS[k], (0.03, L, 0.005), (0.36 + k * 0.09, 1.75 - L / 2, 0.006), 0.001)
        cbox(m, (0.1, 0.09, 0.08), (0.008, 0.008, 0.02), (0.36 + k * 0.09, 1.735, 0.01), 0.001)
    for _ in range(110):  # 대팻밥
        a, r = m.rng.uniform(0, TAU), m.rng.uniform(0.006, 0.014)
        p = V(m.rng.uniform(-w / 2, w / 2), r, m.rng.uniform(0.06, d + 0.02))
        t = np.linspace(0, 4.4, 7)
        u = np.linspace(-0.006, 0.006, 2)
        c, s = np.cos(a), np.sin(a)
        m.color(*WOODS[m.rng.integers(4)])
        m.grid("cloth", np.array([[p + V(np.cos(q) * r * c + v * s, np.sin(q) * r, np.cos(q) * r * s - v * c) for v in u] for q in t]))
    m.color()


@prop("timber_lean", "벽 앞", 0, True, "벽에 기대 세운 각목과 판자, 바닥에 누인 토막. 大井街의 나무 자 공장")
def _(m):
    x = -0.44
    while x < 0.44:
        w, L = m.rng.uniform(0.05, 0.15), m.rng.uniform(1.7, 2.5)
        lean = m.rng.uniform(5, 7.5)
        foot = m.rng.uniform(0.24, 0.32)
        with m.at((x + w / 2, 0, foot), (-lean, 0, m.rng.uniform(-1.2, 1.2))):
            m.color(*(np.array([1.0, 0.95, 0.85]) * m.rng.uniform(0.75, 1.0)))
            m.box("wood", (w * 0.96, L, 0.025), (0, L / 2 + 0.003, 0), 0.002)
            m.color()
        x += w
    for k in range(4):
        with m.at((-0.12 + k * 0.03, 0.03 + 0.042 * (k // 2), 0.38 + 0.07 * (k % 2)), (0, m.rng.uniform(-2, 2), 0)):
            m.box("wood", (0.8, 0.04, 0.06), (0, 0, 0), 0.003)


@prop("bench_fish", "벽 앞", 0, True, "생선살을 긁는 도마와 대야, 완자를 담은 쟁반, 저울. 龍津路 58번의 생선살 공장")
def _(m):
    w, d, h = 1.5, 0.47, 0.8
    m.color(0.7, 0.72, 0.7)
    for sx in (-1, 1):
        for z in (0.04, d - 0.04):
            m.box("steel", (0.035, h, 0.035), (sx * (w / 2 - 0.04), h / 2, z), 0.002)
    m.box("steel", (w, 0.03, d), (0, h - 0.015, d / 2), 0.004)
    m.box("steel", (w - 0.1, 0.02, d - 0.08), (0, 0.3, d / 2), 0.002)
    m.color()
    m.box("wood", (0.5, 0.05, 0.3), (-0.42, h + 0.025, 0.24), 0.008)  # 도마 위의 생선
    for k in range(3):
        with m.at((-0.56 + k * 0.13, h + 0.066, 0.22 + 0.03 * k), (0, 70 + 9 * k, 0)):
            u, v = np.meshgrid(np.linspace(0, TAU, 13), np.linspace(0, 1, 11))
            r = 0.034 * np.sin(np.pi * np.clip(v, 0, 1) ** 0.75) + 0.003
            m.color(0.42, 0.47, 0.48)
            m.grid("glass", np.dstack([-0.13 + v * 0.25, np.sin(u) * r * 0.5, np.cos(u) * r]))
            f = np.array([[(0.115, 0, 0), (0.115, 0.002, 0)], [(0.17, 0, 0.045), (0.17, 0, -0.045)]])
            m.grid("glass", f)
            m.color()
    with m.at((-0.2, h + 0.053, 0.2), (0, -30, 0)):
        m.box("steel", (0.19, 0.003, 0.06), (0, 0.002, 0), 0)
        m.box("wood", (0.11, 0.022, 0.026), (-0.15, 0.011, 0.012), 0.005)
    basin(m, V(0.08, h, 0.22), 0.17, 0.12, (0.6, 0.6, 0.55), (0.62, 0.58, 0.52), True)
    tray(m, V(0.5, h, 0.15), 0.42, 0.24)
    tray(m, V(0.5, h, 0.35), 0.42, 0.2)
    m.color(0.74, 0.70, 0.60)
    for zc, dz in ((0.15, 0.09), (0.35, 0.07)):  # 흰 완자
        for i in range(8):
            for j in range(4 if dz > 0.08 else 3):
                p = V(0.5 - 0.17 + i * 0.048 + m.rng.uniform(-0.004, 0.004), h + 0.028, zc - dz + 0.03 + j * 0.045 - 0.012)
                m.lathe("plain", [(0, -0.02), (0.014, -0.014), (0.02, 0), (0.014, 0.014), (0, 0.02)], 9, p)
    m.color()
    for x, c in ((-0.5, (0.42, 0.11, 0.08)), (0.0, (0.11, 0.25, 0.42)), (0.48, (0.42, 0.11, 0.08))):  # 아래 칸의 대야
        for k in range(3):
            basin(m, V(x, 0.31 + k * 0.045, 0.24), 0.2, 0.14, c)
    m.tube("zinc", [(-0.66, 1.42, 0.03), (0.66, 1.42, 0.03)], 0.01, 8)
    for x in (-0.6, -0.42, -0.2):  # 걸어 둔 앞치마와 고무장갑
        m.color(*[(0.16, 0.24, 0.2), (0.55, 0.22, 0.1), (0.55, 0.22, 0.1)][int((x + 0.6) / 0.19)])
        a, L = (0.13, 0.5) if x == -0.6 else (0.05, 0.3)
        u, v = np.meshgrid(np.linspace(-a, a, 9), np.linspace(0, 1, 7))
        m.grid("rubber", np.dstack([x + u * (0.6 + 0.4 * v), 1.41 - v * L, 0.045 + 0.012 * np.sin(u * 60)]))
        m.color()
    with m.at((0.35, 1.02, 0)):  # 벽의 시계 저울
        m.box("paint_green", (0.05, 0.42, 0.03), (0, 0.2, 0.02), 0.004)
        with m.at((0, 0.34, 0.03), (90, 0, 0)):
            m.lathe("enamel", [(0, 0), (0.12, 0), (0.12, 0.05), (0.11, 0.055), (0, 0.055)], 26)
        art(m, "gauge", 0.17, 0.17, (0, 0.34, 0.087))


@prop("tank_hose", "벽 앞", 0, True, "호스로 물을 받아 두는 파란 플라스틱 통. 龍津路 58번. 물은 공동 수도에서 끌어 옴")
def _(m):
    r = 0.235
    clathe(m, (0.07, 0.2, 0.42), [(0, 0), (r - 0.02, 0), (r, 0.03), (r, 0.3), (r + 0.012, 0.32), (r + 0.012, 0.35), (r, 0.37), (r, 0.66), (r + 0.012, 0.68), (r + 0.012, 0.71), (r, 0.73), (r, 0.98), (r + 0.015, 1.0), (r + 0.015, 1.03), (r - 0.015, 1.03), (r - 0.015, 0.93), (0, 0.93)], 30, (0, 0.1, 0.26))
    m.color(0.03, 0.05, 0.05)
    m.lathe("glass", [(r - 0.016, 1.035), (0, 1.036)], 24, (0, 0.0, 0.26))
    m.color()
    for s in (-1, 1):
        m.box("wood", (0.5, 0.1, 0.09), (0, 0.05, 0.26 + s * 0.14), 0.006)
    m.box("wood", (0.44, 0.02, 0.2), (-0.03, 1.145, 0.15), 0.004)
    m.color(0.12, 0.28, 0.18)
    m.tube("rubber", fillet([(0.1, 1.04, 0.32), (0.1, 1.3, 0.3), (0.2, 1.5, 0.04), (0.2, 2.45, 0.03)], 0.12), 0.015, 9)
    m.color()
    for y in (1.75, 2.2):
        m.box("iron", (0.06, 0.02, 0.006), (0.2, y, 0.01), 0.001)
    m.color(0.35, 0.09, 0.07)
    m.tube("rubber", [V(0.0 + np.cos(t) * (0.19 - 0.002 * t), 0.02 + 0.0045 * t, 0.26 + np.sin(t) * (0.2 - 0.002 * t)) for t in np.linspace(0, TAU * 2.5, 60)], 0.011, 6)
    m.color()


@prop("candy_tins", "벽 앞", 0, True, "사탕을 담은 네모 깡통과 유리 단지, 설탕 자루. 西城路 12번의 사탕 공장")
def _(m):
    def tin(x, y, z, turn, rgb):
        with m.at((x, y, z), (0, turn, 0)):
            m.color(*rgb)
            m.box("steel", (0.235, 0.33, 0.235), (0, 0.165, 0), 0.006)
            m.color()
            m.box("steel", (0.242, 0.025, 0.242), (0, 0.325, 0), 0.004)
            m.lathe("steel", [(0.07, 0.336), (0.07, 0.345), (0, 0.345)], 18)
            decal(m, ["tin_a", "tin_b", "tin_c", "tin_d"][m.rng.integers(4)], 0.2, 0.2, (0, 0.17, 0.1195))
    colors = [(0.75, 0.3, 0.25), (0.8, 0.68, 0.35), (0.4, 0.6, 0.5), (0.7, 0.7, 0.66)]
    for k in range(3):
        tin(-0.4 + k * 0.255, 0.003, 0.15, m.rng.uniform(-3, 3), colors[k])
    for k in range(2):
        tin(-0.3 + k * 0.26, 0.342, 0.15, m.rng.uniform(-5, 5), colors[3 - k])
    tin(-0.2, 0.68, 0.15, 7, colors[1])
    for k, z in enumerate((0.24, 0.24, 0.25)):
        sack(m, V(0.36, 0.01 + k * 0.145, z), 0.46, 0.42, 0.17, 4 - 5 * k)
    m.box("wood", (0.44, 0.02, 0.36), (0.36, 0.475, 0.23), 0.003)
    for k, c in enumerate(((0.65, 0.1, 0.08), (0.75, 0.5, 0.08), (0.12, 0.4, 0.2))):
        jar(m, V(0.22 + k * 0.145, 0.486, 0.16), None, 0.066, 0.24, c, 0.8)
    tray(m, V(0.36, 0.487, 0.33), 0.36, 0.14)
    bits(m, V(0.36, 0.495, 0.33), 0.34, 0.12, 90, 0.017, [(0.7, 0.1, 0.08), (0.75, 0.55, 0.1), (0.15, 0.45, 0.22), (0.75, 0.72, 0.65)], stack=0.03)


@prop("store_hang", "벽", 1.35, False, "가게 앞 줄에 매단 휴지 묶음, 과자 봉지, 비, 플라스틱 바가지. 大井街 12번과 25번에 식료품점이 있었음")
def _(m):
    w = 1.5
    m.tube("zinc", [(-w / 2, 0.86, 0.17), (w / 2, 0.86, 0.17)], 0.009, 8)
    for x in (-w / 2 + 0.04, w / 2 - 0.04):
        m.tube("iron", [(x, 0.86, 0.17), (x, 0.86, 0)], 0.007, 6)
        m.tube("iron", [(x, 0.86, 0.16), (x, 0.7, 0)], 0.006, 6)
    for k in range(2):  # 비닐에 싼 휴지 묶음
        x = -0.6 + k * 0.27
        for j in range(3):
            for i in range(2):
                with m.at((x + (i - 0.5) * 0.112, 0.33 + j * 0.115, 0.17), (90, 0, 0)):
                    clathe(m, (0.72, 0.68, 0.7), [(0.02, -0.05), (0.055, -0.05), (0.055, 0.05), (0.02, 0.05)], 16)
        m.color(0.7, 0.72, 0.78)
        m.box("clear", (0.235, 0.36, 0.115), (x, 0.445, 0.17), 0.02)
        m.color()
        wire(m, [(x, 0.62, 0.17), (x, 0.86, 0.17)], 0.003, "plain", 0.6)
    for k in range(4):  # 줄줄이 묶은 과자 봉지
        x = -0.12 + k * 0.13
        wire(m, [(x, 0.05 + 0.08 * (k % 2), 0.17), (x, 0.86, 0.17)], 0.002, "plain", 0.5)
        for j in range(6 - k % 2):
            m.color(*[(0.62, 0.1, 0.07), (0.72, 0.5, 0.08), (0.1, 0.32, 0.2), (0.16, 0.24, 0.5)][(k + j // 3) % 4])
            u, v = np.meshgrid(np.linspace(-1, 1, 7), np.linspace(-1, 1, 7))
            puff = 0.018 * np.clip((1 - u ** 2) * (1 - v ** 2), 0, 1) ** 0.5
            for s in (-1, 1):
                m.grid("glass", np.dstack([x + u * 0.052, 0.74 - j * 0.125 - v * 0.055, 0.17 + 0.01 * (j % 2) + s * puff]), double=False)
                m.grid("glass", np.dstack([x - u * 0.052, 0.74 - j * 0.125 - v * 0.055, 0.17 + 0.01 * (j % 2) + s * puff]), double=False)
            m.color()
    for k, c in enumerate(((0.42, 0.1, 0.08), (0.1, 0.28, 0.42), (0.5, 0.42, 0.12))):  # 바가지
        with m.at((0.47, 0.72 - k * 0.2, 0.14), (78, 0, 0)):
            basin(m, V(0, 0, 0), 0.09, 0.07, c)
    m.tube("wood", [(0.64, 0.85, 0.1), (0.64, 0.05, 0.05)], 0.011, 7)  # 털이개
    for _ in range(70):
        a = m.rng.uniform(0, TAU)
        y = m.rng.uniform(-0.02, 0.22)
        m.color(*(np.array((0.3, 0.12, 0.06)) * m.rng.uniform(0.6, 1.4)))
        m.tube("cloth", [(0.64, y + 0.06, 0.055), (0.64 + np.cos(a) * 0.055, y - 0.03, max(0.006, 0.06 + np.sin(a) * 0.05))], [0.005, 0.002], 3, False)
    m.color()


def main():
    only, rows = sys.argv[1:], []
    for name, p in PROPS.items():
        m = Mesh(zlib.crc32(name.encode()), fine=True)
        p["fn"](m)
        if p["mount"] == "벽 앞":
            m.press()
        lo, hi = m.bounds()
        if not only or name in only:
            m.save(OUT, name)
        rows.append([name, p["mount"], p["y"], *(f"{v:.2f}" for v in hi - lo), "예" if p["solid"] else "아니오", m.triangles(), "추정", p["note"]])
        assert -0.03 < lo[2] and hi[2] < 0.56, f"{name}: 벽에서 {lo[2]:.3f}~{hi[2]:.3f}"
    with open(ROOT / "data/props_south.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["이름", "붙는 곳", "놓는 높이_m", "폭_m", "높이_m", "깊이_m", "부딪힘", "삼각형", "근거", "설명"])
        w.writerows(rows)
    for r in rows:
        print(*r[:8])


if __name__ == "__main__":
    main()
