"""실내 소품과 방에 쓸 재질 그림. python3 tools/props/textures_indoor.py → game/props/tex/

바닥 모자이크와 벽 타일의 무늬는 사진(fl_29e947bf, GW19655)에서 본 모양을 새로 그린 것이다.
상표는 모두 지어낸 것이다.
"""
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

import textures as t
from textures import BLACK, CREAM, KAI, N, OUT, RED, SANS, WHITE, flat, fractal, lettering, mix, noise, save, step


def cells(nx, ny, gap):
    """nx x ny 칸으로 나눈 타일: 줄눈 가림(1이 타일), 칸 번호."""
    y, x = np.mgrid[0:N, 0:N] / N
    u, v = x * nx, y * ny
    du, dv = np.abs(u % 1 - 0.5), np.abs(v % 1 - 0.5)
    return step(0.5 - np.maximum(du, dv), gap * 0.6, gap * 1.4), np.floor(u).astype(int), np.floor(v).astype(int), u % 1 - 0.5, v % 1 - 0.5


def tiles():
    # 흰 팔각 타일 사이에 검은 네모가 박힌 바닥. 한 칸 약 5cm.
    face, i, j, u, v = cells(20, 20, 0.03)
    corner = (0.5 - np.abs(u)) + (0.5 - np.abs(v))
    dot = corner < 0.27
    seam = np.where(np.abs(corner - 0.27) < 0.045, 0.0, np.where(dot, 1.0, face))
    tone = t.rng.uniform(0.88, 1.0, (20, 20))[j, i]
    dirt = step(fractal(45), 0.35, 0.95)
    color = flat([0.70, 0.69, 0.63]) * tone[..., None]
    color[dot] = [0.055, 0.055, 0.06]
    color = mix(flat([0.20, 0.18, 0.15]), color, seam)
    save("mosaic", mix(color, flat([0.16, 0.14, 0.11]), dirt * 0.45), seam * 0.6, 0.35 + 0.35 * dirt + 0.3 * (1 - seam), bump=1.5)
    # 부엌·작업장 벽 타일 11cm. 기름때가 줄눈을 따라 앉는다.
    for name, rgb in (("tile_white", [0.72, 0.72, 0.67]), ("tile_yellow", [0.72, 0.65, 0.45]), ("tile_blue", [0.44, 0.58, 0.62])):
        face, i, j, u, v = cells(9, 9, 0.03)
        tone = t.rng.uniform(0.92, 1.0, (9, 9))[j, i]
        grease = step(noise(8, 70) * 0.6 + fractal(50) * 0.5, 0.5, 1.0)
        color = flat(rgb) * tone[..., None]
        if name == "tile_yellow":  # 옅은 꽃무늬 도장
            r, a = np.hypot(u, v), np.arctan2(v, u)
            flower = step(0.20 + 0.07 * np.cos(5 * a) - r, 0, 0.03) * ((i + j) % 2 == 0)
            color = mix(color, flat([0.62, 0.42, 0.22]), flower * 0.55)
        color = mix(flat([0.27, 0.24, 0.18]), color, face)
        save(name, mix(color, flat([0.30, 0.21, 0.10]), grease * 0.5), face * 0.6, 0.22 + 0.45 * grease + 0.4 * (1 - face), bump=1.5)


