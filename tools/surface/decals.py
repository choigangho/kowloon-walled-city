"""벽에 덧붙이는 흔적 그림. python3 tools/surface/decals.py  →  game/surface/stains.jpg, trims.jpg, papers.png, papers_n.jpg

stains.jpg: 녹물, 물때, 그을음, 손때. 벽 색에 곱한다(흰색이면 그대로).
trims.jpg: 벽 아래, 위, 모서리를 따라 이어 붙이는 띠. 가로로 이어지고 벽 색에 곱한다.
papers.png: 붙임 종이, 뗀 자국, 페인트 글씨, 덧바른 시멘트, 떨어진 미장. 알파가 0인 곳은 벽이 보인다. papers_n.jpg는 그 요철.
사진의 화소는 쓰지 않는다. 글은 모두 지어냈고 상호와 읽히는 전화번호는 넣지 않는다. 무엇을 보고 그렸는지는 docs/surfaces.md에 있다.
자리 표 CELLS는 tools/surface/place.py가 함께 쓴다.
글꼴: fonts-noto-cjk, fonts-arphic-ukai
"""
import zlib

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage as nd

import textures as T
from textures import blur, field, step

SANS, SERIF, KAI = "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc", "/usr/share/fonts/opentype/noto/NotoSerifCJK-Bold.ttc", "/usr/share/fonts/truetype/arphic/ukai.ttc"
STAINS, TRIMS, PAPERS = (2048, 3072), (1024, 1024), (4096, 2560)  # 가로, 세로
PX = 1000.0  # papers.png의 1m
CELLS = {"stains": {}, "trims": {}, "papers": {}}  # 이름: (x, y, 가로, 세로) 픽셀


