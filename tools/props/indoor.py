"""계단실, 집 안, 작은 공장, 가게, 옥상 소품.

python3 tools/props/indoor.py  →  game/props/*.gltf 와 data/props_indoor.csv
기준점은 props.py 와 같다. 바닥 물건은 가운데 바닥이 원점이고, 벽 앞에 두는 가구는 뒷면이 z=0이다.
근거: 사진(모양 확인), 도면(『大図解 九龍城』 단면도에 있던 물건. 모양은 새로 만듦), 추정.
"""
import csv
import json
import sys
from pathlib import Path

import numpy as np

from mesh import Mesh, V, fillet, sag
from props import OUT, ROOT, bag, bracket, corrugated, plant, valve, wire

GOODS = json.loads((Path(__file__).parent / "goods.json").read_text())
PROPS = {}
TAU = 2 * np.pi


def prop(name, place, mount, solid, basis, note, y=0.0):
    def wrap(fn):
        PROPS[name] = dict(press=name in ("rubbish_heap", "roof_junk", "bench_candy"), fn=fn, place=place, mount=mount, y=y, solid=solid, basis=basis, note=note)
        return fn
    return wrap


# --- 작은 물건 ---------------------------------------------------------------
def decal(m, name, w, h, at, turn=0, tilt=0):
    """상품 그림 한 장."""
    u0, v0, u1, v1 = GOODS[name]
    with m.at(at, (tilt, turn, 0)):
        m.add("goods", [(-w / 2, -h / 2, 0), (w / 2, -h / 2, 0), (w / 2, h / 2, 0), (-w / 2, h / 2, 0)], [(0, 0, 1)] * 4, [[u0, v1], [u1, v1], [u1, v0], [u0, v0]], [[0, 1, 2], [0, 2, 3]])


def pack(m, name, w, h, d, at, turn=0.0):
    """상표가 붙은 상자나 네모 깡통."""
    with m.at(at, (0, turn, 0)):
        c = {"tin_a": (.6, .12, .08), "tin_b": (.12, .33, .22), "tin_c": (.12, .22, .42), "tin_d": (.75, .6, .18), "box_a": (.8, .8, .74), "box_b": (.76, .72, .62), "box_c": (.75, .6, .18), "box_d": (.6, .12, .08)}[name]
        m.color(*c)
        m.box("plain", (w, h, d), (0, h / 2, 0), 0.003)
        m.color()
        for k in (0, 180):
            with m.at(rot=(0, k, 0)):
                decal(m, name, w - 0.006, h - 0.006, (0, h / 2, d / 2 + 0.0008))


def can(m, name, r, h, at, turn=0.0, sides=16):
    """상표를 두른 둥근 깡통."""
    u0, v0, u1, v1 = GOODS[name]
    with m.at(at, (0, turn, 0)):
        a = np.linspace(0, TAU, sides + 1)
        ring = np.c_[np.sin(a), np.zeros(sides + 1), np.cos(a)]
        t = np.abs(((np.linspace(0, 2, sides + 1) + 0.5) % 1))
        pos = np.vstack([ring * r + (0, 0.004, 0), ring * r + (0, h - 0.004, 0)])
        uv = np.vstack([np.c_[u0 + (u1 - u0) * t, np.full(sides + 1, v1)], np.c_[u0 + (u1 - u0) * t, np.full(sides + 1, v0)]])
        k = np.arange(sides)
        k = k[np.abs(np.diff(t)) < 0.5]
        m.add("goods", pos, np.vstack([ring, ring]), uv, np.vstack([np.c_[k, k + 1, k + sides + 1], np.c_[k + 1, k + sides + 2, k + sides + 1]]))
        m.lathe("steel", [(0, 0), (r + 0.001, 0), (r + 0.001, 0.005)], sides)
        m.lathe("steel", [(r + 0.001, h - 0.005), (r + 0.001, h), (r - 0.004, h), (r - 0.004, h - 0.003), (0, h - 0.003)], sides)


def jar(m, at, label=None, r=0.065, h=0.2, fill=(0.35, 0.16, 0.08), level=0.75, lid=(0.55, 0.1, 0.08)):
    """뚜껑 있는 유리병과 속에 든 것."""
    with m.at(at, (0, m.rng.uniform(-25, 25), 0)):
        m.color(*fill)
        m.lathe("cloth", [(0, 0.008), (r - 0.006, 0.008), (r - 0.006, h * level), (r * 0.5, h * level + 0.012), (0, h * level + 0.006)], 14)
        m.color(0.75, 0.85, 0.82)
        m.lathe("clear", [(0, 0.001), (r, 0.001), (r, h * 0.86), (r * 0.72, h * 0.94), (r * 0.72, h * 0.97)], 16)
        m.color(*lid)
        m.lathe("plain", [(r * 0.78, h * 0.93), (r * 0.8, h * 1.03), (0, h * 1.035)], 16)
        m.color()
        if label:
            decal(m, label, r * 1.0, h * 0.42, (0, h * 0.42, r + 0.001))


def bottle(m, at, rgb=(0.07, 0.16, 0.08), h=0.26, r=0.034):
    m.color(*rgb)
    m.lathe("glass", [(0, 0), (r, 0.003), (r, h * 0.58), (r * 0.42, h * 0.76), (r * 0.36, h * 0.93), (r * 0.42, h * 0.94), (r * 0.42, h)], 12, at)
    m.color(0.6, 0.5, 0.2)
    m.lathe("plain", [(r * 0.44, h * 0.96), (r * 0.44, h * 1.02), (0, h * 1.02)], 10, at)
    m.color()


def bowl(m, at, r=0.06, h=0.05, rgb=(0.75, 0.74, 0.68), fill=None):
    m.color(*rgb)
    m.lathe("plain", [(0, 0.004), (r * 0.45, 0), (r * 0.5, 0.008), (r * 0.85, h * 0.55), (r, h), (r - 0.004, h), (r * 0.8, h * 0.55), (0, 0.012)], 18, at)
    if fill:
        m.color(*fill)
        m.lathe("cloth", [(r * 0.86, h * 0.7), (r * 0.5, h * 0.98), (0, h * 1.12)], 14, at)
    m.color()


def basin(m, at, r=0.24, h=0.15, rgb=(0.22, 0.2, 0.42), fill=None, metal=False):
    """대야. fill이 있으면 속을 울퉁불퉁하게 채운다."""
    if not metal:
        m.color(*rgb)
    m.lathe("steel" if metal else "plain", [(0, 0.004), (r * 0.74, 0), (r * 0.96, h * 0.93), (r * 1.05, h * 0.95), (r * 1.05, h), (r * 0.95, h), (r * 0.73, 0.012), (0, 0.012)], 28, at)
    if fill:
        m.color(*fill)
        heap(m, at + V(0, h * 0.72, 0), r * 0.9, h * 0.5)
    m.color()


def heap(m, at, r, h, mat="cloth", rough=0.22, sides=26):
    u, v = np.meshgrid(np.linspace(0, TAU, sides + 1), np.linspace(0, 1, 9))
    bump = m.rng.uniform(-1, 1, u.shape)
    bump[:, -1], bump[-1] = bump[:, 0], bump[-1, 0]
    y = h * (1 - v ** 1.7) * (1 + rough * bump)
    y[0] = y[0, 0]
    m.grid(mat, np.dstack([np.cos(u) * r * v, y, np.sin(u) * r * v]) + np.array(at), double=False, shade=0.82 + 0.18 * bump)


def bits(m, at, w, d, n, size, rgbs, mat="plain", stack=0.03):
    """쟁반 위의 사탕, 포장지처럼 잘고 많은 조각."""
    for _ in range(n):
        s = size * m.rng.uniform(0.7, 1.3)
        m.color(*(np.array(rgbs[m.rng.integers(len(rgbs))]) * m.rng.uniform(0.75, 1.1)))
        x, z = m.rng.normal(0, 0.24, 2).clip(-0.5, 0.5)
        y = max(0, stack * (1 - 3 * (x * x + z * z))) * m.rng.random()
        with m.at(at + V(x * w, y + s * 0.3, z * d), tuple(m.rng.uniform(-60, 60, 3))):
            m.box(mat, (s, s * 0.6, s * 0.75), (0, 0, 0), s * 0.18)
    m.color()


def tray(m, at, w=0.45, d=0.32, mat="steel"):
    with m.at(at):
        m.box(mat, (w, 0.004, d), (0, 0.004, 0), 0)
        for s in (-1, 1):
            m.box(mat, (w + 0.02, 0.028, 0.008), (0, 0.016, s * d / 2), 0.003)
            m.box(mat, (0.008, 0.028, d + 0.02), (s * w / 2, 0.016, 0), 0.003)


def pan(m, at, r=0.12, h=0.12, handle=True, lid=True, mat="steel"):
    with m.at(at, (0, m.rng.uniform(0, 360), 0)):
        m.lathe(mat, [(0, 0), (r * 0.95, 0), (r, 0.01), (r, h), (r + 0.005, h + 0.002), (r - 0.003, h + 0.002), (r - 0.003, 0.01), (0, 0.008)], 22)
        if lid:
            m.lathe(mat, [(r + 0.004, h + 0.003), (r * 0.6, h + 0.02), (0.012, h + 0.028), (0.01, h + 0.04), (0.02, h + 0.05), (0, h + 0.055)], 22)
        if handle:
            m.color(0.05, 0.05, 0.05)
            for s in (-1, 1):
                m.tube("plain", fillet([(s * r, h * 0.75, -0.03), (s * (r + 0.03), h * 0.78, -0.03), (s * (r + 0.03), h * 0.78, 0.03), (s * r, h * 0.75, 0.03)], 0.012), 0.005, 6)
            m.color()


def wok(m, at, r=0.19):
    m.color(0.05, 0.048, 0.045)
    m.lathe("plain", [(0, 0), (r * 0.35, 0.008), (r * 0.7, 0.04), (r, 0.1), (r - 0.004, 0.1), (r * 0.7, 0.045), (0, 0.006)], 26, at)
    m.color()
    m.tube("wood", [at + V(r, 0.095, 0), at + V(r + 0.16, 0.13, 0)], 0.013, 8)


def thermos(m, at):
    m.color(*[(0.55, 0.12, 0.1), (0.15, 0.32, 0.38), (0.5, 0.42, 0.2)][m.rng.integers(3)])
    m.lathe("plain", [(0, 0), (0.06, 0), (0.062, 0.01), (0.062, 0.24), (0.04, 0.29)], 18, at)
    m.color()
    m.lathe("chrome", [(0.063, 0.225), (0.041, 0.292), (0.032, 0.3), (0.034, 0.345), (0.02, 0.352), (0, 0.352)], 18, at)
    m.tube("chrome", fillet([at + V(0.058, 0.24, 0), at + V(0.1, 0.24, 0), at + V(0.1, 0.12, 0), at + V(0.06, 0.12, 0)], 0.02), 0.005, 6)


def carton(m, w, h, d, at, turn=0.0, open_top=False, mark=True):
    with m.at(at, (0, turn, 0)):
        if open_top:
            for s in (-1, 1):
                m.box("carton", (w, h, 0.005), (0, h / 2, s * d / 2), 0)
                m.box("carton", (0.005, h, d), (s * w / 2, h / 2, 0), 0)
                with m.at((0, h, s * d / 2), (s * m.rng.uniform(20, 70), 0, 0)):
                    m.box("carton", (w, 0.005, d * 0.45), (0, 0, s * d * 0.225), 0)
            m.box("carton", (w, 0.005, d), (0, 0.004, 0), 0)
        else:
            m.box("carton", (w, h, d), (0, h / 2, 0), 0.004)
            m.color(0.55, 0.45, 0.28)
            m.box("plain", (w + 0.002, 0.002, 0.05), (0, h, 0), 0)
            m.box("plain", (0.002, h * 0.25, 0.05), (w / 2, h * 0.875, 0), 0)
            m.color()
        if mark:
            s = min(w, h) * 0.55
            decal(m, "carton_mark", s, s, (0, h * 0.5, d / 2 + 0.0035))


def sack(m, at, w=0.72, d=0.42, h=0.17, turn=0.0, mat="sack"):
    """눕혀 놓은 자루. 옆 이음매는 납작하다."""
    with m.at(at, (0, turn, 0)):
        u, v = np.meshgrid(np.linspace(-1, 1, 17), np.linspace(-1, 1, 13))
        fat = np.clip((1 - np.abs(u) ** 3.2) * (1 - np.abs(v) ** 3.0), 0, 1) ** 0.5
        k = m.rng.uniform(0, 6, 3)
        ripple = 1 + 0.06 * np.sin(6 * u + k[0]) * np.sin(5 * v + k[1])
        for s in (1, -1):  # 윗면은 위를, 아랫면은 아래를 보게 x 방향을 뒤집는다
            y = h * 0.44 + h * fat * (0.56 * ripple if s > 0 else -0.44)
            m.grid(mat, np.dstack([-s * u * w / 2 * (1 - 0.05 * v ** 2), y, v * d / 2 * (1 - 0.05 * u ** 2)]), double=False, shade=0.7 + 0.3 * fat if s > 0 else 0.45 + 0.2 * fat)


def stool(m, at=(0, 0, 0), h=0.45, rgb=(0.5, 0.12, 0.09)):
    """접는 철제 의자: 둥근 앉는 판과 엇갈린 다리."""
    with m.at(at):
        m.color(*rgb)
        m.lathe("plain", [(0, h - 0.03), (0.145, h - 0.03), (0.155, h - 0.015), (0.15, h), (0, h + 0.004)], 22)
        m.color()
        for z in (-0.1, 0.1):
            for s in (-1, 1):
                m.tube("steel", [(s * 0.17, 0.0, z * 1.25 + s * 0.012), (-s * 0.11, h - 0.03, z + s * 0.012)], 0.009, 8)
        for s in (-1, 1):
            m.tube("steel", [(s * 0.165, 0.012, -0.13), (s * 0.165, 0.012, 0.13)], 0.009, 8)
            m.tube("steel", [(s * 0.105, h - 0.035, -0.11), (s * 0.105, h - 0.035, 0.11)], 0.008, 8)


def wood_stool(m, at=(0, 0, 0), h=0.42):
    with m.at(at):
        m.box("veneer", (0.34, 0.025, 0.24), (0, h, 0), 0.005)
        for x in (-0.13, 0.13):
            for z in (-0.08, 0.08):
                m.bar("wood", (x * 1.15, 0, z * 1.2), (x, h - 0.01, z), 0.03)
        for x in (-0.14, 0.14):
            m.bar("wood", (x, 0.14, -0.09), (x, 0.14, 0.09), 0.02)


def folding_table(m, w=0.9, d=0.6, h=0.74, top="veneer"):
    m.box(top, (w, 0.022, d), (0, h - 0.011, 0), 0.004)
    m.box("chrome", (w + 0.006, 0.014, d + 0.006), (0, h - 0.012, 0), 0.003)
    for x in (-w * 0.36, w * 0.36):
        for s in (-1, 1):
            m.tube("steel", [(x + s * 0.012, 0.01, s * d * 0.45), (x + s * 0.012, h - 0.03, -s * d * 0.4)], 0.011, 8)
    for s in (-1, 1):
        m.tube("steel", [(-w * 0.36, 0.015, s * d * 0.45), (w * 0.36, 0.015, s * d * 0.45)], 0.011, 8)


def cloth_drape(m, w, h, at, rgb, mat="cloth", folds=14, amp=0.02, turn=0):
    with m.at(at, (0, turn, 0)):
        u, v = np.meshgrid(np.linspace(-0.5, 0.5, 21), np.linspace(0, 1, 11))
        k = m.rng.uniform(0, 6)
        wave = np.sin(u * folds + k) + 0.4 * np.sin(u * folds * 2.3 + k * 2)
        if mat == "cloth":
            m.color(*rgb)
        m.grid(mat, np.dstack([u * w * (1 - 0.06 * v), -v * h, amp * wave * (0.4 + 0.6 * v)]), shade=0.78 + 0.16 * np.cos(u * folds + k))
        m.color()


def shirt(m, at, rgb, turn=0, s=1.0):
    """옷걸이에 건 웃옷."""
    with m.at(at, (0, turn, 0), s):
        m.tube("chrome", [(-0.2, -0.09, 0), (0, 0, 0), (0.2, -0.09, 0)], 0.002, 4)
        m.tube("chrome", fillet([(0, 0, 0), (0, 0.045, 0), (0.025, 0.06, 0), (0.03, 0.035, 0)], 0.012), 0.002, 4)
        m.color(*rgb)
        k = m.rng.uniform(0, 6)
        for side in (-1, 1):
            u, v = np.meshgrid(np.linspace(-1, 1, 13), np.linspace(0, 1, 10))
            half = 0.21 + 0.02 * v
            top = -0.012 - 0.085 * np.abs(u) ** 1.3
            m.grid("cloth", np.dstack([u * half, top * (1 - v) - v * 0.66, side * (0.03 * np.sqrt(np.clip(1 - u ** 4, 0, 1)) + 0.012 * np.sin(u * 7 + k) * v)]), double=True, shade=0.8 + 0.2 * np.cos(u * 7 + k))
            su, sv = np.meshgrid(np.linspace(-1, 1, 5), np.linspace(0, 1, 5))
            m.grid("cloth", np.dstack([side * (0.195 + 0.13 * sv + 0.055 * su * (1 - 0.2 * sv)), -0.095 - 0.2 * sv + 0.045 * su, 0.022 * (1 - su ** 2)]))
        m.color()