def surfaces():
    f, fine = fractal(40), noise(1)
    y, x = np.mgrid[0:N, 0:N] / N
    # 골판지
    flute = 0.5 + 0.5 * np.sin(x * 2 * np.pi * 120)
    damp = step(fractal(60), 0.5, 0.95)
    save("carton", mix(flat([0.50, 0.36, 0.21]) * (0.88 + 0.12 * f[..., None]) * (0.96 + 0.04 * flute[..., None]), flat([0.22, 0.15, 0.09]), damp * 0.5), flute * 0.05 + f * 0.2, 0.9 + 0.05 * fine)
    # 비닐 끈으로 짠 자루
    a, b = np.sin(x * 2 * np.pi * 100), np.sin(y * 2 * np.pi * 100)
    weave = np.where((np.floor(x * 100) + np.floor(y * 100)) % 2 == 0, np.abs(a), np.abs(b))
    save("sack", mix(flat([0.66, 0.65, 0.60]) * (0.8 + 0.2 * weave[..., None]), flat([0.30, 0.27, 0.21]), step(fractal(45), 0.45, 1) * 0.5), weave * 0.35 + f, 0.6 + 0.1 * fine)
    # 나뭇결 무늬 합판(작업대·옷장). 사진 fl_cba328dd의 노란 탁자
    grain = noise(2, 120) * 0.6 + noise(0.8, 60) * 0.4
    save("veneer", mix(flat([0.36, 0.21, 0.10]), flat([0.60, 0.40, 0.21]), grain) * (0.85 + 0.2 * f[..., None]), grain * 0.1, 0.32 + 0.25 * f)
    wear = step(noise(3, 20) * 0.5 + fractal(45) * 0.6, 0.62, 0.8)
    save("formica", mix(flat([0.68, 0.67, 0.60]) * (0.93 + 0.08 * f[..., None]), flat([0.42, 0.34, 0.23]), wear * 0.55), fine * 0.03, 0.28 + 0.4 * wear)
    # 닳은 스테인리스와 알루미늄
    brush = noise(60, 0.8)
    save("steel", flat([0.56, 0.56, 0.55]) * (0.75 + 0.3 * brush[..., None]) * (0.8 + 0.25 * f[..., None]), brush * 0.06, 0.34 + 0.25 * f + 0.1 * brush, 0.4)  # 반사할 풍경이 없는 실내에서 까맣게 보이지 않게 금속값을 낮춤
    # 꽃무늬 이불과 줄무늬 요
    color = flat([0.56, 0.24, 0.22])
    for k in range(60):
        cx, cy, r0 = t.rng.random(), t.rng.random(), t.rng.uniform(0.02, 0.045)
        dx, dy = (x - cx + 0.5) % 1 - 0.5, (y - cy + 0.5) % 1 - 0.5
        r, ang = np.hypot(dx, dy), np.arctan2(dy, dx)
        petal = step(r0 * (0.75 + 0.25 * np.cos(5 * ang + k)) - r, 0, 0.003)
        color = mix(color, flat([[0.70, 0.60, 0.50], [0.68, 0.42, 0.40], [0.26, 0.34, 0.24]][k % 3]), petal)
        color = mix(color, flat([0.66, 0.5, 0.2]), step(r0 * 0.25 - r, 0, 0.003))
    save("quilt", color * (0.8 + 0.25 * f[..., None]), noise(14) * 1.6, 0.95 + 0 * f, bump=2)
    band = step(np.sin(x * 2 * np.pi * 14), 0.3, 0.5)
    save("ticking", mix(flat([0.62, 0.60, 0.53]), flat([0.24, 0.32, 0.42]), band) * (0.78 + 0.25 * f[..., None]), noise(16) * 1.4, 0.95 + 0 * f)
    # 번진 자국이 있는 시멘트 옥상 바닥
    wet = step(fractal(60), 0.5, 0.8)
    save("roofdeck", mix(flat([0.33, 0.32, 0.29]) * (0.75 + 0.35 * noise(3)[..., None]), flat([0.13, 0.13, 0.11]), wet * 0.65), fractal(8) + noise(2) * 0.3, 0.92 - 0.1 * wet)


