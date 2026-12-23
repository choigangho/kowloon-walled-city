"""먼 배경의 지형 높이 data/around/far_dem.npz를 만든다. 자료가 바뀔 때만 돌리고 bake.sh에서는 부르지 않는다.

쓰는 법: python3 tools/far/dem.py N22E114.hgt
원본: 미국 NASA SRTM 1초(약 30m) 격자. https://registry.opendata.aws/terrain-tiles/ 의 skadi/N22/N22E114.hgt.gz
2000년에 잰 표면 높이라 도시에서는 건물이 섞여 있다. 낮은 땅은 둘레의 낮은 값을 골라 건물을 걷어 낸다(추정).
"""
import sys

import numpy as np
from scipy.ndimage import gaussian_filter, minimum_filter

raw = np.fromfile(sys.argv[1], ">i2").reshape(3601, 3601).astype(float)


def lonlat(x, y):
    """측량 좌표(E - 837500, N - 821300)를 경위도로. 이 둘레에서만 쓰는 어림이며 봉우리로 확인했다."""
    e, n = 837500 + x, 821300 + y
    lat = 22 + 18 / 60 + 43.68 / 3600 + (n - 819069.80) / 110740 - 5.5 / 3600
    lon = 114 + 10 / 60 + 42.80 / 3600 + (e - 836694.05) / (111320 * np.cos(np.radians(22.33))) + 8.8 / 3600
    return lon, lat


def pick(grid, x, y):
    lon, lat = lonlat(x, y)
    r, c = (23 - lat) * 3600, (lon - 114) * 3600
    i, j = r.astype(int), c.astype(int)
    u, v = r - i, c - j
    return grid[i, j] * (1 - u) * (1 - v) + grid[i + 1, j] * u * (1 - v) + grid[i, j + 1] * (1 - u) * v + grid[i + 1, j + 1] * u * v


low = gaussian_filter(minimum_filter(gaussian_filter(raw, 0.7), 7), 3)
t = np.clip((gaussian_filter(raw, 4) - 45) / 60, 0, 1)
t = t * t * (3 - 2 * t)
ground = np.maximum(low * (1 - t) + raw * t, -5)
out = {}
for name, (x0, y0, x1, y1, step) in {"near": (-3600, -1200, 5400, 4800, 30), "wide": (-9900, -10800, 9900, 9900, 90)}.items():
    x, y = np.meshgrid(np.arange(x0, x1 + 1, step), np.arange(y0, y1 + 1, step), indexing="ij")
    out[name] = np.round(pick(ground, x, y) * 10).astype("<i2")  # 0.1m
    out[name + "_box"] = np.array([x0, y0, x1, y1, step], "<i4")
np.savez_compressed("data/around/far_dem.npz", **out)
print({k: v.shape for k, v in out.items()})
