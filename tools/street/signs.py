"""東頭村道에 매달린 간판 그림. 가로 48장, 세로 72장을 한 장에 담는다.

모양과 색은 사진(GW44692, WM019)을 따랐다. 상호와 이름은 모두 지어낸 것이고, 사진에 있는 실제 의사·가게·상표는 쓰지 않는다.
결과: game/street/signs.jpg, tools/street/signs.json
"""
import json
import random
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import gaussian_filter, zoom

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools/props"))
from textures import BLACK, CREAM, KAI, RED, SANS, WHITE, lettering  # noqa: E402

pick = random.Random(1987)
NAMES = "康順 安和 回春 瑞寧 永健 寶康 平善 恩澤 仁泰 德順 廣濟 明心 興寧 長春 樂生 正和 慶安 福寧 美善 志成 啟明 培元 健生 惠民".split()
TRADES = [("牙科", 9), ("鑲牙", 6), ("診所", 5), ("西醫", 4), ("跌打", 2), ("藥房", 1), ("士多", 1), ("涼茶", 1), ("五金", 1), ("茶室", 1)]
UNDER = {
    "牙科": ["鑲牙 補牙 脫牙", "全口假牙 即日可取", "無痛脫牙 夜診照常", "二樓 請由側門上"], "鑲牙": ["瓷牙 金牙 膠牙", "修理假牙 快捷妥當", "精工鑲配"],
    "診所": ["內外全科", "皮膚 風濕 小兒科", "日夜應診"], "西醫": ["內外婦兒科", "打針配藥", "全科 夜診"], "跌打": ["接骨 駁骨 風濕", "祖傳秘方"],
    "藥房": ["中西成藥"], "士多": ["汽水 香煙 雜貨"], "涼茶": ["廿四味 五花茶"], "五金": ["鐵閘 水喉 電線"], "茶室": ["早茶 飯市 粉麵"],
}
BLUE, YELLOW, NAVY, GOLD = (52, 78, 128), (214, 170, 52), (32, 44, 84), (226, 190, 84)
LOOKS = [(WHITE, BLACK, RED)] * 8 + [(WHITE, RED, BLACK)] * 5 + [(CREAM, BLACK, RED)] * 5 + [(CREAM, RED, BLACK)] * 3 + [(YELLOW, BLACK, RED), (BLUE, WHITE, WHITE), (RED, GOLD, WHITE), (NAVY, WHITE, YELLOW), (BLACK, GOLD, WHITE)]
trades = [t for t, n in TRADES for _ in range(n)]


def base(w, h, ground):
    art = Image.new("RGB", (w, h), ground)
    ImageDraw.Draw(art).rectangle([4, 4, w - 5, h - 5], outline=tuple(int(c * 0.55) for c in ground), width=4)
    return art


def wide(trades=trades, under=UNDER, names=NAMES):
    trade, (ground, main, small) = pick.choice(trades), pick.choice(LOOKS)
    art, name = base(682, 256, ground), pick.choice(names) + trade
    face = SANS if pick.random() < 0.25 else KAI
    old = pick.random() < 0.4  # 오른쪽부터 읽는 간판
    if pick.random() < 0.8:
        lettering(art, name[::-1] if old else name, face, main, False, (.03, .05, .97, .66))
        lettering(art, pick.choice(under[trade]), KAI, small, False, (.06, .71, .94, .93))
    else:
        lettering(art, name[::-1] if old else name, face, main, False, (.03, .1, .97, .9))
    return art


def tall(trades=trades, names=NAMES):
    trade, (ground, main, small) = pick.choice(trades), pick.choice(LOOKS)
    art = base(170, 682, ground)
    if pick.random() < 0.5:
        lettering(art, pick.choice(names) + trade, KAI, main, True, (.06, .02, .94, .84))
        note = pick.choice(["二樓", "三樓", "樓上", "夜診", "直入"])
        note = "直入" if note == "夜診" and trade not in ("牙科", "鑲牙", "診所", "西醫", "跌打") else note
        lettering(art, note, KAI, small, False, (.1, .87, .9, .97))
    else:
        lettering(art, pick.choice(names) + trade, KAI, main, True, (.06, .02, .94, .98))
    return art


def weather(atlas):
    """때와 흘러내린 녹물"""
    rng = np.random.default_rng(5)
    soft = lambda a, b: (lambda q: (q - q.min()) / (q.max() - q.min()))(gaussian_filter(rng.random((512, 512)), (a, b)))
    grow = lambda q: zoom(q, atlas.width // 512, order=1)[: atlas.height]
    stain, drip = grow(soft(14, 14)), grow(np.clip(soft(22, 1.2) * 2.6 - 1.45, 0, 1))
    a = np.asarray(atlas, np.float32) * (0.74 + 0.3 * stain[..., None]).astype(np.float32)
    k = (drip * 0.45)[..., None].astype(np.float32)
    a = a * (1 - k) + np.array([58, 38, 22], np.float32) * k
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))


def main():
    size, rects = 4096, {"h": [], "v": []}
    atlas = Image.new("RGB", (size, size), (90, 86, 76))
    for key, count, columns, w, h, top, make in (("h", 48, 6, 682, 256, 0, wide), ("v", 72, 24, 170, 682, 2048, tall)):
        for i in range(count):
            x, y = (i % columns) * w, top + (i // columns) * h
            atlas.paste(make(), (x, y))
            rects[key].append([round(q / size, 5) for q in (x + 2, y + 2, x + w - 2, y + h - 2)])
    aged = weather(atlas)
    out = ROOT / "game/street"
    out.mkdir(exist_ok=True)
    aged.save(out / "signs.jpg", quality=86)
    (Path(__file__).parent / "signs.json").write_text(json.dumps(rects))


if __name__ == "__main__":
    main()
