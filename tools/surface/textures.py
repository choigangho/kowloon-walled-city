"""벽, 바닥, 천장 재질 그림. python3 tools/surface/textures.py [이름 ...]  →  game/surface/*.jpg

철거 전 사진에서 본 표면을 잡음과 도형으로 새로 그린다. 사진의 화소는 쓰지 않는다. 표마다 본 사진은 docs/surfaces.md에 있다.
재질 하나가 그림 두 장이다. 이름.jpg는 색, 이름_d.jpg는 R·G 요철 방향, B 거칠기. 가장자리가 이어진다.
"""
import sys
import zlib
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage as nd
from scipy.spatial import cKDTree

OUT = Path(__file__).resolve().parents[2] / "game/surface"
N = 1024
FX, FY = np.meshgrid(np.fft.rfftfreq(N) * N, np.fft.fftfreq(N) * N)
Y, X = np.mgrid[0:N, 0:N] / N
rng = np.random.default_rng(0)


def field(low, high, slope=1.0, sx=1.0, sy=1.0):
    """이어지는 잡음을 순위로 고르게 편 값 0~1. low~high는 한 장에 들어가는 굴곡 수, sx·sy가 1보다 작으면 그 방향으로 길어진다."""
    k = np.hypot(FX / sx, FY / sy)
    gain = np.where((k >= low) & (k <= high * 2), np.maximum(k, 1e-6) ** -slope * np.exp(-((k / high) ** 2)), 0)
    a = np.fft.irfft2(np.fft.rfft2(rng.standard_normal((N, N))) * gain, (N, N))
    edges = np.quantile(a[::4, ::4], np.linspace(0, 1, 257))
    return np.interp(a, edges, np.linspace(0, 1, 257)).astype(np.float32)


def step(a, lo, hi):
    t = np.clip((a - lo) / (hi - lo), 0, 1)
    return t * t * (3 - 2 * t)


def blur(a, s):
    return nd.gaussian_filter(a, s, mode="wrap")


def warp(a, amount, low=3, high=20):
    """그림을 잡음으로 조금 밀어 기계로 그린 선처럼 보이지 않게 한다."""
    dx, dy = (field(low, high, 1.5) - 0.5) * amount * N, (field(low, high, 1.5) - 0.5) * amount * N
    return nd.map_coordinates(a, [Y * N + dy, X * N + dx], order=1, mode="grid-wrap")


def mix(a, b, t):
    return a + (np.asarray(b, np.float32) - a) * (t[..., None] if np.ndim(t) == 2 else t)


def flat(*rgb):
    return np.ones((N, N, 3), np.float32) * np.array(rgb, np.float32)


def cracks(low, high, width=0.012, keep=0.5):
    """가는 금. 뒤틀린 다각형의 변에서 일부만 남긴다. low는 가로에 놓이는 다각형 수, high는 잔물결의 굴곡 수."""
    count = max(5, int(low * low))
    dx, dy = ((field(2, high * 2, 1.5) - 0.5) * 0.55 / low for _ in "xy")
    near, _ = cKDTree(rng.random((count, 2)), boxsize=1.0).query(np.stack([(X + dx) % 1, (Y + dy) % 1], -1).reshape(-1, 2), k=2, workers=-1)
    gap = (near[:, 1] - near[:, 0]).reshape(N, N) * N
    line = np.exp(-((gap / (width * 160)) ** 2)).astype(np.float32)
    return line * step(field(2, 7, 1.2), 1 - keep, 1 - keep + 0.15)


