"""둘째 묶음 소품(homes.py, shops.py, works.py)이 함께 쓰는 부품."""
import json
from pathlib import Path

import numpy as np

from mesh import V, fillet

ART = json.loads((Path(__file__).parent / "art.json").read_text())
PROPS = {}
TAU = 2 * np.pi
WHITE, BLACK = (0.68, 0.67, 0.62), (0.05, 0.05, 0.05)


def prop(name, place, mount, solid, basis, note, y=0.0, press=False):
    def wrap(fn):
        assert name not in PROPS, name
        PROPS[name] = dict(fn=fn, place=place, mount=mount, y=y, solid=solid, basis=basis, note=note, press=press)
        return fn
    return wrap


def art(m, name, w, h, at, turn=0, tilt=0):
    """그림 한 장. +z를 본다."""
    u0, v0, u1, v1 = ART[name]
    with m.at(at, (tilt, turn, 0)):
        m.add("art", [(-w / 2, -h / 2, 0), (w / 2, -h / 2, 0), (w / 2, h / 2, 0), (-w / 2, h / 2, 0)], [(0, 0, 1)] * 4, [[u0, v1], [u1, v1], [u1, v0], [u0, v0]], [[0, 1, 2], [0, 2, 3]])


def tint(m, mat, rgb, draw):
    m.color(*rgb)
    draw(mat)
    m.color()


def cbox(m, rgb, size, at, bevel=0.004, mat="plain"):
    """색을 정한 상자."""
    m.color(*rgb)
    m.box(mat, size, at, bevel)
    m.color()


def clathe(m, rgb, profile, sides=20, at=(0, 0, 0), mat="plain"):
    m.color(*rgb)
    m.lathe(mat, profile, sides, at)
    m.color()


def ctube(m, rgb, path, r, sides=8, mat="plain"):
    m.color(*rgb)
    m.tube(mat, path, r, sides)
    m.color()


def shell(m, mat, points, center):
    """닫힌 겉면. 바깥을 보게 격자의 방향을 맞춘다."""
    p = np.asarray(points, float)
    n = np.cross(np.gradient(p, axis=1), np.gradient(p, axis=0))
    if ((p - np.array(center)) * n).sum() < 0:
        p = p[:, ::-1]
    m.grid(mat, p, double=False)


def pillow(m, mat, size, at, rgb=None, square=0.35, dent=0.0):
    """모서리가 둥근 방석, 매트리스, 이불. square가 작을수록 네모나고, dent만큼 윗면 가운데가 꺼진다."""
    if rgb:
        m.color(*rgb)
    u, v = np.meshgrid(np.linspace(0, TAU, 49 if m.fine else 33), np.linspace(-np.pi / 2, np.pi / 2, 19 if m.fine else 13))
    p = lambda a, e: np.sign(a) * np.abs(a) ** e
    x, z = p(np.cos(v), square) * p(np.cos(u), square), p(np.cos(v), square) * p(np.sin(u), square)
    y = p(np.sin(v), 0.6)
    y = y - np.where(y > 0, dent * (1 - x ** 2) * (1 - z ** 2), 0)
    p = np.dstack([x * size[0] / 2, y * size[1] / 2, z * size[2] / 2])
    n = np.cross(np.gradient(p, axis=1), np.gradient(p, axis=0))
    n *= np.where((n * p).sum(2) < 0, -1, 1)[..., None]
    n[0], n[-1] = (0, -1, 0), (0, 1, 0)
    # 무늬가 극점으로 모이지 않게 위에서 내려다본 좌표로 입힌다. 옆면은 높이만큼 더 펼친다.
    drop = size[1] / 2 - p[..., 1]
    uv = np.dstack([p[..., 0] + drop * np.sign(x) * np.abs(x) ** 8, p[..., 2] + drop * np.sign(z) * np.abs(z) ** 8]) + m._shift()
    h, w = x.shape
    i = (np.arange(h - 1)[:, None] * w + np.arange(w - 1)).ravel()
    m.add(mat, p.reshape(-1, 3) + np.array(at, float), n.reshape(-1, 3), uv.reshape(-1, 2), np.vstack([np.c_[i, i + 1, i + w], np.c_[i + 1, i + w + 1, i + w]]))
    m.color()


