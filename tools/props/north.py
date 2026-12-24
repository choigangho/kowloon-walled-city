"""북쪽 산과 공동묘지에 되풀이해 놓는 나무와 무덤.

python3 tools/props/north.py [이름 ...]  →  game/props/*.gltf 와 data/props_north.csv

나무의 빽빽함과 짙은 색, 무덤의 줄과 밝은 돌색은 항공사진(openverse fl_96a7a83c, 1982년 정사영상)에서 보았다.
나무 종류, 무덤 하나하나의 모양과 치수는 추정이다. 비석에는 아무 글도 적지 않는다. 원점은 땅, 앞은 +z.
"""
import csv
import sys
import zlib

import numpy as np

from mesh import Mesh, V, unit
from props import OUT, ROOT

PROPS = {}


def prop(name, note):
    def wrap(fn):
        PROPS[name] = (fn, note)
        return fn
    return wrap


def crown(m, centre, radius, count, size, tint):
    """바깥을 보는 잎 뭉치. 아래와 안쪽일수록 어둡다."""
    centre, radius = np.array(centre, float), np.array(radius, float)
    pos, nrm, tri, shade = [], [], [], []
    for _ in range(count):
        d = m.rng.normal(size=3)
        d[1] = d[1] if d[1] > 0 else d[1] * 0.45
        d = unit(d)
        r = m.rng.uniform(0.72, 1.04)
        c = centre + d * radius * r
        n = unit(d + m.rng.normal(size=3) * 0.45 + V(0, 0.25, 0))
        a = unit(np.cross(n, m.rng.normal(size=3)))
        b = np.cross(n, a)
        s = size * m.rng.uniform(0.6, 1.25)
        k = len(pos)
        pos += [c - a * s, c - b * s * 0.42, c + a * s * 0.95 - n * s * 0.25, c + b * s * 0.42]
        nrm += [unit(d * 0.8 + n * 0.5)] * 4
        tri += [[k, k + 1, k + 2], [k, k + 2, k + 3]]
        shade += [m.rng.uniform(0.6, 1.1) * (0.45 + 0.55 * max(0, (d[1] + 0.4) / 1.4)) * (0.55 + 0.45 * (r - 0.72) / 0.32)] * 4
    m.color(*tint)
    m.add("leaf", pos, nrm, np.zeros((len(pos), 2)), tri, np.minimum(shade, 1.0))
    # 잎 사이로 비치는 어두운 속
    m.color(*(np.array(tint) * 0.35))
    u, v = np.meshgrid(np.linspace(0, 2 * np.pi, 9), np.linspace(-0.9, 1.45, 6))
    p = np.dstack([np.cos(u) * np.cos(v), np.sin(v), np.sin(u) * np.cos(v)]) * radius * 0.74 + centre
    m.grid("leaf", p[::-1], double=False)
    m.color()