YELLOW, GREEN, BLUE = (222, 176, 52), (32, 92, 60), (30, 62, 122)
# 상품 그림: 이름: (바탕, 띠, [(글, 글꼴, 색, 세로, 상자)])
GOODS = {
    "tin_a": (RED, YELLOW, [("金菊", KAI, WHITE, False, (.1, .2, .9, .62)), ("餅乾", SANS, RED, False, (.25, .72, .75, .94))]),
    "tin_b": (GREEN, CREAM, [("茶葉", KAI, YELLOW, False, (.1, .15, .9, .65)), ("上等", SANS, GREEN, False, (.3, .72, .7, .94))]),
    "tin_c": (BLUE, WHITE, [("奶粉", SANS, WHITE, False, (.1, .2, .9, .62)), ("一磅", SANS, BLUE, False, (.3, .74, .7, .94))]),
    "tin_d": (YELLOW, RED, [("生油", KAI, RED, False, (.1, .12, .9, .66)), ("純正", SANS, YELLOW, False, (.3, .74, .7, .94))]),
    "box_a": (WHITE, RED, [("洗衣粉", SANS, BLUE, False, (.05, .2, .95, .58)), ("潔白", KAI, WHITE, False, (.3, .72, .7, .95))]),
    "box_b": (CREAM, GREEN, [("米粉", KAI, GREEN, False, (.1, .12, .9, .62)), ("幼細", SANS, CREAM, False, (.3, .74, .7, .94))]),
    "box_c": (YELLOW, BLUE, [("肥皂", SANS, BLUE, False, (.1, .15, .9, .62)), ("家用", SANS, YELLOW, False, (.3, .74, .7, .94))]),
    "box_d": (RED, CREAM, [("香", KAI, YELLOW, False, (.2, .08, .8, .68)), ("檀香", KAI, RED, False, (.3, .73, .7, .95))]),
    "jar_a": (CREAM, CREAM, [("陳皮", KAI, RED, True, (.3, .05, .7, .95))]),
    "jar_b": (CREAM, CREAM, [("話梅", KAI, BLACK, True, (.3, .05, .7, .95))]),
    "jar_c": (CREAM, CREAM, [("冬瓜", KAI, RED, True, (.3, .05, .7, .95))]),
    "carton_mark": ((150, 112, 68), (128, 92, 54), [("小心輕放", SANS, (90, 30, 22), False, (.05, .1, .95, .5)), ("此面向上", SANS, (60, 40, 26), False, (.12, .72, .88, .94))]),
    "clock": (WHITE, WHITE, []), "calendar": (WHITE, WHITE, [("廿二", KAI, RED, False, (.14, .24, .86, .74)), ("星期二", SANS, BLACK, False, (.2, .8, .8, .95))]),
    "tv": ((34, 40, 38), (34, 40, 38), []), "altar": ((150, 24, 18), (150, 24, 18), [("神", KAI, YELLOW, False, (.12, .06, .88, .86))]),
}


def goods():
    atlas, rects = Image.new("RGB", (1024, 1024)), {}
    for k, (name, (ground, band, texts)) in enumerate(GOODS.items()):
        art = Image.new("RGB", (256, 256), ground)
        draw = ImageDraw.Draw(art)
        if band != ground:
            draw.rectangle([0, 178, 256, 246], fill=band)
        if name == "clock":
            draw.ellipse([6, 6, 250, 250], fill=(224, 220, 204))
            for h in range(12):
                a = np.radians(h * 30)
                draw.line([128 + np.sin(a) * 96, 128 - np.cos(a) * 96, 128 + np.sin(a) * 112, 128 - np.cos(a) * 112], fill=BLACK, width=8 if h % 3 == 0 else 4)
            for angle, length, width in ((312, 58, 9), (150, 92, 5)):
                a = np.radians(angle)
                draw.line([128, 128, 128 + np.sin(a) * length, 128 - np.cos(a) * length], fill=BLACK, width=width)
        if name == "calendar":
            draw.rectangle([0, 0, 256, 52], fill=(176, 34, 24))
        if name == "tv":
            draw.rounded_rectangle([14, 20, 242, 236], 40, fill=(70, 80, 76))
        for item in texts:
            lettering(art, *item)
        x, y = k % 4 * 256, k // 4 * 256
        atlas.paste(art, (x, y))
        rects[name] = [(x + 3) / 1024, (y + 3) / 1024, (x + 253) / 1024, (y + 253) / 1024]
    a = np.asarray(atlas, float) / 255
    stain = np.kron(fractal(20), np.ones((2, 2)))
    a = mix(a * 0.9, np.ones_like(a) * [0.24, 0.18, 0.11], step(stain, 0.6, 1.0) * 0.45)
    Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8)).save(OUT / "goods.jpg", quality=90)
    (Path(__file__).parent / "goods.json").write_text(json.dumps(rects, indent=1))


if __name__ == "__main__":
    t.rng = np.random.default_rng(1988)
    tiles()
    surfaces()
    goods()
