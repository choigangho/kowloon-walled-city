"""차량 글자판: 택시 표시등, 소형버스와 버스의 행선판, 짐차 옆글씨, 번호판.

python3 tools/vehicles/art.py  →  game/vehicles/art.jpg, plates.jpg, tools/vehicles/art.json
상호와 번호는 모두 지어냈다. 번호판은 앞이 흰색, 뒤가 노란색이고 1980년대 글자(C, D로 시작)를 쓴다.
글꼴: fonts-noto-cjk(-extra), fonts-arphic-ukai, fonts-liberation
"""
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "game/vehicles"
SANS, SERIF, KAI = "/usr/share/fonts/opentype/noto/NotoSansCJK-Black.ttc", "/usr/share/fonts/opentype/noto/NotoSerifCJK-Bold.ttc", "/usr/share/fonts/truetype/arphic/ukai.ttc"
LATIN = "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"
RED, INK, WHITE, CREAM = (176, 28, 22), (22, 22, 24), (236, 234, 226), (226, 217, 190)
S = 2048
sheet, rects, pen = Image.new("RGB", (S, S), (128, 128, 128)), {}, [0, 0, 0]
rng = np.random.default_rng(1987)


def text(d, box, words, font, fill, fit=0.8):
    x0, y0, x1, y1 = box
    size = int((y1 - y0) * fit)
    while size > 6:
        f = ImageFont.truetype(font, size, index=3 if font in (SANS, SERIF) else 0)
        l, t, r, b = d.textbbox((0, 0), words, font=f)
        if r - l <= (x1 - x0) * 0.94 and b - t <= (y1 - y0) * 0.96:
            break
        size -= 1
    d.text(((x0 + x1 - l - r) / 2, (y0 + y1 - t - b) / 2), words, font=f, fill=fill)


def cell(name, w, h, ground, rows):
    """rows: (글, 글꼴, 색, x0, y0, x1, y1) 비율"""
    if pen[0] + w + 8 > S:
        pen[0], pen[1], pen[2] = 0, pen[1] + pen[2] + 8, 0
    x, y = pen[0], pen[1]
    assert y + h <= S, name
    pen[0], pen[2] = x + w + 8, max(pen[2], h)
    image = Image.new("RGB", (w + 8, h + 8), ground)
    d = ImageDraw.Draw(image)
    for words, font, fill, a, b, c, e in rows:
        text(d, (a * w, b * h, c * w, e * h), words, font, fill)
    sheet.paste(image, (x, y))
    rects[name] = [round(q, 5) for q in ((x + 1) / S, (y + 1) / S, (x + w - 1) / S, (y + h - 1) / S)]


