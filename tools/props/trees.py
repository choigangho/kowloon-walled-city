"""주변 동네에 되풀이해 놓는 나무와 산울타리.

python3 tools/props/trees.py  →  game/props/tree_*.gltf, hedge.gltf, data/props_trees.csv

잎이 많아 장소마다 새로 만들면 파일이 커진다. 동네 스크립트는 save()의 many에 자리만 적는다.
나무의 자리와 숲의 짙기는 1980년대 항공사진에서 보이고, 나무의 종류와 모양은 추정이다. 기준점은 줄기 밑 가운데다.
부딪힘은 없으므로 줄기 자리는 동네 스크립트에서 막는다.
"""
import csv
import zlib

import numpy as np

from mesh import Mesh, V
from props import OUT, ROOT

BARK = (0.36, 0.31, 0.26)


def leaves(m, centers, normals, size, tones):
    """마름모 잎. 법선을 나무 바깥쪽으로 눕혀 덩어리째 빛을 받게 한다."""
    n = len(centers)
    d = m.rng.normal(size=(n, 3))
    d[:, 1] = d[:, 1] * 0.5 - 0.25
    d /= np.linalg.norm(d, axis=1, keepdims=True)
    side = np.cross(d, m.rng.normal(size=(n, 3)))
    side /= np.linalg.norm(side, axis=1, keepdims=True)
    long = size * m.rng.uniform(0.7, 1.25, (n, 1))
    pos = np.stack([centers - d * long / 2, centers + side * long * 0.27, centers + d * long / 2, centers - side * long * 0.27], 1).reshape(-1, 3)
    k = np.arange(n)[:, None] * 4
    m.color(0.52, 0.60, 0.30)
    m.add("foliage", pos, np.repeat(normals, 4, 0), np.tile([[0, 0], [1, 0], [1, 1], [0, 1]], (n, 1)), np.vstack([k + (0, 1, 2), k + (0, 2, 3)]), np.repeat(tones, 4))
    m.color()


def tree(m, high, spread, flat, count, size, forks):
    """줄기, 가지, 가지 끝의 잎 덩어리"""
    fork = high * 0.34
    lean = m.rng.uniform(-0.25, 0.25, 2)
    top = V(lean[0], fork, lean[1])
    m.color(*BARK)
    m.tube("plain", [(0, -0.3, 0), (0, 0.15, 0), top * V(0.4, 0.55, 0.4), top], [high * 0.034, high * 0.026, high * 0.022, high * 0.019], 9)
    crown = V(0, high - spread * flat, 0)
    clumps = []
    for i in range(forks):
        a = i / forks * 2 * np.pi * 1.618 * 2 + m.rng.uniform(-0.3, 0.3)
        r = spread * (0.25 if i % 4 == 0 else m.rng.uniform(0.55, 0.82))
        tip = crown + V(np.cos(a) * r, spread * flat * (m.rng.uniform(0.25, 0.6) if i % 4 == 0 else m.rng.uniform(-0.6, 0.35)), np.sin(a) * r)
        knee = top + (tip - top) * 0.5 + V(*m.rng.uniform(-0.05, 0.05, 3)) * high
        m.tube("plain", [top, knee, tip], [high * 0.0085, high * 0.005, high * 0.002], 6, False)
        clumps.append((tip, spread * m.rng.uniform(0.38, 0.54)))
    m.color()
    share = np.array([r ** 2 for _, r in clumps])
    for (tip, r), n in zip(clumps, (count * share / share.sum()).astype(int)):
        o = m.rng.normal(size=(n, 3))
        o /= np.linalg.norm(o, axis=1, keepdims=True)
        out = o * V(1, 0.72, 1)
        depth = m.rng.uniform(0.45, 1.0, (n, 1)) ** 0.5
        p = tip + out * r * depth
        away = p - crown
        nrm = o * 0.6 + away / np.maximum(np.linalg.norm(away, axis=1, keepdims=True), 1e-6) * 0.7 + V(0, 0.25, 0)
        tone = (0.38 + 0.34 * (o[:, 1] * 0.5 + 0.5) + 0.28 * depth[:, 0]) * m.rng.uniform(0.7, 1.15, n)
        leaves(m, p, nrm, size, tone)


def hedge(m, long=2.0, wide=0.8, high=0.95):
    """2m 길이의 산울타리. 이어 놓는다."""
    m.color(0.22, 0.27, 0.13)
    m.box("plain", (long, high - 0.06, wide - 0.08), (0, (high - 0.06) / 2, 0), 0.05)
    m.color()
    n = 1500
    p = m.rng.uniform(-1, 1, (n, 3))
    k = np.where(m.rng.random(n) < 0.45, 1, 2)
    p[np.arange(n), k] = np.where(k == 1, 1, np.sign(p[np.arange(n), k]))
    nrm = np.zeros((n, 3))
    nrm[np.arange(n), k] = p[np.arange(n), k]
    q = p * V(long / 2, high / 2, wide / 2) + V(0, high / 2, 0) + m.rng.normal(0, 0.035, (n, 3))
    q[:, 1] = np.maximum(q[:, 1], 0.06)
    leaves(m, q, nrm + V(0, 0.4, 0) + m.rng.normal(0, 0.25, (n, 3)), 0.16, m.rng.uniform(0.45, 1.0, n) * (0.6 + 0.4 * q[:, 1] / high))


PROPS = {
    "tree_a": (lambda m: tree(m, 7.6, 3.3, 0.62, 3600, 0.31, 15), "옆으로 퍼진 큰 나무. 길가와 마당"),
    "tree_b": (lambda m: tree(m, 9.4, 2.7, 0.95, 3600, 0.31, 16), "키가 큰 나무. 아파트 둘레"),
    "tree_c": (lambda m: tree(m, 4.8, 2.0, 0.72, 2000, 0.26, 11), "작은 나무. 화단과 비탈"),
    "hedge": (hedge, "2m 길이의 산울타리"),
}

if __name__ == "__main__":
    rows = []
    for name, (fn, note) in PROPS.items():
        m = Mesh(zlib.crc32(name.encode()), fine=True)
        fn(m)
        lo, hi = m.bounds()
        m.save(OUT, name)
        rows.append([name, "바닥", 0, *(f"{v:.2f}" for v in hi - lo), "아니오", m.triangles(), "추정", note])
        print(*rows[-1][:8])
    with open(ROOT / "data/props_trees.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["이름", "붙는 곳", "놓는 높이_m", "폭_m", "높이_m", "깊이_m", "부딪힘", "삼각형", "근거", "설명"])
        w.writerows(rows)
