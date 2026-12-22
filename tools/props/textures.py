"""소품 재질 그림을 만든다. 사진을 쓰지 않고 잡음과 도형만으로 그린다.

python3 tools/props/textures.py  →  game/props/tex/*.jpg|png
한 장이 1m x 1m이고 가장자리가 이어진다. 간판 글자는 시스템 글꼴(UKai, Noto CJK)로 그린다.
"""
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.ndimage import gaussian_filter, zoom

OUT = Path(__file__).resolve().parents[2] / "game/props/tex"
N = 512
rng = np.random.default_rng(1987)


def noise(sx, sy=None, n=N):
    """이어지는 잡음, 0~1. sx·sy가 클수록 그 방향으로 길게 번진다."""
    a = gaussian_filter(rng.random((n, n)), (sy or sx, sx), mode="wrap")
    lo, hi = np.percentile(a, (1, 99))
    return np.clip((a - lo) / (hi - lo), 0, 1)


def fractal(base=40):
    return noise(base) * 0.5 + noise(base / 3) * 0.3 + noise(base / 10) * 0.2


def step(a, lo, hi):
    t = np.clip((a - lo) / (hi - lo), 0, 1)
    return t * t * (3 - 2 * t)


def mix(a, b, t):
    return a * (1 - t[..., None]) + b * t[..., None]


def flat(rgb):
    return np.ones((N, N, 3)) * np.array(rgb, float)


def save(name, rgb, height, rough, metal=0.0, bump=2.0, alpha=None):
    dx = (np.roll(height, -1, 1) - np.roll(height, 1, 1)) * bump
    dy = (np.roll(height, -1, 0) - np.roll(height, 1, 0)) * bump
    normal = np.dstack([-dx, dy, np.ones_like(dx)])
    normal /= np.linalg.norm(normal, axis=2, keepdims=True)
    orm = np.dstack([np.ones_like(height), rough, np.ones_like(height) * metal])
    to8 = lambda a: (np.clip(a, 0, 1) * 255).round().astype(np.uint8)
    if alpha is None:
        Image.fromarray(to8(rgb)).save(OUT / f"{name}.jpg", quality=88)
    else:
        Image.fromarray(np.dstack([to8(rgb), to8(alpha)])).save(OUT / f"{name}.png")
    Image.fromarray(to8(normal * 0.5 + 0.5)).save(OUT / f"{name}_n.jpg", quality=90)
    Image.fromarray(to8(orm)).save(OUT / f"{name}_orm.jpg", quality=85)


RUST_DARK, RUST = np.array([0.13, 0.085, 0.065]), np.array([0.31, 0.185, 0.115])


def rust_layer():
    f = fractal(18)
    return mix(flat(RUST_DARK), flat(RUST), step(f, 0.25, 0.8)), f


def painted(name, rgb, wear=0.62, rough=0.5, metal=0.0):
    """칠한 철판. 칠이 벗겨진 자리에 녹이 있고 녹물이 아래로 흐른다."""
    f, fine = fractal(34), noise(1.2)
    chip = step(f + (fine - 0.5) * 0.16, wear, wear + 0.03)
    halo = step(gaussian_filter(chip, 6, mode="wrap"), 0.02, 0.7)
    streak = step(noise(3, 60), 0.62, 1.0) * 0.45
    color = flat(rgb) * (0.86 + 0.2 * fractal(60)[..., None])
    color = mix(color, flat([0.33, 0.21, 0.12]), np.clip(halo * 0.45 + streak, 0, 0.75))
    color = mix(color, flat([0.13, 0.12, 0.10]), step(noise(26, 50), 0.55, 1.0) * 0.45)
    rust, rf = rust_layer()
    color = mix(color, rust, chip)
    save(name, color, (1 - chip) * 0.6 + rf * chip * 0.5 + fine * 0.05,
         rough + 0.35 * chip + 0.15 * streak + 0.12 * fine, metal)


