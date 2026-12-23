"""집, 가게, 공장 둘째 묶음에 쓸 재질 그림. python3 tools/props/textures_rooms.py → game/props/tex/

사진을 쓰지 않고 잡음과 도형, 시스템 글꼴로만 그린다. 상호와 값, 그림 속 인물은 모두 지어낸 것이다.
"""
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

import textures as t
from textures import BLACK, CREAM, KAI, N, OUT, RED, SANS, WHITE, flat, fractal, lettering, mix, noise, painted, save, step


def surfaces():
    y, x = np.mgrid[0:N, 0:N] / N
    f, fine = fractal(40), noise(1)
    # 그을린 벽돌. 가로 5장, 세로 14단
    row = np.floor(y * 14).astype(int)
    u, v = x * 5 + (row % 2) * 0.5, y * 14
    face = step(0.5 - np.abs(u % 1 - 0.5), 0.015, 0.04) * step(0.5 - np.abs(v % 1 - 0.5), 0.05, 0.12)
    tone = t.rng.uniform(0.7, 1.1, (14, 5))[row, np.floor(u).astype(int) % 5]
    color = mix(flat([0.38, 0.35, 0.31]), flat([0.44, 0.21, 0.14]) * tone[..., None], face)
    save("brick", mix(color, flat([0.07, 0.06, 0.055]), step(fractal(70), 0.45, 0.95) * 0.7), face * 0.8 + fine * 0.12, 0.9 + 0 * f)
    # 대오리를 엮은 돗자리
    strip = np.abs(np.sin(y * np.pi * 90))
    tie = step(np.abs((x * 8) % 1 - 0.5), 0.46, 0.49)
    save("bamboo", mix(flat([0.50, 0.38, 0.20]), flat([0.70, 0.58, 0.35]), noise(40, 0.8)) * (0.6 + 0.4 * strip[..., None]) * (1 - 0.35 * tie[..., None]), strip * 0.4 - tie * 0.2, 0.5 + 0.2 * f)
    # 옅은 바탕에 갈색 꽃을 찍은 소파 천
    color = flat([0.52, 0.46, 0.35])
    for k in range(46):
        cx, cy, r0 = t.rng.random(), t.rng.random(), t.rng.uniform(0.02, 0.05)
        dx, dy = (x - cx + 0.5) % 1 - 0.5, (y - cy + 0.5) % 1 - 0.5
        r, a = np.hypot(dx, dy), np.arctan2(dy, dx)
        color = mix(color, flat([[0.34, 0.17, 0.10], [0.42, 0.27, 0.12], [0.22, 0.25, 0.15]][k % 3]), step(r0 * (0.6 + 0.4 * np.abs(np.cos(3 * a + k))) - r, 0, 0.004) * 0.85)
    save("upholstery", color * (0.78 + 0.25 * f[..., None]), noise(1.4) * 0.3, 0.95 + 0 * f)
    # 갈라진 인조가죽
    crack = step(np.abs(noise(9) - 0.5), 0.0, 0.03)
    worn = step(fractal(50), 0.55, 0.9)
    save("leather", mix(flat([0.17, 0.085, 0.055]) * (0.8 + 0.4 * f[..., None]), flat([0.34, 0.22, 0.15]), worn * 0.5) * (0.65 + 0.35 * crack[..., None]), crack * 0.4 + noise(3) * 0.4, 0.38 + 0.25 * worn)
    painted("paint_grey", [0.40, 0.43, 0.42], 0.66)
    # 여러 번 덧칠한 나무
    g = noise(2, 90)
    chip = step(noise(4, 30) * 0.6 + fractal(40) * 0.5, 0.72, 0.76)
    save("wood_paint", mix(flat([0.30, 0.42, 0.38]) * (0.8 + 0.25 * f[..., None]), flat([0.33, 0.22, 0.13]) * (0.7 + 0.5 * g[..., None]), chip), (1 - chip) * 0.4 + g * 0.2, 0.55 + 0.3 * chip)


