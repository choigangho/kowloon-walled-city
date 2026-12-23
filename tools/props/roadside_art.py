"""길가 물건에 붙는 그림: 표지판, 거리 이름판, 신문과 잡지, 상자 글씨.

거리 이름은 측량도에 있는 공공 도로 이름이다. 신문 이름, 상자 글씨, 노점 글은 모두 지어냈다.
결과: game/props/tex/roadside.jpg, tools/props/roadside.json
"""
import json
import math
import random

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.ndimage import gaussian_filter, zoom

from textures import BLACK, KAI, RED, SANS, lettering

SIZE = 2048
WHITE, PAPER = (226, 226, 218), (206, 200, 182)
BLUE, GREEN, YELLOW = (28, 74, 146), (24, 102, 66), (232, 182, 40)
ROADS = {  # 이름판: 열쇠 → (한자, 영어). 1987년 측량도의 표기
    "carpenter": ("賈炳達道", "CARPENTER ROAD"), "junction": ("聯合道", "JUNCTION ROAD"), "ntw": ("衙前圍道", "NGA TSIN WAI ROAD"), "ntl": ("衙前塱道", "NGA TSIN LONG ROAD"),
    "hauwong": ("侯王道", "HAU WONG ROAD"), "lionrock": ("獅子石道", "LION ROCK ROAD"), "namkok": ("南角道", "NAM KOK ROAD"), "lungkong": ("龍崗道", "LUNG KONG ROAD"),
    "southwall": ("城南道", "SOUTH WALL ROAD"), "takkuling": ("打鼓嶺道", "TAK KU LING ROAD"), "kaitak": ("啟德道", "KAI TAK ROAD"), "sapo": ("沙埔道", "SA PO ROAD"),
    "tungtsing": ("東正道", "TUNG TSING ROAD"), "loksin": ("樂善道", "LOK SIN ROAD"),
}
LATIN = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
rects, pick = {}, random.Random(1986)
atlas = Image.new("RGB", (SIZE, SIZE), (120, 118, 110))


def latin(art, text, box, color):
    w, h = art.size
    x0, y0, x1, y1 = box[0] * w, box[1] * h, box[2] * w, box[3] * h
    glyph = Image.new("L", (len(text) * 80 + 60, 130))
    ImageDraw.Draw(glyph).text((20, 10), text, 255, ImageFont.truetype(LATIN, 92))
    glyph = glyph.crop(glyph.getbbox())
    k = min((x1 - x0) / glyph.width, (y1 - y0) / glyph.height)
    glyph = glyph.resize((max(1, int(glyph.width * k)), max(1, int(glyph.height * k))), Image.LANCZOS)
    art.paste(Image.new("RGB", glyph.size, color), (int((x0 + x1 - glyph.width) / 2), int((y0 + y1 - glyph.height) / 2)), glyph)


def paste(key, art, x, y):
    atlas.paste(art, (x, y))
    rects[key] = [q / SIZE for q in (x + 1, y + 1, x + art.width - 1, y + art.height - 1)]


def big(w, h, color, draw):
    """네 배로 그려 줄인다(테두리가 매끈하게)."""
    art = Image.new("RGB", (w * 4, h * 4), color)
    draw(ImageDraw.Draw(art), art)
    return art.resize((w, h), Image.LANCZOS)


def disc(ground, ring, inside):
    def draw(d, art):
        d.ellipse([8, 8, 1016, 1016], fill=ring)
        d.ellipse([104, 104, 920, 920], fill=ground)
        inside(d)
    return big(256, 256, ring, draw)


def bar(d, a, b, w, color):
    t = math.atan2(b[1] - a[1], b[0] - a[0])
    o = (-math.sin(t) * w / 2, math.cos(t) * w / 2)
    d.polygon([(a[0] + o[0], a[1] + o[1]), (b[0] + o[0], b[1] + o[1]), (b[0] - o[0], b[1] - o[1]), (a[0] - o[0], a[1] - o[1])], fill=color)


def keep_left(d):
    d.ellipse([8, 8, 1016, 1016], fill=WHITE)
    d.ellipse([40, 40, 984, 984], fill=BLUE)
    bar(d, (740, 290), (400, 630), 130, WHITE)
    d.polygon([(250, 780), (290, 440), (590, 740)], fill=WHITE)


