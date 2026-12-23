"""셋째 묶음 소품에 쓸 재질과 그림. python3 tools/props/textures_more.py → game/props/tex/, tools/props/art_more.json

사진을 쓰지 않고 잡음과 도형, 시스템 글꼴로만 그린다. 영화, 가수, 상호, 글은 모두 지어낸 것이다.
"""
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

import textures as t
from textures import BLACK, KAI, N, OUT, RED, SANS, WHITE, flat, fractal, lettering, mix, noise, save, step

INK, GOLD, CREAM = (38, 42, 40), (226, 178, 56), (226, 218, 190)


def surfaces():
    y, x = np.mgrid[0:N, 0:N] / N
    f, fine = fractal(40), noise(1)
    weave = 0.5 + 0.25 * np.sin(x * 2 * np.pi * 128) + 0.25 * np.sin(y * 2 * np.pi * 128)
    dirt = step(noise(8, 40) * 0.4 + f * 0.7, 0.5, 0.95)
    # 빨강·하양·파랑 비닐 천 가방
    color = flat([0.66, 0.66, 0.63])
    for axis in (x, y):
        k = (axis * 8) % 1
        color = mix(color, flat([0.13, 0.22, 0.44]), step(0.1 - np.abs(k - 0.25), 0, 0.01) * 0.75)
        color = mix(color, flat([0.52, 0.11, 0.10]), step(0.1 - np.abs(k - 0.7), 0, 0.01) * 0.75)
    save("tartan", mix(color * (0.85 + 0.15 * weave[..., None]), flat([0.25, 0.22, 0.17]), dirt * 0.35), weave * 0.2, 0.5 + 0.1 * fine)
    # 네모 무늬에 과일을 찍은 비닐 식탁보
    check = ((np.floor(x * 10) + np.floor(y * 10)) % 2)[..., None]
    color = flat([0.68, 0.64, 0.50]) * check + flat([0.60, 0.40, 0.26]) * (1 - check)
    for k in range(25):
        cx, cy = (k % 5) / 5 + 0.1, (k // 5) / 5 + 0.1
        r = np.hypot((x - cx + 0.5) % 1 - 0.5, (y - cy + 0.5) % 1 - 0.5)
        color = mix(color, flat([(0.58, 0.13, 0.10), (0.26, 0.40, 0.18), (0.66, 0.44, 0.12)][k % 3]), step(0.034 - r, 0, 0.004))
    save("oilcloth", mix(color, flat([0.26, 0.21, 0.15]), dirt * 0.45), f * 0.1, 0.32 + 0.3 * dirt)
    # 잔돌을 갈아 낸 돌판
    grain = noise(2.2)
    color = mix(flat([0.52, 0.50, 0.45]), flat([0.20, 0.19, 0.17]), step(grain, 0.7, 0.76))
    color = mix(color, flat([0.50, 0.27, 0.20]), step(noise(2.6), 0.8, 0.85))
    save("terrazzo", mix(color, flat([0.18, 0.16, 0.13]), dirt * 0.5), grain * 0.05, 0.35 + 0.35 * dirt)
    # 검붉게 옻칠한 나무
    g = noise(2, 110)
    save("rosewood", (flat([0.21, 0.075, 0.045]) * (0.6 + 0.7 * g[..., None])) * (0.8 + 0.35 * f[..., None]), g * 0.15, 0.3 + 0.3 * f)
    # 구멍 뚫린 철판
    hole = step(0.27 - np.hypot((x * 32) % 1 - 0.5, (y * 32) % 1 - 0.5), 0, 0.06)
    save("perf", mix(flat([0.46, 0.47, 0.44]) * (0.8 + 0.25 * f[..., None]), flat([0.05, 0.05, 0.05]), hole), -hole * 0.5, 0.5 + 0.2 * f)


def face(d, x, y, r, skin=(204, 164, 128), hair=(26, 22, 22), long=False):
    if long:
        d.rounded_rectangle([x - r * 1.3, y - r * 1.2, x + r * 1.3, y + r * 1.9], r, fill=hair)
    d.ellipse([x - r, y - r, x + r, y + r * 1.25], fill=skin)
    d.pieslice([x - r * 1.12, y - r * 1.35, x + r * 1.12, y + r * .9], 180, 360, fill=hair)
    for s in (-1, 1):
        d.ellipse([x + s * r * .4 - 4, y + r * .1, x + s * r * .4 + 4, y + r * .24], fill=hair)
    d.line([x - r * .25, y + r * .8, x + r * .25, y + r * .8], fill=(150, 40, 40), width=4)


def fight(d, w, h):
    d.polygon([(0, h), (w, 0), (w, h)], fill=(206, 120, 30))
    for x, y, s in ((90, 110, 1), (172, 130, -1)):
        d.line([x, y, x, y + 60], fill=INK, width=24)
        d.line([x, y + 55, x - s * 30, y + 100], fill=INK, width=14)
        d.line([x, y + 55, x + s * 46, y + 74], fill=INK, width=14)
        d.line([x, y + 8, x + s * 44, y - 10], fill=(204, 164, 128), width=11)
        d.ellipse([x - 15, y - 34, x + 15, y + 2], fill=(204, 164, 128))


def romance(d, w, h):
    for k in range(h):
        d.line([0, k, w, k], fill=(60 + k // 3, 40 + k // 5, 90 + k // 6))
    face(d, 88, 100, 38, long=True)
    face(d, 172, 88, 36)


def girl(d, w, h):
    d.rectangle([0, 0, w, 150], fill=(120, 168, 176))
    d.ellipse([90, 92, 170, 220], fill=(188, 48, 60))
    face(d, 130, 62, 30, long=True)
    d.rectangle([0, 150, w, h], fill=CREAM)
    for k in range(31):
        x, y = 12 + k % 7 * 34, 160 + k // 7 * 19
        d.text((x, y), str(k + 1), fill=RED if k % 7 == 0 else BLACK)


def world(d, w, h):
    d.rectangle([6, 6, w - 6, h - 6], fill=(146, 176, 186), outline=INK, width=3)
    for pts, c in (([(40, 60), (150, 50), (170, 110), (120, 190), (90, 130), (50, 110)], (200, 170, 90)), ([(130, 190), (170, 200), (150, 236), (128, 240)], (150, 170, 90)),
                   ([(240, 60), (300, 50), (310, 100), (330, 150), (290, 210), (260, 140), (236, 100)], (196, 130, 100)), ([(300, 46), (460, 44), (470, 100), (420, 150), (380, 140), (340, 120)], (180, 160, 120)), ([(410, 180), (470, 176), (474, 214), (420, 216)], (204, 150, 120))):
        d.polygon(pts, fill=c, outline=INK)
    for k in range(1, 8):
        d.line([k * 64, 6, k * 64, h - 6], fill=(120, 150, 160))


def god(d, w, h):
    d.rectangle([0, 0, w, h], fill=(150, 24, 18))
    d.rectangle([12, 12, w - 12, h - 12], outline=GOLD, width=5)
    d.ellipse([40, 110, 216, 330], fill=(40, 90, 60))
    d.ellipse([92, 60, 164, 146], fill=(176, 52, 34))
    d.polygon([(100, 118), (156, 118), (128, 220)], fill=(20, 18, 18))
    d.rectangle([88, 48, 168, 78], fill=(40, 90, 60))
    for s in (112, 144):
        d.line([s - 8, 94, s + 8, 92], fill=(20, 18, 18), width=5)


def screen(d, w, h):
    d.rectangle([0, 0, w, h], fill=(70, 104, 120))
    d.rectangle([0, 170, w, h], fill=(40, 60, 90))
    d.ellipse([70, 120, 190, 300], fill=(40, 44, 60))
    face(d, 130, 90, 36)
    for k in range(0, h, 4):
        d.line([0, k, w, k], fill=(50, 70, 84))


def radio(d, w, h):
    d.rectangle([0, 0, w, h], fill=(60, 58, 54))
    for y in range(20, 150, 10):
        for x in range(20, w - 14, 10):
            d.ellipse([x, y, x + 5, y + 5], fill=(20, 20, 20))
    d.rectangle([14, 168, w - 14, 206], fill=(214, 200, 150))
    for k in range(20):
        d.line([24 + k * 11, 172, 24 + k * 11, 184 if k % 5 else 196], fill=BLACK, width=2)
    d.line([112, 168, 112, 206], fill=RED, width=4)
    for x in (30, 80, 130, 180):
        d.rectangle([x, 220, x + 36, 240], fill=(190, 188, 180))


COLORS = [(176, 52, 44), (54, 86, 132), (216, 178, 70), (74, 122, 86), (190, 120, 150), (220, 214, 196), (60, 56, 70), (206, 120, 50)]


def magazines(d, w, h):
    for k in range(12):
        x, y = 6 + k % 4 * 63, 4 + k // 4 * 84
        d.rectangle([x, y, x + 58, y + 80], fill=COLORS[k * 5 % 8])
        face(d, x + 29, y + 44, 15, long=k % 2 == 0)
        d.rectangle([x + 4, y + 4, x + 54, y + 18], fill=COLORS[(k * 3 + 2) % 8])


def spines(d, w, h):
    x, k = 0, 0
    r = np.random.default_rng(5)
    while x < w:
        a = int(r.integers(9, 22))
        d.rectangle([x, 0, x + a - 2, h], fill=COLORS[k * 3 % 8])
        d.rectangle([x + 2, 24, x + a - 4, 90], fill=CREAM)
        d.line([x + a // 2, 30, x + a // 2, 84], fill=INK, width=3)
        x, k = x + a, k + 1


def body(d, w, h):
    d.rectangle([0, 0, w, h], fill=(222, 212, 176))
    skin = (206, 162, 122)
    for x in (72, 184):
        d.ellipse([x - 15, 26, x + 15, 62], fill=skin)
        d.rounded_rectangle([x - 25, 64, x + 25, 142], 10, fill=skin)
        for s in (-1, 1):
            d.line([x + s * 26, 72, x + s * 40, 146], fill=skin, width=11)
            d.line([x + s * 13, 138, x + s * 15, 240], fill=skin, width=17)
            d.line([x + s * 10, 40, x + s * 14, 236], fill=(160, 44, 40), width=2)
            for k in range(8):
                y = 74 + k * 20
                d.ellipse([x + s * 13 - 3, y, x + s * 13 + 3, y + 6], fill=(40, 60, 120))


def letters(d, w, h):
    d.rectangle([0, 0, w, h], fill=(214, 208, 180))
    for k in range(24):
        x, y = 6 + k % 6 * 41, 6 + k // 6 * 62
        d.rectangle([x, y, x + 37, y + 57], fill=COLORS[k * 5 % 8])
        d.ellipse([x + 8, y + 26, x + 29, y + 50], fill=COLORS[(k * 3 + 1) % 8])


def comic(d, w, h):
    d.rectangle([0, 0, w, h], fill=(222, 216, 196))
    for x0, y0, x1, y1 in ((8, 8, 150, 90), (158, 8, 248, 90), (8, 98, 100, 180), (108, 98, 248, 180), (8, 188, 248, 248)):
        d.rectangle([x0, y0, x1, y1], outline=INK, width=3, fill=(200, 196, 180))
        face(d, (x0 + x1) // 2, (y0 + y1) // 2 + 6, 17)
        d.ellipse([x0 + 6, y0 + 5, x0 + 48, y0 + 26], fill=(240, 238, 226), outline=INK)


def cards(d, w, h):
    d.rectangle([0, 0, w, h], fill=(92, 78, 60))
    for k in range(20):
        x, y = 8 + k % 4 * 62, 10 + k // 4 * 48
        d.rectangle([x, y, x + 52, y + 42], fill=(226, 218, 186), outline=INK)
        d.line([x + 6, y + 12, x + 44, y + 12], fill=RED, width=3)
        for q in (20, 27, 34):
            d.line([x + 6, y + q, x + 46, y + q], fill=(130, 126, 110), width=2)


def border(d, w, h):
    d.rectangle([10, 10, w - 10, h - 10], outline=(160, 40, 30), width=5)
    d.rectangle([20, 20, w - 20, h - 20], outline=GOLD, width=3)


# 이름: (가로 칸, 세로 칸, 바탕, 그리는 함수, 글자들). 한 칸은 256픽셀
ART = {
    "world": (2, 1, WHITE, world, []),
    "film_a": (1, 1, (150, 30, 22), fight, [("龍拳", KAI, (240, 220, 120), False, (.05, .72, .95, .98))]),
    "film_b": (1, 1, WHITE, romance, [("夜雨情", KAI, (240, 214, 226), False, (.06, .7, .94, .96))]),
    "god": (1, 2, WHITE, god, [("關聖帝君", KAI, GOLD, False, (.12, .8, .88, .94))]),
    "scroll_l": (1, 2, (168, 32, 22), border, [("家和萬事興", KAI, GOLD, True, (.2, .06, .8, .94))]),
    "scroll_r": (1, 2, (168, 32, 22), border, [("出入皆平安", KAI, GOLD, True, (.2, .06, .8, .94))]),
    "girl": (1, 1, WHITE, girl, []),
    "day": (1, 1, (232, 228, 210), None, [("23", SANS, RED, False, (.16, .24, .84, .76)), ("星期三", KAI, INK, False, (.2, .8, .8, .97)), ("十二月大", KAI, INK, False, (.14, .04, .86, .2))]),
    "award": (1, 1, (228, 214, 164), border, [("獎狀", KAI, RED, False, (.24, .12, .76, .36)), ("品學兼優", KAI, INK, False, (.18, .46, .82, .64)), ("一九八六年", SANS, INK, False, (.24, .74, .76, .86))]),
    "fook": (1, 1, (172, 30, 20), None, [("福", KAI, GOLD, False, (.12, .1, .88, .9))]),
    "screen": (1, 1, WHITE, screen, []),
    "radio": (1, 1, WHITE, radio, []),
    "magazines": (1, 1, (40, 40, 38), magazines, []),
    "spines": (1, 1, WHITE, spines, []),
    "body": (1, 1, WHITE, body, []),
    "letters": (1, 1, WHITE, letters, []),
    "comic": (1, 1, WHITE, comic, []),
    "cards": (1, 1, WHITE, cards, []),
    "smoke": (1, 1, (226, 222, 204), None, [("嚴禁", SANS, RED, False, (.12, .08, .88, .48)), ("吸煙", SANS, RED, False, (.12, .52, .88, .92))]),
    "careful": (1, 1, (220, 176, 50), None, [("小心", SANS, BLACK, False, (.12, .08, .88, .48)), ("機器", SANS, BLACK, False, (.12, .52, .88, .92))]),
    "dishes": (2, 1, (222, 214, 184), None, [(s, KAI, RED if k % 2 else INK, True, (.02 + k * .122, .05, .12 + k * .122, .95)) for k, s in enumerate(("蒸水蛋", "炒牛河", "鹹魚飯", "白灼蝦", "滷豬手", "生滾粥", "菜心", "例湯"))]),
    "rate": (1, 1, (236, 232, 216), None, [("剪髮", KAI, INK, False, (.06, .06, .56, .3)), ("洗頭", KAI, INK, False, (.06, .38, .56, .62)), ("剃鬚", KAI, INK, False, (.06, .7, .56, .94)), ("$8", SANS, RED, False, (.66, .08, .94, .28)), ("$4", SANS, RED, False, (.66, .4, .94, .6)), ("$3", SANS, RED, False, (.66, .72, .94, .92))]),
}


def art():
    rows, cols = 7, 4
    size = (cols * 256, rows * 256)
    atlas, rects, taken = Image.new("RGB", size, (128, 128, 128)), {}, np.zeros((rows, cols), bool)
    for name, (cw, ch, ground, draw_fn, texts) in ART.items():
        r, c = next((r, c) for r in range(rows + 1 - ch) for c in range(cols + 1 - cw) if not taken[r:r + ch, c:c + cw].any())
        taken[r:r + ch, c:c + cw] = True
        w, h = cw * 256, ch * 256
        tile = Image.new("RGB", (w, h), ground)
        if draw_fn:
            draw_fn(ImageDraw.Draw(tile), w, h)
        for item in texts:
            lettering(tile, *item)
        atlas.paste(tile, (c * 256, r * 256))
        rects[name] = [(c * 256 + 3) / size[0], (r * 256 + 3) / size[1], (c * 256 + w - 3) / size[0], (r * 256 + h - 3) / size[1]]
    a = np.asarray(atlas, float) / 255
    stain = np.kron(fractal(24), np.ones((4, 2)))[:size[1], :size[0]]
    a = mix(a * 0.86, np.ones_like(a) * [0.30, 0.22, 0.12], step(stain, 0.55, 1.0) * 0.4)
    Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8)).save(OUT / "art_more.jpg", quality=90)
    (Path(__file__).parent / "art_more.json").write_text(json.dumps(rects, indent=1) + "\n")


if __name__ == "__main__":
    t.rng = np.random.default_rng(1991)
    surfaces()
    art()