def trowel(length=46):
    """흙손 자국. 휘어진 방향을 따라 잡음을 문지른다."""
    angle = field(1, 5, 1.6) * 7.0
    grain, total = rng.random((N, N)).astype(np.float32), 0
    y, x = Y * N, X * N
    for _ in range(length // 2):
        total = total + nd.map_coordinates(grain, [y, x], order=1, mode="grid-wrap")
        i, j = y.astype(int) % N, x.astype(int) % N
        x, y = x + 2 * np.cos(angle[i, j]), y + 2 * np.sin(angle[i, j])
    total = total - blur(total, 9)
    return np.clip(0.5 + total / (total.std() * 5), 0, 1)


def mould(amount=0.002, size=1.6):
    """무리 지어 핀 검은 점"""
    seeds = (rng.random((N, N)) < amount * 6 * step(field(3, 14, 1.3), 0.52, 0.9)).astype(np.float32)
    big = (rng.random((N, N)) < amount * step(field(3, 14, 1.3), 0.55, 0.9)).astype(np.float32)
    return np.clip(blur(seeds, size) * size**2 * 5 + blur(big, size * 2.6) * size**2 * 30, 0, 1)


def drips(sx=1.0, start=0.62):
    """아래로 흐른 줄. 굵은 것과 가는 것이 섞인다."""
    wide = field(5, 40, 0.7, sx, 0.045)
    thin = field(20, 160, 0.4, sx, 0.02)
    return step(wide * 0.6 + thin * 0.4, start, 0.98)


def save(name, rgb, height, rough, metres, bump=1.0):
    """height는 mm, metres는 그림 한 장의 폭."""
    scale = bump * N / (metres * 1000)
    dx = (np.roll(height, -1, 1) - np.roll(height, 1, 1)) * 0.5 * scale
    dy = (np.roll(height, -1, 0) - np.roll(height, 1, 0)) * 0.5 * scale
    length = np.sqrt(dx**2 + dy**2 + 1)
    data = np.dstack([-dx / length * 0.5 + 0.5, dy / length * 0.5 + 0.5, np.broadcast_to(rough, (N, N))])
    for suffix, image, quality in (("", rgb, 88), ("_d", data, 90)):
        Image.fromarray((np.clip(image, 0, 1) * 255 + 0.5).astype(np.uint8)).save(OUT / f"{name}{suffix}.jpg", quality=quality, subsampling=0)


CEMENT = (0.44, 0.43, 0.395)


def cement_base():
    """시멘트 색, 요철(mm), 모래알"""
    arcs, sand, cloud = trowel(), field(120, 500, 0.0), field(2, 60, 1.4)
    color = flat(*CEMENT) * (0.74 + 0.40 * cloud + 0.10 * (arcs - 0.5) + 0.16 * (sand - 0.5))[..., None]
    return color, 0.22 * arcs + 0.30 * sand + 4.0 * field(2, 14, 1.8), cloud


# --- 벽 -----------------------------------------------------------------
def render():
    """칠하지 않은 시멘트 벽(GW17592 오른쪽). 흙손 자국 위로 길고 흐린 세로 얼룩과 곰팡이 점."""
    color, height, _ = cement_base()
    color = mix(color, color * [0.60, 0.64, 0.58], drips(1.0, 0.42) * 0.85)
    color = mix(color, color * 1.28, step(field(3, 30, 0.8, 1.0, 0.07), 0.62, 1.0) * 0.6)
    line = cracks(2, 9, keep=0.30)
    pits = blur((rng.random((N, N)) < 0.0007).astype(np.float32), 1.8) * 22
    color = mix(color, (0.13, 0.13, 0.115), np.clip(line * 0.7 + mould(0.0006, 1.2) * 0.6 + pits * 0.6, 0, 0.9))
    save("render", color, height - 0.9 * line - 1.3 * pits, 0.90, 2.4)


def limewash():
    """여러 번 덧바른 석회칠이 얇게 일어난 벽(GW17592 왼쪽, WM031 왼쪽)"""
    color, height, _ = cement_base()
    shape = field(3, 90, 1.15)
    for level, paint in ((0.30, (0.47, 0.49, 0.43)), (0.40, (0.55, 0.565, 0.52)), (0.52, (0.64, 0.635, 0.585))):
        edge = warp(shape, 0.012) * 0.86 + field(40, 260, 0.6) * 0.14
        cover = step(edge, level, level + 0.012)
        lip = np.clip(blur(cover, 1.0) - blur(cover, 5.0), 0, 1)
        brush = field(12, 220, 0.5, 0.12, 1.0)
        color = mix(color, flat(*paint) * (0.86 + 0.16 * brush + 0.10 * field(2, 20, 1.3))[..., None], cover * 0.94)
        color = mix(color, (0.72, 0.71, 0.66), lip * 0.5)
        color *= 1 - 0.55 * (np.clip(blur(cover, 3.0) - cover, 0, 1))[..., None]
        height = height * (1 - 0.35 * cover) + 0.65 * cover + 0.5 * lip
    color = mix(color, color * [0.44, 0.45, 0.40], drips(1.3, 0.55) * 0.75)
    color = mix(color, (0.10, 0.105, 0.09), np.clip(mould(0.002, 1.5), 0, 1) * 0.7)
    save("limewash", color, height, 0.93, 2.4)


def roughcast():
    """모래를 뿌려 우둘투둘한 벽(WM031 왼쪽 위). 파인 곳에 때가 앉았다."""
    bumps = field(45, 110, 0.0) * 0.7 + field(110, 300, 0.0) * 0.3
    pit = step(bumps, 0.50, 0.18)
    cloud = field(2, 40, 1.3)
    color = flat(0.54, 0.545, 0.51) * (0.72 + 0.42 * cloud + 0.10 * bumps)[..., None]
    color = mix(color, (0.15, 0.15, 0.135), pit * (0.22 + 0.45 * step(cloud, 0.7, 0.2)))
    color = mix(color, color * [0.55, 0.55, 0.50], drips(0.8, 0.5) * 0.6)
    save("roughcast", color, 1.5 * step(bumps, 0.15, 0.85), 0.95, 0.9)


def drip():
    """흰 칠이 바래고 가는 물줄기가 촘촘히 흐른 벽(fl_cba328dd 오른쪽)"""
    color, height, cloud = cement_base()
    thin = step(field(3, 40, 1.2, 1.0, 0.5) * 0.65 + field(8, 110, 0.7, 1.0, 0.05) * 0.35, 0.10, 0.50)
    color = mix(color, flat(0.67, 0.655, 0.60) * (0.86 + 0.2 * cloud)[..., None], thin * 0.9)
    for wide, tone, amount in ((1.6, (0.40, 0.37, 0.30), 0.45), (0.5, (0.27, 0.25, 0.21), 0.42), (3.0, (0.44, 0.40, 0.32), 0.35)):
        color = mix(color, tone, drips(wide, 0.55) * amount)
    speck = step(field(60, 400, 0.2), 0.90, 0.97)
    color = mix(color, (0.17, 0.16, 0.135), speck * 0.30 + mould(0.0006, 1.2) * 0.4)
    save("drip", color, height * 0.8 + 0.3 * thin, 0.88, 2.4)


def cream():
    """누렇게 바랜 크림색 외벽 칠(fl_a3224d4c, fl_7fd654cb). 실금이 많고 군데군데 배가 부르다."""
    sand, cloud = field(80, 420, 0.1), field(2, 50, 1.4)
    blister = step(field(6, 40, 1.4), 0.80, 0.97)
    color = flat(0.66, 0.60, 0.46) * (0.82 + 0.26 * cloud + 0.10 * (sand - 0.5))[..., None]
    line = np.clip(cracks(3, 14, keep=0.5) + cracks(7, 30, 0.008, 0.35), 0, 1)
    chip = step(field(5, 120, 1.1) + 0.25 * blister, 1.0, 1.02)
    lip = np.clip(blur(chip, 3) - chip, 0, 1)
    color = mix(color, flat(*CEMENT) * (0.75 + 0.4 * sand)[..., None], chip)
    color = mix(color, (0.27, 0.225, 0.145), np.clip(line * 0.65 + drips(1.0, 0.6) * 0.5 + lip * 0.6, 0, 0.8))
    save("cream", color, 0.6 * sand + 2.2 * blister - 1.1 * line - 1.2 * chip + 2.0 * field(2, 12, 1.8), 0.82, 2.4)


def grid(nx, ny, gap, shift=0.0):
    """타일 칸. 줄눈이 0인 가림, 칸마다 다른 난수 세 개, 칸 안의 좌표(-0.5~0.5)."""
    v = Y * ny
    j = np.floor(v).astype(int)
    u = X * nx + shift * (j % 2)
    i = np.floor(u).astype(int) % nx
    du, dv = (0.5 - np.abs(u % 1 - 0.5)) / nx, (0.5 - np.abs(v % 1 - 0.5)) / ny
    face = step(np.minimum(du, dv), gap * 0.45, gap)
    dome = step(np.minimum(du, dv), gap * 0.6, gap * 2.6)
    return face, dome, [rng.random((ny, nx))[j, i].astype(np.float32) for _ in range(3)], u % 1 - 0.5, v % 1 - 0.5


def glazed(name, nx, ny, colour, metres, shift=0.0, art=None, grout=(0.33, 0.30, 0.24), gap=0.0022, lost=0.0):
    """유약 바른 벽 타일. 칸마다 색과 기울기가 조금 다르고, 줄눈 가까이 때가 낀다."""
    face, dome, (tone, tilt, roll), u, v = grid(nx, ny, gap / metres, shift)
    color = flat(*colour) * (0.93 + 0.09 * tone + 0.05 * field(2, 30, 1.2))[..., None]
    if art is not None:
        color = art(color, u, v, nx, ny)
    craze = cracks(14, 50, 0.005, 0.3)
    color = mix(color, color * 0.72, craze * step(tone, 0.55, 0.75) * 0.7)
    color = mix(color, (0.40, 0.31, 0.18), (1 - dome) * 0.35 + step(field(3, 60, 1.0, 1.0, 0.25), 0.72, 1.0) * 0.22)
    gone = (roll < lost).astype(np.float32) * face
    color = mix(color, flat(0.36, 0.345, 0.31) * (0.7 + 0.5 * field(30, 300, 0.4))[..., None], gone)
    color = mix(flat(*grout) * (0.6 + 0.6 * field(3, 80, 0.8))[..., None], color, face)
    height = 1.5 * dome + (tilt - 0.5) * 0.7 * u * dome + (tone - 0.5) * 0.7 * v * dome - gone * (3 + 1.5 * field(20, 200, 0.4))
    rough = 0.80 - 0.62 * face * (1 - gone) + 0.25 * step(field(3, 60, 1.0), 0.6, 1.0)
    save(name, color, height, rough, metres)


def flower_art(color, u, v, nx, ny):
    """한 칸 건너 찍힌 황토색 풀꽃 무늬(fl_29e947bf 오른쪽 벽). 굽은 줄기 다섯과 끝의 붉은 점."""
    i, j = np.floor(X * nx).astype(int), np.floor(Y * ny).astype(int)
    here = ((i + j) % 2 == 0).astype(np.float32)
    ink, dots = np.zeros((N, N), np.float32), np.zeros((N, N), np.float32)
    t = np.linspace(0, 1, 26)
    for bend, reach in ((-0.40, 0.17), (-0.24, 0.27), (0.0, 0.29), (0.24, 0.27), (0.40, 0.17)):
        px, py = bend * t**1.3, 0.24 - (0.24 + reach) * np.sin(t * (1.6 + 2.2 * abs(bend)))
        for a, b, s in zip(px, py, t):
            ink = np.maximum(ink, step(np.hypot(u - a, v - b), 0.030 - 0.014 * s, 0.012 - 0.008 * s))
        dots = np.maximum(dots, step(np.hypot(u - px[-1], v - py[-1]), 0.036, 0.018))
    color = mix(color, (0.68, 0.53, 0.24), ink * here * 0.85)
    return mix(color, (0.60, 0.29, 0.15), dots * here * 0.8)


def white_tile():
    """東頭村道 진료소의 가로로 긴 흰 타일(fl_bc1fcfc1). 반 칸씩 어긋나고 떨어진 종이 자국이 남았다."""
    def paper(color, u, v, nx, ny):
        w = np.zeros((N, N), np.float32)
        for _ in range(5):
            x, y, a, b = rng.random(), rng.random(), rng.uniform(0.07, 0.14), rng.uniform(0.05, 0.12)
            w = np.maximum(w, ((np.abs((X - x + 0.5) % 1 - 0.5) < a) & (np.abs((Y - y + 0.5) % 1 - 0.5) < b)) * rng.uniform(0.4, 1.0))
        torn = w * step(field(4, 80, 1.1), 0.40, 0.45)
        return mix(color, (0.62, 0.54, 0.40), torn * 0.55)
    glazed("tile_white", 10, 20, (0.76, 0.755, 0.71), 2.0, 0.5, paper, lost=0.012)


def tile_flower():
    glazed("tile_flower", 8, 8, (0.78, 0.73, 0.58), 1.2, art=flower_art, grout=(0.55, 0.48, 0.35))


def tile_pink():
    """치과의 분홍 잔타일(GW19655). 2.5cm쯤 되는 칸마다 색이 조금씩 다르다."""
    def tint(color, u, v, nx, ny):
        i, j = np.floor(X * nx).astype(int), np.floor(Y * ny).astype(int)
        r = rng.random((ny, nx))[j, i]
        color = mix(color, (0.72, 0.52, 0.50), step(r, 0.72, 0.74) * 0.8)
        return mix(color, (0.46, 0.24, 0.25), step(r, 0.10, 0.08) * 0.8)
    glazed("tile_pink", 40, 40, (0.62, 0.375, 0.365), 1.0, art=tint, grout=(0.60, 0.52, 0.48), gap=0.0018)


def marble():
    """초록빛 도는 회색 돌무늬 판(fl_29e947bf 안쪽 벽). 세로결이 흐르고 번들거린다."""
    vein = np.abs(warp(field(3, 40, 1.0, 1.0, 0.06), 0.012) - 0.5) * 2
    cloud = field(2, 40, 1.2, 1.0, 0.25)
    color = mix(flat(0.50, 0.525, 0.47), (0.36, 0.385, 0.335), step(cloud, 0.35, 0.9))
    color = mix(color, (0.35, 0.28, 0.17), step(vein, 0.22, 0.0) * 0.32)
    color = mix(color, (0.62, 0.63, 0.57), step(field(10, 120, 0.7, 1.0, 0.05), 0.78, 0.98) * 0.5)
    joint = np.minimum(np.abs((X * 4) % 1 - 0.5), 0.5)
    seam = step(joint, 0.4960, 0.4985) + step(np.abs((Y * 2) % 1 - 0.5), 0.4980, 0.4993)
    seam = np.clip(seam, 0, 1)
    color = mix(color, (0.16, 0.15, 0.12), seam * 0.8)
    save("marble", color, -1.5 * seam + 0.15 * field(2, 12, 1.6), 0.24 + 0.22 * step(field(3, 40, 1.0), 0.55, 1.0) + 0.4 * seam, 2.4)


def boards():
    """그을음과 기름때가 앉은 널판 칸막이(fl_cba328dd 왼쪽)"""
    n = 10
    at = X * n
    i = np.floor(at).astype(int) % n
    tone, slide = rng.random(n)[i], (rng.random(n) * N).astype(int)[i]
    rows, cols = np.mgrid[0:N, 0:N]
    grain = field(14, 240, 0.7, 1.0, 0.035)[(rows + slide) % N, (cols + slide) % N]
    ring = field(4, 30, 1.2, 1.0, 0.10)[(rows + slide) % N, cols]
    grain = 0.55 * grain + 0.45 * np.abs((ring * 7) % 1 - 0.5) * 2
    color = mix(flat(0.27, 0.165, 0.085), (0.56, 0.40, 0.23), grain) * (0.68 + 0.5 * tone)[..., None]
    gap = step(np.abs(at % 1 - 0.5), 0.478, 0.492)
    nail = np.zeros((N, N), np.float32)
    for y in (0.12, 0.62):
        nail = np.maximum(nail, step(np.hypot((np.abs(at % 1 - 0.5) - 0.32) / n, Y - y), 0.0045, 0.0025))
    soot = step(field(2, 24, 1.3, 1.0, 0.35), 0.45, 1.0)
    color = mix(color, (0.055, 0.045, 0.035), np.clip(soot * 0.72 + gap + nail * 0.8, 0, 0.97))
    save("boards", color, 0.8 * grain - 5 * gap + (tone - 0.5) * 1.5, 0.78 - 0.25 * soot, 1.6)


def paint():
    """실내에 바른 유성 칠. 붓결과 롤러 자국, 물집, 가는 금. 색은 셰이더가 곱하므로 밝은 회색으로 둔다."""
    brush, orange = field(16, 260, 0.4, 0.09, 1.0), field(90, 260, 0.0)
    blister = step(field(8, 50, 1.2), 0.86, 0.99)
    line = cracks(3, 14, 0.008, 0.35)
    color = flat(0.80, 0.80, 0.785) * (0.93 + 0.035 * brush + 0.09 * field(2, 40, 1.3))[..., None]
    color = mix(color, (0.34, 0.31, 0.25), np.clip(line * 0.6 + drips(1.4, 0.66) * 0.38 + mould(0.0006) * 0.5, 0, 0.8))
    save("paint", color, 0.18 * brush + 0.35 * orange + 1.8 * blister - 0.8 * line + 1.8 * field(2, 10, 1.8), 0.55 + 0.2 * field(3, 60, 1.0), 2.4)


def teal():
    """청록색 칠이 여러 겹 일어난 벽(GW17593 아래층의 청록 벽). 벗겨진 가장자리로 먼저 칠한 누런 칠과 시멘트가 드러난다."""
    color, height, cloud = cement_base()
    shape = warp(field(2, 70, 1.35), 0.014) * 0.88 + field(40, 260, 0.6) * 0.12
    brush = field(12, 220, 0.5, 0.12, 1.0)
    for level, coat in ((0.14, (0.60, 0.56, 0.42)), (0.25, (0.30, 0.435, 0.40))):
        cover = step(shape, level, level + 0.010)
        lip = np.clip(blur(cover, 1.0) - blur(cover, 5.0), 0, 1)
        color = mix(color, flat(*coat) * (0.84 + 0.14 * brush + 0.20 * cloud)[..., None], cover * 0.95)
        color = mix(color, color * 1.25, lip * 0.6)
        color *= 1 - 0.55 * np.clip(blur(cover, 3.0) - cover, 0, 1)[..., None]
        height = height * (1 - 0.35 * cover) + 0.6 * cover + 0.5 * lip
    line = cracks(3, 14, 0.008, 0.4)
    color = mix(color, (0.12, 0.13, 0.11), np.clip(line * 0.6 + drips(1.2, 0.58) * 0.55 + mould(0.001, 1.4) * 0.6, 0, 0.85))
    save("teal", color, height - 0.8 * line, 0.72, 2.4)


def brick():
    """미장이 떨어져 붉은 벽돌이 드러난 벽. 한 장 22x6.5cm, 줄눈 1cm(추정)."""
    face, dome, (tone, tilt, roll), u, v = grid(10, 30, 0.0052, 0.5)
    sand = field(60, 420, 0.1)
    color = mix(flat(0.40, 0.235, 0.175), (0.26, 0.165, 0.13), tone) * (0.70 + 0.35 * sand + 0.20 * field(2, 40, 1.2))[..., None]
    color = mix(color, (0.42, 0.40, 0.34), step(field(4, 90, 1.0), 0.70, 0.95) * 0.5)  # 허옇게 뜬 소금기와 남은 석회
    color = mix(flat(0.36, 0.34, 0.29) * (0.55 + 0.6 * sand)[..., None], color, face)
    height = 5.0 * dome * (0.7 + 0.3 * tone) + 0.8 * sand + (tilt - 0.5) * 1.2 * u * dome
    base, rough_height, cloud = cement_base()
    shape = warp(field(2, 80, 1.4), 0.02)
    cover = step(shape, 0.40, 0.408)  # 남은 미장
    lip = np.clip(blur(cover, 1.0) - blur(cover, 6.0), 0, 1)
    color *= 1 - 0.65 * np.clip(blur(cover, 5.0) - cover, 0, 1)[..., None]
    color = mix(color, mix(base, flat(0.60, 0.585, 0.52) * (0.8 + 0.3 * cloud)[..., None], 0.55), cover)
    color = mix(color, (0.60, 0.58, 0.52), lip * 0.15)
    color = mix(color, color * [0.42, 0.42, 0.37], np.clip(drips(1.1, 0.55) * 0.75 + mould(0.001) * 0.5, 0, 0.9))
    save("brick", color, height * (1 - cover) + (6 + rough_height * 0.8) * cover, 0.93, 2.4, 0.6)


def tile_green():
    """짙은 녹색 잔타일(紙皮石). 1950~60년대 홍콩에서 가장 흔했다는 글만 있고 성채 사진은 없다. 크기 2.5cm는 추정."""
    def tint(color, u, v, nx, ny):
        i, j = np.floor(X * nx).astype(int), np.floor(Y * ny).astype(int)
        r = rng.random((ny, nx))[j, i]
        color = mix(color, (0.30, 0.42, 0.34), step(r, 0.74, 0.76) * 0.8)
        return mix(color, (0.10, 0.17, 0.14), step(r, 0.16, 0.14) * 0.8)
    glazed("tile_green", 40, 40, (0.18, 0.295, 0.235), 1.0, art=tint, grout=(0.40, 0.385, 0.33), gap=0.0020, lost=0.02)


# --- 천장 ---------------------------------------------------------------
def stipple():
    """치과의 뿜칠 천장(GW19655). 잔 알갱이가 도드라진다."""
    bumps = field(50, 130, 0.0)
    grain = step(bumps, 0.45, 0.95)
    color = flat(0.76, 0.75, 0.71) * (0.76 + 0.16 * grain + 0.12 * field(2, 20, 1.3))[..., None]
    color = mix(color, (0.42, 0.34, 0.22), step(field(3, 30, 1.2), 0.80, 1.0) * 0.45)
    save("stipple", color, 3.4 * grain, 0.92, 1.2)


def slab():
    """거푸집 널 자국이 남은 콘크리트 천장에 흰 칠이 일어난 모습. 물이 샌 자리에 둥근 테가 겹친다."""
    n = 12
    at = Y * n
    j = np.floor(at).astype(int) % n
    board = rng.random(n)[j]
    ridge = step(np.abs(at % 1 - 0.5), 0.470, 0.496)
    grain = field(20, 260, 0.5, 0.05, 1.0)
    color = flat(0.41, 0.40, 0.365) * (0.76 + 0.22 * board + 0.14 * grain + 0.14 * field(3, 60, 1.0))[..., None]
    wash = step(field(2, 70, 1.45) * 0.93 + 0.07 * board, 0.17, 0.19)
    color = mix(color, flat(0.69, 0.68, 0.625) * (0.86 + 0.16 * field(2, 40, 1.3) + 0.05 * grain)[..., None], wash * 0.92)
    curl = np.clip(blur(wash, 1.2) - blur(wash, 6), 0, 1)
    color *= 1 - 0.6 * np.clip(blur(wash, 4) - wash, 0, 1)[..., None]
    for _ in range(5):  # 물 테
        x, y, r = rng.random(), rng.random(), rng.uniform(0.05, 0.15)
        d = np.hypot((X - x + 0.5) % 1 - 0.5, (Y - y + 0.5) % 1 - 0.5) + (field(3, 24, 1.3) - 0.5) * 0.09
        color = mix(color, (0.36, 0.27, 0.14), np.exp(-(((d - r) / 0.007) ** 2)) * 0.55 + step(d, r, r * 0.3) * 0.22)
    save("slab", color, 1.6 * board + 1.8 * ridge + 0.6 * grain + 0.7 * wash + 1.2 * curl, 0.90, 2.4)


# --- 바닥 ---------------------------------------------------------------
def broken():
    """덧바른 시멘트가 깨지고 갈라진 골목 바닥(WM031, GW17592). 얇은 층이 계단처럼 떨어졌다."""
    shape = warp(field(3, 60, 1.25), 0.03)
    grit = field(70, 420, 0.0)
    color = flat(0.40, 0.39, 0.35) * (0.62 + 0.5 * grit)[..., None]
    height = 2.6 * grit
    for level, tone in ((0.28, 0.82), (0.50, 1.0), (0.73, 1.14)):
        cover = step(shape + 0.05 * (field(20, 160, 0.6) - 0.5), level, level + 0.010)
        skin = flat(0.43, 0.42, 0.385) * tone * (0.80 + 0.25 * field(4, 90, 0.9) + 0.12 * grit)[..., None]
        color = mix(color, skin, cover * 0.9)
        color *= 1 - 0.75 * np.clip(blur(cover, 3.5) - cover, 0, 1)[..., None]
        height = height * (1 - 0.6 * cover) + cover * 3.5
    line = np.clip(cracks(2, 9, 0.02, 0.6) + cracks(5, 22, 0.012, 0.4), 0, 1)
    stones = step(field(30, 80, 0.0), 0.90, 0.95) * step(shape, 0.50, 0.40)
    color = mix(color, (0.09, 0.085, 0.07), line * 0.8)
    color = mix(color, flat(0.50, 0.48, 0.42) * (0.7 + 0.5 * field(20, 60, 0.2))[..., None], stones * 0.6)
    save("floor_broken", color, height - 4 * line + 3 * stones, 0.88, 2.4)


def worn():
    """사람 발에 닳아 매끈해진 실내 시멘트 바닥"""
    arcs, cloud, sand = trowel(60), field(2, 50, 1.4), field(120, 480, 0.0)
    color = flat(0.42, 0.405, 0.365) * (0.70 + 0.38 * cloud + 0.10 * (arcs - 0.5) + 0.14 * (sand - 0.5))[..., None]
    patch = step(warp(field(2, 14, 1.8), 0.02), 0.74, 0.75)
    color = mix(color, color * 1.22, patch * 0.8)
    line = cracks(2, 8, 0.015, 0.45)
    spill = step(field(2, 60, 1.4), 0.60, 1.0)
    color = mix(color, (0.10, 0.095, 0.08), np.clip(line * 0.75 + spill * 0.32 + mould(0.0004, 1.4) * 0.4, 0, 0.9))
    save("floor_worn", color, 0.25 * arcs + 0.4 * sand - 1.6 * line + 0.8 * patch, 0.72 - 0.28 * spill, 2.4)


def tiled_floor(name, color, face, dome, tone, metres, grout, dirt=0.35):
    """바닥 타일 공통: 칸마다 다른 색, 줄눈 때, 닳은 자리"""
    color = color * (0.88 + 0.16 * tone)[..., None]
    wear = step(field(2, 40, 1.2), 0.35, 1.0)
    color = mix(color, (0.21, 0.18, 0.13), wear * dirt)
    color = mix(flat(*grout) * (0.6 + 0.5 * field(3, 90, 0.8))[..., None], color, face)
    save(name, color, 1.1 * dome, 0.30 + 0.30 * wear + 0.35 * (1 - face), metres)


def floor_mosaic():
    """만두 작업장 바닥(fl_29e947bf): 회색 네모를 흰 막대가 두르고 네 귀에 검은 점이 놓인다. 한 무늬 8cm."""
    n, metres, bar = 12, 0.96, 0.30
    u, v = (X * n) % 1, (Y * n) % 1
    inx, iny = u < bar, v < bar
    du = np.where(inx, np.minimum(u, bar - u), np.minimum(u - bar, 1 - u))
    dv = np.where(iny, np.minimum(v, bar - v), np.minimum(v - bar, 1 - v))
    edge = np.minimum(du, dv)
    i, j = np.floor(X * n).astype(int), np.floor(Y * n).astype(int)
    tone = rng.random((n * 2, n * 2))[j * 2 + iny, i * 2 + inx]
    color = flat(0.47, 0.475, 0.45)
    color[inx ^ iny] = (0.74, 0.725, 0.65)
    color[inx & iny] = (0.05, 0.05, 0.05)
    tiled_floor("floor_mosaic", color, step(edge, 0.010, 0.024), step(edge, 0.01, 0.07), tone, metres, (0.24, 0.215, 0.17))


def floor_dots():
    """치과 바닥(GW19655): 잿빛 도는 자주색 잔타일에 짙은 네모가 엇갈려 박혔다."""
    n = 36
    i, j = np.floor(X * n).astype(int), np.floor(Y * n).astype(int)
    face, dome, (tone, _, _), _, _ = grid(n, n, 0.0016)
    dark = ((i // 2 + 3 * ((j // 2) // 2 % 2) // 2) % 3 == 0) & ((j // 2) % 2 == 0)
    color = flat(0.41, 0.325, 0.325)
    color[dark] = (0.13, 0.085, 0.095)
    tiled_floor("floor_dots", color, face, dome, tone, 1.0, (0.20, 0.16, 0.15), 0.3)


def floor_small():
    """사탕 작업장 바닥(fl_cba328dd): 2.5cm 베이지 잔타일. 대부분 검은 때에 덮였고 닳은 데만 드러난다."""
    face, dome, (tone, _, _), _, _ = grid(40, 40, 0.0024)
    tiled_floor("floor_small", flat(0.56, 0.49, 0.36), face, dome, tone, 1.0, (0.07, 0.06, 0.05), 0.35)


def granite():
    """골목을 가로질러 깐 긴 화강석(남문 유적의 WM105, WM121). 길이와 폭이 제각각이고 모서리가 닳아 둥글다. 틈은 흙과 이끼가 메웠다."""
    rows, long = np.array([0.0, 0.155, 0.31, 0.50, 0.66, 0.835, 1.0]), np.zeros((N, N), np.float32)
    wave = (field(2, 12, 1.6) - 0.5) * 0.012
    y = (Y + wave) % 1
    j = np.clip(np.searchsorted(rows, y, "right") - 1, 0, 5)
    side = np.minimum(y - rows[j], rows[j + 1] - y)
    tone = np.zeros((N, N), np.float32)
    for k in range(6):
        cuts = np.sort((rng.random() + np.array([0, 0.36, 0.71]) + rng.uniform(-0.06, 0.06, 3)) % 1)
        gap = np.abs((X[..., None] + wave[..., None] - cuts + 0.5) % 1 - 0.5).min(-1)
        long = np.where(j == k, gap, long)
        tone = np.where(j == k, rng.random(3)[np.searchsorted(cuts, (X + wave) % 1) % 3], tone)
    edge = np.minimum(side, long) + (field(20, 120, 0.8) - 0.5) * 0.004
    face, dome = step(edge, 0.0025, 0.0065), step(edge, 0.002, 0.024)
    salt, cloud = field(110, 480, 0.0), field(2, 60, 1.3)
    color = mix(flat(0.45, 0.44, 0.405), (0.52, 0.47, 0.425), tone) * (0.64 + 0.30 * cloud + 0.16 * tone + 0.22 * (salt - 0.5))[..., None]
    color = mix(color, (0.13, 0.13, 0.125), step(field(140, 500, 0.0), 0.86, 0.97) * 0.45)  # 검은 운모
    chisel = step(field(24, 90, 0.2, 1.0, 0.45), 0.72, 0.95) * (1 - 0.6 * step(cloud, 0.4, 0.8))
    color = mix(color, color * 0.72, chisel * 0.6)
    line = cracks(2, 7, 0.012, 0.25)
    color = mix(color, (0.10, 0.095, 0.08), line * 0.7)
    mud = mix(flat(0.12, 0.11, 0.085), (0.13, 0.155, 0.075), step(field(3, 30, 1.2), 0.5, 0.8)) * (0.6 + 0.7 * field(40, 300, 0.3))[..., None]
    color = mix(mud, color, face)
    color *= (0.62 + 0.38 * dome)[..., None]
    save("floor_granite", color, 9 * dome + 0.9 * salt - 1.6 * chisel - 3 * line + 4 * (tone - 0.5) * dome, 0.80, 2.4)


def scored():
    """미끄러지지 않게 줄눈을 그은 시멘트 바닥(추정). 한 칸 40cm. 군데군데 깨지고 새로 바른 칸이 있다."""
    face, _, (tone, _, roll), _, _ = grid(6, 6, 0.0042)
    arcs, cloud, sand = trowel(60), field(2, 50, 1.4), field(110, 480, 0.0)
    color = flat(0.435, 0.415, 0.365) * (0.62 + 0.36 * cloud + 0.16 * tone + 0.16 * (sand - 0.5))[..., None]
    fresh = (roll > 0.86).astype(np.float32)
    color = mix(color, flat(0.49, 0.485, 0.45) * (0.78 + 0.25 * arcs)[..., None], fresh * 0.8)
    lost = step(warp(field(2, 60, 1.3), 0.02), 0.80, 0.808)
    line = cracks(2, 9, 0.014, 0.40)
    color *= 1 - 0.55 * np.clip(blur(lost, 4) - lost, 0, 1)[..., None]
    color = mix(color, flat(0.32, 0.305, 0.265) * (0.5 + 0.8 * field(40, 240, 0.0))[..., None], lost)
    color = mix(color, (0.10, 0.095, 0.08), np.clip((1 - face) * 0.75 * (1 - lost) + line * 0.75, 0, 0.9))
    save("floor_scored", color, 0.3 * arcs + 0.5 * sand - 3.2 * (1 - face) * (1 - lost) - 2.5 * line - 5 * lost + 1.5 * lost * field(40, 160, 0.0), 0.84, 2.4)


def patched():
    """관을 묻느라 파고 되메운 자리가 겹친 바닥(추정). 검은 아스팔트 띠, 새 시멘트 판, 자갈이 드러난 헌 바닥."""
    sand, cloud = field(90, 460, 0.0), field(2, 60, 1.3)
    stones = step(field(26, 70, 0.0), 0.62, 0.86)
    color = mix(flat(0.27, 0.255, 0.22), (0.47, 0.45, 0.40), stones * 0.8) * (0.62 + 0.45 * cloud + 0.2 * (sand - 0.5))[..., None]
    height = 2.2 * stones + 0.6 * sand
    bend = (field(2, 40, 1.3) - 0.5) * 0.035
    near = lambda a, b: np.abs((a - b + 0.5) % 1 - 0.5)
    for x, y, w, h, tone, grain in ((0.30, 0.5, 0.13, 0.60, (0.125, 0.125, 0.12), 1.0), (0.72, 0.28, 0.17, 0.21, (0.46, 0.45, 0.41), 0.35), (0.62, 0.78, 0.24, 0.12, (0.38, 0.37, 0.33), 0.45), (0.08, 0.62, 0.09, 0.16, (0.50, 0.48, 0.42), 0.3)):
        inside = np.minimum(w - near(X + bend, x), h - near(Y + bend.T, y))
        cover = step(inside, 0.0, 0.003)
        rim = np.exp(-((inside / 0.006) ** 2))
        color = mix(color, flat(*tone) * (0.74 + 0.30 * cloud + 0.30 * grain * (sand - 0.5))[..., None], cover * 0.95)
        color = mix(color, (0.08, 0.075, 0.065), rim * 0.7)
        height = height * (1 - cover) + cover * (3.2 + 1.4 * grain * sand) - 2.0 * rim
    line = cracks(3, 12, 0.012, 0.4)
    color = mix(color, (0.08, 0.075, 0.065), line * 0.65)
    save("floor_patched", color, height - 2.5 * line, 0.88, 2.4)


SURFACES = {f.__name__: f for f in (render, limewash, roughcast, drip, cream, white_tile, tile_flower, tile_pink, marble, boards, paint, stipple, slab, broken, worn, floor_mosaic, floor_dots, floor_small, teal, brick, tile_green, granite, scored, patched)}

if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    for key in sys.argv[1:] or SURFACES:
        rng = np.random.default_rng(zlib.crc32(key.encode()))  # 하나만 다시 그려도 결과가 같다
        SURFACES[key]()
        print(key, flush=True)