def metals():
    painted("paint_cream", [0.66, 0.63, 0.52])
    painted("paint_green", [0.18, 0.36, 0.29], 0.60)
    painted("paint_blue", [0.30, 0.42, 0.48], 0.66)
    painted("paint_red", [0.47, 0.10, 0.07], 0.66)
    painted("enamel", [0.64, 0.62, 0.55], 0.76, 0.45)
    painted("iron", [0.13, 0.13, 0.12], 0.60, 0.6)
    rust, rf = rust_layer()
    save("rust", mix(rust, flat([0.10, 0.08, 0.07]), step(noise(30), 0.5, 1) * 0.6), rf + noise(1) * 0.3, 0.82 + 0.15 * noise(2))
    # 아연 골판: 결정 무늬 위로 녹이 번진다.
    spangle = noise(5) * 0.5 + noise(2) * 0.5
    zinc = flat([0.44, 0.44, 0.42]) * (0.8 + 0.3 * spangle[..., None])
    bad = step(fractal(50) * 0.6 + noise(4, 70) * 0.5, 0.48, 0.80)
    save("zinc", mix(zinc, rust, bad), rf * bad * 0.5 + spangle * 0.06, 0.42 + 0.45 * bad + 0.1 * spangle, 0.35)


def others():
    f, fine = fractal(40), noise(1)
    drip = step(noise(4, 80), 0.5, 1.0)
    save("pvc", mix(flat([0.50, 0.51, 0.49]) * (0.85 + 0.25 * f[..., None]), flat([0.16, 0.15, 0.12]), drip * 0.6), fine * 0.08, 0.5 + 0.3 * drip)
    grain = noise(1.2, 90) * 0.6 + noise(3, 140) * 0.4
    save("wood", mix(flat([0.17, 0.11, 0.065]), flat([0.42, 0.30, 0.18]), grain) * (0.75 + 0.35 * f[..., None]), grain * 0.5, 0.75 + 0.15 * fine)
    # 대나무 바구니: 가로 살이 세로 살 위아래로 엇갈린다.
    y, x = np.mgrid[0:N, 0:N] / N
    col, row = np.floor(x * 24), np.floor(y * 40)
    over = (col + row) % 2
    ribs = np.abs(np.sin(np.pi * y * 40)) ** 0.5
    arch = np.abs(np.sin(np.pi * x * 24))
    h = ribs * np.where(over == 1, 0.35 + 0.65 * arch, 0.55 * (1 - arch))
    tone = rng.random((40, 24))[row.astype(int), col.astype(int)]
    save("wicker", mix(flat([0.14, 0.085, 0.045]), flat([0.60, 0.45, 0.26]), np.clip(h * (0.7 + 0.4 * tone), 0, 1)) * (0.8 + 0.25 * f[..., None]), h, 0.75 + 0.1 * fine, bump=1.6)
    # 접이식 철문 살 한 장: 위쪽에 꽃무늬 구멍. u 0~1이 폭, v 0~1이 높이.
    w, hgt = 128, 1024
    yy, xx = np.mgrid[0:hgt, 0:w]
    hole = np.zeros((hgt, w), bool)
    for k in range(4):
        cx, cy = 64, 70 + k * 74
        r = np.hypot(xx - cx, yy - cy)
        a = np.arctan2(yy - cy, xx - cx)
        hole |= (r < 5) | ((np.abs(r - 17) < 6.5 * np.abs(np.cos(2 * a))) & (np.abs(np.cos(2 * a)) > 0.35))
        for sx in (-32, 32):
            hole |= np.hypot(xx - cx - sx, (yy - cy - 26) * 0.6) < 5
    base = np.array([0.64, 0.62, 0.52]) * (0.82 + 0.2 * np.tile(fractal(40), (2, 1))[:, :w, None]) * (1 - 0.35 * np.tile(drip, (2, 1))[:, 200:200 + w, None])
    grime = step(yy / hgt, 0.55, 1.0) * 0.55
    base = mix(base * np.array([0.80, 0.84, 0.84]), flat([0.1, 0.09, 0.08])[:1, :1] * np.ones((hgt, w, 3)), grime)
    rim = gaussian_filter(hole.astype(float), 2)
    save("gate", base * (1 - 0.5 * rim[..., None]), -rim, np.full((hgt, w), 0.6), bump=3, alpha=(~hole).astype(float))
    save("plaster", mix(flat([0.45, 0.45, 0.40]) * (0.75 + 0.35 * f[..., None]), flat([0.10, 0.10, 0.085]), np.clip(drip * 0.35 + step(noise(70), 0.4, 1.0) * 0.6, 0, 0.8)), fractal(9) * 0.8 + step(fractal(30), 0.6, 0.63) * 0.5, 0.88 + 0.1 * fine)
    wet = step(noise(60) * 0.7 + noise(14) * 0.3, 0.3, 0.85)
    save("floor", mix(flat([0.20, 0.195, 0.18]) * (0.65 + 0.6 * fractal(8)[..., None]), flat([0.045, 0.045, 0.042]), wet * 0.8), fractal(7) * (1 - wet) * 0.9, 0.9 - 0.78 * wet)


