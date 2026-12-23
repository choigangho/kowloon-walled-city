"""셋째 묶음 소품(homes_more.py, shops_more.py, works_more.py)이 함께 쓰는 부품."""
import json
from pathlib import Path

import numpy as np

import mesh
from indoor import GOODS
from mesh import V, fillet
from parts import BLACK, TAU, WHITE, ball, cbox, clathe, ctube, disc, legs, panel_door, pillow, pull, shell

mesh.TEXTURED.update({k: k for k in ("paint_teal", "paint_sky", "paint_white", "tarp", "stripe", "floral", "frost")})
MORE = json.loads((Path(__file__).parent / "art_more.json").read_text())
RED, GREEN, BLUE, YELLOW = (0.5, 0.1, 0.07), (0.12, 0.3, 0.2), (0.12, 0.26, 0.44), (0.62, 0.44, 0.12)
PINK, IVORY, BROWN, GREY = (0.62, 0.34, 0.36), (0.66, 0.62, 0.5), (0.26, 0.15, 0.09), (0.36, 0.37, 0.36)


def pic(m, name, w, h, at, turn=0, tilt=0):
    """art_more의 그림 한 장. +z를 본다."""
    u0, v0, u1, v1 = MORE[name]
    with m.at(at, (tilt, turn, 0)):
        m.add("art_more", [(-w / 2, -h / 2, 0), (w / 2, -h / 2, 0), (w / 2, h / 2, 0), (-w / 2, h / 2, 0)], [(0, 0, 1)] * 4, [[u0, v1], [u1, v1], [u1, v0], [u0, v0]], [[0, 1, 2], [0, 2, 3]])


def board(m, mat, size, at, rgb=None):
    """모서리를 깎지 않은 판. 잘 보이지 않는 곳에 쓴다."""
    if rgb:
        m.color(*rgb)
    m.box(mat, size, at, 0)
    m.color()


def framed(m, name, w, h, at, mat="wood", t=0.025, mount=True):
    """테를 두른 그림. at은 가운데이고 z는 벽 쪽."""
    x, y, z = at
    for s in (-1, 1):
        m.box(mat, (t, h, 0.02), (x + s * (w - t) / 2, y, z + 0.01), 0.002)
        m.box(mat, (w - 2 * t, t, 0.02), (x, y + s * (h - t) / 2, z + 0.01), 0.002)
    if name:
        pic(m, name, w - 2 * t, h - 2 * t, (x, y, z + 0.008))


def mirror(m, w, h, at, tilt=0):
    with m.at(at, (tilt, 0, 0)):
        cbox(m, (0.42, 0.47, 0.47), (w, h, 0.005), (0, 0, 0), 0, "chrome")


def drawers(m, mat, w, h, at, rows, cols=1, knob="pull", gap=0.012, t=0.016):
    """서랍 앞판들. at은 앞판을 붙일 면의 가운데."""
    x, y, z = at
    cw, ch = w / cols, h / rows
    for r in range(rows):
        for c in range(cols):
            p = (x - w / 2 + cw * (c + 0.5), y - h / 2 + ch * (r + 0.5))
            m.box(mat, (cw - gap, ch - gap, t), (*p, z + t / 2), 0.003)
            if knob == "pull":
                pull(m, (*p, z + t), min(0.1, cw * 0.4))
            elif knob == "ring":
                m.tube("chrome", [V(p[0] + np.cos(a) * 0.016, p[1] - 0.008 + np.sin(a) * 0.016, z + t + 0.004) for a in np.linspace(0, TAU, 9)], 0.0025, 4, False)
            else:
                clathe_z(m, (0.5, 0.42, 0.24), 0.011, 0.02, (*p, z + t))


def clathe_z(m, rgb, r, depth, at, mat="plain", sides=10):
    disc(m, mat, at, r, depth, "z", rgb, sides, min(0.004, depth / 3))


def round_top(m, mat, r, y, t=0.025, sides=32, at=(0, 0)):
    m.lathe(mat, [(0, y - t), (r - 0.006, y - t), (r, y - t / 2), (r - 0.006, y), (0, y)], sides, (at[0], 0, at[1]))