cell("taxi_roof", 420, 130, (240, 236, 214), [("TAXI", LATIN, RED, 0.02, 0.05, 0.56, 0.95), ("的士", SANS, RED, 0.57, 0.05, 0.98, 0.95)])
cell("taxi_door", 256, 128, WHITE, [("TAXI", LATIN, INK, 0, 0.0, 1, 0.5), ("的士", SANS, INK, 0, 0.48, 1, 1)])
cell("for_hire", 256, 80, (188, 26, 20), [("FOR HIRE", LATIN, WHITE, 0, 0, 1, 1)])
cell("plb_sign", 900, 150, WHITE, [("公共小型巴士", SANS, RED, 0.0, 0.02, 1, 0.62), ("PUBLIC LIGHT BUS", LATIN, RED, 0.1, 0.6, 0.9, 0.98)])
cell("plb_side", 900, 90, CREAM, [("公共小型巴士", SANS, INK, 0, 0, 0.45, 1), ("PUBLIC LIGHT BUS", LATIN, INK, 0.46, 0.1, 1, 0.9)])
cell("plb_board_a", 420, 150, WHITE, [("九龍城", KAI, RED, 0, 0, 1, 0.68), ("KOWLOON CITY", LATIN, INK, 0, 0.66, 1, 1)])
cell("plb_board_b", 420, 150, WHITE, [("觀塘", KAI, RED, 0, 0, 1, 0.68), ("KWUN TONG", LATIN, INK, 0, 0.66, 1, 1)])
cell("plb_seats", 200, 110, WHITE, [("14 座位", SANS, INK, 0, 0, 1, 0.55), ("SEATS", LATIN, INK, 0, 0.55, 1, 1)])
cell("bus_blind", 900, 170, (18, 18, 20), [("九龍城碼頭", SANS, WHITE, 0.02, 0.0, 0.98, 0.64), ("KOWLOON CITY FERRY", LATIN, WHITE, 0.05, 0.62, 0.95, 0.98)])
cell("bus_number", 260, 170, (18, 18, 20), [("28", LATIN, WHITE, 0, 0, 1, 1)])
cell("bus_ad_a", 1400, 150, (240, 224, 150), [("雙鯉牌 臘腸", SANS, RED, 0, 0, 0.55, 1), ("家家歡喜  冬日美味", KAI, INK, 0.55, 0.1, 1, 0.9)])
cell("bus_ad_b", 1400, 150, (30, 70, 130), [("明輝電器", SANS, WHITE, 0, 0, 0.45, 1), ("MING FAI ELECTRICAL", LATIN, (240, 210, 70), 0.46, 0.15, 1, 0.85)])
cell("lorry_peak", 700, 240, (158, 23, 15), [("廣", KAI, WHITE, 0.04, 0.05, 0.38, 0.95), ("成", KAI, WHITE, 0.62, 0.05, 0.96, 0.95)])
cell("lorry_side", 1100, 330, (158, 23, 15), [("廣成搬運公司", KAI, WHITE, 0.02, 0.04, 0.98, 0.66), ("搬屋  搬寫字樓  送貨", SANS, WHITE, 0.1, 0.66, 0.9, 0.96)])
cell("lorry_rear", 620, 640, (219, 217, 209), [("九龍", SERIF, RED, 0.3, 0.02, 0.7, 0.16), ("永豐隆紙品", SERIF, RED, 0.03, 0.18, 0.97, 0.42), ("印刷  包裝  批發", SERIF, INK, 0.1, 0.44, 0.9, 0.58), ("有限公司", SERIF, RED, 0.15, 0.6, 0.85, 0.8), ("WING FUNG LUNG PAPER", LATIN, INK, 0.05, 0.84, 0.95, 0.94)])
cell("lorry_long", 1300, 300, (219, 217, 209), [("永豐隆紙品有限公司", SERIF, RED, 0.02, 0.04, 0.98, 0.66), ("WING FUNG LUNG PAPER PRODUCTS", LATIN, INK, 0.08, 0.68, 0.92, 0.94)])
cell("weight", 256, 100, WHITE, [("許可車輛總重", SANS, INK, 0, 0, 1, 0.5), ("P.G.V.W. 5.5 TONNES", LATIN, INK, 0, 0.5, 1, 1)])
OUT.mkdir(parents=True, exist_ok=True)
shade = np.asarray(sheet, float) * (1 + rng.normal(0, 0.012, (S, S, 1)))
Image.fromarray(np.clip(shade, 0, 255).astype(np.uint8)).save(OUT / "art.jpg", quality=90)

ROWS, W, H = 32, 512, 112
plates = Image.new("RGB", (W * 2, H * ROWS))
letters = "ABCDEFGHJKLMNPRSTUVWXYZ"
for i in range(ROWS):
    word = f"{'CD'[i % 2]}{letters[int(rng.integers(len(letters)))]}{int(rng.integers(1000, 9999))}"
    for k, ground in enumerate(((232, 231, 224), (226, 176, 30))):
        image = Image.new("RGB", (W, H), ground)
        d = ImageDraw.Draw(image)
        d.rectangle((3, 3, W - 4, H - 4), outline=(40, 40, 40), width=2)
        text(d, (20, 6, W - 20, H - 6), word[:2] + " " + word[2:], LATIN, (18, 18, 20), 1.05)
        plates.paste(image, (k * W, i * H))
plates.save(OUT / "plates.jpg", quality=88)
json.dump(rects, open(Path(__file__).with_name("art.json"), "w"), ensure_ascii=False, indent=0)
print(len(rects), "칸, 번호판", ROWS)