def black():
    """검은 칠을 한 냉장고 문. 손때와 닦은 자국이 뿌옇게 남고 군데군데 긁혔다(fl_29e947bf 왼쪽).

    비칠 풍경이 없어 번들거림이 생기지 않으므로 뿌연 자국을 그림에 넣는다."""
    fine, haze = noise(1), step(noise(26, 60) * 0.6 + noise(9, 22) * 0.4, 0.38, 0.95)
    wipe = step(noise(2, 34), 0.62, 1.0) * step(fractal(60), 0.35, 0.8)  # 위아래로 닦은 자국
    scratch = step(noise(0.6, 5), 0.93, 1.0) * step(noise(30), 0.55, 0.9)
    chip = step(fractal(26) + (fine - 0.5) * 0.14, 0.86, 0.9)
    color = flat([0.180, 0.180, 0.165]) * (0.85 + 0.3 * fractal(50)[..., None])
    color = mix(color, flat([0.42, 0.42, 0.38]), np.clip(haze * 0.38 + wipe * 0.4, 0, 0.7))
    color = mix(color, flat([0.52, 0.52, 0.49]), scratch * 0.3)
    color = mix(color, flat([0.27, 0.19, 0.14]), chip * 0.8)
    save("paint_black", color, (1 - chip) * 0.3 + fine * 0.03, 0.34 + 0.22 * haze + 0.3 * chip)


INK = (38, 42, 40)


def landscape(d, w, h):
    d.rectangle([0, 0, w, h], fill=(196, 190, 160))
    for k, (base, color) in enumerate(((.42, (150, 164, 150)), (.55, (104, 128, 112)), (.68, (62, 88, 74)))):
        xs = np.linspace(0, w, 60)
        ys = h * base - h * .16 * np.abs(np.sin(xs / w * (5 + k * 2) + k)) - h * .1 * np.abs(np.sin(xs / w * 11 + k * 3))
        d.polygon([(0, h)] + list(zip(xs, ys)) + [(w, h)], fill=color)
    d.rectangle([0, h * .78, w, h], fill=(146, 160, 152))
    for k in range(9):
        y = h * (.8 + k * .022)
        d.line([w * (.1 + k * .05), y, w * (.45 + k * .05), y], fill=(176, 184, 170), width=2)
    d.polygon([(w * .3, h * .86), (w * .5, h * .86), (w * .47, h * .9), (w * .33, h * .9)], fill=(56, 38, 26))
    d.polygon([(w * .4, h * .7), (w * .4, h * .855), (w * .48, h * .855)], fill=(188, 150, 92))
    d.ellipse([w * .72, h * .1, w * .82, h * .1 + w * .1], fill=(190, 84, 50))


def people(d, w, h, n):
    d.rectangle([0, 0, w, h], fill=(150, 140, 118))
    d.rectangle([0, h * .7, w, h], fill=(112, 100, 80))
    for k in range(n):
        x, r, top = w * (k + .8) / (n + .6), w * .28 / (n + .6), h * (.26 + .1 * (k % 2))
        d.ellipse([x - r * 2, top + r * 2, x + r * 2, h * 1.3], fill=[(48, 52, 60), (124, 58, 48), (180, 172, 150)][k % 3])
        d.ellipse([x - r, top, x + r, top + r * 2.5], fill=(192, 156, 122))
        d.pieslice([x - r * 1.1, top - r * .2, x + r * 1.1, top + r * 2], 180, 360, fill=(28, 24, 22))


def teeth(d, w, h, gum=(188, 82, 74)):
    """위아래 치열을 그린 치과 그림판."""
    d.rectangle([0, 0, w, h], fill=(214, 214, 196))
    for cy, sign in ((h * .42, -1), (h * .60, 1)):
        for ring, color in ((1.0, gum), (.55, (214, 214, 196))):
            box = [w * (.5 - .34 * ring), cy - h * .22 * ring, w * (.5 + .34 * ring), cy + h * .22 * ring]
            d.pieslice(box, 180 if sign < 0 else 0, 360 if sign < 0 else 180, fill=color)
        for k in range(14):
            a = np.pi * (k + .5) / 14
            x, y = w * (.5 + .27 * np.cos(a)), cy + sign * h * .17 * np.sin(a)
            d.ellipse([x - w * .027, y - h * .024, x + w * .027, y + h * .024], fill=(244, 240, 222), outline=(120, 90, 80))


