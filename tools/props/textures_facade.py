"""건물 겉면 소품에 쓸 재질 그림. python3 tools/props/textures_facade.py → game/props/tex/

색은 철거 전 겉면 사진(LOC_pmru06590~06592, WM019, WM020)에서 많이 보이는 것을 눈으로 골랐다. 사진을 붙이지 않는다.
"""
import numpy as np

import textures as t
from textures import N, flat, fractal, mix, noise, painted, save, step


def main():
    painted("paint_teal", [0.23, 0.45, 0.40], 0.72)
    painted("paint_sky", [0.17, 0.36, 0.53], 0.71)
    painted("paint_white", [0.70, 0.70, 0.64], 0.76)
    y, x = np.mgrid[0:N, 0:N] / N
    f, fine = fractal(40), noise(1)
    dirt = step(noise(5, 60) * 0.5 + f * 0.6, 0.5, 0.95)
    weave = 0.5 + 0.25 * np.sin(x * 2 * np.pi * 128) + 0.25 * np.sin(y * 2 * np.pi * 128)

    def fabric(name, color, stain=0.45, rough=0.85):
        save(name, mix(color * (0.9 + 0.1 * weave[..., None]), flat([0.27, 0.23, 0.17]), dirt * stain), weave * 0.12 + f * 0.3, rough + 0.08 * fine)
    # 파랑·하양 줄무늬 비닐 천막
    band = step(np.abs((x * 8) % 1 - 0.5), 0.22, 0.27)
    fabric("tarp", mix(flat([0.68, 0.70, 0.68]), flat([0.24, 0.40, 0.56]), band), rough=0.5)
    # 초록·크림 줄무늬 차양 천
    band = step(np.abs((x * 5) % 1 - 0.5), 0.24, 0.26)
    fabric("stripe", mix(flat([0.66, 0.62, 0.50]), flat([0.16, 0.34, 0.25]), band))
    # 꽃무늬 커튼
    color = flat([0.66, 0.50, 0.50])
    for k in range(70):
        cx, cy, r0 = t.rng.random(), t.rng.random(), t.rng.uniform(0.018, 0.04)
        dx, dy = (x - cx + 0.5) % 1 - 0.5, (y - cy + 0.5) % 1 - 0.5
        r, a = np.hypot(dx, dy), np.arctan2(dy, dx)
        petal = step(r0 * (0.72 + 0.28 * np.cos(6 * a + k)) - r, 0, 0.003)
        color = mix(color, flat([(0.62, 0.16, 0.20), (0.70, 0.68, 0.60), (0.28, 0.40, 0.30)][k % 3]), petal * 0.9)
    fabric("floral", color, 0.3)
    # 울퉁불퉁한 불투명 유리. 모서리에 때가 앉는다.
    dimple = np.sin(x * 2 * np.pi * 48) * np.sin(y * 2 * np.pi * 48)
    save("frost", mix(flat([0.40, 0.47, 0.46]) * (0.8 + 0.3 * f[..., None]), flat([0.20, 0.19, 0.15]), dirt * 0.6), dimple * 0.12 + fine * 0.05, 0.22 + 0.45 * dirt, bump=1.5)


if __name__ == "__main__":
    main()