def plastic_stool(m, at, rgb, h=0.43, turn=0):
    """한 덩어리로 찍은 네모 플라스틱 걸상."""
    with m.at(at, (0, turn, 0)):
        m.color(*rgb)
        m.box("plain", (0.28, 0.02, 0.28), (0, h - 0.01, 0), 0.008)
        for a in range(4):
            with m.at(rot=(0, a * 90, 0)):
                m.box("plain", (0.25, 0.05, 0.006), (0, h - 0.045, 0.133), 0)
                m.tube("plain", [(0.155, 0, 0.155), (0.122, h - 0.02, 0.122)], [0.018, 0.026], 4)
        m.color()


def round_stool(m, at, rgb=RED, h=0.44, r=0.15, mat="chrome"):
    """비닐 방석에 쇠 다리 넷이 달린 둥근 걸상."""
    with m.at(at):
        clathe(m, rgb, [(0, h - 0.05), (r, h - 0.05), (r + 0.006, h - 0.02), (r - 0.02, h), (0, h + 0.006)], 20)
        for a in np.linspace(0.78, 0.78 + TAU, 5)[:4]:
            c, s = np.cos(a), np.sin(a)
            m.tube(mat, [(c * (r + 0.03), 0, s * (r + 0.03)), (c * (r - 0.03), h - 0.05, s * (r - 0.03))], 0.01, 6)
        m.tube(mat, [V(np.cos(a) * (r + 0.01), 0.15, np.sin(a) * (r + 0.01)) for a in np.linspace(0, TAU, 17)], 0.006, 5, False)


def bottle_crate(m, at, rgb, turn=0, full=True, h=0.26):
    """칸막이가 있는 플라스틱 병 상자."""
    with m.at(at, (0, turn, 0)):
        for s in (-1, 1):
            for y, t in ((0.05, 0.09), (0.2, 0.09)):
                cbox(m, rgb, (0.42, t, 0.012), (0, y, s * 0.14), 0.002)
                cbox(m, rgb, (0.012, t, 0.28), (s * 0.21, y, 0), 0.002)
        cbox(m, rgb, (0.42, 0.01, 0.28), (0, 0.008, 0), 0)
        for x in range(6):
            for z in range(4):
                if full and m.rng.random() < 0.85:
                    clathe(m, [(0.06, 0.16, 0.08), (0.2, 0.1, 0.04), (0.34, 0.38, 0.36)][m.rng.integers(3) if z else 0], [(0.027, 0.01), (0.027, 0.15), (0.011, 0.2), (0.012, h - 0.02), (0, h - 0.02)], 8, (-0.17 + x * 0.068, 0, -0.1 + z * 0.067), "glass")


def tartan_bag(m, size, at, turn=0):
    """빨강·하양·파랑 비닐 천 가방."""
    w, h, d = size
    with m.at(at, (0, turn, 0)):
        pillow(m, "tartan", (w, h, d), (0, h / 2, 0), None, 0.22)
        for s in (-1, 1):
            ctube(m, (0.14, 0.2, 0.4), fillet([(-w * 0.2, h * 0.7, s * d * 0.5), (-w * 0.16, h + 0.06, s * d * 0.2), (w * 0.16, h + 0.06, s * d * 0.2), (w * 0.2, h * 0.7, s * d * 0.5)], 0.05), 0.008, 5)


def knob(m, at, r=0.02, depth=0.02, rgb=(0.07, 0.07, 0.07)):
    clathe_z(m, rgb, r, depth, at)
    x, y, z = at
    cbox(m, WHITE, (0.003, r * 0.9, 0.002), (x, y + r * 0.4, z + depth), 0)


def ring(m, mat, r, at, thick=0.01, axis="y", rgb=None, sides=24, n=6):
    if rgb:
        m.color(*rgb)
    at = np.array(at, float)
    f = {"y": lambda a: V(np.cos(a) * r, 0, np.sin(a) * r), "z": lambda a: V(np.cos(a) * r, np.sin(a) * r, 0), "x": lambda a: V(0, np.cos(a) * r, np.sin(a) * r)}[axis]
    m.tube(mat, [at + f(a) for a in np.linspace(0, TAU, sides + 1)], thick, n, False)
    m.color()


def mesh_panel(m, w, h, at, pitch=0.05, r=0.0016, turn=0, mat="steel"):
    """성긴 철망 한 장."""
    with m.at(at, (0, turn, 0)):
        for x in np.arange(-w / 2, w / 2 + 0.001, pitch):
            m.tube(mat, [(x, 0, 0), (x, h, 0)], r, 3, False)
        for y in np.arange(0, h + 0.001, pitch):
            m.tube(mat, [(-w / 2, y, 0), (w / 2, y, 0)], r, 3, False)