def tree(m, high, wide, lobes, count, tint, size=0.34):
    m.color(0.33, 0.28, 0.22)
    lean = m.rng.uniform(-0.05, 0.05, 2) * high
    fork = V(lean[0], high * 0.42, lean[1])
    m.tube("cloth", [(0, -0.4, 0), (lean[0] * 0.3, high * 0.2, lean[1] * 0.3), fork], [high * 0.024, high * 0.018, high * 0.014], 7)
    spots = [V(fork[0], high * 0.74, fork[2])]
    for i in range(lobes):
        a = 2 * np.pi * (i + m.rng.uniform(-0.25, 0.25)) / lobes
        spots.append(fork + V(np.cos(a) * wide * 0.55, high * m.rng.uniform(0.10, 0.30), np.sin(a) * wide * 0.55))
    for s in spots:
        m.color(0.33, 0.28, 0.22)
        m.tube("cloth", [fork, (fork + s) / 2 + V(0, high * 0.02, 0), s], [high * 0.012, high * 0.008, high * 0.004], 5, False)
    for i, s in enumerate(spots):
        k = m.rng.uniform(0.85, 1.12)
        r = (wide * (0.62 if i == 0 else 0.5), high * (0.26 if i == 0 else 0.2), wide * (0.62 if i == 0 else 0.5))
        crown(m, s, r, count // (lobes + 1), size, np.array(tint) * k)


@prop("tree_hill_a", "산에 빽빽한 넓은잎나무. 9m")
def _(m):
    tree(m, 9.0, 3.4, 5, 1500, (0.27, 0.36, 0.17))


@prop("tree_hill_b", "산에 빽빽한 넓은잎나무. 7m, 조금 밝은 잎")
def _(m):
    tree(m, 7.0, 2.9, 4, 1200, (0.33, 0.41, 0.19))


@prop("tree_hill_c", "산에 빽빽한 넓은잎나무. 11m, 짙은 잎")
def _(m):
    tree(m, 11.0, 4.0, 6, 1900, (0.22, 0.31, 0.16))


@prop("bush_hill", "비탈의 덤불. 2m")
def _(m):
    for i in range(4):
        a = 1.6 * i
        crown(m, (np.cos(a) * 0.8, 0.55 + 0.2 * (i % 2), np.sin(a) * 0.8), (0.95, 0.85, 0.95), 170, 0.22, (0.31, 0.38, 0.17))


STONES = [(0.80, 0.79, 0.75), (0.70, 0.70, 0.67), (0.84, 0.81, 0.73), (0.62, 0.63, 0.61)]


def plot(m, tone):
    """낮은 돌턱을 두른 네모 자리와 덮개돌"""
    m.color(*tone)
    for s in (-1, 1):
        m.box("plaster", (0.10, 0.22, 1.95), (s * 0.48, 0.06, 1.0), 0.01)
    m.box("plaster", (1.06, 0.18, 0.10), (0, 0.04, 1.95), 0.01)
    m.box("plaster", (0.86, 0.10, 1.75), (0, 0.06, 1.02), 0.01)


@prop("grave_a", "네모난 비석과 덮개돌")
def _(m):
    plot(m, STONES[0])
    m.box("plaster", (0.86, 0.16, 0.34), (0, 0.18, 0.22), 0.012)
    m.box("plaster", (0.62, 0.86, 0.12), (0, 0.68, 0.18), 0.012)
    m.color(0.36, 0.36, 0.36)
    m.box("plaster", (0.46, 0.56, 0.01), (0, 0.72, 0.245), 0.002)


@prop("grave_b", "받침 위의 돌 십자가")
def _(m):
    plot(m, STONES[2])
    m.color(*STONES[2])
    for y, w in ((0.2, 0.62), (0.36, 0.46), (0.52, 0.32)):
        m.box("plaster", (w, 0.16, w * 0.7), (0, y, 0.25), 0.01)
    m.box("plaster", (0.13, 0.92, 0.11), (0, 1.05, 0.25), 0.01)
    m.box("plaster", (0.54, 0.13, 0.11), (0, 1.22, 0.25), 0.01)


@prop("grave_c", "위가 둥근 비석")
def _(m):
    plot(m, STONES[1])
    m.color(*STONES[1])
    m.box("plaster", (0.8, 0.14, 0.32), (0, 0.17, 0.2), 0.01)
    m.box("plaster", (0.56, 0.55, 0.11), (0, 0.5, 0.17), 0.008)
    m.tube("plaster", [(0, 0.775, 0.115), (0, 0.775, 0.225)], 0.28, 18)
    m.color(0.42, 0.40, 0.37)
    m.box("plaster", (0.4, 0.4, 0.01), (0, 0.56, 0.23), 0.002)


@prop("grave_d", "낮은 비석과 꽃병 둘")
def _(m):
    plot(m, STONES[3])
    m.color(*STONES[3])
    m.box("plaster", (0.74, 0.5, 0.2), (0, 0.32, 0.2), 0.02)
    for s in (-1, 1):
        m.lathe("plaster", [(0.04, 0), (0.07, 0.08), (0.05, 0.2), (0.065, 0.24)], 10, (s * 0.3, 0.12, 0.5))
        m.color(0.62, 0.3, 0.3)
        for _ in range(5):
            p = V(s * 0.3, 0.36, 0.5)
            m.rod("cloth", p, p + V(*m.rng.uniform(-0.09, 0.09, 3)) + V(0, 0.14, 0), 0.02, 4)
        m.color(*STONES[3])


def main():
    only, rows = sys.argv[1:], []
    for name, (fn, note) in PROPS.items():
        m = Mesh(zlib.crc32(name.encode()), fine=True)
        fn(m)
        lo, hi = m.bounds()
        if not only or name in only:
            m.save(OUT, name)
        rows.append([name, "바닥", 0, *(f"{v:.2f}" for v in hi - lo), "아니오", m.triangles(), "추정", note])
    with open(ROOT / "data/props_north.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["이름", "붙는 곳", "놓는 높이_m", "폭_m", "높이_m", "깊이_m", "부딪힘", "삼각형", "근거", "설명"])
        w.writerows(rows)
    for r in rows:
        print(*r[:8])


if __name__ == "__main__":
    main()