KAI = ("/usr/share/fonts/truetype/arphic/ukai.ttc", 2)
SANS = ("/usr/share/fonts/opentype/noto/NotoSansCJK-Black.ttc", 3)
RED, BLACK = (186, 38, 24), (26, 26, 28)
CREAM, WHITE = (222, 214, 192), (230, 228, 218)
# 이름: (가로, 세로, 바탕, [(글, 글꼴, 색, 세로쓰기, 글 상자 x0 y0 x1 y1 비율)]).
# 흰 판에 검정·빨강 해서체, 층·호수를 작게 적고 가로 간판 일부는 오른쪽부터 읽는 방식은 사진(fl_7fd654cb, fl_2680fdaa)을 따랐다.
# 상호는 모두 지어낸 것이다. 사진에 있는 실제 의사·가게 이름은 쓰지 않는다.
SIGNS = {
    "v_dentist": (256, 1024, WHITE, [("康順牙科", KAI, BLACK, True, (.08, .03, .92, .80)), ("二樓四室", KAI, RED, False, (.06, .86, .94, .95))]),
    "v_bones": (256, 1024, CREAM, [("跌打中醫", KAI, BLACK, True, (.08, .03, .92, .80)), ("內進十步", KAI, RED, False, (.06, .86, .94, .95))]),
    "v_clinic": (256, 1024, WHITE, [("安和診所", KAI, RED, True, (.08, .03, .92, .80)), ("三樓二室", KAI, BLACK, False, (.06, .86, .94, .95))]),
    "v_barber": (256, 1024, CREAM, [("明麗理髮", KAI, BLACK, True, (.08, .03, .92, .96))]),
    "h_dentist": (1024, 384, WHITE, [("科牙順康", KAI, RED, False, (.03, .06, .97, .68)), ("室四樓二", KAI, BLACK, False, (.25, .74, .75, .93))]),
    "h_clinic": (1024, 384, CREAM, [("安和診所", KAI, RED, False, (.03, .05, .97, .56)), ("皮膚 風濕 跌打 內外全科", KAI, BLACK, False, (.03, .59, .97, .77)), ("三樓二室", KAI, RED, False, (.3, .81, .7, .95))]),
    "h_fish": (1024, 384, WHITE, [("雙葉魚蛋", KAI, BLACK, False, (.03, .06, .97, .68)), ("新鮮製造 批發零售", KAI, RED, False, (.08, .74, .92, .93))]),
    "h_metal": (1024, 384, CREAM, [("昌盛五金", KAI, BLACK, False, (.03, .06, .97, .68)), ("鐵閘 水喉 電線", KAI, RED, False, (.14, .74, .86, .93))]),
    "s_repair": (512, 512, WHITE, [("修理", KAI, RED, False, (.06, .04, .94, .5)), ("電器風扇", KAI, BLACK, False, (.06, .53, .94, .75)), ("上三樓", KAI, RED, False, (.2, .79, .8, .95))]),
    "s_candy": (512, 512, CREAM, [("糖果", KAI, RED, False, (.06, .04, .94, .54)), ("花生糖 椰子糖", KAI, BLACK, False, (.04, .59, .96, .75)), ("工場", KAI, BLACK, False, (.3, .79, .7, .96))]),
    "v_teeth": (256, 1024, CREAM, [("精工鑲牙", KAI, RED, True, (.08, .03, .92, .80)), ("上二樓", KAI, BLACK, False, (.12, .86, .88, .95))]),
    "v_tailor": (256, 1024, WHITE, [("新美洋服", KAI, BLACK, True, (.08, .03, .92, .80)), ("改衫快捷", KAI, RED, False, (.06, .86, .94, .95))]),
    "v_noodle": (256, 1024, WHITE, [("榮記粉麵", KAI, RED, True, (.08, .03, .92, .96))]),
    "v_herbs": (256, 1024, CREAM, [("回春藥材", KAI, BLACK, True, (.08, .03, .92, .80)), ("前行右轉", KAI, RED, False, (.06, .86, .94, .95))]),
    "h_flower": (1024, 384, WHITE, [("廣榮膠花", KAI, RED, False, (.03, .06, .97, .68)), ("塑膠製品 外發加工", KAI, BLACK, False, (.08, .74, .92, .93))]),
    "h_store": (1024, 384, CREAM, [("合利士多", KAI, BLACK, False, (.03, .06, .97, .68)), ("汽水 香煙 雜貨", KAI, RED, False, (.14, .74, .86, .93))]),
    "h_roast": (1024, 384, WHITE, [("臘燒福金", KAI, RED, False, (.03, .06, .97, .68)), ("發批 肉豬", KAI, BLACK, False, (.22, .74, .78, .93))]),
    "h_knit": (1024, 384, CREAM, [("和昇織造", KAI, BLACK, False, (.03, .06, .97, .68)), ("四樓全層", KAI, RED, False, (.25, .74, .75, .93))]),
    "s_rent": (512, 512, WHITE, [("有房", KAI, RED, False, (.06, .04, .94, .48)), ("出租", KAI, RED, False, (.06, .47, .94, .76)), ("五樓後座", KAI, BLACK, False, (.12, .79, .88, .95))]),
    "s_rubbish": (512, 512, CREAM, [("嚴禁", KAI, RED, False, (.06, .04, .94, .5)), ("在此倒垃圾", KAI, BLACK, False, (.04, .56, .96, .86))]),
    "s_keys": (512, 512, WHITE, [("配匙", KAI, BLACK, False, (.06, .04, .94, .5)), ("補鞋 磨刀", KAI, RED, False, (.06, .54, .94, .75)), ("轉左第三間", KAI, BLACK, False, (.08, .79, .92, .95))]),
    "s_buy": (512, 512, CREAM, [("收買", KAI, RED, False, (.06, .04, .94, .5)), ("舊電器 銅鐵", KAI, BLACK, False, (.04, .56, .96, .74)), ("請上六樓", KAI, BLACK, False, (.14, .79, .86, .95))]),
    "s_mail": (512, 512, (60, 96, 84), [("信箱", SANS, CREAM, False, (.2, .3, .8, .7))]),
    "s_shrine": (512, 512, (150, 26, 20), [("門口土地財神", KAI, (226, 186, 72), True, (.3, .04, .7, .96))]),
}