def rice_cooker(m, at, rgb=WHITE):
    clathe(m, rgb, [(0, 0), (0.1, 0), (0.115, 0.02), (0.115, 0.17), (0.12, 0.175), (0.12, 0.185), (0.1, 0.2), (0, 0.205)], 22, at)
    x, y, z = at
    ball(m, BLACK, 0.016, (x, y + 0.215, z), sides=8)
    cbox(m, BLACK, (0.05, 0.06, 0.02), (x, y + 0.06, z + 0.112), 0.004)
    for s in (-1, 1):
        cbox(m, BLACK, (0.03, 0.015, 0.05), (x + s * 0.128, y + 0.15, z), 0.004)


def kettle(m, at, mat="steel", rgb=None, s=1.0):
    with m.at(at, scale=s):
        if rgb:
            m.color(*rgb)
        m.lathe(mat, [(0, 0), (0.09, 0), (0.1, 0.02), (0.085, 0.1), (0.05, 0.135), (0.045, 0.14), (0, 0.15)], 20)
        m.tube(mat, [(0.08, 0.05, 0), (0.13, 0.1, 0), (0.15, 0.13, 0)], [0.018, 0.012, 0.009], 7)
        m.color()
        ctube(m, BLACK, fillet([(-0.06, 0.12, 0), (-0.05, 0.21, 0), (0.05, 0.21, 0), (0.06, 0.12, 0)], 0.03), 0.007, 6)
        ball(m, BLACK, 0.01, (0, 0.157, 0), sides=6)


def burner(m, at, r=0.09):
    """가스 불구멍과 받침."""
    x, y, z = at
    clathe(m, BLACK, [(0, 0), (0.05, 0), (0.05, 0.02), (0.03, 0.026), (0, 0.026)], 14, at)
    for a in np.linspace(0, TAU, 5)[:4]:
        c, s = np.cos(a), np.sin(a)
        ctube(m, BLACK, [(x + c * r, y, z + s * r), (x + c * r, y + 0.035, z + s * r), (x + c * 0.03, y + 0.035, z + s * 0.03)], 0.005, 4)


def wheel(m, at, r=0.03, axis="x", w=0.02):
    x, y, z = at
    disc(m, "rubber", (x - w / 2, y, z) if axis == "x" else (x, y, z - w / 2), r, w, axis, (0.05, 0.05, 0.05), 12)


def dial(m, r, at, name="clock", mat="goods"):
    """둥근 글자판. 네모 그림의 가운데만 둥글게 오려 붙인다."""
    u0, v0, u1, v1 = GOODS[name]
    a = np.linspace(0, TAU, 25)[:24]
    x, y, z = at
    pos = np.vstack([[x, y, z], np.c_[x + np.cos(a) * r, y + np.sin(a) * r, np.full(24, z)]])
    uv = np.vstack([[(u0 + u1) / 2, (v0 + v1) / 2], np.c_[(u0 + u1) / 2 + np.cos(a) * (u1 - u0) * 0.49, (v0 + v1) / 2 - np.sin(a) * (v1 - v0) * 0.49]])
    m.add(mat, pos, [(0, 0, 1)] * 25, uv, [[0, k + 1, (k + 1) % 24 + 1] for k in range(24)])


def tied_sack(m, at, r=0.2, h=0.55, mat="sack", rgb=None, tie=(0.5, 0.2, 0.2), turn=0):
    """입을 묶어 세운 자루. 배가 처지고 주름이 진다."""
    with m.at(at, (0, turn, 0)):
        u, v = np.meshgrid(np.linspace(0, TAU, 29), np.linspace(0, 1, 15))
        k = m.rng.uniform(0, 6, 3)
        prof = np.interp(v, [0, 0.02, 0.1, 0.3, 0.6, 0.78, 0.86, 0.93, 1], [0, 0.75, 1.0, 1.08, 0.92, 0.5, 0.2, 0.3, 0.42])
        fold = 1 + 0.05 * np.sin(3 * u + k[0]) + (0.03 + 0.22 * np.clip(v - 0.55, 0, 1)) * np.sin(9 * u + k[1] + 2 * v)
        if rgb:
            m.color(*rgb)
        shell(m, mat, np.dstack([np.cos(u) * r * prof * fold, v * h, np.sin(u) * r * prof * fold * 0.88]), (0, h * 0.4, 0))
        ring(m, "plain", r * 0.21, (0, h * 0.86, 0), 0.008, "y", tie, 14, 5)