def _row(sheet, name, count, x, y, w, h, columns=99):
    for i in range(count):
        CELLS[sheet][f"{name}_{i}"] = (x + i % columns * w, y + i // columns * h, w, h)


_row("stains", "rust", 8, 0, 0, 256, 768)
_row("stains", "wet", 8, 0, 768, 256, 768)
_row("stains", "bloom", 4, 0, 1536, 512, 512)
_row("stains", "grease", 2, 0, 2048, 512, 512)
_row("stains", "soot", 2, 1024, 2048, 512, 512)
_row("stains", "hand", 4, 0, 2560, 512, 512)
_row("trims", "foot", 4, 0, 0, 1024, 128, 1)
_row("trims", "top", 2, 0, 512, 1024, 128, 1)
_row("trims", "crease", 2, 0, 768, 1024, 128, 1)
_row("papers", "couplet", 8, 0, 0, 136, 720)
_row("papers", "lintel", 4, 1088, 0, 512, 144, 1)
_row("papers", "lucky", 4, 1600, 0, 256, 256, 2)
_row("papers", "chip", 6, 2112, 0, 136, 720)
_row("papers", "poster", 4, 2928, 0, 292, 400)
_row("papers", "sticker", 8, 1600, 560, 128, 96, 4)
_row("papers", "leaflet", 14, 0, 720, 240, 320)
_row("papers", "scraps", 8, 0, 1040, 384, 384)
_row("papers", "news", 2, 3072, 1040, 480, 640)
_row("papers", "verse", 4, 3072, 1680, 32, 448)
_row("papers", "painted", 6, 0, 1424, 640, 224, 3)
_row("papers", "column", 6, 1920, 1424, 192, 640)
_row("papers", "mark", 7, 0, 1872, 256, 256)
_row("papers", "patch", 4, 0, 2128, 432, 432)
_row("papers", "fallen", 4, 1728, 2128, 432, 432)
_row("papers", "crack", 1, 3456, 2128, 432, 432)

rng = np.random.default_rng(0)


def seed(name):
    global rng
    T.rng = rng = np.random.default_rng(zlib.crc32(name.encode()))


def cut(a, w, h):
    """이어지는 1024 그림에서 아무 데나 오려 낸다."""
    x, y = rng.integers(0, 1024, 2)
    return np.take(np.take(a, np.arange(y, y + h) % 1024, 0), np.arange(x, x + w) % 1024, 1)


def noise(w, h, *shape):
    return cut(field(*shape), w, h)


def axes(w, h):
    return np.meshgrid((np.arange(w) + 0.5) / w, (np.arange(h) + 0.5) / h)


def edge_fade(w, h, px=14):
    x, y = np.meshgrid(np.arange(w) + 0.5, np.arange(h) + 0.5)
    return step(np.minimum(np.minimum(x, w - x), np.minimum(y, h - y)), 2, px)


def tint(amount, *color):
    """1에서 color까지 amount만큼 곱하는 색"""
    return 1 + (np.array(color, np.float32) - 1) * np.clip(amount, 0, 1)[..., None]


# --- 곱하는 얼룩 ----------------------------------------------------------
def runs(w, h, count, spread, thick):
    """위에서 시작해 아래로 흐르며 가늘어지는 줄기들. 돌려주는 값은 진하기 0~1."""
    x, y = np.meshgrid(np.arange(w, dtype=np.float32), np.arange(h, dtype=np.float32))
    wander = cut(field(1, 5, 1.6, 1.0, 0.6), w, h) - 0.5
    fine = cut(field(6, 50, 1.0, 1.0, 0.3), w, h) - 0.5
    x = x + wander * 26 + fine * 5
    total = np.zeros((h, w), np.float32)
    for _ in range(count):
        at = w / 2 + rng.normal(0, 1) * spread * w
        long = h * rng.uniform(0.25, 0.92)
        wide = thick * rng.lognormal(0, 0.55)
        fall = np.clip(1 - y / long, 0, 1) ** rng.uniform(0.5, 1.1)
        width = wide * (0.6 + 0.4 * fall)
        line = np.exp(-(((x - at) / width) ** 2)) * fall * rng.uniform(0.35, 1.0)
        side = np.exp(-(((np.abs(x - at) - width) / (1.2 + width * 0.18)) ** 2)) * fall * 0.35  # 마르며 가장자리에 남은 띠
        total = 1 - (1 - total) * (1 - np.clip(line + side, 0, 0.95))
    return total * (0.62 + 0.55 * noise(w, h, 30, 220, 0.5, 1.0, 0.12)) * edge_fade(w, h, 40)


def rust(i):
    """쇠붙이에서 흐른 녹물. 위는 짙은 적갈색, 아래로 갈수록 옅은 주황(fl_7fd654cb의 간판 나사, fl_a3224d4c의 난간 끝)"""
    w, h = 256, 768
    _, y = axes(w, h)
    a = runs(w, h, [3, 5, 9, 14, 2, 7, 20, 4][i], [0.04, 0.08, 0.14, 0.2, 0.02, 0.17, 0.22, 0.12][i], [7, 5, 5, 4, 12, 9, 3, 7][i])
    head = np.exp(-((y * h / 26) ** 2)) * step(noise(w, h, 12, 90, 0.9), 0.35, 0.8) * np.exp(-(((np.arange(w) - w / 2) / (w * 0.2)) ** 2))
    deep = np.clip(a * 1.25 + head * 0.8, 0, 1) * edge_fade(w, h, 6)
    return tint(deep**0.8, 0.70, 0.42, 0.22) * tint(step(deep, 0.35, 1.0), 0.42, 0.33, 0.30)


def wet(i):
    """에어컨, 창턱, 배관 아래로 늘 흐른 물의 검은 이끼와 물때(fl_a3224d4c 오른쪽 벽)"""
    w, h = 256, 768
    x, y = axes(w, h)
    a = runs(w, h, [10, 18, 6, 26, 8, 14, 30, 5][i], [0.10, 0.17, 0.07, 0.2, 0.13, 0.15, 0.21, 0.05][i], [9, 7, 16, 6, 12, 9, 5, 20][i])
    body = np.exp(-((np.abs(x - 0.5 + 0.10 * (noise(w, h, 2, 12, 1.4, 1.0, 0.4) - 0.5)) / (0.19 + 0.04 * (i % 3))) ** 2.4)) * np.clip(1 - y / rng.uniform(0.7, 0.98), 0, 1) ** 0.7
    moss = body * step(noise(w, h, 3, 120, 1.0, 1.0, 0.3), 0.30, 0.95)
    a = np.clip(0.85 * a + 0.75 * moss, 0, 1) * edge_fade(w, h, 34)
    green = noise(w, h, 2, 14, 1.4)[..., None]
    return tint(a, 0.24, 0.25, 0.20) * (1 - 0.12 * a[..., None] * green * np.array([1.0, 0.3, 1.0]))


def bloom(i):
    """젖었다 마르며 번진 얼룩. 테두리가 겹겹이 남고 곰팡이가 핀다."""
    w = h = 512
    x, y = axes(w, h)
    r = np.hypot(x - 0.5, (y - 0.5) * (1.0 if i % 2 else 0.8)) / 0.44
    r = r + (noise(w, h, 2, 40, 1.4) - 0.5) * 0.75
    a = np.zeros((h, w), np.float32)
    for k in range(4):
        edge = 0.92 - k * rng.uniform(0.13, 0.22)
        a += step(edge - r, 0, 0.05) * 0.12 + np.exp(-(((r - edge) / 0.022) ** 2)) * 0.26
    dots = cut(T.mould(0.004, 1.5), w, h) * step(1 - r, 0.05, 0.5)
    fade = edge_fade(w, h, 60)
    return tint(np.clip(a, 0, 1) * fade, 0.44, 0.37, 0.25) * tint(dots * fade, 0.12, 0.13, 0.11)


def grease(i):
    """환풍기와 화덕에서 나온 기름때. 가운데가 새까맣고 아래로 흘러내린다."""
    w = h = 512
    x, y = axes(w, h)
    r = np.hypot((x - 0.5) / 0.40, (y - 0.30) / np.where(y > 0.30, 0.62, 0.28))
    haze = np.clip(1.05 - r + (noise(w, h, 3, 60, 1.3) - 0.5) * 0.5, 0, 1)
    drop = runs(w, h, 34, 0.17, 4.5)
    drop = nd.shift(drop, (h * 0.14, 0), order=0) * step(y, 0.14, 0.42) * step(1.25 - r, 0, 0.5)
    a = np.clip(haze**1.3 * 0.95 + drop * 0.65, 0, 1) * edge_fade(w, h, 50)
    return tint(a, 0.13, 0.095, 0.05)


def soot(i):
    """불 위로 오른 그을음. 위로 갈수록 넓게 흩어진다."""
    w = h = 512
    x, y = axes(w, h)
    up = 1 - y
    a = np.exp(-(((x - 0.5) / (0.10 + 0.24 * up)) ** 2)) * step(up, 0.0, 0.12) * np.clip(1.15 - up, 0, 1)
    a = a * (0.55 + 0.7 * noise(w, h, 2, 40, 1.4, 1.0, 0.5))
    return tint(np.clip(a, 0, 1) * edge_fade(w, h, 60), 0.10, 0.085, 0.07)


def hand(i):
    """손이 늘 닿는 자리의 누런 때와 손자국"""
    w = h = 512
    x, y = axes(w, h)
    r = np.hypot((x - 0.5) / 0.42, (y - 0.5) / [0.45, 0.3, 0.45, 0.36][i])
    haze = np.clip(1 - r + (noise(w, h, 3, 40, 1.3) - 0.5) * 0.7, 0, 1)
    swipe = cut(field(8, 120, 0.7, 0.10, 1.0) if i % 2 else field(8, 120, 0.7, 1.0, 0.16), w, h)
    prints = np.zeros((h, w), np.float32)
    for _ in range(26):
        cx, cy = rng.normal(0.5, 0.15, 2)
        prints += np.exp(-((np.hypot((x - cx) * w / rng.uniform(5, 9), (y - cy) * h / rng.uniform(9, 16))) ** 3)) * 0.35
    a = np.clip(haze * (0.35 + 0.65 * step(swipe, 0.35, 0.95)) + np.clip(prints, 0, 0.6) * haze, 0, 1)
    return tint(a * edge_fade(w, h, 40), 0.40, 0.33, 0.23)


# --- 띠 -------------------------------------------------------------------
def strip(name, i):
    w, h = 1024, 128
    y = (np.arange(h)[:, None] + 0.5) / h
    pick = lambda *s: field(*s)[:h]
    if name == "foot":  # 바닥에서 튄 물과 흙, 걸레질 자국. 아래가 짙다
        wave = 0.30 + 0.45 * field(2, 20, 1.3)[7][None] * [1.0, 0.8, 1.3, 0.6][i]
        a = step(y + (pick(6, 120, 0.9) - 0.5) * 0.45, 1 - wave, 1.12 - wave * 0.4)
        spray = blur((rng.random((1024, 1024)) < 0.004).astype(np.float32), 1.1)[:h] * 9 * y**1.5
        rise = step(pick(6, 50, 0.7, 1.0, 0.06), 0.55, 1.0) * y * 0.6
        a = np.clip(a * (0.45 + 0.55 * pick(8, 160, 0.7)) + spray * 0.8 + rise, 0, 1) * step(y, 0.03, 0.3)
        return tint(a, *[(0.20, 0.20, 0.16), (0.24, 0.20, 0.14), (0.17, 0.18, 0.14), (0.28, 0.24, 0.18)][i])
    if name == "top":  # 천장 밑에서 번진 습기와 곰팡이, 흘러내린 줄
        a = step(1 - y + (pick(3, 60, 1.2) - 0.5) * 0.9, 0.62, 1.25)
        run = step(pick(8, 80, 0.6, 1.0, 0.05), 0.60, 1.0) * (1 - y) ** 0.7
        dots = T.mould(0.006, 1.3)[:h] * (1 - y)
        a = np.clip(a * 0.8 + run * 0.6, 0, 1) * step(1 - y, 0.03, 0.35)
        return tint(a, 0.36, 0.32, 0.22) * tint(dots * step(1 - y, 0.05, 0.4), 0.1, 0.11, 0.09)
    a = np.exp(-(((1 - y) / (0.10 + 0.35 * pick(2, 40, 1.2))) ** 1.4))  # crease: 모서리 구석에 낀 때. 아래쪽이 모서리
    return tint(np.clip(a * (0.7 + 0.5 * pick(5, 90, 0.8)), 0, 1) * step(y, 0.03, 0.3), 0.20, 0.19, 0.16)


# --- 덧붙는 것: (색, 알파, 높이 mm) -----------------------------------------
def font(path, size):
    return ImageFont.truetype(path, size, index=3 if path in (SANS, SERIF) else 0)


def ink(w, h, draw, wobble=0.0):
    """draw가 그린 글자를 0~1 농도로. wobble은 손글씨처럼 흔드는 픽셀 수."""
    image = Image.new("L", (w, h))
    draw(ImageDraw.Draw(image))
    a = np.asarray(image, np.float32) / 255
    if wobble:
        dx, dy = ((noise(w, h, 3, 14, 1.5) - 0.5) * wobble for _ in "xy")
        y, x = np.mgrid[0:h, 0:w].astype(np.float32)
        a = nd.map_coordinates(a, [y + dy, x + dx], order=1)
    return a


def put(d, x, y, words, path, size, down=False, gap=1.04, fill=255):
    """글을 (x, y) 가운데에. down이면 세로로 쓴다."""
    f = font(path, size)
    if not down:
        d.text((x, y), words, font=f, fill=fill, anchor="mm")
        return
    for k, c in enumerate(words):
        d.text((x, y + (k - (len(words) - 1) / 2) * size * gap), c, font=f, fill=fill, anchor="mm")


def torn(w, h, tear=0.3, margin=5):
    """종이 한 장의 알파. tear가 크면 귀퉁이와 가장자리가 많이 뜯겨 나갔다."""
    x, y = np.meshgrid(np.arange(w) + 0.5, np.arange(h) + 0.5)
    lean = (x / w - 0.5) * rng.normal(0, 3)
    d = np.minimum(np.minimum(x, w - x), np.minimum(y + lean, h - y - lean)) - margin
    rip = noise(w, h, 2, 90, 1.25)
    for cx, cy in ((0, 0), (w, 0), (0, h), (w, h)):
        if rng.random() < tear * 1.1:
            size = rng.uniform(0.1, 0.5) * min(w, h) * (0.4 + tear)
            d = np.minimum(d, (np.hypot(x - cx, y - cy) - size) + (rip - 0.5) * size * 0.8)
    if rng.random() < tear:
        low = h * rng.uniform(0.45, 0.9)
        d = np.minimum(d, low - y + (rip - 0.5) * h * 0.35 + (x / w - 0.5) * h * rng.normal(0, 0.3))
    holes = step(rip, 1.02 - tear * 0.10, 1.03 - tear * 0.10)
    return step(d, 0, 1.6) * (1 - holes)


def sheet(w, h, color, art=None, art_color=(0.1, 0.1, 0.1), age=0.5, tear=0.3, wrinkle=1.0):
    """종이. color는 바탕색, art는 0~1 인쇄(또는 (농도, 색) 목록)."""
    alpha = torn(w, h, tear)
    crumple = noise(w, h, 2, 26, 1.5) * 1.6 + noise(w, h, 8, 60, 1.0, 1.0, 0.3) * 0.35
    rgb = np.ones((h, w, 3), np.float32) * np.array(color, np.float32)
    for density, paint in ([(art, art_color)] if art is not None and not isinstance(art, list) else art or []):
        fade = np.clip(density * (0.92 - 0.45 * age * noise(w, h, 4, 160, 0.8)), 0, 1)
        rgb = rgb + (np.array(paint, np.float32) - rgb) * fade[..., None]
    stain = step(noise(w, h, 2, 30, 1.4), 0.50, 0.95)[..., None] * age
    rgb = rgb * (1 - stain * np.array([0.22, 0.32, 0.48])) * (1 - 0.35 * age * step(noise(w, h, 4, 60, 0.9, 1.0, 0.1), 0.6, 1.0))[..., None]
    rgb = rgb + (np.array([0.63, 0.57, 0.44]) - rgb) * (0.25 * age)
    inside = nd.distance_transform_edt(alpha > 0.5)
    rgb *= (1 - 0.35 * np.exp(-inside / 3.0) * age)[..., None]
    curl = np.exp(-inside / 14.0) * noise(w, h, 2, 10, 1.4) * 3.2
    return rgb, alpha, crumple * wrinkle + curl


def scribble(w, h, rows, size, x0=0.12, x1=0.88, y0=0.4, y1=0.92, down=False):
    """읽히지 않는 잔글씨 줄"""
    common = "人之初性本善相近習遠水電工程搬運修理裝清潔包送貨快捷平價專業"
    def draw(d):
        for k in range(rows):
            a = (k + 0.5) / rows
            count = int(((y1 - y0) * h if down else (x1 - x0) * w) / (size * 1.08))
            count = max(1, count - int(rng.integers(0, max(1, count // 2))) * (k % 3 == 2))
            for j in range(count):
                c = common[int(rng.integers(len(common)))]
                at = ((x1 - a * (x1 - x0)) * w, y0 * h + (j + 0.5) * size * 1.08) if down else (x0 * w + (j + 0.5) * size * 1.08, (y0 + a * (y1 - y0)) * h)
                put(d, *at, c, SANS, size)
    return ink(w, h, draw)


RED = [(0.62, 0.10, 0.07), (0.70, 0.20, 0.13), (0.55, 0.16, 0.12), (0.72, 0.34, 0.26)]


def couplet(i):
    """문 양옆에 붙이는 붉은 종이. 해가 지나 바랬다."""
    words = ["出入平安", "財源廣進", "生意興隆", "龍馬精神", "一帆風順", "身體健康", "", "五福臨門"][i]
    w, h = 136, 720
    art = ink(w, h, lambda d: put(d, w / 2, h / 2, words, KAI, 112, True, 1.38), 4)
    paint = (0.05, 0.035, 0.03) if i % 3 else (0.62, 0.46, 0.16)
    return sheet(w, h, RED[i % 4], art, paint, 0.35 + 0.09 * i, [0.15, 0.5, 0.3, 0.9, 0.2, 0.7, 1.0, 0.4][i])


def verse(i):
    """붉은 종이를 붙인 문 소품(home_door_paper)의 좁은 종이에 얹는 설 글귀"""
    w, h = 32, 448
    art = ink(w, h, lambda d: put(d, w / 2, h / 2, ["爆竹一聲除舊歲", "桃符萬戶迎新春", "天增歲月人增壽", "春滿乾坤福滿門"][i], KAI, 27, True, 2.1), 1)
    return np.ones((h, w, 3), np.float32) * np.array([(0.05, 0.035, 0.03), (0.62, 0.46, 0.16)][i // 2], np.float32), art * 0.9, 0 * art


def lintel(i):
    w, h = 512, 144
    art = ink(w, h, lambda d: [put(d, w * (0.14 + 0.24 * k), h / 2, c, KAI, 108) for k, c in enumerate(["天官賜福", "五福臨門", "出入平安", "大吉大利"][i][::-1])], 4)
    return sheet(w, h, RED[(i + 1) % 4], art, (0.05, 0.035, 0.03) if i % 2 else (0.64, 0.48, 0.17), 0.5, [0.2, 0.6, 0.3, 0.5][i])


def lucky(i):
    w = h = 256
    x, y = np.meshgrid(np.arange(w) - w / 2 + 0.5, np.arange(h) - h / 2 + 0.5)
    art = ink(w, h, lambda d: put(d, w / 2, h / 2, "福滿春招"[i], KAI, 132), 4)
    rgb, alpha, height = sheet(w, h, RED[i % 3], art, (0.05, 0.03, 0.03) if i % 2 else (0.66, 0.5, 0.18), 0.35 + 0.15 * i, 0.12)
    return rgb, step(118 - (np.abs(x) + np.abs(y)) + 3 * noise(w, h, 4, 60, 1.0), 0, 2) * step(alpha, 0, 0.5) if i != 3 else alpha, height


def poster(i):
    """벽보. 0은 치과 포스터(GW19655: 푸른 바탕, 붉은 제목, 노란 칸), 나머지는 달력 그림과 위생 포스터로 추정"""
    w, h = 292, 400
    x, y = axes(w, h)
    box = lambda x0, y0, x1, y1: ((x > x0) & (x < x1) & (y > y0) & (y < y1)).astype(np.float32)
    disc = lambda cx, cy, r, k=1.0: step(r - np.hypot(x - cx, (y - cy) * h / w * k), 0, 0.012)
    if i == 0:
        title = ink(w, h, lambda d: put(d, w / 2, h * 0.11, "強齒健牙", SANS, 58))
        teeth = sum(box(a, b, a + 0.17, b + 0.17) * (1 - disc(a + 0.085, b + 0.085, 0.05)) for a in (0.1, 0.32, 0.54, 0.76 - 0.03) for b in (0.40, 0.66))
        art = [(box(0, 0, 1, 0.21), (0.80, 0.78, 0.70)), (title, (0.66, 0.08, 0.06)), (np.clip(teeth, 0, 1), (0.78, 0.62, 0.20)), (scribble(w, h, 2, 13, y0=0.25, y1=0.36), (0.8, 0.8, 0.75))]
        return sheet(w, h, (0.10, 0.22, 0.46), art, age=0.4, tear=0.2)
    if i == 1:  # 모란 달력 그림
        art = [(np.clip(sum(disc(cx + 0.07 * np.cos(t), cy + 0.05 * np.sin(t), 0.075) * (0.35 + 0.65 * np.hypot(x - cx - 0.07 * np.cos(t), y - cy - 0.05 * np.sin(t)) / 0.075) * 0.6 for t in np.arange(0, 6.28, 0.9)), 0, 1), c) for cx, cy, c in ((0.35, 0.36, (0.74, 0.20, 0.26)), (0.63, 0.27, (0.80, 0.42, 0.46)), (0.6, 0.52, (0.70, 0.14, 0.20)))]
        leaf = step(noise(w, h, 9, 40, 0.8, 1.0, 0.5), 0.45, 0.5) * disc(0.5, 0.42, 0.36)
        table = ink(w, h, lambda d: [put(d, w * (0.14 + 0.12 * (k % 7)), h * (0.78 + 0.043 * (k // 7)), str(k + 1), SANS, 13) for k in range(30)])
        art = [(leaf * 0.9, (0.15, 0.28, 0.14))] + art + [(box(0.06, 0.72, 0.94, 0.955) * 0.9, (0.84, 0.82, 0.76)), (table, (0.55, 0.08, 0.06))]
        return sheet(w, h, (0.72, 0.68, 0.52), art, age=0.6, tear=0.35)
    if i == 2:  # 산수 달력
        sky = np.clip(1 - y * 1.6, 0, 1)
        art = [(sky * 0.8, (0.35, 0.50, 0.60))]
        for k, c in enumerate(((0.45, 0.52, 0.52), (0.28, 0.38, 0.34), (0.16, 0.24, 0.17))):
            ridge = 0.30 + 0.12 * k - 0.20 * (cut(field(2, 14, 1.5), w, 1) - 0.4)
            art.append((step(y - ridge, 0, 0.008), c))
        art += [(step(y, 0.60, 0.605), (0.44, 0.52, 0.52)), (box(0, 0.78, 1, 1), (0.80, 0.77, 0.68)), (scribble(w, h, 3, 14, y0=0.81, y1=0.96), (0.2, 0.2, 0.25))]
        return sheet(w, h, (0.72, 0.72, 0.66), art, age=0.7, tear=0.25)
    title = ink(w, h, lambda d: (put(d, w / 2, h * 0.12, "保持清潔", SANS, 60), put(d, w / 2, h * 0.88, "人人有責", SANS, 46)))
    art = [(disc(0.5, 0.5, 0.30), (0.78, 0.70, 0.24)), (box(0.40, 0.36, 0.60, 0.62) * 0.95, (0.20, 0.33, 0.24)), (box(0.36, 0.33, 0.64, 0.365), (0.12, 0.2, 0.15)), (title, (0.62, 0.09, 0.06))]
    return sheet(w, h, (0.76, 0.75, 0.66), art, age=0.65, tear=0.35)


def sticker(i):
    """문과 계량기함에 붙은 작은 딱지"""
    w, h = 128, 96
    words = ["已檢查", "危險", "電", "小心", "通渠", "開鎖", "收買", "三樓"][i]
    base, paint = [((0.80, 0.78, 0.70), (0.1, 0.2, 0.45)), ((0.78, 0.62, 0.14), (0.08, 0.07, 0.06)), ((0.80, 0.78, 0.72), (0.65, 0.1, 0.07)), ((0.68, 0.12, 0.09), (0.82, 0.8, 0.74)), ((0.80, 0.79, 0.74), (0.1, 0.1, 0.12)), ((0.76, 0.70, 0.30), (0.6, 0.08, 0.06)), ((0.74, 0.76, 0.72), (0.1, 0.28, 0.2)), ((0.62, 0.72, 0.74), (0.1, 0.1, 0.2))][i]
    return sheet(w, h, base, ink(w, h, lambda d: put(d, w / 2, h / 2, words, SANS, [36, 48, 66, 48, 46, 46, 46, 46][i])), paint, 0.45, 0.35, 0.4)


def leaflet(i):
    """전단지와 손으로 쓴 알림(fl_bc1fcfc1 문 옆에 겹쳐 붙은 종이들). 글은 지어냈다."""
    w, h = 240, 320
    title = ["通渠", "搬屋", "招工", "平租床位", "收買舊電器", "水電工程", "招請女工", "尋人", "補習", "修理冷氣", "中醫", "茶會通告", "停水通告", "清理垃圾"][i]
    paper = [(0.80, 0.79, 0.72), (0.76, 0.66, 0.32), (0.80, 0.78, 0.70), (0.72, 0.46, 0.42), (0.80, 0.79, 0.74), (0.55, 0.66, 0.60), (0.80, 0.78, 0.70)][i % 7]
    paint = [(0.10, 0.10, 0.12), (0.60, 0.08, 0.06), (0.10, 0.14, 0.34)][i % 3]
    path, size = (KAI, 1.0) if i % 2 else (SANS, 0.95)
    if len(title) <= 2:
        head = ink(w, h, lambda d: put(d, w / 2, h * 0.22, title, path, int(100 * size)), 5 * (i % 2))
        body = scribble(w, h, 5, 20, y0=0.46, y1=0.93)
    elif i % 4 == 3:
        head = ink(w, h, lambda d: put(d, w * 0.76, h / 2, title, path, int(290 / len(title) * 0.92), True, 1.0), 4)
        body = scribble(w, h, 5, 19, 0.08, 0.56, 0.08, 0.92, True)
    else:
        head = ink(w, h, lambda d: put(d, w / 2, h * 0.17, title, path, int(214 / len(title))), 4 * (i % 2))
        body = scribble(w, h, 6, 17, y0=0.34, y1=0.93)
    return sheet(w, h, paper, [(head, paint), (body, tuple(0.6 * c + 0.05 for c in paint))], age=0.25 + 0.05 * i, tear=[0.1, 0.4, 0.2, 0.7, 0.3, 0.9, 0.15][i % 7])


def scraps(i):
    """종이를 뗀 자국. 풀과 얇은 속지만 얼룩덜룩하게 남았다(fl_bc1fcfc1 흰 벽)."""
    w = h = 384
    alpha, tone = np.zeros((h, w), np.float32), np.ones((h, w, 3), np.float32)
    for _ in range(3 + i % 4):
        a, b = int(rng.integers(90, 210)), int(rng.integers(110, 280))
        x, y = int(rng.integers(8, w - a - 8)), int(rng.integers(8, h - b - 8))
        rip = noise(a, b, 3, 80, 1.0)
        keep = torn(a, b, 0.5, 2) * step(rip, *((0.50, 0.54) if rng.random() < 0.6 else (0.20, 0.25)))
        color = np.array([(0.66, 0.64, 0.56), (0.60, 0.55, 0.42), (0.70, 0.69, 0.63), (0.58, 0.28, 0.22)][int(rng.choice(4, p=[0.35, 0.3, 0.25, 0.1]))], np.float32)
        color = color * (0.82 + 0.3 * noise(a, b, 6, 120, 0.7))[..., None]
        spot = np.s_[y : y + b, x : x + a]
        tone[spot] = np.where(keep[..., None] > 0.3, color, tone[spot])
        alpha[spot] = np.maximum(alpha[spot], keep * rng.uniform(0.55, 0.95))
    return tone, alpha, 0.9 * alpha + 0.3 * noise(w, h, 20, 200, 0.5)


def news(i):
    """벽지 대신 바른 신문지. 누렇게 삭았다."""
    w, h = 480, 640
    text = np.zeros((h, w), np.float32)
    head = ink(w, h, lambda d: (put(d, w * 0.30, h * 0.07, "本港新聞", SERIF, 52), put(d, w * 0.86, h * 0.34, "颱風襲港" if i else "食水增加", SERIF, 58, True)))
    for x0, y0, x1, y1 in ((0.04, 0.14, 0.74, 0.36), (0.04, 0.40, 0.40, 0.66), (0.04, 0.70, 0.95, 0.97)):
        text = np.maximum(text, scribble(w, h, int((x1 - x0) * w / 12), 9, x0, x1, y0, y1, True))
    x, y = axes(w, h)
    photo = ((x > 0.44) & (x < 0.76) & (y > 0.41) & (y < 0.65)).astype(np.float32) * (0.35 + 0.6 * noise(w, h, 2, 40, 1.3))
    return sheet(w, h, (0.66, 0.60, 0.44), [(text * 0.7, (0.12, 0.11, 0.10)), (head, (0.10, 0.09, 0.09)), (photo, (0.12, 0.11, 0.10))], age=0.75, tear=0.5, wrinkle=1.4)


def brush(a, w, h, wear=0.35, drip=True):
    """벽에 바로 쓴 붓글씨. 닳은 데는 벽이 비친다."""
    if drip:  # 묽은 칠이 흘러내린 줄
        run = np.zeros_like(a)
        for _ in range(7):
            ys, xs = np.nonzero(a > 0.8)
            k = int(rng.integers(len(ys)))
            y0, x0, n = ys[k], xs[k], int(rng.integers(12, 60))
            run[y0 : y0 + n, max(0, x0 - 1) : x0 + 2] = np.linspace(0.9, 0.2, n)[: len(run[y0 : y0 + n]), None]
        a = np.maximum(a, blur(run, 0.7))
    grit = noise(w, h, 40, 300, 0.4) * 0.45 + noise(w, h, 4, 60, 1.1) * 0.55
    return a * step(grit, wear - 0.12, wear + 0.10) * (0.75 + 0.25 * noise(w, h, 3, 30, 1.0))


def words_on_wall(w, h, words, path, size, color, down=False, wear=0.35, wobble=7):
    a = ink(w, h, lambda d: put(d, w / 2, h / 2, words, path, size, down, 1.08), wobble)
    return np.ones((h, w, 3), np.float32) * np.array(color, np.float32) * (0.85 + 0.3 * noise(w, h, 5, 80, 0.8))[..., None], brush(a, w, h, wear), 0.15 * a


def painted(i):
    """벽에 붉은 칠로 쓴 글(fl_cba328dd 오른쪽 벽에서 붉은 글씨를 확인. 글귀는 추정)"""
    words, color = [("禁止小便", (0.56, 0.09, 0.06)), ("不准倒垃圾", (0.56, 0.09, 0.06)), ("由此上樓", (0.08, 0.08, 0.08)), ("此路不通", (0.52, 0.12, 0.08)), ("小心地滑", (0.50, 0.10, 0.07)), ("往天台", (0.09, 0.16, 0.34))][i]
    return words_on_wall(640, 224, words, KAI if i % 3 else SANS, min(150, int(600 / len(words))), color, wear=0.25 + 0.05 * i)


def column(i):
    words, color = [("閒人免進", (0.56, 0.09, 0.06)), ("請勿停留", (0.09, 0.09, 0.09)), ("保持安靜", (0.55, 0.11, 0.07)), ("內有惡犬", (0.56, 0.09, 0.06)), ("小心樓梯", (0.10, 0.18, 0.36)), ("水喉重地", (0.09, 0.09, 0.09))][i]
    return words_on_wall(192, 640, words, KAI if i % 2 else SERIF, 138, color, True, 0.28 + 0.04 * i)


def mark(i):
    """화살표, 분필 낙서, 층 숫자. 쇠문의 흰 낙서는 GW17592에서 확인"""
    w = h = 256
    if i in (0, 1):
        a = ink(w, h, lambda d: (d.line([(40, 128), (200, 128)], fill=255, width=20), d.polygon([(160, 74), (232, 128), (160, 182)], fill=255)), 12)
        color = [(0.56, 0.09, 0.06), (0.62, 0.62, 0.58)][i]
    elif i in (2, 3):
        a = ink(w, h, lambda d: put(d, w / 2, h / 2, ["樓", "3/F"][i - 2], [KAI, SANS][i - 2], [190, 110][i - 2]), 9)
        color = [(0.55, 0.1, 0.07), (0.60, 0.60, 0.56)][i - 2]
    else:  # 분필로 적은 셈과 낙서
        rows = [("正正正", "丁"), ("二〇", "三八"), ("張正", "欠十元")][i - 4]
        a = ink(w, h, lambda d: [put(d, w * 0.5, h * (0.32 + 0.36 * k), r, KAI, 70) for k, r in enumerate(rows)], 13)
        a = a * step(noise(w, h, 80, 400, 0.2), 0.25, 0.7)
        color = (0.66, 0.66, 0.62)
    return np.ones((h, w, 3), np.float32) * np.array(color, np.float32), brush(a, w, h, 0.32, i not in (4, 5, 6)), 0.1 * a


def island(w, h, fill=0.8, rough=0.55):
    """들쭉날쭉한 덩어리 하나의 안쪽 거리(픽셀, 밖은 음수)"""
    x, y = axes(w, h)
    r = np.maximum(np.abs(x - 0.5), np.abs(y - 0.5)) * 0.6 + np.hypot(x - 0.5, y - 0.5) * 0.4
    shape = fill * 0.5 - r + (noise(w, h, 2, 50, 1.45) - 0.5) * rough * 0.45
    shape = np.minimum(shape, 0.485 - np.maximum(np.abs(x - 0.5), np.abs(y - 0.5)))
    label, _ = nd.label(shape > 0)
    keep = label == label[h // 2, w // 2] if label[h // 2, w // 2] else shape > 0
    keep = nd.binary_fill_holes(keep)
    return nd.distance_transform_edt(keep) - nd.distance_transform_edt(~keep)


def patch(i):
    """배관을 묻거나 구멍을 메우며 덧바른 시멘트. 둘레가 조금 도드라지고 흙손 자국이 남는다."""
    w = h = 432
    d = island(w, h, [0.78, 0.62, 0.74, 0.55][i], [0.4, 0.8, 0.55, 0.9][i])
    color, height, _ = T.cement_base()
    color, height = cut(color, w, h) * [0.86, 1.18, 0.70, 1.0][i] * np.array([1, 0.99, 0.96]), cut(height, w, h) * 1.6
    rim = np.exp(-(((d - 7) / 5) ** 2))
    return color * (0.95 + 0.12 * rim[..., None]), step(d, 0, 3), height + 1.5 * step(d, 0, 10) + 0.9 * rim


def fallen(i):
    """미장이 떨어져 속이 드러난 자리. 짝수는 벽돌, 홀수는 거친 속시멘트(fl_a3224d4c의 떨어진 콘크리트)"""
    w = h = 432
    d = island(w, h, 0.60, 0.95)
    x, y = np.meshgrid(np.arange(w, dtype=np.float32), np.arange(h, dtype=np.float32))
    if i % 2 == 0:  # 벽돌 22×7cm
        row = np.floor(y / 76)
        u, v = (x + (row % 2) * 113) % 226, y % 76
        inside = np.minimum(np.minimum(u, 226 - u), np.minimum(v, 76 - v)) + (noise(w, h, 10, 90, 0.8) - 0.5) * 9
        brick = step(inside, 4, 8)
        tone = 0.75 + 0.5 * np.random.default_rng(i).random(400)[((row * 7 + np.floor((x + (row % 2) * 113) / 226)) % 400).astype(int)]
        color = np.array([0.31, 0.175, 0.125]) * (tone * (0.7 + 0.6 * noise(w, h, 8, 200, 0.7)))[..., None]
        color = T.mix(color, np.array([0.40, 0.38, 0.33]) * (0.7 + 0.5 * noise(w, h, 20, 200, 0.5))[..., None], 1 - brick)
        height = 3.0 * brick + 1.6 * noise(w, h, 10, 150, 0.8)
    else:
        stone = noise(w, h, 18, 60, 0.3)
        color = np.array([0.33, 0.30, 0.25]) * (0.62 + 0.75 * step(stone, 0.45, 0.8) * noise(w, h, 5, 60, 0.6) + 0.2 * noise(w, h, 80, 400, 0.2))[..., None]
        height = 4.0 * step(stone, 0.35, 0.8) + 2.0 * noise(w, h, 4, 40, 1.2)
    lip = np.exp(-((np.clip(d, 0, None) / 6) ** 2))
    color = color * (1 - 0.6 * lip * step(d, 0, 2))[..., None]  # 떨어진 두께의 그늘
    rim = step(d, -9, -2) * (d < 0)  # 깨진 단면이 밝게 보인다
    color = np.where((d < 0)[..., None], np.array([0.52, 0.50, 0.44]) * (0.8 + 0.4 * noise(w, h, 30, 300, 0.4))[..., None], color)
    return color, np.maximum(step(d, 0, 1.5), rim * step(noise(w, h, 5, 60, 0.9), 0.35, 0.6)), height - 7.0 * step(d, -3, 5)


def chip(i):
    """벽 모서리가 부딪혀 깨진 자리. 왼쪽 변이 모서리"""
    w, h = 136, 720
    y = (np.arange(h) + 0.5) / h
    x = np.arange(w)[None] + 0.5
    ends = step(np.minimum(y, 1 - y), 0.0, 0.10)
    deep = (cut(field(2, 24, 1.5), 1, h)[:, 0] ** [1.5, 1.1, 2.0, 1.3, 2.4, 1.7][i]) * ends * 88
    d = deep[:, None] - x + (noise(w, h, 8, 90, 0.9) - 0.5) * 12 * ends[:, None]
    color = np.array([0.40, 0.37, 0.31]) * (0.6 + 0.7 * noise(w, h, 8, 200, 0.5))[..., None]
    if i % 2:
        color = T.mix(color, np.array([0.38, 0.19, 0.12]) * (0.7 + 0.6 * noise(w, h, 8, 100, 0.6))[..., None], step(deep[:, None] * 0.7 - x, 0, 6) * (np.floor(np.arange(h) / 76) % 1 == 0)[:, None] * step(np.abs((np.arange(h) % 76) - 38), 35, 31)[:, None])
    color *= (1 - 0.55 * np.exp(-((np.clip(d, 0, None) / 5) ** 2)))[..., None]
    return color, step(d, 0, 1.5), 2.5 * noise(w, h, 12, 120, 0.7) - 6.0 * step(d, -2, 6)


def crack(i):
    """벽을 가로지르는 금. 꺾이며 나아가고 갈수록 가늘어지며 갈래를 친다."""
    w = h = 432
    image = Image.new("L", (w * 2, h * 2))
    d = ImageDraw.Draw(image)

    def walk(x, y, angle, length, wide):
        while length > 0 and wide > 0.6:
            step_long = rng.uniform(8, 26)
            turn = angle + rng.normal(0, 0.42)
            nx, ny = x + np.cos(turn) * step_long, y + np.sin(turn) * step_long
            d.line([x, y, nx, ny], fill=255, width=max(1, round(wide + rng.uniform(-0.6, 0.6))))
            if rng.random() < 0.07:
                walk(nx, ny, angle + rng.choice([-1, 1]) * rng.uniform(0.5, 1.1), length * 0.4, wide * 0.6)
            x, y, length, wide = nx, ny, length - step_long, wide - 0.045

    walk(w * rng.uniform(0.7, 1.1), 24, np.pi / 2 + rng.normal(0, 0.2), h * 1.75, 4.2)
    a = blur(np.asarray(image.resize((w, h), Image.LANCZOS), np.float32) / 255, 0.35) * edge_fade(w, h, 30)
    return np.ones((h, w, 3), np.float32) * 0.07, np.clip(a * 0.85, 0, 0.9), -2.0 * a


def main():
    for name, size in (("stains", STAINS), ("trims", TRIMS)):
        page = np.ones((size[1], size[0], 3), np.float32)
        for key, (x, y, w, h) in CELLS[name].items():
            seed(key)
            kind, i = key.rsplit("_", 1)
            page[y : y + h, x : x + w] = strip(kind, int(i)) if name == "trims" else globals()[kind](int(i))
        Image.fromarray((np.clip(page, 0, 1) * 255 + 0.5).astype(np.uint8)).save(T.OUT / f"{name}.jpg", quality=90, subsampling=0)
    w0, h0 = PAPERS
    page, bump = np.zeros((h0, w0, 4), np.uint8), np.full((h0, w0, 3), (128, 128, 255), np.uint8)
    for key, (x, y, w, h) in CELLS["papers"].items():
        seed(key)
        kind, i = key.rsplit("_", 1)
        rgb, alpha, height = globals()[kind](int(i))
        alpha = alpha * edge_fade(w, h, 4)
        near = nd.distance_transform_edt(alpha < 0.05, return_distances=False, return_indices=True)
        rgb = np.where((alpha < 0.05)[..., None], np.broadcast_to(rgb, (h, w, 3))[tuple(near)], rgb)  # 축소될 때 테두리에 딴 색이 섞이지 않게 바깥으로 늘린다
        page[y : y + h, x : x + w] = (np.clip(np.dstack([rgb, alpha]), 0, 1) * 255 + 0.5).astype(np.uint8)
        dx, dy = np.gradient(blur(height, 0.8), axis=1), np.gradient(blur(height, 0.8), axis=0)
        long = np.sqrt(dx**2 + dy**2 + 1)
        bump[y : y + h, x : x + w] = (np.dstack([-dx / long, dy / long, 1 / long]) * 127.5 + 128).clip(0, 255).astype(np.uint8)
    Image.fromarray(page).save(T.OUT / "papers.png")
    Image.fromarray(bump).save(T.OUT / "papers_n.jpg", quality=90, subsampling=0)


if __name__ == "__main__":
    main()