def folded(m, at, w, d, n, mats=("quilt", "ticking", "cloth"), h=0.075):
    """개어 쌓은 이불."""
    y = at[1]
    for k in range(n):
        t = h * m.rng.uniform(0.75, 1.2)
        mat = mats[k % len(mats)]
        rgb = [(0.32, 0.42, 0.40), (0.52, 0.42, 0.30), (0.42, 0.22, 0.24)][m.rng.integers(3)] if mat == "cloth" else None
        with m.at((at[0] + m.rng.uniform(-0.015, 0.015), y + t / 2, at[2]), (0, m.rng.uniform(-3, 3), 0)):
            pillow(m, mat, (w * m.rng.uniform(0.92, 1), t, d * m.rng.uniform(0.92, 1)), (0, t * 0.12, 0), rgb, 0.25)
            pillow(m, mat, (w * 0.95, t * 0.5, d * 0.97), (0, -t * 0.2, 0), rgb, 0.25)
        y += t
    return y


def ball(m, rgb, r, at, mat="plain", sides=12, squash=1.0):
    clathe(m, rgb, [(max(np.sin(t) * r, 0), -np.cos(t) * r * squash) for t in np.linspace(0, np.pi, m.sides(r, sides) // 2 + 2 if m.fine else 8)], sides, at, mat)


def disc(m, mat, at, r, depth, axis="z", rgb=None, sides=20, edge=0.004):
    """납작한 원판이나 손잡이. at은 뒷면의 가운데이고 axis 쪽으로 depth만큼 나온다."""
    if rgb:
        m.color(*rgb)
    with m.at(at, {"z": (90, 0, 0), "x": (0, 0, -90), "y": (0, 0, 0)}[axis]):
        m.lathe(mat, [(0, 0), (r, 0), (r, depth - edge), (r - edge, depth), (0, depth)], sides)
    m.color()


def pull(m, at, length=0.1, upright=False, out=0.025, mat="chrome"):
    """서랍과 문의 손잡이."""
    a = V(0, length / 2, 0) if upright else V(length / 2, 0, 0)
    at, o = np.array(at, float), V(0, 0, out)
    m.tube(mat, fillet([at - a, at - a + o, at + a + o, at + a], 0.01), 0.004, 6)


def legs(m, mat, w, d, h, at=(0, 0, 0), t=0.04, splay=0.0, taper=1.0):
    """네 다리. at은 네 다리의 가운데 바닥."""
    for sx in (-1, 1):
        for sz in (-1, 1):
            top, foot = V(sx * (w / 2 - t / 2), h, sz * (d / 2 - t / 2)), V(sx * (w / 2 - t / 2 + splay), 0, sz * (d / 2 - t / 2 + splay))
            m.tube(mat, [foot + np.array(at), top + np.array(at)], [t * 0.7071 * taper, t * 0.7071], 4)


def panel_door(m, mat, w, h, at, frame=0.05, inner=None, t=0.02):
    """테두리와 안쪽 판이 있는 문. at은 문 앞면의 가운데."""
    x, y, z = at
    for s in (-1, 1):
        m.box(mat, (frame, h, t), (x + s * (w - frame) / 2, y, z - t / 2), 0.003)
        m.box(mat, (w - frame * 2, frame, t), (x, y + s * (h - frame) / 2, z - t / 2), 0.003)
    if inner == "glass":
        m.color(0.24, 0.3, 0.29)
        m.box("clear", (w - frame * 2, h - frame * 2, 0.003), (x, y, z - t * 0.6), 0)
        m.color()
    elif inner == "mesh":
        m.color(0.24, 0.29, 0.25)
        for a in np.arange(-w / 2 + frame, w / 2 - frame, 0.012):
            m.box("plain", (0.0016, h - frame * 2, 0.001), (x + a, y, z - t * 0.6), 0)
        for b in np.arange(-h / 2 + frame, h / 2 - frame, 0.012):
            m.box("plain", (w - frame * 2, 0.0016, 0.001), (x, y + b, z - t * 0.6), 0)
        m.color()
    else:
        m.box(inner or mat, (w - frame * 2, h - frame * 2, t * 0.5), (x, y, z - t * 0.65), 0.002)


def case(m, mat, w, h, d, z=0.0, y=0.0, shelves=(), t=0.02, back=True):
    """앞이 트인 장. 뒷면이 z이고 shelves는 바닥에서 잰 선반 높이."""
    for s in (-1, 1):
        m.box(mat, (t, h, d), (s * (w - t) / 2, y + h / 2, z + d / 2), 0.003)
    for k in (t / 2, *shelves, h - t / 2):
        m.box(mat, (w - t * 2, t, d - 0.004), (0, y + k, z + d / 2), 0.002)
    if back:
        m.box(mat, (w - t * 2, h - t * 2, 0.008), (0, y + h / 2, z + 0.006), 0)


def flywheel(m, mat, at, r, axis="x", spokes=6, rim=0.028, hub=0.05, width=0.06):
    """살이 있는 큰 바퀴."""
    with m.at(at, {"z": (90, 0, 0), "x": (0, 0, -90)}[axis]):
        m.tube(mat, [V(np.cos(a) * r, 0, np.sin(a) * r) for a in np.linspace(0, TAU, 41)], rim, 8, False)
        m.lathe(mat, [(0, -width / 2), (hub, -width / 2), (hub, width / 2), (0, width / 2)], 16)
        for k in range(spokes):
            a = k * TAU / spokes + 0.3
            m.tube(mat, [(np.cos(a) * hub * 0.8, 0, np.sin(a) * hub * 0.8), (np.cos(a) * r, 0, np.sin(a) * r)], [rim * 0.75, rim * 0.5], 6)


def motor(m, at, r=0.09, length=0.24, mat="paint_grey", turn=0):
    """식히는 골이 있는 전동기. 축은 x 방향, at은 받침 바닥."""
    with m.at(at, (0, turn, 0)):
        m.box("iron", (length * 0.7, 0.025, r * 1.9), (0, 0.0125, 0), 0.004)
        with m.at((-length / 2, r + 0.025, 0), (0, 0, -90)):
            m.lathe(mat, [(0, 0), (r * 0.8, 0), (r, 0.025), (r, length - 0.025), (r * 0.8, length), (0, length)], 20)
            for k in range(7):
                y = 0.045 + k * (length - 0.09) / 6
                m.lathe(mat, [(r, y - 0.004), (r + 0.01, y - 0.003), (r + 0.01, y + 0.003), (r, y + 0.004)], 20)
            m.lathe("steel", [(0.014, length), (0.014, length + 0.05), (0, length + 0.05)], 10)
        m.box(mat, (0.08, 0.05, 0.06), (0, r * 2 + 0.04, 0), 0.006)


def belt(m, c0, r0, c1, r1, axis="x", width=0.028):
    """두 바퀴에 건 벨트. 중심은 같은 평면에 있어야 한다."""
    c0, c1 = np.array(c0, float), np.array(c1, float)
    i, j, k = {"x": (2, 1, 0), "z": (0, 1, 2)}[axis]
    dx, dy = c1[i] - c0[i], c1[j] - c0[j]
    L, base = np.hypot(dx, dy), np.arctan2(dy, dx)
    off = np.arccos(np.clip((r0 - r1) / L, -1, 1))
    ring = [(c0, r0, a) for a in np.linspace(base + off, base + TAU - off, 15)] + [(c1, r1, a) for a in np.linspace(base - off, base + off, 11)]
    ring.append(ring[0])
    p = np.zeros((2, len(ring), 3))
    for n, (c, r, a) in enumerate(ring):
        p[:, n, i], p[:, n, j] = c[i] + np.cos(a) * r, c[j] + np.sin(a) * r
        p[0, n, k], p[1, n, k] = c[k] - width / 2, c[k] + width / 2
    m.color(0.09, 0.075, 0.06)
    m.grid("rubber", p, thick=0.005)
    m.color()


def books(m, x0, x1, y, z, h=0.2, d=0.14):
    """세워 꽂은 책과 공책. z는 뒤쪽 끝."""
    x = x0
    while True:
        t, k = m.rng.uniform(0.008, 0.035), m.rng.uniform(0.72, 1)
        if x + t > x1:
            break
        cbox(m, [(0.42, 0.13, 0.10), (0.14, 0.24, 0.36), (0.55, 0.50, 0.38), (0.18, 0.30, 0.22), (0.46, 0.34, 0.14), (0.6, 0.6, 0.55)][m.rng.integers(6)], (t * 0.94, h * k, d * m.rng.uniform(0.8, 1)), (x + t / 2, y + h * k / 2, z + d / 2), 0.001)
        x += t


def paper(m, at, w=0.21, h=0.29, turn=0, rgb=WHITE, lift=0.001):
    with m.at((at[0], at[1] + lift, at[2]), (0, turn, 0)):
        m.color(*rgb)
        u, v = np.meshgrid(np.linspace(-0.5, 0.5, 4), np.linspace(-0.5, 0.5, 4))
        m.grid("cloth", np.dstack([u * w, 0.004 * m.rng.random(u.shape), v * h]))
        m.color()


def cup(m, at, r=0.032, h=0.07, rgb=WHITE):
    clathe(m, rgb, [(0, 0), (r * 0.8, 0), (r, h), (r - 0.003, h), (r * 0.76, 0.006), (0, 0.006)], 14, at)


def teapot(m, at, rgb=(0.34, 0.16, 0.10), r=0.07):
    with m.at(at):
        clathe(m, rgb, [(0, 0), (r * 0.6, 0), (r, r * 0.6), (r * 0.95, r), (r * 0.55, r * 1.35), (r * 0.5, r * 1.4), (r * 0.12, r * 1.5), (r * 0.16, r * 1.65), (0, r * 1.7)], 18)
        ctube(m, rgb, [(r * 0.9, r * 0.6, 0), (r * 1.4, r * 0.95, 0), (r * 1.6, r * 1.35, 0)], [0.013, 0.009, 0.007])
        ctube(m, rgb, fillet([(-r * 0.85, r * 1.05, 0), (-r * 1.5, r * 1.1, 0), (-r * 1.45, r * 0.4, 0), (-r * 0.9, r * 0.5, 0)], 0.02), 0.006, 6)


def ladle(m, at, length=0.28, kind=0):
    """고리에 거는 국자, 뒤집개, 체. at은 고리."""
    with m.at(at):
        m.tube("chrome", [(0, 0, 0.004), (0, -length, 0.004)], 0.0045, 6)
        if kind == 0:
            with m.at((0, -length, 0.028), (70, 0, 0)):
                m.lathe("steel", [(0.004, -0.026), (0.03, -0.016), (0.042, 0.004), (0.039, 0.004), (0.028, -0.012), (0, -0.022)], 14, double=True)
        elif kind == 1:
            m.box("steel", (0.085, 0.1, 0.002), (0, -length - 0.04, 0.006), 0)
        else:
            m.tube("chrome", [V(np.cos(a) * 0.065, -length - 0.06 + np.sin(a) * 0.065, 0.006) for a in np.linspace(0, TAU, 21)], 0.004, 5, False)
            for k in np.linspace(-0.05, 0.05, 8):
                s = np.sqrt(0.065 ** 2 - k ** 2)
                m.tube("chrome", [(k, -length - 0.06 - s, 0.006), (k, -length - 0.06 + s, 0.006)], 0.0012, 3, False)
                m.tube("chrome", [(-s, -length - 0.06 + k, 0.006), (s, -length - 0.06 + k, 0.006)], 0.0012, 3, False)


def tap(m, at, reach=0.13, mat="chrome"):
    """벽 수도꼭지. at은 벽 쪽 끝이고 +z로 나온다."""
    at = np.array(at, float)
    m.tube(mat, fillet([at, at + V(0, 0, reach), at + V(0, -0.05, reach + 0.01)], 0.025), 0.009, 9)
    m.tube(mat, [at + V(0, 0, reach * 0.45), at + V(0, 0.035, reach * 0.45)], 0.007, 8)
    m.tube(mat, [at + V(-0.028, 0.038, reach * 0.45), at + V(0.028, 0.038, reach * 0.45)], 0.006, 6)


def suitcase(m, size, at, rgb, turn=0):
    w, h, d = size
    with m.at(at, (0, turn, 0)):
        m.color(*rgb)
        m.box("plain", size, (0, h / 2, 0), 0.022)
        m.color(rgb[0] * 0.5, rgb[1] * 0.5, rgb[2] * 0.5)
        m.box("plain", (w + 0.004, 0.008, d + 0.004), (0, h * 0.55, 0), 0.002)
        m.tube("plain", fillet([(-0.06, h * 0.5, d / 2), (-0.055, h * 0.5, d / 2 + 0.035), (0.055, h * 0.5, d / 2 + 0.035), (0.06, h * 0.5, d / 2)], 0.015), 0.007, 6)
        m.color()
        for s in (-1, 1):
            m.box("chrome", (0.035, 0.04, 0.006), (s * w * 0.3, h * 0.55, d / 2 + 0.002), 0.002)