def lettering(image, text, font, color, vertical, box):
    w, h = image.size
    x0, y0, x1, y1 = box[0] * w, box[1] * h, box[2] * w, box[3] * h
    n = len(text)
    cell = (x1 - x0, (y1 - y0) / n) if vertical else ((x1 - x0) / n, y1 - y0)
    size = 200
    face = ImageFont.truetype(font[0], size, index=font[1])
    for i, char in enumerate(text):
        if char == " ":
            continue
        glyph = Image.new("L", (size + 40, size + 40))
        bold = 6 if font is KAI else 0
        ImageDraw.Draw(glyph).text((size / 2 + 20, size / 2 + 20), char, 255, face, anchor="mm", stroke_width=bold)
        glyph = glyph.crop(glyph.getbbox())
        full = min(cell) * 0.94
        k = min(full / max(glyph.size), 9)
        # 손으로 쓴 듯 칸에 맞춰 가로세로를 조금 늘인다.
        gw = min(glyph.width * k * (1.12 if cell[0] > cell[1] else 1.0), cell[0] * 0.96)
        gh = min(glyph.height * k * (1.12 if cell[1] > cell[0] else 1.0), cell[1] * 0.96)
        glyph = glyph.resize((max(1, int(gw)), max(1, int(gh))), Image.LANCZOS)
        cx = x0 + cell[0] * (0.5 if vertical else i + 0.5)
        cy = y0 + cell[1] * (i + 0.5 if vertical else 0.5)
        image.paste(Image.new("RGB", glyph.size, color), (int(cx - gw / 2), int(cy - gh / 2)), glyph)