# 이름: (가로 칸, 세로 칸, 바탕, 그리는 함수, 글자들). 한 칸은 256픽셀
ART = {
    "landscape": (2, 1, WHITE, landscape, []),
    "family": (1, 1, WHITE, lambda d, w, h: people(d, w, h, 4), []),
    "elder": (1, 1, WHITE, lambda d, w, h: people(d, w, h, 1), []),
    "teeth_a": (1, 1, WHITE, teeth, [("保護牙齒", SANS, (150, 28, 24), False, (.1, .02, .9, .16)), ("早晚刷牙", SANS, INK, False, (.2, .85, .8, .97))]),
    "teeth_b": (1, 1, WHITE, lambda d, w, h: teeth(d, w, h, (206, 118, 96)), [("鑲牙", KAI, (24, 60, 120), False, (.25, .01, .75, .18)), ("補牙 脫牙", SANS, INK, False, (.15, .85, .85, .97))]),
    "board": (2, 1, (30, 62, 50), None, [("人之初", KAI, (214, 218, 208), False, (.06, .1, .5, .42)), ("性本善", KAI, (206, 210, 200), False, (.06, .52, .5, .84)), ("12+7=", SANS, (200, 206, 196), False, (.6, .14, .93, .34)), ("8x3=", SANS, (200, 206, 196), False, (.6, .46, .88, .66))]),
    "menu": (1, 1, (222, 214, 184), None, [("魚蛋粉", KAI, RED, False, (.06, .05, .62, .26)), ("牛腩麵", KAI, RED, False, (.06, .29, .62, .5)), ("淨雲吞", KAI, RED, False, (.06, .53, .62, .74)), ("油菜", KAI, RED, False, (.06, .77, .46, .96)), ("$4", SANS, BLACK, False, (.72, .08, .94, .24)), ("$6", SANS, BLACK, False, (.72, .32, .94, .48)), ("$5", SANS, BLACK, False, (.72, .56, .94, .72)), ("$3", SANS, BLACK, False, (.72, .8, .94, .95))]),
    "month": (1, 1, (232, 228, 210), None, [("十二月", SANS, RED, False, (.25, .02, .75, .18))]),
    "deity": (1, 1, (150, 24, 18), None, [("神", KAI, (226, 178, 56), False, (.3, .04, .7, .46)), ("位", KAI, (226, 178, 56), False, (.3, .5, .7, .92))]),
    "earth": (1, 1, (150, 24, 18), None, [("土地", KAI, (226, 178, 56), True, (.3, .05, .7, .95))]),
    "notices": (1, 1, (196, 190, 170), None, [("出售", SANS, RED, False, (.06, .03, .46, .2)), ("三樓", KAI, BLACK, False, (.08, .23, .44, .4)), ("招租", SANS, RED, False, (.54, .05, .94, .22)), ("天台", KAI, BLACK, False, (.56, .25, .92, .42)), ("放盤", SANS, RED, False, (.06, .53, .46, .7)), ("地舖", KAI, BLACK, False, (.08, .73, .44, .9)), ("急讓", SANS, RED, False, (.54, .55, .94, .72)), ("二樓", KAI, BLACK, False, (.56, .75, .92, .92))]),
    "paper": (1, 1, (190, 186, 170), None, [("晚報", KAI, BLACK, True, (.76, .04, .95, .4))]),
    "gauge": (1, 1, (222, 220, 206), None, []),
    "dial": (1, 1, (30, 30, 30), None, []),
    "soda": (1, 1, (176, 36, 26), None, [("汽水", KAI, WHITE, False, (.08, .16, .92, .62)), ("凍飲", SANS, (240, 206, 90), False, (.25, .7, .75, .92))]),
    "eyes": (1, 1, (226, 224, 210), None, [("E", SANS, BLACK, False, (.36, .04, .64, .34)), ("F P", SANS, BLACK, False, (.3, .4, .7, .58)), ("T O Z", SANS, BLACK, False, (.28, .64, .72, .76)), ("L P E D", SANS, BLACK, False, (.28, .82, .72, .92))]),
    "roll": (1, 1, (206, 196, 206), None, [("廁紙", SANS, (40, 70, 130), False, (.12, .2, .88, .6)), ("柔軟", KAI, (170, 50, 60), False, (.28, .66, .72, .9))]),
}