def names():
    for i, (key, (han, eng)) in enumerate(ROADS.items()):
        art = Image.new("RGB", (512, 160), WHITE)
        d = ImageDraw.Draw(art)
        d.rectangle([5, 5, 506, 154], outline=BLACK, width=4)
        lettering(art, han, SANS, BLACK, False, (.08, .08, .92, .62))
        latin(art, eng, (.06, .67, .94, .88), BLACK)
        paste(f"name_{key}", art, i % 4 * 512, i // 4 * 160)


def signs(y):
    cross = lambda d: (bar(d, (190, 190), (834, 834), 90, RED), bar(d, (834, 190), (190, 834), 90, RED))
    no_entry = lambda d: (d.ellipse([8, 8, 1016, 1016], fill=RED), d.rectangle([170, 430, 854, 594], fill=WHITE))
    for i, (key, art) in enumerate((("nostop", disc(BLUE, RED, cross)), ("noentry", disc(RED, RED, no_entry)), ("keepleft", disc(BLUE, WHITE, keep_left)))):
        paste(key, art, i * 256, y)

    def give(d, art):
        d.polygon([(0, 0), (1024, 0), (512, 1000)], fill=RED)
        d.polygon([(190, 110), (834, 110), (512, 740)], fill=WHITE)
    art = big(256, 256, RED, give)
    lettering(art, "讓", SANS, BLACK, False, (.38, .13, .62, .36))
    latin(art, "GIVE WAY", (.33, .4, .67, .46), BLACK)
    paste("giveway", art, 768, y)

    art = Image.new("RGB", (256, 256), RED)  # 버스 정류장. 회사 표지는 쓰지 않는다
    ImageDraw.Draw(art).rectangle([14, 92, 241, 241], fill=WHITE)
    lettering(art, "巴士站", SANS, WHITE, False, (.08, .05, .92, .32))
    latin(art, "BUS STOP", (.14, .42, .86, .56), BLACK)
    lettering(art, "上落客", SANS, RED, False, (.2, .62, .8, .88))
    paste("busstop", art, 1024, y)
    art = Image.new("RGB", (256, 256), GREEN)  # 초록 틀에 노란 판(fl_bc1fcfc1)
    ImageDraw.Draw(art).rectangle([26, 26, 229, 229], fill=YELLOW)
    lettering(art, "小巴站", SANS, BLACK, False, (.14, .16, .86, .52))
    latin(art, "MINIBUS", (.2, .6, .8, .76), BLACK)
    paste("minibus", art, 1280, y)
    art = Image.new("RGB", (256, 256), WHITE)  # 정류장 기둥의 시간표
    d = ImageDraw.Draw(art)
    d.rectangle([0, 0, 255, 40], fill=RED)
    lettering(art, "路線時刻", SANS, WHITE, False, (.1, .02, .9, .14))
    for r in range(13):
        for c in range(5):
            d.rectangle([14 + c * 48, 56 + r * 15, 14 + c * 48 + pick.randint(18, 38), 61 + r * 15], fill=(70, 70, 74))
    paste("timetable", art, 1536, y)
    art = Image.new("RGB", (256, 256), PAPER)  # 주차 요금기 얼굴
    d = ImageDraw.Draw(art)
    d.pieslice([20, 24, 236, 240], 180, 360, fill=(240, 238, 228), outline=BLACK, width=5)
    for k in range(9):
        a = math.pi + math.pi * k / 8
        d.line([(128 + 90 * math.cos(a), 132 + 90 * math.sin(a)), (128 + 106 * math.cos(a), 132 + 106 * math.sin(a))], fill=BLACK, width=5)
    d.line([(128, 132), (72, 66)], fill=RED, width=8)
    lettering(art, "停車收費", SANS, BLACK, False, (.08, .6, .92, .78))
    latin(art, "INSERT COIN", (.12, .83, .88, .94), BLACK)
    paste("meter", art, 1792, y)


def papers(y):
    titles = ["城東日報", "晨光報", "南方晚報", "新風報", "民聲日報", "快訊報", "龍津報", "午後報"]
    for i, title in enumerate(titles):
        art = Image.new("RGB", (256, 184), (214, 209, 194))
        d = ImageDraw.Draw(art)
        red = i % 3 != 2
        if red:
            d.rectangle([4, 4, 251, 50], fill=RED)
        lettering(art, title, KAI, WHITE if red else BLACK, False, (.04, .03, .96, .26))
        lettering(art, pick.choice(["今日頭條", "港聞要覽", "賽馬專頁", "天氣酷熱"]), SANS, BLACK, False, (.04, .31, .96, .48))
        d.rectangle([10, 96, 118, 174], fill=tuple(pick.randint(80, 150) for _ in range(3)))
        d.ellipse([44, 104, 84, 150], fill=(150, 126, 106))
        for r in range(9):
            d.line([(128, 98 + r * 9), (pick.randint(215, 248), 98 + r * 9)], fill=(90, 88, 84), width=3)
        paste(f"paper_{i}", art, i * 256, y)
    for i in range(16):  # 잡지 표지
        ground = [(196, 52, 50), (226, 190, 70), (62, 120, 160), (214, 130, 150), (232, 226, 210), (70, 140, 100)][i % 6]
        art = Image.new("RGB", (128, 176), ground)
        d = ImageDraw.Draw(art)
        d.ellipse([40, 66, 90, 128], fill=(214, 176, 148))
        d.pieslice([34, 54, 96, 124], 170, 370, fill=(40, 32, 30))
        d.rectangle([24, 126, 106, 176], fill=tuple(pick.randint(60, 220) for _ in range(3)))
        lettering(art, pick.choice(["影星", "歌迷", "週末", "少女", "電視", "姊妹", "武俠", "馬經"]), KAI, WHITE if sum(ground) < 460 else RED, False, (.06, .02, .94, .3))
        paste(f"mag_{i:02d}", art, i * 128, y + 184)


def boards(y):
    def board(key, w, h, ground, main, color, small, tone, x, dy=0):
        art = Image.new("RGB", (w, h), ground)
        ImageDraw.Draw(art).rectangle([5, 5, w - 6, h - 6], outline=tone, width=4)
        lettering(art, main, KAI, color, False, (.04, .06, .96, .62))
        lettering(art, small, KAI, tone, False, (.08, .67, .92, .92))
        paste(key, art, x, y + dy)
    board("cook", 512, 176, RED, "有記粉麵", YELLOW, "魚蛋 牛腩 白粥 油條", WHITE, 0)
    board("cobbler", 256, 176, WHITE, "補鞋", BLACK, "配匙 修遮", RED, 512)
    board("news", 512, 176, GREEN, "報紙雜誌", WHITE, "香煙 汽水 代寫信", YELLOW, 768)
    board("litter", 256, 176, (196, 164, 40), "廢紙", BLACK, "請投此箱", BLACK, 1280)
    board("post", 256, 176, (150, 26, 20), "郵政", WHITE, "信箱", WHITE, 1536)
    board("price_a", 128, 80, PAPER, "三元", RED, "一磅", BLACK, 1792)
    board("price_b", 128, 80, PAPER, "五元", RED, "兩個", BLACK, 1920)
    board("price_c", 128, 80, PAPER, "靚橙", RED, "平賣", BLACK, 1792, 88)
    board("price_d", 128, 80, PAPER, "菜心", GREEN, "每斤", BLACK, 1920, 88)
    names = [("橙", "金山"), ("蘋果", "FRESH"), ("花生油", "小心輕放"), ("罐頭", "向上"), ("麵粉", "五十磅"), ("洗衣粉", "十二包"), ("汽水", "廿四支"), ("紙巾", "一百包")]
    for i, (a, b) in enumerate(names):  # 종이 상자의 옆면 글씨
        art = Image.new("RGB", (256, 176), (176, 140, 96))
        ink = [(150, 44, 30), (36, 62, 110), (34, 84, 54), (40, 36, 34)][i % 4]
        ImageDraw.Draw(art).rectangle([18, 18, 237, 157], outline=ink, width=5)
        lettering(art, a, SANS, ink, False, (.14, .14, .86, .62))
        latin(art, b, (.2, .68, .8, .82), ink) if b.isascii() else lettering(art, b, KAI, ink, False, (.18, .66, .82, .86))
        paste(f"carton_{i}", art, i * 256, y + 176)


def worn(image):
    """얼룩과 바랜 색"""
    a = np.asarray(image, float)
    noise = np.random.default_rng(7)
    blot = zoom(gaussian_filter(noise.random((128, 128)), 2.2), 16, order=1)
    blot = (blot - blot.min()) / (blot.max() - blot.min())
    grain = zoom(noise.random((512, 512)), 4, order=1)
    return Image.fromarray(np.clip(a * (0.80 + 0.22 * blot + 0.05 * grain)[..., None], 0, 255).astype(np.uint8))


def main():
    names()
    signs(640)
    papers(896)
    boards(1256)
    worn(atlas).save("game/props/tex/roadside.jpg", quality=88)
    json.dump(rects, open("tools/props/roadside.json", "w"), ensure_ascii=False, indent=0)
    print(len(rects), "칸")


if __name__ == "__main__":
    main()