COTTON = [(0.66, 0.66, 0.62), (0.28, 0.36, 0.46), (0.5, 0.45, 0.33), (0.45, 0.16, 0.14), (0.2, 0.24, 0.3), (0.58, 0.5, 0.52), (0.3, 0.38, 0.32)]


def shelf_goods(m, x0, x1, y, z, height, kinds=("tin", "box", "jar", "bottle", "pan", "bowl"), depth=0.2):
    """선반 한 칸을 물건으로 채운다."""
    x, k = x0 + 0.02, 0
    while x < x1 - 0.05:
        kind = kinds[m.rng.integers(len(kinds))]
        zz = z + m.rng.uniform(-0.2, 0.2) * depth
        room = x1 - x
        if kind == "tin":
            r, h = m.rng.uniform(0.045, 0.075), min(m.rng.uniform(0.11, 0.2), height - 0.03)
            if 2 * r > room:
                break
            can(m, ["tin_a", "tin_b", "tin_c", "tin_d"][m.rng.integers(4)], r, h, (x + r, y, zz), m.rng.uniform(-30, 30))
            if h * 2 < height - 0.03 and m.rng.random() < 0.5:
                can(m, ["tin_a", "tin_b", "tin_c", "tin_d"][m.rng.integers(4)], r, h, (x + r, y + h, zz), m.rng.uniform(-30, 30))
            x += 2 * r
        elif kind == "box":
            w, h = m.rng.uniform(0.09, 0.16), min(m.rng.uniform(0.08, 0.2), height - 0.03)
            if w > room:
                break
            name = ["box_a", "box_b", "box_c", "box_d"][m.rng.integers(4)]
            for s in range(int(max(1, min(3, (height - 0.02) // h)))):
                pack(m, name, w, h, min(depth, 0.09), (x + w / 2, y + s * h, zz), m.rng.uniform(-6, 6))
            x += w
        elif kind == "jar":
            r, h = m.rng.uniform(0.05, 0.075), min(m.rng.uniform(0.15, 0.24), height - 0.02)
            if 2 * r > room:
                break
            jar(m, (x + r, y, zz), ["jar_a", "jar_b", "jar_c"][m.rng.integers(3)], r, h, tuple(np.array([(0.35, 0.16, 0.08), (0.5, 0.36, 0.15), (0.25, 0.2, 0.1), (0.5, 0.42, 0.3)][m.rng.integers(4)])), m.rng.uniform(0.35, 0.8))
            x += 2 * r
        elif kind == "bottle":
            for _ in range(m.rng.integers(1, 4)):
                if x + 0.07 > x1:
                    break
                bottle(m, V(x + 0.035, y, zz + m.rng.uniform(-0.03, 0.03)), [(0.07, 0.16, 0.08), (0.2, 0.09, 0.03), (0.3, 0.3, 0.26)][m.rng.integers(3)], min(m.rng.uniform(0.2, 0.3), height - 0.02))
                x += 0.072
        elif kind == "pan":
            r = m.rng.uniform(0.08, 0.12)
            if 2 * r + 0.06 > room or height < 0.18:
                k += 1
                if k > 4:
                    break
                continue
            pan(m, (x + r + 0.03, y, z), r, min(0.13, height - 0.08))
            x += 2 * r + 0.06
        else:
            if 0.14 > room:
                break
            for s in range(m.rng.integers(2, 6)):
                if 0.05 + s * 0.018 < height:
                    bowl(m, V(x + 0.065, y + s * 0.018, zz))
            x += 0.13
        x += m.rng.uniform(0.004, 0.03)


# --- 계단실과 복도 --------------------------------------------------------------
@prop("bin_broom", "계단실·복도", "바닥", True, "도면", "양철 쓰레기통과 빗자루. 빗자루는 사진 fl_cba328dd에도 있음")
def _(m):
    m.lathe("zinc", [(0, 0.02), (0.15, 0.02), (0.15, 0), (0.155, 0), (0.185, 0.42), (0.195, 0.425), (0.195, 0.44), (0.18, 0.44), (0.15, 0.03)], 22)
    for y in (0.13, 0.29):
        r = 0.156 + 0.03 * y / 0.42
        m.lathe("zinc", [(r, y - 0.008), (r + 0.006, y), (r + 0.001, y + 0.008)], 22)
    m.color(0.17, 0.15, 0.12)
    heap(m, V(0, 0.36, 0), 0.165, 0.09, "cloth", 0.3)
    m.color()
    bits(m, V(0, 0.42, 0), 0.3, 0.3, 14, 0.055, [(0.7, 0.7, 0.66), (0.5, 0.2, 0.15), (0.3, 0.4, 0.3), (0.45, 0.35, 0.2)], stack=0.05)
    broom(m, (0.29, 0, -0.08), (7, 0, 6))


def broom(m, at, rot, rgb=(0.48, 0.12, 0.07)):
    with m.at(at, rot):
        m.color(0.52, 0.42, 0.24)
        m.tube("plain", [(0, 0.26, 0), (0, 1.25, 0)], 0.011, 8)
        m.color(*rgb)
        for k in range(46):
            a, r = m.rng.uniform(0, TAU), m.rng.uniform(0.2, 1) ** 0.5
            tip = V(np.cos(a) * 0.12 * r, m.rng.uniform(0, 0.03), np.sin(a) * 0.045 * r)
            m.tube("cloth", [(np.cos(a) * 0.014, 0.34, np.sin(a) * 0.012), tip * 0.6 + V(0, 0.17, 0), tip], 0.0035, 4, False)
        m.lathe("plain", [(0.024, 0.25), (0.02, 0.36), (0.012, 0.37)], 10)
        m.color()


@prop("shoe_rack", "계단실·복도", "벽 앞", True, "추정", "집 앞 얕은 신발장과 우산. 복도에 놓도록 깊이 0.26m")
def _(m):
    w = 0.62
    for y in (0.08, 0.3, 0.52):
        m.box("wood", (w, 0.016, 0.24), (0, y, 0.13), 0.002)
    for s in (-1, 1):
        m.box("wood", (0.02, 0.56, 0.25), (s * w / 2, 0.28, 0.13), 0.002)
    colors = [(0.06, 0.06, 0.06), (0.2, 0.12, 0.07), (0.45, 0.13, 0.12), (0.16, 0.24, 0.4), (0.6, 0.58, 0.52)]
    for y in (0.09, 0.31, 0.53):
        for k in range(3):
            if m.rng.random() < 0.88:
                for s in (-1, 1):
                    shoe(m, (-0.2 + k * 0.2 + s * 0.043, y, 0.14), m.rng.uniform(-8, 8), colors[(k + int(y * 10)) % 5])
    m.color(0.05, 0.06, 0.1)
    m.tube("cloth", [(0.37, 0.02, 0.1), (0.375, 0.2, 0.07), (0.38, 0.62, 0.035)], [0.006, 0.026, 0.012], 8)
    m.tube("plain", fillet([(0.38, 0.62, 0.035), (0.385, 0.78, 0.02), (0.385, 0.8, 0.09), (0.385, 0.74, 0.09)], 0.03), 0.009, 6)
    m.color()


@prop("slippers", "계단실·복도", "벽 앞", False, "추정", "문 앞에 벗어 둔 슬리퍼 두 켤레")
def _(m):
    for x, z, turn, rgb in ((-0.17, 0.14, 170, (0.45, 0.13, 0.12)), (-0.07, 0.15, 184, (0.45, 0.13, 0.12)), (0.08, 0.14, 12, (0.16, 0.24, 0.4)), (0.21, 0.18, 34, (0.16, 0.24, 0.4))):
        shoe(m, (x, 0, z), turn, rgb, True)


@prop("cartons_folded", "계단실·복도", "벽 앞", False, "사진", "벽에 기대 둔 접은 골판지와 노끈. fl_cba328dd의 상자를 접은 모양. 깊이 0.2m")
def _(m):
    for k in range(9):
        h = m.rng.uniform(0.7, 1.0)
        with m.at((m.rng.uniform(-0.03, 0.03), 0.002, 0.17 + k * 0.004 - 0.02), (-8.5, 0, m.rng.uniform(-1.2, 1.2))):
            m.box("carton", (m.rng.uniform(0.6, 0.78), h, 0.006), (0, h / 2 + 0.008, k * 0.0045), 0)


@prop("dustpan_mop", "계단실·복도", "벽 앞", False, "추정", "벽에 기대 둔 자루걸레와 쓰레받기. 깊이 0.25m")
def _(m):
    with m.at((-0.12, 0, 0.17), (-7, 0, 3)):
        m.color(0.52, 0.42, 0.24)
        m.tube("plain", [(0, 0.2, 0), (0, 1.3, 0)], 0.012, 8)
        m.color(0.42, 0.4, 0.36)
        for k in range(48):
            a, r = m.rng.uniform(0, TAU), m.rng.uniform(0.3, 1)
            m.tube("cloth", [(np.cos(a) * 0.015, 0.27, np.sin(a) * 0.015), (np.cos(a) * 0.05 * r, 0.15, np.sin(a) * 0.035 * r), (np.cos(a) * 0.1 * r, 0.035, np.sin(a) * 0.055 * r)], 0.005, 4)
    with m.at((0.16, 0, 0.1), (-10, 0, 0)):
        m.color(0.16, 0.3, 0.42)
        m.box("plain", (0.26, 0.22, 0.006), (0, 0.13, 0), 0.002)
        for s in (-1, 1):
            m.box("plain", (0.008, 0.2, 0.05), (s * 0.127, 0.14, 0.025), 0.002)
        m.box("plain", (0.26, 0.008, 0.05), (0, 0.24, 0.025), 0.002)
        m.tube("plain", [(0, 0.24, 0.02), (0, 0.62, 0.01)], 0.011, 8)
        m.color()


@prop("umbrella_hooks", "계단실·복도", "벽", False, "추정", "문 옆 못에 건 우산, 비옷, 장바구니", 1.5)
def _(m):
    m.box("wood", (0.6, 0.06, 0.016), (0, 0, 0.01), 0.002)
    for x in (-0.22, 0.0, 0.22):
        m.tube("rust", [(x, 0.01, 0.01), (x, 0.0, 0.05), (x, 0.02, 0.06)], 0.004, 6)
    m.color(0.05, 0.055, 0.08)
    m.tube("plain", fillet([(-0.22, -0.09, 0.045), (-0.22, 0.015, 0.045), (-0.22, 0.015, 0.085), (-0.22, -0.05, 0.085)], 0.018), 0.008, 7)
    m.tube("cloth", [(-0.22, -0.12, 0.045), (-0.22, -0.2, 0.045), (-0.22, -0.6, 0.04), (-0.22, -0.78, 0.035), (-0.22, -0.86, 0.035)], [0.012, 0.03, 0.024, 0.008, 0.004], 10)
    m.color()
    cloth_drape(m, 0.3, 0.75, (0.0, -0.005, 0.075), (0.42, 0.4, 0.2), folds=24, amp=0.026)
    with m.at((0.22, -0.42, 0.1)):
        m.color(0.5, 0.17, 0.15)
        for k in range(12):
            m.tube("plain", [(-0.11, 0.012 + k * 0.018, -0.05), (0.11, 0.012 + k * 0.018, -0.05), (0.11, 0.012 + k * 0.018, 0.05), (-0.11, 0.012 + k * 0.018, 0.05), (-0.11, 0.012 + k * 0.018, -0.05)], 0.004, 4, False)
        for x in np.linspace(-0.11, 0.11, 9):
            for z in (-0.05, 0.05):
                m.box("plain", (0.009, 0.22, 0.003), (x, 0.11, z), 0)
        m.box("plain", (0.22, 0.005, 0.1), (0, 0.005, 0), 0)
        for z in (-0.045, 0.045):
            m.tube("plain", fillet([(-0.06, 0.2, z), (-0.03, 0.43, -0.04), (0.03, 0.43, -0.04), (0.06, 0.2, z)], 0.03), 0.004, 5)
        m.color()


@prop("laundry_across", "계단실·복도", "천장", False, "도면", "1.1m 복도 위를 가로지른 줄과 빨래. 원점은 줄 높이의 복도 가운데이고 줄은 x 방향", 2.3)
def _(m):
    wire(m, sag((-0.55, 0.0, 0), (0.55, 0.0, 0), 0.03, 12), 0.004, tone=1.8)
    for s in (-1, 1):
        m.tube("rust", [(s * 0.55, 0, 0), (s * 0.53, 0, 0)], 0.006, 6)
    for x, k in ((-0.36, 4), (-0.24, 0)):
        shirt(m, (x, -0.045, 0), COTTON[k], 90 + m.rng.uniform(-12, 12), 0.62)
    cloth_drape(m, 0.34, 0.32, (0.02, -0.025, 0), COTTON[5], folds=16, amp=0.012)
    cloth_drape(m, 0.26, 0.26, (0.36, -0.022, 0), COTTON[2], folds=18, amp=0.012)
    m.color(0.5, 0.3, 0.12)
    for x in (-0.12, 0.16, 0.25, 0.46):
        m.box("plain", (0.008, 0.05, 0.012), (x, -0.03, 0), 0.002)
    m.color()


def shoe(m, at, turn, rgb, slipper=False):
    with m.at(at, (0, turn, 0)):
        m.color(0.05, 0.045, 0.04)
        m.box("plain", (0.076, 0.014, 0.245), (0, 0.008, 0), 0.006)
        m.color(*rgb)
        u, v = np.meshgrid(np.linspace(-1, 1, 9), np.linspace(0, 1, 9))
        zz = -0.115 + v * 0.235 if not slipper else 0.0 + v * 0.115
        high = np.where(v < 0.45, 0.06, 0.06 - 0.034 * (np.clip(v - 0.45, 0, 1) / 0.55) ** 1.4) if not slipper else 0.045 - 0.022 * v
        narrow = 1 - 0.35 * np.clip((v - 0.6) / 0.4, 0, 1) ** 2
        m.grid("plain", np.dstack([u * 0.037 * narrow, 0.014 + high * np.sqrt(np.clip(1 - np.abs(u) ** 3, 0, 1)), zz]))
        if not slipper:
            m.color(0.02, 0.02, 0.02)
            m.lathe("cloth", [(0.026, 0.0), (0, 0.001)], 10, (0, 0.0742, -0.055))
        m.color()


@prop("carton_stack", "계단실·복도", "바닥", True, "사진", "쌓아 둔 종이 상자와 접은 골판지. fl_cba328dd")
def _(m):
    carton(m, 0.5, 0.36, 0.38, (0, 0, 0), 4)
    carton(m, 0.46, 0.32, 0.36, (0.02, 0.36, -0.01), -7)
    carton(m, 0.4, 0.24, 0.3, (-0.02, 0.68, 0), 11, True)
    bits(m, V(-0.02, 0.8, 0), 0.34, 0.24, 30, 0.05, [(0.62, 0.62, 0.58), (0.6, 0.4, 0.42)], "cloth", 0.05)
    for k in range(6):
        with m.at((0.36 + k * 0.013, 0.0, -0.02), (0, 90 + m.rng.uniform(-3, 3), 0)):
            with m.at(rot=(-7, 0, 0)):
                h = m.rng.uniform(0.7, 0.95)
                m.box("carton", (m.rng.uniform(0.5, 0.66), h, 0.008), (0, h / 2, 0), 0)


@prop("bicycle", "계단실·복도", "바닥", True, "도면", "배달 자전거와 앞 바구니. 단면도의 노인가 골목. 크기는 추정")
def _(m):
    R, back, front = 0.325, V(-0.53, 0.325, 0), V(0.55, 0.325, 0)
    for c in (back, front):
        ring = [c + V(np.cos(a) * R, np.sin(a) * R, 0) for a in np.linspace(0, TAU, 37)]
        m.color(0.035, 0.035, 0.035)
        m.tube("rubber", ring, 0.019, 8, False)
        m.color()
        m.tube("steel", [c + V(np.cos(a) * (R - 0.025), np.sin(a) * (R - 0.025), 0) for a in np.linspace(0, TAU, 37)], 0.01, 6, False)
        for k in range(28):
            a, b = k * TAU / 28, (k + (1 if k % 2 else -1)) * TAU / 28
            m.tube("chrome", [c + V(np.cos(b) * 0.02, np.sin(b) * 0.02, 0.02 * (-1) ** (k // 2)), c + V(np.cos(a) * (R - 0.03), np.sin(a) * (R - 0.03), 0)], 0.0012, 3, False)
        m.tube("steel", [c - V(0, 0, 0.05), c + V(0, 0, 0.05)], 0.014, 8)
        m.tube("iron", [c + V(np.cos(a) * (R + 0.04), np.sin(a) * (R + 0.04), 0) for a in np.linspace(0.15, np.pi * (1.02 if c is back else 0.8), 20)], 0.02, 6)
    crank, seat, head = V(-0.08, 0.29, 0), V(-0.22, 0.78, 0), V(0.36, 0.82, 0)
    low = head - V(-0.03, 0.12, 0)
    for a, b, r in ((crank, seat, 0.016), (seat - (seat - crank) * 0.08, head, 0.014), (crank, low, 0.017), (head + V(-0.02, 0.08, 0), low, 0.019)):
        m.tube("iron", [a, b], r, 10)
    for z in (-0.045, 0.045):
        m.tube("iron", [crank + V(0, 0, z * 0.4), back + V(0, 0, z)], 0.01, 8)
        m.tube("iron", [seat - V(0, 0.05, -z * 0.3), back + V(0, 0, z)], 0.008, 8)
        m.tube("iron", fillet([low + V(0, 0, z * 0.6), low + V(0.03, -0.08, z), front + V(0, 0, z)], 0.05), 0.01, 8)
    m.tube("chrome", [seat, seat + V(-0.035, 0.12, 0)], 0.012, 8)
    m.color(0.06, 0.045, 0.035)
    with m.at(seat + V(-0.04, 0.12, 0)):
        u, v = np.meshgrid(np.linspace(-1, 1, 9), np.linspace(0, 1, 9))
        wide = 0.1 * (1 - v) ** 0.8 + 0.02
        m.grid("plain", np.dstack([-0.12 + v * 0.27, 0.05 - 0.03 * u ** 2 * (1 - 0.5 * v) + 0.012 * (v - 0.5) ** 2 * 4, u * wide]))
        m.grid("plain", np.dstack([-0.12 + v * 0.27, 0.0 + 0.02 * v, u * wide * 0.8]))
    m.color()
    top = head + V(-0.045, 0.17, 0)
    m.tube("chrome", [head, top], 0.011, 8)
    m.tube("chrome", fillet([top + V(-0.16, 0.02, -0.28), top + V(0.0, 0.04, -0.24), top, top + V(0.0, 0.04, 0.24), top + V(-0.16, 0.02, 0.28)], 0.08), 0.011, 8)
    m.color(0.05, 0.05, 0.05)
    for z in (-1, 1):
        m.tube("plain", [top + V(-0.17, 0.02, z * 0.282), top + V(-0.06, 0.03, z * 0.262)], 0.016, 8)
    m.color()
    m.tube("steel", [crank - V(0, 0, 0.09), crank + V(0, 0, 0.09)], 0.012, 8)
    with m.at(crank + V(0, 0, 0.05), (90, 0, 0)):
        m.lathe("steel", [(0.03, 0.004), (0.09, 0.004), (0.092, 0), (0.09, -0.004), (0.03, -0.004)], 26, double=True)
    for s in (-1, 1):
        end = crank + V(s * 0.12, -s * 0.11, s * 0.09)
        m.tube("steel", [crank + V(0, 0, s * 0.09), end], 0.009, 6)
        m.color(0.05, 0.05, 0.05)
        m.box("plain", (0.09, 0.022, 0.075), end + V(0, 0, s * 0.045), 0.004)
        m.color()
    for y in (-0.085, 0.085):
        m.tube("iron", [crank + V(0, y, 0.05), back + V(0, y * 0.4, 0.05)], 0.004, 4)
    for z in (-0.06, 0.06):
        m.tube("iron", [back + V(-0.17, 0.43, z), seat + V(-0.02, -0.03, z * 0.3)], 0.006, 6)
        m.tube("iron", [back + V(0, 0, z), back + V(-0.12, 0.43, z)], 0.006, 6)
    for x in np.linspace(-0.16, 0.12, 5):
        m.tube("iron", [back + V(x, 0.43, -0.07), back + V(x, 0.43, 0.07)], 0.005, 6)
    with m.at(front + V(0.02, 0.42, 0)):  # 앞 바구니
        for y, k in ((0, 0.75), (0.09, 0.86), (0.18, 0.97), (0.24, 1.04)):
            w, d = 0.17 * k, 0.2 * k
            m.tube("steel", fillet([(-w, y, -d), (w, y, -d), (w, y, d), (-w, y, d), (-w, y, -d)], 0.03), 0.003, 5)
        for a in np.linspace(0, TAU, 29)[:-1]:
            c, s = np.cos(a), np.sin(a)
            k = 1 / max(abs(c), abs(s))
            m.tube("steel", [(c * k * 0.17 * 0.75, 0, s * k * 0.2 * 0.75), (c * k * 0.17 * 1.04, 0.24, s * k * 0.2 * 1.04)], 0.0018, 4)
        for x in np.linspace(-0.11, 0.11, 6):
            m.tube("steel", [(x, 0, -0.15), (x, 0, 0.15)], 0.0018, 4)
        bag(m, 0.12, 0.2, (0.62, 0.6, 0.56))


@prop("birdcage", "계단실·복도", "천장", False, "도면", "천장에 매단 새장. 단면도 곳곳의 창밖과 방 안. y는 천장 높이", 2.5)
def _(m):
    m.tube("chrome", [(0, 0, 0), (0, -0.16, 0)], 0.003, 5)
    r, y0, y1 = 0.15, -0.62, -0.34
    m.color(0.42, 0.28, 0.13)
    for k in range(30):
        a = k * TAU / 30
        c, s = np.cos(a), np.sin(a)
        m.tube("plain", [(c * r, y0, s * r), (c * r, y1, s * r), (c * r * 0.93, y1 + 0.06, s * r * 0.93), (c * r * 0.68, y1 + 0.12, s * r * 0.68), (c * r * 0.3, y1 + 0.165, s * r * 0.3), (0, y1 + 0.178, 0)], 0.0017, 4, False)
    for y, rr in ((y0, r), (y0 + 0.09, r), (y1, r), (y0 - 0.03, r)):
        m.tube("plain", [V(np.cos(a) * rr, y, np.sin(a) * rr) for a in np.linspace(0, TAU, 29)], 0.005, 6, False)
    m.lathe("plain", [(r, y0 - 0.034), (r, y0 - 0.012), (0, y0 - 0.012)], 26)
    m.tube("plain", [(-r, y0 + 0.14, 0), (r, y0 + 0.14, 0)], 0.005, 6)
    m.color(0.55, 0.62, 0.66)
    m.lathe("plain", [(0, 0), (0.022, 0), (0.028, 0.03), (0.024, 0.03), (0, 0.006)], 12, (0.09, y0 + 0.13, 0.05))
    m.color(0.35, 0.38, 0.12)  # 새
    m.tube("cloth", [(-0.07, y0 + 0.15, 0), (-0.035, y0 + 0.168, 0), (0.0, y0 + 0.185, 0), (0.03, y0 + 0.205, 0), (0.045, y0 + 0.21, 0)], [0.004, 0.017, 0.022, 0.014, 0.007], 10)
    m.color()


@prop("water_yoke", "계단실·복도", "바닥", True, "도면", "물 나르는 멜대와 물통 둘. 단면도의 물 배달꾼")
def _(m):
    for x in (-0.24, 0.24):
        m.lathe("zinc", [(0, 0.02), (0.115, 0.02), (0.115, 0), (0.12, 0), (0.15, 0.29), (0.157, 0.293), (0.157, 0.303), (0.147, 0.303), (0.116, 0.03)], 22, (x, 0, 0))
        m.color(0.03, 0.045, 0.045)
        m.lathe("glass", [(0.14, 0.235), (0, 0.235)], 22, (x, 0, 0))
        m.color()
        m.tube("rust", [V(x + np.cos(a) * 0.152, 0.29 + np.sin(a) * 0.14, 0) for a in np.linspace(0.05, np.pi - 0.05, 13)], 0.004, 5)
    m.color(0.5, 0.38, 0.2)
    m.tube("plain", [(-0.52, 0.012, 0.24), (-0.3, 0.03, 0.235), (0.1, 0.045, 0.23), (0.5, 0.034, 0.22), (0.72, 0.014, 0.215)], [0.012, 0.018, 0.022, 0.018, 0.012], 8)
    m.color()
    for x in (-0.46, 0.66):
        m.color(0.4, 0.34, 0.22)
        m.tube("cloth", [(x, 0.03, 0.23), (x + 0.02, 0.008, 0.3), (x + 0.12, 0.007, 0.34), (x + 0.16, 0.007, 0.28)], 0.005, 5)
        m.color()


@prop("gas_cylinder", "계단실·복도", "바닥", True, "도면", "프로판 가스통과 고무관. 단면도 설명에 부엌은 프로판 가스를 썼다고 적힘. 크기는 추정")
def _(m):
    m.lathe("paint_red", [(0.11, 0), (0.12, 0.0), (0.12, 0.05), (0.145, 0.07), (0.155, 0.1), (0.155, 0.41), (0.145, 0.46), (0.1, 0.51), (0.045, 0.53), (0.045, 0.545), (0, 0.545)], 26)
    m.lathe("paint_red", [(0.1565, 0.25), (0.159, 0.255), (0.159, 0.262), (0.1565, 0.267)], 26)
    for a in (0.6, 2.2, 3.8, 5.4):
        m.box("paint_red", (0.03, 0.12, 0.005), (np.cos(a) * 0.1, 0.56, np.sin(a) * 0.1), 0.001)
    m.tube("paint_red", [V(np.cos(a) * 0.1, 0.62, np.sin(a) * 0.1) for a in np.linspace(0, TAU, 25)], 0.008, 6, False)
    m.lathe("steel", [(0.018, 0.54), (0.018, 0.575), (0.012, 0.58), (0.012, 0.6), (0, 0.6)], 12)
    m.color(0.1, 0.2, 0.35)
    m.lathe("plain", [(0, 0.598), (0.03, 0.6), (0.03, 0.612), (0, 0.614)], 10)
    m.color(0.4, 0.17, 0.08)
    m.tube("rubber", fillet([(0.02, 0.565, 0), (0.1, 0.59, 0.03), (0.18, 0.5, 0.08), (0.19, 0.25, 0.1), (0.2, 0.01, 0.12), (0.28, 0.01, 0.17), (0.36, 0.01, 0.12)], 0.035, 5), 0.007, 7)
    m.color()


@prop("rubbish_heap", "계단실·복도", "바닥", True, "도면", "모아 둔 쓰레기 더미. 단면도의 쓰레기장과 건물 틈")
def _(m):
    m.color(0.17, 0.15, 0.12)
    heap(m, V(0, 0, 0), 0.62, 0.2, "cloth", 0.3, 34)
    m.color()
    for x, z, r, h, c in ((-0.2, 0.1, 0.22, 0.32, (0.08, 0.08, 0.09)), (0.18, -0.1, 0.24, 0.36, (0.07, 0.08, 0.08)), (0.05, 0.25, 0.18, 0.24, (0.5, 0.5, 0.48)), (-0.05, -0.2, 0.2, 0.44, (0.5, 0.18, 0.16)), (0.38, 0.12, 0.15, 0.2, (0.2, 0.3, 0.42))):
        with m.at((x, 0.05, z), (m.rng.uniform(-12, 12), m.rng.uniform(0, 360), m.rng.uniform(-12, 12))):
            bag(m, r, h, c)
    with m.at((-0.34, 0.1, -0.12), (14, 30, 18)):
        carton(m, 0.34, 0.26, 0.28, (0, 0, 0), 0, True)
    for k in range(5):
        with m.at((m.rng.uniform(-0.4, 0.4), 0.18, m.rng.uniform(-0.3, 0.3)), tuple(m.rng.uniform(-70, 70, 3))):
            m.box("wood", (m.rng.uniform(0.3, 0.6), 0.018, 0.045), (0, 0, 0), 0.001)
    bits(m, V(0, 0.1, 0.1), 1.15, 1.0, 90, 0.055, [(0.6, 0.6, 0.56), (0.5, 0.2, 0.15), (0.25, 0.35, 0.28), (0.45, 0.35, 0.2), (0.2, 0.28, 0.45)], stack=0.24)
    for k in range(4):
        with m.at((m.rng.uniform(-0.5, 0.5), 0.05, m.rng.uniform(0.2, 0.5)), (90, m.rng.uniform(0, 360), 0)):
            bottle(m, V(0, 0, 0))


@prop("ladder_wood", "계단실·복도", "벽 앞", False, "사진", "벽에 기댄 나무 사다리. fl_cba328dd. 단면도에는 중이층으로 오르는 데 씀")
def _(m):
    h = 2.3
    with m.at((0, 0, 0.36), (-8, 0, 0)):
        for s in (-1, 1):
            m.box("wood", (0.045, h, 0.065), (s * (0.19), h / 2, 0), 0.006)
        for y in np.arange(0.25, h, 0.3):
            m.box("wood", (0.4, 0.05, 0.028), (0, y, 0.012), 0.004)


@prop("laundry_line", "계단실·복도", "벽", False, "도면", "복도를 따라 옷걸이에 건 빨래. 단면도의 복도와 통로. 벽을 따라 1.6m", 2.15)
def _(m):
    for x in (-0.8, 0.8):
        m.bar("rust", (x, 0, 0), (x, 0, 0.3), 0.018)
    m.tube("steel", [(-0.85, 0.012, 0.25), (0, 0.004, 0.25), (0.85, 0.012, 0.25)], 0.008, 7)
    for k, x in enumerate(np.linspace(-0.66, 0.66, 7)):
        shirt(m, (x, -0.035, 0.25), COTTON[k % 7], 24 + m.rng.uniform(-12, 12), m.rng.uniform(0.76, 0.9))
    m.tube("steel", [(-0.2, 0.0, 0.25), (-0.2, 0.02, 0.25)], 0.01, 6)


# --- 집 안 -----------------------------------------------------------------
def bed_frame(m, L, D, y, rail=0.0, mat="paint_green"):
    for s in (0.02, D - 0.02):
        m.bar(mat, (-L / 2, y, s), (L / 2, y, s), 0.035)
    for x in np.linspace(-L / 2 + 0.1, L / 2 - 0.1, 9):
        m.box("wood", (0.09, 0.014, D - 0.04), (x, y + 0.012, D / 2), 0.001)
    m.box("ticking", (L - 0.05, 0.07, D - 0.05), (0, y + 0.055, D / 2), 0.025)
    if rail:
        m.bar(mat, (-L / 2, y + rail, D - 0.02), (L / 2 - 0.45, y + rail, D - 0.02), 0.022)
        for x in np.linspace(-L / 2, L / 2 - 0.45, 13):
            m.rod(mat, (x, y, D - 0.02), (x, y + rail, D - 0.02), 0.005)


def bedding(m, L, D, y, side=-1):
    # 베개와 밀어 둔 이불
    u, v = np.meshgrid(np.linspace(-1, 1, 13), np.linspace(-1, 1, 13))
    puff = np.clip((1 - np.abs(u) ** 3) * (1 - np.abs(v) ** 3), 0, 1) ** 0.5
    m.color(0.62, 0.6, 0.55)
    m.grid("cloth", np.dstack([side * (L / 2 - 0.24) - u * 0.17, y + 0.02 + 0.1 * puff, D / 2 + v * 0.27]), double=False, shade=0.75 + 0.25 * puff)
    m.color()
    u, v = np.meshgrid(np.linspace(0, 1, 31), np.linspace(0, 1, 21))
    k = m.rng.uniform(0, 6, 2)
    bulge = 0.09 * np.sin(np.pi * u) ** 0.5 + 0.035 * np.sin(u * 17 + 3 * np.sin(v * 4 + k[0])) + 0.025 * np.sin(v * 13 + 5 * u + k[1])
    z = 0.03 + v * (D + 0.04)
    over = np.clip((v - 0.9) / 0.1, 0, 1)
    m.grid("quilt", np.dstack([-side * (L / 2 - 0.06) + side * u * L * 0.62, y + 0.03 + np.abs(bulge) * (1 - over) - over * 0.2, np.minimum(z, D + 0.012 + 0.02 * np.sin(u * 14))]), thick=0.012)


@prop("bed_bunk", "집 안", "벽 앞", True, "도면", "철제 이층 침대와 이불. 단면도 여러 방. 길이 1.9m 폭 0.8m는 추정")
def _(m):
    L, D, mat = 1.9, 0.8, "paint_green"
    for x in (-L / 2, L / 2):
        for z in (0.02, D - 0.02):
            m.bar(mat, (x, 0, z), (x, 1.95, z), 0.038)
        for y in (0.62, 1.68, 1.93):
            m.bar(mat, (x, y, 0.02), (x, y, D - 0.02), 0.024)
        for z in np.linspace(0.14, D - 0.14, 5):
            m.rod(mat, (x, 0.35, z), (x, 0.62, z), 0.005)
            m.rod(mat, (x, 1.42, z), (x, 1.93, z), 0.005)
    bed_frame(m, L, D, 0.35)
    bedding(m, L, D, 0.44)
    bed_frame(m, L, D, 1.42, 0.27)
    bedding(m, L, D, 1.51, 1)
    for s in (-0.11, 0.11):  # 오르는 발판
        m.bar(mat, (L / 2 - 0.22 + s, 0.1, D + 0.01), (L / 2 - 0.22 + s, 1.72, D + 0.01), 0.022)
    for y in (0.38, 0.68, 0.98, 1.28):
        m.rod(mat, (L / 2 - 0.33, y, D + 0.01), (L / 2 - 0.11, y, D + 0.01), 0.009)
    cloth_drape(m, 0.75, 0.8, (-0.5, 1.39, D + 0.02), (0.36, 0.42, 0.44), folds=22, amp=0.014)
    for x, k in ((-0.6, 0.3), (-0.15, 0.4), (0.35, 0.34)):  # 침대 밑 짐
        m.box("carton", (0.38, 0.22, 0.4), (x, 0.11, k), 0.004)
    m.color(0.45, 0.15, 0.13)
    m.box("plain", (0.3, 0.2, 0.42), (0.75, 0.1, 0.4), 0.02)
    m.color()


@prop("wardrobe", "집 안", "벽 앞", True, "도면", "합판 옷장과 위에 얹은 가방, 상자. 단면도의 거울 달린 옷장")
def _(m):
    w, h, d = 0.92, 1.75, 0.5
    m.box("veneer", (w, h, d), (0, h / 2 + 0.06, d / 2 + 0.01), 0.004)
    m.box("wood", (w - 0.06, 0.06, d - 0.06), (0, 0.03, d / 2 + 0.01), 0.002)
    for s in (-1, 1):
        m.box("veneer", (w / 2 - 0.02, h - 0.4, 0.018), (s * w / 4, h / 2 + 0.24, d + 0.018), 0.004)
        m.box("veneer", (w / 2 - 0.02, 0.27, 0.018), (s * w / 4, 0.21, d + 0.018), 0.004)
        m.tube("chrome", fillet([(s * 0.04, 0.94, d + 0.027), (s * 0.04, 0.94, d + 0.05), (s * 0.04, 1.06, d + 0.05), (s * 0.04, 1.06, d + 0.027)], 0.01), 0.004, 6)
        m.tube("chrome", fillet([(s * w / 4 - 0.05, 0.22, d + 0.027), (s * w / 4 - 0.05, 0.22, d + 0.045), (s * w / 4 + 0.05, 0.22, d + 0.045), (s * w / 4 + 0.05, 0.22, d + 0.027)], 0.01), 0.004, 6)
    m.color(0.42, 0.45, 0.45)
    m.box("chrome", (w / 2 - 0.12, h - 0.62, 0.003), (w / 4, h / 2 + 0.26, d + 0.0285), 0)
    m.color(0.28, 0.14, 0.09)
    m.box("plain", (0.62, 0.2, 0.4), (-0.1, h + 0.165, d / 2), 0.025)
    m.color()
    for x in (-0.28, 0.08):
        m.box("chrome", (0.04, 0.03, 0.006), (x, h + 0.2, d / 2 + 0.202), 0.002)
    carton(m, 0.42, 0.24, 0.34, (-0.12, h + 0.27, d / 2), 8)
    with m.at((0.34, h + 0.065, d / 2)):
        bag(m, 0.13, 0.2, (0.55, 0.52, 0.5))


@prop("tv_drawers", "집 안", "벽 앞", True, "도면", "서랍장 위의 텔레비전과 시계, 보온병. 단면도 여러 방. 모양은 1980년대 제품으로 추정")
def _(m):
    w, h, d = 0.8, 0.72, 0.42
    m.box("veneer", (w, h, d), (0, h / 2, d / 2 + 0.01), 0.005)
    for k in range(3):
        for s in (-1, 1):
            m.box("veneer", (w / 2 - 0.025, h / 3 - 0.03, 0.016), (s * w / 4, h / 6 + k * h / 3, d + 0.016), 0.004)
            m.color(0.1, 0.08, 0.06)
            with m.at((s * w / 4, h / 6 + k * h / 3, d + 0.024), (90, 0, 0)):
                m.lathe("plain", [(0.008, 0), (0.008, 0.012), (0.016, 0.02), (0.012, 0.028), (0, 0.03)], 12)
            m.color()
    with m.at((-0.1, h, 0.03)):
        m.color(0.1, 0.095, 0.09)
        m.box("plain", (0.5, 0.4, 0.2), (0, 0.215, 0.28), 0.015)
        m.box("plain", (0.38, 0.3, 0.2), (0, 0.2, 0.12), 0.03)
        m.color(0.42, 0.42, 0.4)
        m.box("plain", (0.49, 0.39, 0.012), (0, 0.215, 0.382), 0.006)
        m.color(0.09, 0.09, 0.09)
        m.box("plain", (0.36, 0.3, 0.012), (-0.045, 0.225, 0.386), 0.004)
        m.color(0.1, 0.13, 0.125)  # 볼록한 화면
        u, v = np.meshgrid(np.linspace(-1, 1, 11), np.linspace(-1, 1, 9))
        m.grid("glass", np.dstack([-0.045 + u * 0.163 * (1 - 0.03 * v ** 2), 0.225 + v * 0.132 * (1 - 0.03 * u ** 2), 0.392 + 0.022 * (1 - (u ** 2 + v ** 2) / 2)]), double=False)
        for y in (0.33, 0.26):
            with m.at((0.195, y, 0.388), (90, 0, 0)):
                m.color(0.12, 0.12, 0.12)
                m.lathe("plain", [(0.025, 0), (0.023, 0.018), (0, 0.02)], 14)
        for k in range(8):
            m.box("plain", (0.07, 0.004, 0.003), (0.195, 0.08 + k * 0.014, 0.389), 0)
        m.color()
        for s, lean in ((-1, 0.34), (1, 0.22)):
            m.tube("chrome", [(s * 0.015, 0.415, 0.24), (s * (0.02 + lean), 0.9 - lean * 0.3, 0.2)], 0.0022, 5)
    thermos(m, V(0.3, h, 0.17))
    for k, (x, z) in enumerate(((0.22, 0.32), (0.31, 0.33))):
        m.color(0.7, 0.68, 0.62)
        m.lathe("plain", [(0, 0), (0.028, 0), (0.032, 0.08), (0.029, 0.08), (0, 0.006)], 14, (x, h, z))
        m.color()


@prop("fan_ceiling", "집 안", "천장", False, "사진", "천장 선풍기. fl_29e947bf. 지름 1.1m는 추정. y는 천장 높이", 2.6)
def _(m):
    m.lathe("enamel", [(0, 0), (0.05, 0), (0.045, -0.04), (0.014, -0.06)], 18)
    m.tube("enamel", [(0, -0.05, 0), (0, -0.25, 0)], 0.012, 10)
    m.lathe("enamel", [(0.014, -0.24), (0.07, -0.25), (0.1, -0.28), (0.1, -0.33), (0.075, -0.36), (0.03, -0.375), (0, -0.377)], 24)
    for k in range(3):
        with m.at((0, -0.315, 0), (0, k * 120 + 20, 0)):
            m.box("steel", (0.14, 0.006, 0.035), (0.14, 0, 0), 0.001)
            u, v = np.meshgrid(np.linspace(0, 1, 7), np.linspace(-1, 1, 5))
            m.grid("enamel", np.dstack([0.18 + u * 0.37, v * 0.02 - 0.004 * u, v * (0.055 + 0.015 * u)]), thick=0.003)


@prop("fan_desk", "집 안", "바닥", False, "추정", "탁상 선풍기")
def _(m):
    m.color(0.24, 0.36, 0.38)
    m.lathe("plain", [(0, 0), (0.115, 0), (0.115, 0.015), (0.09, 0.035), (0.03, 0.05), (0.018, 0.1), (0.018, 0.22), (0, 0.22)], 24)
    for k in range(3):
        m.box("plain", (0.022, 0.012, 0.016), (-0.035 + k * 0.035, 0.038, 0.07), 0.003)
    with m.at((0, 0.26, 0), (90, 0, 0)):
        m.lathe("plain", [(0, -0.11), (0.03, -0.105), (0.045, -0.07), (0.045, 0.02), (0, 0.025)], 18)
        m.color(0.35, 0.5, 0.52)
        for k in range(4):
            with m.at((0, 0.045, 0), (0, k * 90, 0)):
                u, v = np.meshgrid(np.linspace(0, 1, 7), np.linspace(-1, 1, 7))
                m.grid("plain", np.dstack([0.02 + u * 0.11, 0.018 * v * (0.4 + u), v * 0.055 * np.sin(np.pi * (0.2 + 0.7 * u))]))
        m.color()
        m.lathe("chrome", [(0.02, 0.03), (0.02, 0.06), (0, 0.065)], 12)
        for y, bow in ((0.085, 1), (0.005, -1)):
            for k in range(40):
                a = k * TAU / 40
                c, s = np.cos(a), np.sin(a)
                m.tube("chrome", [(c * 0.03, y + bow * 0.012, s * 0.03), (c * 0.1, y + bow * 0.006, s * 0.1), (c * 0.15, 0.045, s * 0.15)], 0.0011, 3, False)
        for r, y in ((0.15, 0.045), (0.1, 0.091), (0.03, 0.097)):
            m.tube("chrome", [V(np.cos(a) * r, y, np.sin(a) * r) for a in np.linspace(0, TAU, 33)], 0.003, 5, False)


@prop("altar_home", "집 안", "벽", False, "도면", "벽에 단 제단. 신위, 향로, 붉은 등. 단면도 설명에 제단 아래 집 지키는 신을 둔다고 적힘", 1.45)
def _(m):
    w, d = 0.55, 0.3
    m.color(0.42, 0.07, 0.05)
    m.box("plain", (w, 0.022, d), (0, 0.011, d / 2), 0.004)
    m.box("plain", (w, 0.52, 0.016), (0, 0.28, 0.01), 0.003)
    for s in (-1, 1):
        m.box("plain", (0.02, 0.52, d * 0.7), (s * w / 2, 0.28, d * 0.35), 0.003)
        m.tube("plain", [(s * (w / 2 - 0.05), 0.0, d - 0.04), (s * (w / 2 - 0.05), -0.18, 0.01)], 0.01, 6)
    m.box("plain", (w + 0.08, 0.025, d * 0.82), (0, 0.55, d * 0.4), 0.006)
    m.color(0.72, 0.5, 0.14)
    m.box("plain", (w - 0.02, 0.035, 0.012), (0, 0.515, d * 0.7), 0.004)
    m.box("plain", (0.27, 0.35, 0.006), (0, 0.28, 0.021), 0.003)
    m.color()
    decal(m, "altar", 0.25, 0.33, (0, 0.28, 0.026))
    m.color(0.62, 0.42, 0.13)
    m.lathe("plain", [(0, 0.022), (0.03, 0.022), (0.05, 0.05), (0.047, 0.085), (0.052, 0.09), (0.044, 0.09), (0.04, 0.08), (0, 0.078)], 18, (0, 0, 0.2))
    m.color(0.42, 0.1, 0.06)
    for k in range(5):
        x, z = m.rng.uniform(-0.02, 0.02, 2)
        m.tube("plain", [(x, 0.07, 0.2 + z), (x * 1.8, 0.07 + m.rng.uniform(0.1, 0.2), 0.2 + z * 1.5)], 0.0014, 4)
    m.color(0.9, 0.12, 0.06)
    for s in (-1, 1):
        m.color(0.62, 0.42, 0.13)
        m.lathe("plain", [(0, 0.022), (0.026, 0.022), (0.01, 0.035), (0.01, 0.08), (0.018, 0.085)], 12, (s * 0.19, 0, 0.18))
        m.color(1.0, 0.18, 0.08)
        m.lathe("bulb", [(0.012, 0.085), (0.02, 0.1), (0.017, 0.125), (0, 0.145)], 12, (s * 0.19, 0, 0.18))
    m.color(0.7, 0.68, 0.62)
    for x in (-0.1, 0.0, 0.1):
        m.lathe("plain", [(0, 0.022), (0.014, 0.022), (0.02, 0.045), (0.017, 0.045), (0, 0.027)], 12, (x, 0, 0.265))
    m.color(0.72, 0.3, 0.06)
    for x, y, z in ((-0.115, 0.04, 0.19), (-0.085, 0.04, 0.165), (-0.1, 0.065, 0.175)):
        m.lathe("plain", [(np.sin(t) * 0.022, y - np.cos(t) * 0.021) for t in np.linspace(0, np.pi, 8)], 12, (x, 0, z))
    m.color()


@prop("kitchen_counter", "집 안", "벽 앞", True, "도면", "타일 조리대, 가스 화구, 솥과 냄비, 개수대. 단면도의 부엌. 폭 1.5m는 추정")
def _(m):
    w, d, h = 1.5, 0.52, 0.78
    m.box("plaster", (w, 0.08, d), (0, h - 0.04, d / 2), 0.006)
    m.box("tile_white", (w + 0.01, 0.012, d + 0.01), (0, h + 0.006, d / 2), 0.003)
    m.box("tile_white", (w + 0.008, 0.085, 0.012), (0, h - 0.04, d + 0.004), 0.002)
    for x in (-w / 2 + 0.05, 0.08, w / 2 - 0.05):
        m.box("tile_white", (0.1, h - 0.08, d - 0.05), (x, (h - 0.08) / 2, d / 2), 0.004)
    top = h + 0.012
    with m.at((-0.36, top, 0.27)):  # 화구 둘
        m.box("steel", (0.62, 0.075, 0.32), (0, 0.05, 0), 0.008)
        for s in (-1, 1):
            m.box("iron", (0.6, 0.012, 0.03), (0, 0.006, s * 0.13), 0.002)
            x = s * 0.15
            m.color(0.05, 0.05, 0.05)
            m.lathe("plain", [(0.05, 0.088), (0.05, 0.1), (0.03, 0.104), (0, 0.1)], 18, (x, 0, 0))
            m.tube("plain", [V(x + np.cos(a) * 0.1, 0.112, np.sin(a) * 0.1) for a in np.linspace(0, TAU, 25)], 0.005, 5, False)
            for a in np.arange(4) * TAU / 4 + 0.78:
                m.box("plain", (0.008, 0.03, 0.06), (x + np.cos(a) * 0.08, 0.103, np.sin(a) * 0.08), 0.001)
            with m.at((x, 0.05, 0.16), (90, 0, 0)):
                m.lathe("plain", [(0.022, 0), (0.02, 0.022), (0, 0.024)], 14)
            m.color()
        wok(m, V(-0.15, 0.095, 0))
        pan(m, (0.15, 0.118, 0), 0.105, 0.13)
    with m.at((0.42, top, 0.26)):  # 개수대
        m.color(0.02, 0.022, 0.022)
        m.box("glass", (0.36, 0.002, 0.3), (0, 0.001, 0), 0)
        m.color()
        for s in (-1, 1):
            m.box("steel", (0.42, 0.018, 0.03), (0, 0.007, s * 0.165), 0.004)
            m.box("steel", (0.03, 0.018, 0.34), (s * 0.195, 0.007, 0), 0.004)
        basin(m, V(0.0, 0.004, 0.0), 0.14, 0.09, (0.5, 0.17, 0.15))
        m.tube("zinc", fillet([(0.05, 0.34, -0.255), (0.05, 0.34, -0.12), (0.05, 0.27, -0.12)], 0.03), 0.01, 8)
        valve(m, (0.05, 0.34, -0.17))
        m.tube("zinc", [(0.05, 0.34, -0.245), (0.05, 1.3, -0.245)], 0.01, 8)
    for k in range(5):
        bowl(m, V(0.12, top + 0.018 * k, 0.4))
    bottle(m, V(0.1, top, 0.12), (0.12, 0.05, 0.03), 0.24)
    bottle(m, V(0.17, top, 0.1), (0.3, 0.2, 0.06), 0.22)
    m.box("wood", (0.26, 0.03, 0.2), (0.1, top + 0.015, 0.26), 0.006)
    with m.at((0.12, top + 0.034, 0.27), (0, 30, 0)):
        m.box("steel", (0.17, 0.003, 0.08), (0, 0, 0), 0)
        m.box("wood", (0.1, 0.022, 0.026), (0.13, 0.005, 0.02), 0.006)
    with m.at((-0.3, 0, 0.26)):
        PROPS["gas_cylinder"]["fn"](m)
    basin(m, V(0.42, 0.0, 0.3), 0.2, 0.13, (0.18, 0.32, 0.45))


@prop("shelf_kitchen", "집 안", "벽", False, "도면", "그릇, 깡통, 병이 빽빽한 벽 선반과 고리에 건 조리 도구. 단면도의 부엌", 1.35)
def _(m):
    w = 1.2
    for y in (0.0, 0.36, 0.7):
        m.box("wood", (w, 0.02, 0.24), (0, y, 0.12), 0.002)
        for x in (-w / 2 + 0.1, w / 2 - 0.1):
            m.bar("rust", (x, y - 0.015, 0), (x, y - 0.015, 0.2), 0.012)
            m.bar("rust", (x, y - 0.12, 0.006), (x, y - 0.02, 0.17), 0.01)
        shelf_goods(m, -w / 2, w / 2, y + 0.01, 0.13, 0.32)
    m.tube("steel", [(-0.56, -0.05, 0.2), (0.56, -0.05, 0.2)], 0.005, 6)
    for k, x in enumerate(np.linspace(-0.48, 0.48, 9)):
        m.tube("chrome", fillet([(x, -0.045, 0.2), (x, -0.08, 0.205), (x, -0.08, 0.215), (x, -0.07, 0.218)], 0.008), 0.002, 4)
        with m.at((x, -0.075, 0.212), (0, m.rng.uniform(-25, 25), m.rng.uniform(-4, 4))):
            if k % 3 == 0:
                m.box("steel", (0.018, 0.2, 0.004), (0, -0.11, 0), 0.001)
                m.lathe("steel", [(0, 0), (0.03, 0.01), (0.042, 0.03), (0.04, 0.03), (0, 0.004)], 16, (0, -0.25, 0.02))
            elif k % 3 == 1:
                m.box("wood", (0.022, 0.1, 0.012), (0, -0.06, 0), 0.004)
                m.box("steel", (0.085, 0.13, 0.003), (0.015, -0.17, 0), 0)
            else:
                m.color(*COTTON[k % 7])
                m.grid("cloth", [[(-0.05, 0, 0), (0.0, 0.005, 0.01), (0.05, 0, 0)], [(-0.07, -0.13, 0.01), (0.0, -0.14, -0.01), (0.07, -0.12, 0.01)], [(-0.06, -0.26, 0), (0.01, -0.27, 0.015), (0.07, -0.25, 0)]])
                m.color()


@prop("clothes_rail", "집 안", "벽", False, "도면", "벽에 걸린 옷가지. 단면도의 거의 모든 방", 1.75)
def _(m):
    m.box("wood", (1.0, 0.07, 0.018), (0, 0, 0.012), 0.003)
    for k, x in enumerate(np.linspace(-0.42, 0.42, 6)):
        m.tube("chrome", fillet([(x, 0.0, 0.02), (x, -0.015, 0.06), (x, 0.025, 0.075)], 0.015), 0.004, 6)
        if k in (0, 2, 5):
            shirt(m, (x, -0.02, 0.07), COTTON[(k * 2 + 1) % 7], m.rng.uniform(-10, 10), 0.95)
        elif k == 1:
            m.color(0.16, 0.2, 0.28)
            for s in (-1, 1):
                m.tube("cloth", [(x, 0.0, 0.065), (x + s * 0.035, -0.25, 0.055), (x + s * 0.05, -0.85, 0.05)], [0.02, 0.05, 0.04], 10)
            m.color()
        else:
            cloth_drape(m, 0.24, 0.52, (x, -0.01, 0.075), COTTON[k], folds=20, amp=0.02)


@prop("clock_calendar", "집 안", "벽", False, "도면", "벽시계와 하루씩 뜯는 달력. 단면도의 방과 작업장. 달력 글자는 지어냄", 1.7)
def _(m):
    with m.at((0, 0.18, 0), (90, 0, 0)):
        m.color(0.12, 0.2, 0.3)
        m.lathe("plain", [(0.14, 0), (0.145, 0.03), (0.13, 0.036), (0.125, 0.026)], 30)
        m.color()
    a = np.linspace(0, TAU, 31)
    u0, v0, u1, v1 = GOODS["clock"]
    pos = np.vstack([[[0, 0.18, 0.026]], np.c_[np.sin(a) * 0.127, 0.18 + np.cos(a) * 0.127, np.full(31, 0.026)]])
    uv = np.vstack([[[(u0 + u1) / 2, (v0 + v1) / 2]], np.c_[(u0 + u1) / 2 + np.sin(a) * (u1 - u0) * 0.47, (v0 + v1) / 2 - np.cos(a) * (v1 - v0) * 0.47]])
    m.add("goods", pos, [(0, 0, 1)] * 32, uv, [[0, k, k + 1] for k in range(1, 31)])
    m.color(0.62, 0.16, 0.12)
    m.box("plain", (0.2, 0.36, 0.003), (0.34, 0.14, 0.003), 0)
    m.color(0.75, 0.73, 0.66)
    m.box("cloth", (0.13, 0.15, 0.03), (0.34, 0.07, 0.02), 0.001)
    m.color()
    decal(m, "calendar", 0.128, 0.148, (0.34, 0.07, 0.0365))
    decal(m, "tin_b", 0.13, 0.1, (0.34, 0.235, 0.006))


@prop("table_meal", "집 안", "바닥", True, "도면", "접는 밥상과 밥그릇, 의자 셋. 단면도의 다리가 엇갈린 탁자")
def _(m):
    folding_table(m, 0.8, 0.6, 0.72, "formica")
    for x, z in ((-0.26, 0.14), (0.24, 0.17), (0.02, -0.19)):
        bowl(m, V(x, 0.72, z), fill=(0.72, 0.7, 0.64))
        m.color(0.42, 0.24, 0.12)
        for s in (0, 0.009):
            m.tube("plain", [(x + 0.085 + s, 0.724, z - 0.1), (x + 0.075 + s, 0.724, z + 0.12)], 0.0028, 5)
        m.color()
    bowl(m, V(-0.08, 0.72, 0.0), 0.11, 0.04, (0.6, 0.66, 0.66), (0.2, 0.3, 0.1))
    bowl(m, V(0.14, 0.72, -0.02), 0.1, 0.04, (0.72, 0.7, 0.64), (0.4, 0.2, 0.09))
    pan(m, (-0.25, 0.72, -0.14), 0.09, 0.09)
    stool(m, (-0.62, 0, 0.1))
    stool(m, (0.6, 0, -0.05), rgb=(0.16, 0.3, 0.4))
    stool(m, (0.05, 0, 0.55))


@prop("toilet_squat", "집 안", "바닥", False, "도면", "쪼그려 앉는 변기와 물통. 단면도 설명에 앉는 변기와 쪼그리는 변기가 다 있다고 적힘")
def _(m):
    m.box("tile_white", (0.9, 0.16, 1.0), (0, 0.08, 0), 0.006)
    m.color(0.82, 0.82, 0.78)
    a = np.linspace(0, TAU, 33)
    def loop(w, l, y):
        return np.c_[np.sin(a) * w, np.full(33, y), np.cos(a) * l * (1 + 0.08 * np.sin(a) ** 2)]
    m.grid("glass", [loop(0.17, 0.3, 0.162), loop(0.165, 0.295, 0.178), loop(0.11, 0.24, 0.178), loop(0.095, 0.22, 0.17)], double=True)
    m.color(0.3, 0.26, 0.2)
    m.grid("glass", [loop(0.095, 0.22, 0.17), loop(0.05, 0.12, 0.1635), loop(0.001, 0.001, 0.163)])
    m.color(0.82, 0.82, 0.78)
    for s in (-1, 1):
        for k in range(5):
            m.box("plain", (0.09, 0.014, 0.014), (s * 0.215, 0.166, -0.08 + k * 0.035), 0.002)
    m.color()
    with m.at((0.32, 0.16, -0.32)):
        m.color(0.2, 0.34, 0.45)
        m.lathe("plain", [(0, 0.004), (0.1, 0), (0.125, 0.24), (0.132, 0.24), (0.132, 0.252), (0.12, 0.252), (0.097, 0.012), (0, 0.012)], 22)
        m.color(0.03, 0.04, 0.04)
        m.lathe("glass", [(0.116, 0.2), (0, 0.2)], 20)
        m.color(0.55, 0.16, 0.14)
        m.lathe("plain", [(0, 0), (0.05, 0), (0.06, 0.09), (0.056, 0.09), (0, 0.006)], 16, (0.02, 0.19, 0))
        m.color()


# --- 작은 공장 ---------------------------------------------------------------
@prop("bench_candy", "공장", "바닥", True, "사진", "사탕을 싸는 작업대. 쟁반, 포장지, 비닐 자루, 상자. fl_cba328dd")
def _(m):
    folding_table(m, 1.4, 0.62, 0.74)
    for x in (-0.42, 0.12):
        tray(m, (x, 0.741, 0.06), 0.42, 0.36)
        bits(m, V(x, 0.748, 0.06), 0.38, 0.32, 130, 0.023, [(0.42, 0.12, 0.05), (0.5, 0.18, 0.07), (0.34, 0.09, 0.05)], stack=0.05)
    bits(m, V(-0.12, 0.742, -0.2), 0.7, 0.22, 170, 0.034, [(0.72, 0.6, 0.6), (0.74, 0.7, 0.66), (0.7, 0.48, 0.5)], "cloth", 0.09)
    m.color(0.74, 0.62, 0.62)
    with m.at((0.3, 0.74, -0.18)):
        heap(m, V(0, 0, 0), 0.125, 0.3, rough=0.12)
        m.color(0.85, 0.85, 0.85)
        m.lathe("clear", [(0.13, 0), (0.15, 0.1), (0.14, 0.3), (0.07, 0.38), (0.1, 0.45)], 14)
        m.color()
    carton(m, 0.42, 0.32, 0.3, (0.56, 0.74, -0.05), -28)
    m.color(0.74, 0.73, 0.68)
    for x, z, t in ((0.4, 0.22, 12), (0.24, 0.25, -24)):
        with m.at((x, 0.743, z), (0, t, 0)):
            m.box("cloth", (0.21, 0.004, 0.15), (0, 0, 0), 0)
    m.color()
    wood_stool(m, (-0.45, 0, 0.55))
    wood_stool(m, (0.15, 0, 0.56))
    basin(m, V(0.62, 0, 0.42), 0.2, 0.17, (0.2, 0.16, 0.42))
    bits(m, V(0, 0, 0.35), 1.7, 1.0, 40, 0.035, [(0.7, 0.6, 0.6), (0.66, 0.65, 0.6)], "cloth", 0.0)


@prop("bench_dumpling", "공장", "벽 앞", True, "사진", "흰 작업대와 나무 등받이 의자, 소를 담은 대야, 저울. fl_29e947bf")
def _(m):
    w = 1.7
    m.box("veneer", (w, 0.75, 0.03), (0, 0.72, 0.02), 0.004)
    m.box("veneer", (w, 0.035, 0.32), (0, 0.44, 0.19), 0.006)
    for x in (-w / 2 + 0.05, w / 2 - 0.05):
        m.box("wood", (0.04, 0.43, 0.3), (x, 0.215, 0.18), 0.004)
    with m.at((0, 0, 0.78)):
        m.box("formica", (w - 0.1, 0.03, 0.7), (0, 0.725, 0), 0.004)
        m.box("wood", (w - 0.09, 0.05, 0.69), (0, 0.69, 0), 0.003)
        for x in (-w / 2 + 0.12, w / 2 - 0.12):
            for z in (-0.29, 0.29):
                m.box("wood", (0.05, 0.67, 0.05), (x, 0.335, z), 0.004)
        y = 0.741
        pink = (0.60, 0.40, 0.34)
        basin(m, V(0.2, y, -0.08), 0.15, 0.07, fill=pink, metal=True)
        basin(m, V(0.58, y, 0.05), 0.16, 0.08, fill=pink, metal=True)
        m.color(0.66, 0.65, 0.6)
        for x, z, t in ((0.36, 0.2, 10), (-0.05, 0.18, -16), (0.0, -0.22, 5)):
            with m.at((x, y + 0.004, z), (0, t, 0)):
                u, v = np.meshgrid(np.linspace(-1, 1, 11), np.linspace(-1, 1, 9))
                m.grid("cloth", np.dstack([-u * 0.19, 0.012 * np.abs(np.sin(u * 5 + v * 3 + t)) + 0.003, v * 0.13]), double=False)
        m.color(0.62, 0.12, 0.08)  # 저울
        with m.at((-0.38, y, 0.0)):
            m.box("plain", (0.2, 0.1, 0.18), (0, 0.05, 0), 0.02)
            m.color(0.75, 0.74, 0.68)
            m.box("plain", (0.12, 0.06, 0.002), (0, 0.05, 0.091), 0)
            m.color()
            m.tube("steel", [(0, 0.1, 0), (0, 0.125, 0)], 0.03, 10)
            tray(m, (0, 0.125, 0), 0.36, 0.28)
            m.color(0.72, 0.68, 0.6)
            for k in range(26):
                x, z = m.rng.uniform(-0.15, 0.15), m.rng.uniform(-0.11, 0.11)
                with m.at((x, 0.137, z), (0, m.rng.uniform(0, 360), 0)):
                    m.tube("cloth", [(-0.02, 0, 0), (-0.01, 0.006, 0.003), (0.01, 0.006, 0.003), (0.02, 0, 0)], [0.003, 0.012, 0.012, 0.003], 7)
        m.color()
    stool(m, (-0.4, 0, 1.36), rgb=(0.1, 0.1, 0.1))
    stool(m, (0.3, 0, 1.38), rgb=(0.1, 0.1, 0.1))


@prop("cold_store", "공장", "벽 앞", True, "사진", "검은 문에 긴 쇠 손잡이가 달린 업소용 냉장고. fl_29e947bf 왼쪽. 치수는 추정")
def _(m):
    w, h, d = 1.5, 2.0, 0.72
    m.box("steel", (w, h, d - 0.05), (0, h / 2 + 0.05, (d - 0.05) / 2), 0.008)
    m.box("iron", (w - 0.08, 0.06, d - 0.12), (0, 0.03, d / 2 - 0.03), 0.002)
    for i in range(2):
        for j in range(2):
            x, y0, hh = -w / 4 + i * w / 2, 0.1 + j * 0.98, 0.93
            m.color(0.05, 0.05, 0.05)  # 문틀과 문 사이의 고무
            m.box("rubber", (w / 2 - 0.03, hh + 0.01, 0.03), (x, y0 + hh / 2, d - 0.035), 0.004)
            m.color()
            m.box("paint_black", (w / 2 - 0.04, hh, 0.045), (x, y0 + hh / 2, d - 0.0125), 0.012)
            for a in (y0 + 0.03, y0 + hh - 0.03):
                m.box("steel", (w / 2 - 0.04, 0.045, 0.008), (x, a, d + 0.012), 0.002)
            hx = x + (w / 4 - 0.06) * (1 if i == 0 else -1)
            m.box("chrome", (0.03, hh - 0.12, 0.012), (hx, y0 + hh / 2, d + 0.03), 0.004)
            for y in (y0 + 0.16, y0 + hh - 0.16):
                m.box("chrome", (0.075, 0.05, 0.03), (hx, y, d + 0.022), 0.006)
                m.box("chrome", (0.05, 0.075, 0.018), (x - (w / 4 - 0.035) * (1 if i == 0 else -1), y, d + 0.016), 0.004)
            m.tube("chrome", fillet([(hx, y0 + hh * 0.46, d + 0.03), (hx, y0 + hh * 0.46, d + 0.075), (hx, y0 + hh * 0.66, d + 0.075)], 0.02), 0.01, 8)
    with m.at((-0.2, h + 0.05, 0.32)):
        bag(m, 0.26, 0.2, (0.66, 0.66, 0.64))
    carton(m, 0.44, 0.24, 0.36, (0.38, h + 0.05, 0.36), 6)


@prop("sack_stack", "공장", "벽 앞", True, "사진", "쌓아 올린 밀가루 자루. fl_29e947bf")
def _(m):
    for k in range(6):
        sack(m, (m.rng.uniform(-0.02, 0.02), k * 0.145, 0.24 + m.rng.uniform(-0.02, 0.02)), 0.76, 0.46, 0.19, m.rng.uniform(-4, 4))
    with m.at((0.56, 0, 0.22), (0, 20, 0)):  # 세워 둔 반쯤 찬 자루
        u, v = np.meshgrid(np.linspace(0, TAU, 25), np.linspace(0, 1, 13))
        k = m.rng.uniform(0, 6)
        r = 0.15 * (1 + 0.12 * np.sin(v * 3.0)) * np.where(v > 0.8, 1 - (v - 0.8) * 1.5, 1) * (1 + 0.05 * np.sin(5 * u + 6 * v + k))
        r[0] *= 0.85
        m.grid("sack", np.dstack([np.cos(u) * r * 1.15, v * 0.6, np.sin(u) * r]))


@prop("crates_basins", "공장", "바닥", True, "사진", "빨간 플라스틱 바구니와 파란 대야에 담은 새우와 고기. fl_29e947bf 바닥")
def _(m):
    def crate(at, turn):
        with m.at(at, (0, turn, 0)):
            w, d, h = 0.54, 0.38, 0.17
            m.color(0.55, 0.07, 0.05)
            m.box("plain", (w, 0.012, d), (0, 0.008, 0), 0.002)
            for s in (-1, 1):
                for y in (0.015, 0.06, 0.105, 0.155):
                    m.box("plain", (w, 0.022, 0.01), (0, y, s * d / 2), 0.002)
                    m.box("plain", (0.01, 0.022, d), (s * w / 2, y, 0), 0.002)
                for x in np.linspace(-w / 2, w / 2, 10):
                    m.box("plain", (0.012, h, 0.012), (x, h / 2, s * d / 2), 0.001)
                for z in np.linspace(-d / 2, d / 2, 7):
                    m.box("plain", (0.012, h, 0.012), (s * w / 2, h / 2, z), 0.001)
                m.box("plain", (w + 0.03, 0.014, 0.03), (0, h, s * d / 2), 0.004)
                m.box("plain", (0.03, 0.014, d + 0.03), (s * w / 2, h, 0), 0.004)
            m.color(0.55, 0.32, 0.24)
            u, v = np.meshgrid(np.linspace(-1, 1, 25), np.linspace(-1, 1, 19))
            b = m.rng.random(u.shape)
            m.grid("cloth", np.dstack([-u * w * 0.485, 0.11 + 0.035 * (1 - u ** 2) + 0.03 * b, v * d * 0.48]), double=False, shade=0.65 + 0.35 * b)
            m.color()
    crate((-0.3, 0, -0.16), 5)
    crate((-0.28, 0.172, -0.17), -3)
    crate((0.32, 0, -0.2), -8)
    basin(m, V(-0.42, 0, 0.3), 0.23, 0.17, (0.2, 0.19, 0.46))
    m.color(0.05, 0.06, 0.06)
    m.lathe("glass", [(0.2, 0.11), (0, 0.11)], 24, (-0.42, 0, 0.3))
    m.color()
    basin(m, V(0.24, 0, 0.26), 0.23, 0.17, (0.2, 0.19, 0.46), (0.5, 0.26, 0.16))


@prop("switchboard", "공장", "벽", False, "사진", "검은 배전함에 흰 스위치 줄. fl_29e947bf 오른쪽 위. 치수는 추정", 1.75)
def _(m):
    w, h = 0.9, 0.62
    m.color(0.05, 0.05, 0.052)
    m.box("plain", (w, h, 0.07), (0, h / 2, 0.035), 0.004)
    m.box("plain", (0.27, h - 0.04, 0.012), (-w / 2 + 0.15, h / 2, 0.072), 0.003)
    m.box("plain", (w - 0.33, 0.32, 0.012), (0.13, h - 0.18, 0.072), 0.003)
    m.color(0.72, 0.71, 0.64)
    for j in range(2):
        for i in range(4):
            x, y = -0.07 + i * 0.125, 0.07 + j * 0.115
            m.box("plain", (0.112, 0.105, 0.014), (x, y, 0.076), 0.003)
            m.color(0.6, 0.58, 0.5)
            m.box("plain", (0.018, 0.028, 0.012), (x, y, 0.087), 0.003)
            m.color(0.72, 0.71, 0.64)
    m.box("plain", (0.085, 0.085, 0.012), (-0.35, 0.5, 0.084), 0.003)
    for k in range(3):
        with m.at((-0.4 + k * 0.095, 0.1, 0.078), (90, 0, 0)):
            m.lathe("plain", [(0.032, 0), (0.03, 0.02), (0.012, 0.024), (0.012, 0.03), (0, 0.03)], 16)
    m.color(0.03, 0.03, 0.03)
    for x, z in ((-0.362, 0.001), (-0.338, 0.001), (-0.35, 0.001)):
        m.box("plain", (0.006, 0.014, 0.002), (x, 0.488 if x != -0.35 else 0.515, 0.0905), 0)
    m.color()
    wire(m, sag((-0.35, 0.48, 0.1), (0.36, 0.12, 0.1), 0.05, 10), 0.005, tone=0.5)
    for x in (-0.3, -0.2, 0.1, 0.14, 0.3):
        m.tube("zinc", [(x, h, 0.03), (x, h + 0.5, 0.03)], 0.011, 8)


@prop("noodle_machine", "공장", "바닥", True, "도면", "국수 뽑는 기계와 말리는 막대. 단면도의 제면 공장. 기계 모양은 추정")
def _(m):
    for s in (-1, 1):
        m.box("paint_green", (0.07, 0.95, 0.5), (s * 0.32, 0.475, 0), 0.01)
        m.box("paint_green", (0.12, 0.05, 0.62), (s * 0.32, 0.025, 0), 0.008)
    for y, z, r in ((0.8, -0.075, 0.07), (0.8, 0.08, 0.07), (0.5, 0.0, 0.05)):
        m.tube("steel", [(-0.29, y, z), (0.29, y, z)], r, 22)
    m.box("paint_green", (0.58, 0.02, 0.36), (0, 0.95, -0.26), 0.004)
    m.color(0.7, 0.62, 0.42)
    u, v = np.meshgrid(np.linspace(-0.24, 0.24, 7), np.linspace(0, 1, 13))
    m.grid("cloth", np.dstack([u, 0.962 - 0.11 * v ** 3, -0.42 + v * 0.42]), thick=0.006)
    for x in np.linspace(-0.23, 0.23, 58):
        z = 0.1 + m.rng.uniform(-0.004, 0.004)
        m.tube("cloth", [(x, 0.72, 0.01), (x, 0.6, 0.08), (x + m.rng.uniform(-0.01, 0.01), 0.46, 0.2), (x + m.rng.uniform(-0.02, 0.02), 0.27, 0.27 + z)], 0.0022, 3, False)
    m.color()
    m.box("wood", (0.6, 0.03, 0.36), (0, 0.25, 0.38), 0.004)
    m.color(0.7, 0.62, 0.42)
    for k in range(90):
        a, x, zz = m.rng.uniform(0, TAU), m.rng.uniform(-0.2, 0.2), 0.38 + m.rng.uniform(-0.1, 0.1)
        m.tube("cloth", [V(x + np.cos(a + t) * 0.05, 0.268 + m.rng.uniform(0, 0.035), zz + np.sin(a + t) * 0.045) for t in np.linspace(0, 4, 7)], 0.0022, 3, False)
    m.color()
    with m.at((0.44, 0.55, 0), (0, 0, 90)):  # 피대 바퀴
        m.lathe("iron", [(0.04, -0.03), (0.04, 0.03), (0.03, 0.03)], 12)
        m.lathe("iron", [(0.2, -0.03), (0.225, -0.03), (0.225, 0.03), (0.2, 0.03), (0.2, -0.03)], 30)
        for k in range(5):
            a = k * TAU / 5
            m.tube("iron", [(np.cos(a) * 0.035, 0, np.sin(a) * 0.035), (np.cos(a) * 0.205, 0, np.sin(a) * 0.205)], 0.012, 6)
    m.box("paint_blue", (0.2, 0.2, 0.28), (0.44, 0.12, -0.02), 0.03)
    m.color(0.04, 0.04, 0.04)
    for s in (-1, 1):
        m.box("rubber", (0.045, 0.36, 0.005), (0.44, 0.35, s * 0.14), 0)
    m.color()
    m.box("paint_green", (0.66, 0.06, 0.4), (0, 0.3, 0), 0.004)


@prop("noodle_rack", "공장", "벽 앞", True, "도면", "막대에 걸어 말리는 국수. 단면도의 제면 공장. 모양은 추정")
def _(m):
    for s in (-1, 1):
        for z in (0.05, 0.55):
            m.box("wood", (0.04, 1.7, 0.04), (s * 0.5, 0.85, z), 0.003)
        for y in (0.85, 1.65):
            m.box("wood", (0.04, 0.05, 0.56), (s * 0.5, y, 0.3), 0.003)
    for y in (0.88, 1.68):
        for z in (0.1, 0.2, 0.3, 0.4, 0.5):
            m.color(0.5, 0.42, 0.25)
            m.tube("plain", [(-0.55, y, z), (0.55, y, z)], 0.009, 6)
            m.color(0.72, 0.65, 0.46)
            for x in np.linspace(-0.43, 0.43, 34):
                L, j = 0.6 + m.rng.uniform(-0.05, 0.05), m.rng.uniform(-0.006, 0.006)
                m.tube("cloth", [(x + j, y - L, z - 0.016), (x, y - 0.02, z - 0.012), (x, y + 0.011, z), (x, y - 0.02, z + 0.012), (x - j, y - L, z + 0.016)], 0.0024, 3, False)
            m.color()


@prop("press_plastic", "공장", "바닥", True, "도면", "플라스틱 부품 찍는 기계와 부품 상자. 단면도의 장난감 부품 공장. 기계 모양은 추정")
def _(m):
    m.box("paint_green", (1.5, 0.55, 0.42), (0, 0.3, 0), 0.015)
    m.box("iron", (1.56, 0.06, 0.48), (0, 0.03, 0), 0.004)
    for x in (-0.62, -0.28, 0.02):
        m.box("paint_green", (0.09, 0.44, 0.4), (x, 0.8, 0), 0.01)
    for y in (0.67, 0.93):
        for z in (-0.14, 0.14):
            m.tube("chrome", [(-0.66, y, z), (0.06, y, z)], 0.02, 12)
    m.box("steel", (0.12, 0.24, 0.22), (-0.17, 0.8, 0), 0.006)
    m.box("steel", (0.09, 0.24, 0.22), (-0.065, 0.8, 0), 0.006)
    m.tube("steel", [(0.06, 0.8, 0), (0.52, 0.8, 0)], 0.075, 18)
    for x in (0.14, 0.26, 0.38):
        m.tube("iron", [(x, 0.8, 0), (x + 0.05, 0.8, 0)], 0.088, 18)
    m.tube("paint_green", [(0.52, 0.8, 0), (0.74, 0.8, 0)], 0.1, 18)
    m.lathe("steel", [(0.03, 0.86), (0.035, 0.98), (0.15, 1.2), (0.15, 1.27), (0.145, 1.27), (0.145, 1.2), (0.03, 0.98)], 22, (0.46, 0, 0))
    m.color(0.6, 0.12, 0.1)
    heap(m, V(0.46, 1.17, 0), 0.135, 0.06, "plain", 0.3)
    m.color()
    m.box("paint_cream", (0.3, 0.34, 0.12), (0.5, 0.36, 0.27), 0.008)
    for k in range(6):
        m.color(*[(0.55, 0.1, 0.08), (0.12, 0.35, 0.16), (0.1, 0.1, 0.1)][k % 3])
        with m.at((0.42 + (k % 3) * 0.08, 0.44 - (k // 3) * 0.09, 0.332), (90, 0, 0)):
            m.lathe("plain", [(0.018, 0), (0.017, 0.012), (0, 0.014)], 12)
    m.color()
    for k in range(3):
        wire(m, sag((0.12 + k * 0.12, 0.86, 0.06), (0.4 + k * 0.05, 0.52, 0.26), 0.1), 0.006)
    carton(m, 0.46, 0.3, 0.36, (-0.3, 0, 0.46), 3, True, False)
    bits(m, V(-0.3, 0.17, 0.46), 0.42, 0.32, 140, 0.038, [(0.55, 0.1, 0.08), (0.7, 0.55, 0.12), (0.14, 0.3, 0.5), (0.14, 0.42, 0.22)], stack=0.12)


@prop("boiler", "공장", "바닥", True, "도면", "큰 보일러 통과 굵은 관. 단면도의 방적 공장 옆. 크기는 추정")
def _(m):
    m.lathe("rust", [(0.25, 0.25), (0.42, 0.3), (0.45, 0.4), (0.45, 1.55), (0.38, 1.72), (0.2, 1.82), (0, 1.84)], 30, (-0.4, 0, 0))
    m.lathe("iron", [(0.0, 0.3), (0.25, 0.32), (0.42, 0.42), (0.5, 0.62), (0.5, 1.12), (0.42, 1.32), (0.25, 1.43), (0, 1.45)], 30, (0.62, 0, 0))
    for c, r, ys in ((-0.4, 0.452, (0.45, 0.98, 1.5)), (0.62, 0.502, (0.66, 1.08))):
        for y in ys:
            m.lathe("iron", [(r - 0.004, y - 0.03), (r + 0.012, y - 0.025), (r + 0.012, y + 0.025), (r - 0.004, y + 0.03)], 30, (c, 0, 0))
            for a in np.linspace(0, TAU, 21)[:-1]:
                m.tube("iron", [(c + np.cos(a) * r, y, np.sin(a) * r), (c + np.cos(a) * (r + 0.022), y, np.sin(a) * (r + 0.022))], 0.009, 5)
        for a in (0.8, 2.4, 3.9, 5.5):
            m.box("iron", (0.07, 0.42, 0.07), (c + np.cos(a) * r * 0.72, 0.21, np.sin(a) * r * 0.72), 0.004)
    m.tube("rust", fillet([(-0.4, 1.8, 0), (-0.4, 2.2, 0), (0.62, 2.2, 0), (0.62, 1.4, 0)], 0.14, 6), 0.065, 14)
    m.tube("zinc", fillet([(0.62, 1.42, -0.2), (0.62, 1.95, -0.2), (1.15, 1.95, -0.2), (1.15, 0.0, -0.2)], 0.1, 5), 0.04, 12)
    for x, y in ((-0.4, 2.02), (0.62, 1.6)):
        m.tube("iron", [(x, y - 0.03, 0), (x, y - 0.01, 0), (x, y + 0.01, 0), (x, y + 0.03, 0)], 0.09, 16)
    with m.at((-0.4, 1.2, 0.45), (90, 0, 0)):
        m.lathe("chrome", [(0.02, 0), (0.02, 0.04), (0.07, 0.045), (0.07, 0.075), (0.062, 0.078)], 20)
        m.color(0.75, 0.74, 0.68)
        m.lathe("plain", [(0.062, 0.07), (0, 0.07)], 20)
        m.color()
    with m.at((0.62, 0.62, 0.5), (90, 0, 0)):
        m.lathe("iron", [(0, -0.02), (0.16, -0.02), (0.16, 0.03), (0.12, 0.05), (0, 0.055)], 22)
    m.tube("paint_red", [V(-0.4 + np.cos(a) * 0.08, 0.7 + np.sin(a) * 0.08, 0.54) for a in np.linspace(0, TAU, 21)], 0.008, 6, False)
    m.tube("steel", [(-0.4, 0.7, 0.44), (-0.4, 0.7, 0.55)], 0.012, 8)
    m.tube("paint_red", [(-0.48, 0.7, 0.54), (-0.32, 0.7, 0.54)], 0.006, 5)


@prop("tray_rack", "공장", "벽 앞", True, "도면", "빵과 과자를 식히는 쟁반 선반. 단면도의 빵집. 빵 모양은 추정")
def _(m):
    w, d, h = 0.7, 0.5, 1.75
    for x in (-w / 2, w / 2):
        for z in (0.03, d):
            m.bar("steel", (x, 0.08, z), (x, h, z), 0.025)
            with m.at((x, 0.035, z), (0, 0, 90)):
                m.color(0.05, 0.05, 0.05)
                m.lathe("rubber", [(0, -0.012), (0.035, -0.012), (0.035, 0.012), (0, 0.012)], 14)
                m.color()
    for k in range(8):
        y = 0.22 + k * 0.2
        for x in (-w / 2, w / 2):
            m.bar("steel", (x, y, 0.03), (x, y, d), 0.014)
        tray(m, (0, y + 0.005, d / 2 + 0.015), w - 0.05, d - 0.02, "steel")
        if k in (2, 6):
            continue
        for i in range(5):
            for j in range(3):
                m.color(*(np.array((0.42, 0.24, 0.1) if k % 3 else (0.7, 0.67, 0.6)) * m.rng.uniform(0.85, 1.1)))
                m.lathe("cloth", [(0.05, 0), (0.055, 0.015), (0.045, 0.036), (0.02, 0.046), (0, 0.047)], 14, (-0.25 + i * 0.125, y + 0.012, 0.11 + j * 0.145))
        m.color()


# --- 가게 ------------------------------------------------------------------
@prop("dentist_chair", "가게", "바닥", True, "사진", "치과 의자. GW19655. 크림색 몸통과 검은 방석. 치수는 추정")
def _(m):
    cream = (0.68, 0.6, 0.42)
    m.color(0.06, 0.06, 0.06)
    m.lathe("plain", [(0, 0), (0.3, 0), (0.3, 0.025), (0.26, 0.045), (0, 0.05)], 30)
    m.color(*cream)
    m.lathe("plain", [(0.18, 0.045), (0.16, 0.09), (0.12, 0.14), (0.12, 0.3), (0, 0.3)], 26)
    m.box("plain", (0.36, 0.3, 0.42), (0, 0.38, 0.02), 0.05)
    m.box("plain", (0.46, 0.06, 0.48), (0, 0.53, 0.03), 0.02)
    m.color(0.045, 0.045, 0.045)
    m.box("plain", (0.44, 0.09, 0.46), (0, 0.6, 0.04), 0.035)
    with m.at((0, 0.64, -0.2), (-14, 0, 0)):
        m.box("plain", (0.4, 0.5, 0.08), (0, 0.26, 0), 0.035)
        m.color(*cream)
        m.box("plain", (0.42, 0.54, 0.04), (0, 0.26, -0.05), 0.015)
        m.color()
        for s in (-1, 1):
            m.tube("chrome", [(s * 0.04, 0.48, -0.05), (s * 0.04, 0.68, -0.05)], 0.009, 8)
        m.color(0.045, 0.045, 0.045)
        for s in (-1, 1):
            with m.at((s * 0.065, 0.68, -0.01), (0, s * -18, 0)):
                m.box("plain", (0.12, 0.13, 0.05), (0, 0, 0), 0.022)
    m.color()
    for s in (-1, 1):
        m.tube("chrome", fillet([(s * 0.24, 0.52, -0.16), (s * 0.27, 0.8, -0.18), (s * 0.27, 0.8, 0.2), (s * 0.25, 0.56, 0.22)], 0.05), 0.012, 8)
        m.color(*cream)
        m.box("plain", (0.055, 0.03, 0.34), (s * 0.27, 0.82, 0.0), 0.012)
        m.color()
    with m.at((0, 0.5, 0.26), (34, 0, 0)):
        m.color(*cream)
        m.box("plain", (0.32, 0.05, 0.4), (0, -0.04, 0.2), 0.015)
        m.color(0.045, 0.045, 0.045)
        m.box("plain", (0.28, 0.02, 0.36), (0, -0.01, 0.2), 0.008)
        m.color(*cream)
        m.box("plain", (0.36, 0.03, 0.16), (0, -0.06, 0.44), 0.01)
        m.color()
        for k in range(5):
            m.box("chrome", (0.32, 0.006, 0.008), (0, -0.042, 0.39 + k * 0.025), 0.001)


@prop("dentist_unit", "가게", "바닥", True, "사진", "치과 기구대. 흰 기둥, 기구 쟁반, 굽은 팔의 조명, 수건. GW19655. 치수는 추정")
def _(m):
    m.color(0.72, 0.7, 0.62)
    m.box("plain", (0.32, 0.86, 0.3), (0, 0.43, 0), 0.025)
    m.box("plain", (0.86, 0.09, 0.36), (-0.24, 0.89, 0.02), 0.02)
    m.color(0.06, 0.06, 0.06)
    m.box("plain", (0.34, 0.04, 0.32), (0, 0.02, 0), 0.006)
    m.color()
    tray(m, (-0.42, 0.935, 0.02), 0.3, 0.24)
    for k in range(8):
        x = -0.52 + k * 0.026
        m.tube("chrome", [(x, 0.95, -0.07), (x + m.rng.uniform(-0.01, 0.01), 0.952, 0.06), (x, 0.956, 0.085)], [0.0035, 0.0028, 0.001], 6)
    basin(m, V(0.02, 0.935, 0.03), 0.1, 0.05, metal=True)
    m.tube("chrome", fillet([(0.1, 0.93, -0.08), (0.1, 1.12, -0.08), (0.04, 1.12, 0.0), (0.04, 1.06, 0.01)], 0.03), 0.006, 8)
    m.color(0.72, 0.7, 0.62)
    m.tube("plain", [(-0.02, 0.9, -0.12), (-0.02, 1.72, -0.12)], 0.022, 12)
    m.tube("plain", fillet([(-0.02, 1.7, -0.12), (-0.3, 1.88, -0.04), (-0.66, 1.62, 0.1)], 0.05), 0.016, 10)
    with m.at((-0.7, 1.56, 0.12), (30, 0, 24)):
        m.lathe("plain", [(0, 0.08), (0.05, 0.075), (0.12, 0.03), (0.14, -0.02), (0.135, -0.02), (0.11, 0.025)], 24)
        m.color()
        m.lathe("bulb", [(0.05, -0.005), (0.03, -0.018), (0, -0.022)], 16)
    m.color(0.05, 0.05, 0.05)
    with m.at((0.05, 1.45, -0.1), (90, 0, 0)):  # 줄로 돌리는 드릴
        m.lathe("plain", [(0.03, 0), (0.05, 0.005), (0.05, 0.02), (0.03, 0.03), (0, 0.03)], 18)
    m.tube("plain", [(0.05, 1.45, -0.06), (-0.08, 1.3, 0.06), (-0.2, 1.05, 0.12)], 0.007, 6)
    m.color()
    m.tube("chrome", [(-0.2, 1.05, 0.12), (-0.24, 0.98, 0.14)], 0.009, 8)
    m.tube("chrome", [(0.17, 0.74, -0.08), (0.21, 0.74, -0.08), (0.21, 0.74, 0.1), (0.17, 0.74, 0.1)], 0.005, 6)
    cloth_drape(m, 0.16, 0.44, (0.218, 0.745, 0.01), (0.72, 0.71, 0.68), folds=18, amp=0.012, turn=90)


@prop("denture_case", "가게", "벽 앞", True, "도면", "틀니를 늘어놓은 진열장. 단면도 설명에 치과 진열창에 틀니가 늘어서 있다고 적힘. 가구 모양은 추정")
def _(m):
    w, h, d = 0.9, 1.5, 0.36
    m.box("veneer", (w, 0.62, d), (0, 0.31, d / 2), 0.006)
    for s in (-1, 1):
        m.box("veneer", (w / 2 - 0.02, 0.54, 0.014), (s * w / 4, 0.31, d + 0.006), 0.004)
        for z in (0.015, d - 0.015):
            m.bar("chrome", (s * (w / 2 - 0.012), 0.62, z), (s * (w / 2 - 0.012), h, z), 0.016)
    m.box("veneer", (w, 0.03, d), (0, h, d / 2), 0.004)
    m.color(0.62, 0.64, 0.6)
    m.box("plain", (w - 0.02, h - 0.62, 0.008), (0, (h + 0.62) / 2, 0.01), 0)
    for y in (0.635, 0.93, 1.21):
        m.color(0.52, 0.12, 0.12)
        m.box("cloth", (w - 0.04, 0.012, d - 0.04), (0, y, d / 2), 0.002)
        for i in range(5):
            for j in range(2):
                denture(m, (-0.34 + i * 0.17, y + 0.008, 0.11 + j * 0.13), m.rng.uniform(-14, 14))
    m.color(0.8, 0.9, 0.88)
    m.box("clear", (w - 0.03, h - 0.64, 0.004), (0, (h + 0.62) / 2, d - 0.005), 0)
    m.color()
    m.tube("tube", [(-w / 2 + 0.06, h - 0.035, 0.05), (w / 2 - 0.06, h - 0.035, 0.05)], 0.008, 8)


def denture(m, at, turn):
    with m.at(at, (0, turn, 0)):
        arch = [V(np.sin(a) * 0.03, 0.01, np.cos(a) * 0.034 - 0.006) for a in np.linspace(-1.9, 1.9, 13)]
        for y, s in ((0.008, 1), (0.036, -1)):
            m.color(0.66, 0.24, 0.24)
            m.tube("plain", [p + V(0, y - 0.01, 0) for p in arch], 0.008, 7)
            m.color(0.78, 0.75, 0.64)
            for p in arch:
                m.box("plain", (0.0068, 0.011, 0.0068), p + V(0, y - 0.01 + s * 0.0085, 0), 0)
        m.color()


@prop("counter_glass", "가게", "바닥", True, "도면", "유리 진열대에 든 담배와 과자. 단면도의 골목 가게. 모양은 추정")
def _(m):
    w, h, d = 1.2, 0.92, 0.45
    m.box("wood", (w, 0.24, d), (0, 0.12, 0), 0.005)
    for x in (-w / 2 + 0.012, w / 2 - 0.012):
        for z in (-d / 2 + 0.012, d / 2 - 0.012):
            m.bar("steel", (x, 0.24, z), (x, h, z), 0.02)
    for y in (h, 0.58):
        for s in (-1, 1):
            m.bar("steel", (-w / 2, y, s * (d / 2 - 0.01)), (w / 2, y, s * (d / 2 - 0.01)), 0.018)
            m.bar("steel", (s * (w / 2 - 0.01), y, -d / 2), (s * (w / 2 - 0.01), y, d / 2), 0.018)
    m.box("wood", (w - 0.04, 0.012, d - 0.04), (0, 0.58, 0), 0.001)
    for y in (0.25, 0.59):
        for row in range(2):
            shelf_goods(m, -w / 2 + 0.04, w / 2 - 0.04, y, -0.09 + row * 0.19, 0.24, ("box", "box", "tin"), 0.1)
    m.color(0.75, 0.86, 0.84)
    m.box("clear", (w - 0.03, h - 0.27, 0.004), (0, (h + 0.25) / 2, d / 2 - 0.004), 0)
    m.box("clear", (w, 0.006, d), (0, h + 0.012, 0), 0.001)
    for s in (-1, 1):
        m.box("clear", (0.004, h - 0.27, d - 0.03), (s * (w / 2 - 0.004), (h + 0.25) / 2, 0), 0)
    m.color()
    for k in range(5):
        jar(m, (-0.48 + k * 0.17, h + 0.016, -0.06), ["jar_a", "jar_b", "jar_c"][k % 3], 0.07, 0.24, [(0.35, 0.16, 0.08), (0.12, 0.08, 0.06), (0.6, 0.5, 0.3), (0.5, 0.12, 0.08), (0.4, 0.25, 0.1)][k], m.rng.uniform(0.45, 0.85))
    m.color(0.1, 0.1, 0.1)  # 주판
    with m.at((0.42, h + 0.02, 0.05), (0, 18, 0)):
        for s in (-1, 1):
            m.box("plain", (0.26, 0.018, 0.012), (0, 0.009, s * 0.06), 0.002)
            m.box("plain", (0.012, 0.018, 0.13), (s * 0.125, 0.009, 0), 0.002)
        for k in range(11):
            x = -0.105 + k * 0.021
            m.tube("plain", [(x, 0.009, -0.06), (x, 0.009, 0.06)], 0.0012, 4)
            for z in (-0.045, -0.034, 0.0, 0.012, 0.024, 0.036):
                m.tube("plain", [(x, 0.009, z - 0.005), (x, 0.009, z), (x, 0.009, z + 0.005)], [0.004, 0.0088, 0.004], 7)
    m.color()


@prop("shop_shelves", "가게", "벽 앞", True, "도면", "깡통, 병, 상자가 가득한 가게 선반. 단면도의 골목 가게. 상표는 지어냄")
def _(m):
    w, h, d = 1.5, 2.1, 0.32
    for x in (-w / 2, 0, w / 2):
        m.box("wood", (0.025, h, d), (x, h / 2, d / 2), 0.002)
    m.box("wood", (w, h, 0.008), (0, h / 2, 0.006), 0)
    for k in range(6):
        y = 0.08 + k * 0.38
        m.box("wood", (w, 0.02, d), (0, y, d / 2), 0.002)
        if k < 5:
            for x0, x1 in ((-w / 2 + 0.02, -0.02), (0.02, w / 2 - 0.02)):
                kinds = ("tin", "tin", "box", "box", "bottle", "jar")
                shelf_goods(m, x0, x1, y + 0.01, 0.1, 0.35, kinds, 0.1)
                shelf_goods(m, x0, x1, y + 0.01, 0.23, 0.26, kinds, 0.08)
    carton(m, 0.5, 0.3, 0.3, (-0.4, h - 0.1, 0.16), 3)
    carton(m, 0.42, 0.26, 0.3, (0.25, h - 0.1, 0.16), -4)


@prop("medicine_drawers", "가게", "벽 앞", True, "도면", "약재 서랍장과 약 단지. 단면도의 서랍이 가득한 방. 약재 이름은 글자 대신 종이 조각으로만 나타냄")
def _(m):
    w, h, d, nx, ny = 1.4, 1.5, 0.34, 8, 9
    m.box("wood", (w, h, d), (0, h / 2 + 0.05, d / 2), 0.005)
    m.box("wood", (w - 0.06, 0.05, d - 0.05), (0, 0.025, d / 2), 0.002)
    cw, ch = (w - 0.04) / nx, (h - 0.04) / ny
    for i in range(nx):
        for j in range(ny):
            x, y = -w / 2 + 0.02 + cw * (i + 0.5), 0.07 + ch * (j + 0.5)
            out = 0.03 if m.rng.random() < 0.05 else m.rng.uniform(0, 0.004)
            m.box("veneer", (cw - 0.01, ch - 0.01, 0.014 + out), (x, y, d + 0.004 + out / 2), 0.003)
            m.color(0.72, 0.68, 0.55)
            m.box("cloth", (cw * 0.55, ch * 0.32, 0.002), (x, y + ch * 0.2, d + 0.0125 + out), 0)
            m.color(0.5, 0.36, 0.13)
            m.tube("plain", [V(x + np.cos(a) * 0.014, y - ch * 0.2 + np.sin(a) * 0.014, d + 0.016 + out) for a in np.linspace(0, TAU, 13)], 0.002, 4, False)
            m.color()
    for k, x in enumerate(np.linspace(-0.58, 0.58, 7)):
        if k % 2:
            jar(m, (x, h + 0.05, 0.17), ["jar_a", "jar_b", "jar_c"][k % 3], 0.075, 0.26, (0.36, 0.24, 0.12), 0.7)
        else:
            m.color(0.62, 0.64, 0.62)
            m.lathe("plain", [(0, 0), (0.06, 0), (0.09, 0.08), (0.085, 0.17), (0.055, 0.2), (0.055, 0.215), (0.065, 0.22), (0.04, 0.24), (0.012, 0.25), (0.015, 0.265), (0, 0.27)], 20, (x, h + 0.05, 0.17))
            m.color(0.1, 0.18, 0.4)
            m.lathe("plain", [(0.0895, 0.075), (0.0912, 0.08), (0.0912, 0.09), (0.0893, 0.095)], 20, (x, h + 0.05, 0.17))
            m.color()


@prop("barber_chair", "가게", "바닥", True, "도면", "이발 의자. 단면도의 이발소. 모양은 1970~80년대 제품으로 추정")
def _(m):
    m.lathe("chrome", [(0, 0), (0.29, 0), (0.29, 0.02), (0.1, 0.06), (0.055, 0.09), (0.055, 0.36), (0, 0.36)], 30)
    m.color(0.36, 0.06, 0.05)
    m.box("plain", (0.5, 0.12, 0.5), (0, 0.46, 0), 0.04)
    with m.at((0, 0.52, -0.22), (-12, 0, 0)):
        m.box("plain", (0.48, 0.52, 0.1), (0, 0.28, 0), 0.04)
        m.color()
        for s in (-1, 1):
            m.tube("chrome", [(s * 0.05, 0.5, -0.02), (s * 0.05, 0.7, -0.02)], 0.008, 8)
        m.color(0.36, 0.06, 0.05)
        m.box("plain", (0.26, 0.13, 0.08), (0, 0.74, 0), 0.035)
    m.color()
    m.box("chrome", (0.54, 0.03, 0.54), (0, 0.39, 0), 0.008)
    for s in (-1, 1):
        m.box("enamel", (0.05, 0.24, 0.42), (s * 0.29, 0.58, -0.01), 0.02)
        m.color(0.36, 0.06, 0.05)
        m.box("plain", (0.09, 0.05, 0.44), (s * 0.29, 0.72, -0.01), 0.02)
        m.color()
        m.tube("chrome", fillet([(s * 0.18, 0.4, 0.24), (s * 0.18, 0.34, 0.34), (s * 0.18, 0.14, 0.44)], 0.05), 0.012, 8)
    m.box("chrome", (0.44, 0.02, 0.2), (0, 0.13, 0.5), 0.005)
    m.tube("chrome", [(0.05, 0.3, 0.02), (0.34, 0.34, 0.06)], 0.009, 8)


@prop("mahjong_table", "가게", "바닥", True, "도면", "마작 탁자와 패, 의자 넷. 단면도의 마작집. 패의 글자는 그리지 않음")
def _(m):
    s2 = 0.42
    m.color(0.05, 0.25, 0.15)
    m.box("cloth", (s2 * 2 - 0.06, 0.02, s2 * 2 - 0.06), (0, 0.735, 0), 0.003)
    m.color()
    for s in (-1, 1):
        m.box("veneer", (s2 * 2, 0.05, 0.045), (0, 0.735, s * (s2 - 0.02)), 0.006)
        m.box("veneer", (0.045, 0.05, s2 * 2), (s * (s2 - 0.02), 0.735, 0), 0.006)
        for z in (-1, 1):
            m.box("wood", (0.045, 0.71, 0.045), (s * (s2 - 0.05), 0.355, z * (s2 - 0.05)), 0.004)

    def tile(x, z, turn, up=False, y=0.746):
        with m.at((x, y, z), (0, turn, 0)):
            t = (0.024, 0.032, 0.018) if up else (0.024, 0.018, 0.032)
            m.color(0.75, 0.73, 0.64)
            m.box("plain", t, (0, t[1] / 2, 0), 0.003)
            m.color(0.06, 0.32, 0.17)
            m.box("plain", (0.0245, 0.0325, 0.006) if up else (0.0245, 0.006, 0.0325), (0, t[1] / 2 if up else 0.0155, -0.0075 if up else 0), 0.002)
    for k in range(4):
        with m.at(rot=(0, k * 90, 0)):
            for i in range(13):
                tile(-0.15 + i * 0.0252, 0.31, 0, True)
            for i in range(m.rng.integers(6, 15)):
                for j in range(2):
                    tile(-0.17 + i * 0.0252, 0.2, 0, False, 0.746 + j * 0.0185)
            stool(m, (0.02, 0, 0.68), rgb=[(0.5, 0.12, 0.09), (0.16, 0.3, 0.4)][k % 2])
    for k in range(24):
        tile(m.rng.uniform(-0.13, 0.13), m.rng.uniform(-0.13, 0.13), m.rng.uniform(0, 360))
    m.color()


# --- 옥상 ------------------------------------------------------------------
@prop("tank_steel", "옥상", "바닥", True, "기록", "옥상 물탱크와 관. 물을 옥상 탱크로 올렸다는 기록이 있음. 모양과 크기는 추정")
def _(m):
    w, h, d = 1.3, 1.0, 1.0
    for x in (-0.5, 0.5):
        m.box("plaster", (0.2, 0.32, d), (x, 0.16, 0), 0.01)
    m.box("zinc", (w, h, d), (0, 0.32 + h / 2, 0), 0.012)
    for y in (0.36, 0.82, 1.28):
        for s in (-1, 1):
            m.box("rust", (w + 0.03, 0.04, 0.02), (0, y, s * (d / 2 + 0.006)), 0.002)
            m.box("rust", (0.02, 0.04, d + 0.03), (s * (w / 2 + 0.006), y, 0), 0.002)
    for s in (-1, 1):
        for z in (-1, 1):
            m.box("rust", (0.045, h, 0.045), (s * w / 2, 0.32 + h / 2, z * d / 2), 0.003)
    m.box("zinc", (0.55, 0.03, 0.5), (0.2, 1.345, 0.1), 0.004)
    m.tube("rust", fillet([(0.1, 1.36, 0.3), (0.1, 1.4, 0.3), (0.3, 1.4, 0.3), (0.3, 1.36, 0.3)], 0.02), 0.006, 6)
    m.tube("zinc", fillet([(0.78, 0, 0.3), (0.78, 1.5, 0.3), (0.45, 1.5, 0.3), (0.45, 1.33, 0.3)], 0.06), 0.02, 10)
    m.tube("zinc", fillet([(-0.4, 0.45, 0.5), (-0.4, 0.45, 0.66), (-0.4, 0.0, 0.66)], 0.05), 0.02, 10)
    valve(m, (-0.4, 0.24, 0.66))
    m.tube("pvc", fillet([(0.1, 0.42, 0.5), (0.1, 0.42, 0.62), (0.1, 0.03, 0.62), (0.9, 0.03, 0.62)], 0.05), 0.016, 8)
    for z in (-0.12, 0.12):
        m.bar("rust", (-w / 2 - 0.03, 0.05, z), (-w / 2 - 0.03, 1.35, z), 0.018)
    for y in np.arange(0.2, 1.3, 0.25):
        m.rod("rust", (-w / 2 - 0.03, y, -0.12), (-w / 2 - 0.03, y, 0.12), 0.008)


@prop("tank_round", "옥상", "바닥", True, "추정", "둥근 물탱크")
def _(m):
    for a in np.arange(4) * TAU / 4 + 0.78:
        m.box("plaster", (0.22, 0.22, 0.22), (np.cos(a) * 0.34, 0.11, np.sin(a) * 0.34), 0.01)
    prof = [(0, 0.22), (0.5, 0.22)]
    for k in range(6):
        y = 0.26 + k * 0.17
        prof += [(0.5, y), (0.518, y + 0.03), (0.518, y + 0.07), (0.5, y + 0.1)]
    m.lathe("paint_blue", prof + [(0.5, 1.28), (0.46, 1.33), (0.2, 1.42), (0.18, 1.42), (0.18, 1.46), (0, 1.47)], 34)
    m.tube("zinc", fillet([(0.6, 0, 0.1), (0.6, 1.36, 0.1), (0.35, 1.36, 0.1)], 0.06), 0.018, 9)
    m.tube("zinc", fillet([(0.0, 0.32, 0.5), (0.0, 0.32, 0.62), (0.0, 0.0, 0.62)], 0.05), 0.018, 9)
    valve(m, (0, 0.18, 0.62))


def yagi(m, base, h, turn, n=9, lean=0.03):
    top = V(base[0] + lean * h, base[1] + h, base[2] + lean * h * 0.5)
    m.tube("rust" if m.rng.random() < 0.4 else "zinc", [base, top], 0.014, 7)
    for frac in ((0.96,) if m.rng.random() < 0.6 else (0.96, 0.72)):
        p = V(*base) + (top - V(*base)) * frac
        L = m.rng.uniform(0.45, 0.72)
        with m.at(p, (m.rng.uniform(-6, 6), turn + (0 if frac > 0.9 else 70), m.rng.uniform(-5, 5))):
            m.tube("zinc", [(0, 0, -L), (0, 0, L)], 0.009, 6)
            for i, z in enumerate(np.linspace(-L * 0.95, L * 0.95, n)):
                if m.rng.random() < 0.08:
                    continue
                half = 0.42 - 0.022 * i
                m.tube("zinc", [(-half, m.rng.uniform(-0.03, 0.03), z), (0, 0.008, z), (half, m.rng.uniform(-0.04, 0.03), z)], 0.004, 5)
    return top


@prop("antenna_cluster", "옥상", "바닥", True, "도면", "빽빽하게 선 텔레비전 안테나와 엉킨 선. 단면도 설명에 옥상에 안테나가 숲처럼 섰다고 적힘. 1989년 사진에도 보임")
def _(m):
    tops = []
    for k in range(7):
        x, z = (k % 4 - 1.5) * 0.45 + m.rng.uniform(-0.12, 0.12), (k // 4 - 0.5) * 0.6 + m.rng.uniform(-0.15, 0.15)
        h = m.rng.uniform(1.8, 3.4)
        m.box("plaster", (0.18, 0.12, 0.18), (x, 0.06, z), 0.01)
        tops.append((yagi(m, (x, 0.1, z), h, m.rng.uniform(-35, 35), m.rng.integers(6, 11), m.rng.uniform(-0.05, 0.05)), x, z))
    for top, x, z in tops:
        wire(m, [top + V(0, -0.06, 0.02), V(x + 0.05, top[1] * 0.6, z + 0.04), V(x - 0.03, top[1] * 0.3, z + 0.04), V(x + 0.03, 0.03, z + 0.12), V(m.rng.uniform(-0.2, 0.2) + x, 0.012, 0.8)], 0.0035)
    for (a, _, _), (b, _, _) in zip(tops, tops[2:]):
        wire(m, sag(a * 0.7 + V(0, 0.2, 0), b * 0.7 + V(0, 0.2, 0), 0.12), 0.002)


@prop("roof_junk", "옥상", "바닥", True, "사진", "옥상에 버린 텔레비전, 판자, 함석, 바퀴. 1989년 항공사진에 잡동사니가 널려 있음. 물건 종류는 추정")
def _(m):
    for k in range(9):
        with m.at((m.rng.uniform(-0.5, 0.5), 0.03 + k * 0.024, m.rng.uniform(-0.15, 0.15)), (m.rng.uniform(-3, 3), m.rng.uniform(-24, 24), m.rng.uniform(-3, 3))):
            m.box("wood", (m.rng.uniform(1.0, 1.8), 0.022, m.rng.uniform(0.07, 0.18)), (0, 0, 0), 0.002)
    with m.at((-0.35, 0.33, 0.1), (6, 26, 5)):
        m.color(0.24, 0.14, 0.08)
        m.box("plain", (0.52, 0.4, 0.36), (0, 0.18, 0), 0.015)
        m.color(0.05, 0.055, 0.055)
        m.box("glass", (0.34, 0.28, 0.02), (-0.06, 0.19, 0.178), 0.008)
        m.color(0.5, 0.48, 0.42)
        m.box("plain", (0.09, 0.32, 0.01), (0.19, 0.19, 0.18), 0.002)
        m.color()
    with m.at((0.55, 0.12, -0.1), (12, -20, 14)):
        corrugated(m, 0.9, 0.7, (0, 0.2, -0.35), 12, 0.1)
    m.color(0.045, 0.045, 0.045)
    for at, tilt in (((0.35, 0.1, 0.55), (4, 0, 3)), ((0.4, 0.26, 0.5), (12, 20, -8))):
        with m.at(at, tilt):
            m.tube("rubber", [V(np.cos(a) * 0.22, 0, np.sin(a) * 0.22) for a in np.linspace(0, TAU, 29)], 0.075, 12, False)
    m.color()
    m.lathe("rust", [(0, 0.0), (0.16, 0.0), (0.17, 0.3), (0.175, 0.31), (0.165, 0.31), (0.155, 0.02)], 20, (-0.85, 0, 0.4))
    bits(m, V(0, 0.0, 0.3), 2.0, 1.3, 60, 0.06, [(0.3, 0.28, 0.25), (0.4, 0.24, 0.16), (0.5, 0.5, 0.46)], stack=0.02)


@prop("roof_garden", "옥상", "바닥", True, "도면", "스티로폼 상자와 깡통에 심은 옥상 화초. 단면도와 1989년 항공사진의 옥상 풀. 화분 종류는 추정")
def _(m):
    for x, z, w in ((-0.5, 0, 0.6), (0.2, -0.04, 0.55)):
        m.color(0.68, 0.68, 0.64)
        for s in (-1, 1):
            m.box("plain", (w, 0.26, 0.03), (x, 0.13, z + s * 0.17), 0.006)
            m.box("plain", (0.03, 0.26, 0.36), (x + s * w / 2, 0.13, z), 0.006)
        m.color(0.09, 0.065, 0.045)
        m.box("cloth", (w - 0.02, 0.02, 0.33), (x, 0.21, z), 0)
        m.color()
        for k in range(5):
            shrub(m, V(x - w * 0.38 + k * w * 0.19, 0.21, z + m.rng.uniform(-0.08, 0.08)), m.rng.uniform(0.25, 0.6))
    with m.at((0.68, 0, 0.02)):
        m.box("zinc", (0.235, 0.35, 0.235), (0, 0.175, 0), 0.008)
        shrub(m, V(0, 0.34, 0), 0.95, 80)
    with m.at((-0.95, 0, 0.05), scale=1.3):
        plant(m)


def shrub(m, at, h, n=34):
    """가지와 잎 뭉치."""
    m.color(0.16, 0.11, 0.06)
    stems = []
    for k in range(4):
        a, lean = m.rng.uniform(0, TAU), m.rng.uniform(0.05, 0.25) * h
        tip = at + V(np.cos(a) * lean, h * m.rng.uniform(0.6, 1), np.sin(a) * lean)
        m.tube("plain", [at, at + (tip - at) * 0.5 + V(0.01, 0.02, 0), tip], [0.007, 0.005, 0.002], 5)
        stems.append(tip)
    for k in range(n):
        tip = stems[k % 4]
        c = at + (tip - at) * m.rng.uniform(0.35, 1.05) + m.rng.normal(0, 0.055, 3) * (0.6 + h)
        g = m.rng.uniform(0.6, 1.15)
        m.color(0.15 * g, 0.29 * g, 0.09 * g)
        d = m.rng.normal(0, 1, 3) * (1, 0.45, 1)
        d /= np.linalg.norm(d)
        s = np.cross(d, V(0, 1, 0)) + V(0.001, 0, 0)
        s = s / np.linalg.norm(s) * m.rng.uniform(0.014, 0.024)
        L = m.rng.uniform(0.05, 0.095)
        m.grid("leaf", [[c - s * 0.15, c + V(0, -0.003, 0), c + s * 0.15], [c + d * L * 0.5 - s, c + d * L * 0.5 - V(0, 0.006, 0), c + d * L * 0.5 + s], [c + d * L - s * 0.05, c + d * L - V(0, 0.012, 0), c + d * L + s * 0.05]])
    m.color()


@prop("fence_mesh", "옥상", "바닥", True, "도면", "마름모 철망 울타리 2m. 단면도의 옥상 놀이터")
def _(m):
    w, h = 1.0, 1.15
    for x in (-w, 0, w):
        m.tube("rust", [(x, 0, 0), (x, h + 0.04, 0)], 0.02, 9)
    for y in (0.06, h):
        m.tube("rust", [(-w, y, 0), (w, y, 0)], 0.012, 7)
    pitch = 0.1
    for s in (1, -1):
        for c in np.arange(-w - h, w + h, pitch):
            ys = [0.06, h]
            pts = []
            for y in ys:
                pts.append((c + s * (y - 0.06) - (0 if s > 0 else -0.0), y))
            (x0, y0), (x1, y1) = pts
            t0, t1 = 0.0, 1.0
            dx = x1 - x0
            for lo, hi in ((-w, w),):
                a, b = (lo - x0) / dx, (hi - x0) / dx
                t0, t1 = max(t0, min(a, b)), min(t1, max(a, b))
            if t1 - t0 > 0.02:
                m.tube("zinc", [(x0 + dx * t0, y0 + (y1 - y0) * t0, s * 0.003), (x0 + dx * t1, y0 + (y1 - y0) * t1, s * 0.003)], 0.0017, 4, False)


@prop("roof_seat", "옥상", "바닥", True, "도면", "낡은 파라솔과 접는 의자. 단면도의 옥상에서 볕을 쬐는 자리")
def _(m):
    m.lathe("plaster", [(0, 0), (0.2, 0), (0.2, 0.09), (0.05, 0.11), (0, 0.11)], 18, (-0.35, 0, 0))
    with m.at((-0.35, 0.08, 0), (0, 0, -5)):
        m.tube("steel", [(0, 0, 0), (0, 1.95, 0)], 0.016, 9)
        for k in range(8):
            a, b = k * TAU / 8, (k + 1) * TAU / 8
            u, v = np.meshgrid(np.linspace(0, 1, 7), np.linspace(0, 1, 7))
            ang = a + (b - a) * u
            r = 0.95 * v * (1 - 0.05 * np.sin(np.pi * u) * v)
            m.color(*((0.5, 0.2, 0.15) if k % 2 else (0.6, 0.57, 0.48)))
            m.grid("cloth", np.dstack([np.cos(ang) * r, 1.97 - 0.36 * v ** 1.4 - 0.035 * np.sin(np.pi * u) * v, np.sin(ang) * r]))
            m.color()
            m.tube("steel", [(0, 1.95, 0), (np.cos(a) * 0.5, 1.82, np.sin(a) * 0.5), (np.cos(a) * 0.95, 1.6, np.sin(a) * 0.95)], 0.004, 5)
    with m.at((0.42, 0, 0.05), (0, -24, 0)):  # 접는 천 의자
        for s in (-1, 1):
            m.bar("wood", (s * 0.27, 0.02, 0.5), (s * 0.27, 0.95, -0.42), 0.03)
            m.bar("wood", (s * 0.24, 0.02, -0.42), (s * 0.24, 0.42, 0.36), 0.03)
        for y, z in ((0.93, -0.4), (0.4, 0.34), (0.05, 0.47), (0.05, -0.4)):
            m.bar("wood", (-0.27, y, z), (0.27, y, z), 0.026)
        u, v = np.meshgrid(np.linspace(-1, 1, 9), np.linspace(0, 1, 15))
        m.grid("ticking", np.dstack([u * 0.23, 0.92 * (1 - v) + 0.4 * v - 0.33 * np.sin(np.pi * v ** 0.8), -0.39 + v * 0.73]), thick=0.004)


def main():
    only, rows = sys.argv[1:], []
    for i, (name, p) in enumerate(PROPS.items()):
        m = Mesh(100 + i, fine=True)
        p["fn"](m)
        if p.get("press"):
            m.press()
        lo, hi = m.bounds()
        if not only or name in only:
            m.save(OUT, name)
        rows.append([name, p["place"], p["mount"], p["y"], *(f"{v:.2f}" for v in hi - lo), "예" if p["solid"] else "아니오", m.triangles(), p["basis"], p["note"]])
        assert p["mount"] not in ("벽", "벽 앞") or lo[2] > -0.03, f"{name}: 벽 속으로 들어감 {lo[2]:.3f}"
        assert p["mount"] not in ("바닥", "벽 앞") or -0.03 < lo[1] < 0.03, f"{name}: 바닥에서 {lo[1]:.3f}"
    with open(ROOT / "data/props_indoor.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["이름", "쓰는 곳", "붙는 곳", "놓는 높이_m", "폭_m", "높이_m", "깊이_m", "부딪힘", "삼각형", "근거", "설명"])
        w.writerows(rows)
    print(len(rows), "종, 삼각형", sum(r[8] for r in rows), "가장 많은 것", sorted(((r[8], r[0]) for r in rows), reverse=True)[:5])


if __name__ == "__main__":
    main()