def signs():
    # 2048 두 장을 옆으로 붙인 크기. 한 장에 세로 넷, 가로 넷, 작은 것 넷씩 담는다.
    width, height, rects, slots = 4096, 2048, {}, {}
    atlas = Image.new("RGB", (width, height), (90, 86, 76))
    first = ("v_dentist", "v_bones", "v_clinic", "v_barber", "h_dentist", "h_clinic", "h_fish", "h_metal", "s_repair", "s_candy", "s_mail", "s_shrine")
    for half, keys in enumerate((first, [k for k in SIGNS if k not in first])):
        for kind, place in (("v", lambda i: (i * 256, 0)), ("h", lambda i: (1024, i * 384)), ("s", lambda i: ((i % 2) * 512, 1024 + (i // 2) * 512))):
            for i, key in enumerate(k for k in keys if k[0] == kind):
                x, y = place(i)
                slots[key] = (x + half * 2048, y)
    numbers = "地下 一樓 二樓 三樓 四樓 五樓 六樓 七樓 八樓 九樓 十樓 十一樓 十二樓 十三樓".split()
    plates = {f"n_{i}": (256, 128, CREAM if i % 3 else WHITE, [(t, KAI, RED if i % 2 else BLACK, False, (.06, .1, .94, .9))]) for i, t in enumerate(numbers)}
    for i, key in enumerate(plates):  # 층 번호판
        slots[key] = (1024 + (i % 4) * 256, 1536 + (i // 4) * 128)
    for key, (w, h, ground, texts) in {**SIGNS, **plates}.items():
        art = Image.new("RGB", (w, h), ground)
        draw = ImageDraw.Draw(art)
        edge = tuple(int(c * 0.55) for c in ground)
        draw.rectangle([5, 5, w - 6, h - 6], outline=edge, width=4)
        for item in texts:
            lettering(art, *item)
        atlas.paste(art, slots[key])
        x, y = slots[key]
        rects[key] = [x / width, y / height, (x + w) / width, (y + h) / height]
    a = np.asarray(atlas, float) / 255
    up = lambda q: np.clip(zoom(np.hstack([q, q[::-1, ::-1]]), 4, order=1), 0, 1)
    stain, streak, chip = up(fractal(45)), up(step(noise(3, 60), 0.55, 1.0)), up(step(fractal(22), 0.76, 0.80))
    fade = 0.80 + 0.22 * stain
    a = a * fade[..., None]
    a = mix(a, np.ones_like(a) * [0.22, 0.15, 0.09], np.clip(streak * 0.4 + chip * 0.75, 0, 0.8))
    Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8)).save(OUT / "signs.jpg", quality=88)
    (Path(__file__).parent / "signs.json").write_text(json.dumps(rects, indent=1))


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    if "--signs" not in sys.argv:  # 간판만 다시 그릴 때
        metals()
        others()
    signs()