def art():
    atlas, rects, taken = Image.new("RGB", (1024, 1280), (128, 128, 128)), {}, np.zeros((5, 4), bool)
    for name, (cw, ch, ground, draw_fn, texts) in ART.items():
        r, c = next((r, c) for r in range(5) for c in range(5 - cw) if not taken[r, c:c + cw].any())
        taken[r, c:c + cw] = True
        w, h = cw * 256, ch * 256
        tile = Image.new("RGB", (w, h), ground)
        d = ImageDraw.Draw(tile)
        if draw_fn:
            draw_fn(d, w, h)
        if name == "month":
            for k in range(35):
                x, y = 14 + k % 7 * 33, 60 + k // 7 * 38
                d.rectangle([x, y, x + 30, y + 34], outline=(120, 116, 104))
                if k < 31:
                    d.text((x + 7, y + 8), str(k + 1), fill=RED if k % 7 == 0 else BLACK)
        if name == "notices":
            for box in ((8, 4, 122, 108), (134, 8, 248, 114), (8, 132, 122, 236), (134, 136, 248, 244)):
                d.rectangle(box, fill=(228, 222, 196), outline=(150, 140, 120))
        if name == "paper":
            for k in range(11):
                for col in range(3):
                    if not (col == 1 and 2 < k < 8):
                        d.line([12 + col * 60, 20 + k * 21, 62 + col * 60, 20 + k * 21], fill=(84, 82, 76), width=5)
            d.rectangle([74, 76, 126, 176], fill=(110, 106, 98))
        if name in ("gauge", "dial"):
            for k in range(10 if name == "dial" else 11):
                a = np.radians(-130 + k * 26)
                p = lambda r: (128 + np.sin(a) * r, 128 - np.cos(a) * r)
                if name == "dial":
                    x, y = p(86)
                    d.ellipse([x - 17, y - 17, x + 17, y + 17], fill=(206, 200, 182))
                else:
                    d.line([*p(88), *p(110)], fill=BLACK, width=6)
            if name == "gauge":
                d.line([128, 128, 80, 66], fill=RED, width=7)
                d.ellipse([116, 116, 140, 140], fill=BLACK)
            else:
                d.ellipse([84, 84, 172, 172], fill=(206, 200, 182))
        for item in texts:
            lettering(tile, *item)
        atlas.paste(tile, (c * 256, r * 256))
        rects[name] = [(c * 256 + 3) / 1024, (r * 256 + 3) / 1280, (c * 256 + w - 3) / 1024, (r * 256 + h - 3) / 1280]
    a = np.asarray(atlas, float) / 255
    stain = np.kron(fractal(24), np.ones((3, 2)))[:1280, :1024]
    a = mix(a * 0.88, np.ones_like(a) * [0.30, 0.22, 0.12], step(stain, 0.55, 1.0) * 0.4)
    Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8)).save(OUT / "art.jpg", quality=90)
    (Path(__file__).parent / "art.json").write_text(json.dumps(rects, indent=1))


if __name__ == "__main__":
    t.rng = np.random.default_rng(1989)
    surfaces()
    art()
    t.rng = np.random.default_rng(1990)  # 다른 그림이 바뀌지 않게 따로 뽑는다
    black()
