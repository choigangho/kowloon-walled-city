"""골목 간판 60종. 가로 24, 세로 24, 작은 안내판 12. 같은 간판이 되풀이되지 않게 한다.

판의 모양과 글씨는 사진(fl_7fd654cb, fl_2680fdaa, WM031)을 따랐고, 업종은 성채에 있던 것으로 기록된 것만 썼다(docs/research.md).
상호와 내용은 모두 지어낸 것이다. 결과: game/props/sign_*_NN.gltf, game/props/tex/signs_alley.jpg, data/props_signs.csv
"""
import csv
import sys

import numpy as np
from PIL import Image

sys.path[:0] = ["tools/props", "tools/street"]
import signs  # noqa: E402
from mesh import Mesh  # noqa: E402
from props import hook  # noqa: E402
from textures import BLACK, KAI, RED, lettering  # noqa: E402

UNDER = {
    "魚蛋": ["新鮮製造 批發零售", "魚片 魚丸"], "五金": ["鐵閘 水喉 電線", "車床 鑽孔"], "膠花": ["外發加工", "塑膠製品"], "織造": ["四樓全層", "針織 車衣"],
    "麵廠": ["生麵 雲吞皮"], "糖果": ["花生糖 椰子糖"], "理髮": ["剪髮 剃鬚"], "士多": ["汽水 香煙 雜貨"], "燒臘": ["燒肉 叉燒 發售"], "藥材": ["生草藥 涼茶"],
    "牙科": ["鑲牙 補牙 脫牙"], "診所": ["內外全科"], "跌打": ["接骨 風濕"], "洋服": ["改衫快捷"], "橡膠": ["膠鞋底 膠圈"], "木器": ["訂造傢俬"], "電器": ["修理風扇 電視"], "餐室": ["咖啡 奶茶 多士"],
}
NAMES = "利群 裕豐 永昌 合興 德記 廣生 聯發 大成 福記 新記 榮發 協和 祥利 泰興 華豐 萬成 金華 同利 義和 順記 錦記 益新 建業 東興".split()
SMALL = [("招租", "二樓中座"), ("收工", "請拍門"), ("請勿", "隨處吐痰"), ("小心", "地滑"), ("車衣", "請女工"), ("補鞋", "配匙 修遮"), ("雪糕", "汽水 冰塊"), ("水喉", "駁喉 通渠"), ("由此", "上天台"), ("洗衣", "乾洗 熨衫"), ("信件", "請交地下"), ("招工", "熟手優先")]


def main():
    size, rects = 2048, {}
    atlas = Image.new("RGB", (size, size), (90, 86, 76))
    signs.pick.seed(1974)
    trades = list(UNDER)

    def paste(key, art, x, y, w, h):
        atlas.paste(art.resize((w, h), Image.LANCZOS), (x, y))
        rects[key] = [q / size for q in (x + 1, y + 1, x + w - 1, y + h - 1)]

    for i in range(24):
        paste(f"h_{i:02d}", signs.wide([trades[i % len(trades)]], UNDER, [NAMES[i]]), i % 4 * 512, i // 4 * 192, 512, 192)
        paste(f"v_{i:02d}", signs.tall([trades[(i + 7) % len(trades)]], [NAMES[(i * 5 + 3) % 24]]), i % 16 * 128, 1152 + i // 16 * 448, 128, 448)
    for i, (big, small) in enumerate(SMALL):
        ground, main_color, other = signs.pick.choice(signs.LOOKS[:21])
        art = signs.base(256, 256, ground)
        lettering(art, big, KAI, main_color, False, (.06, .06, .94, .56))
        lettering(art, small, KAI, RED if main_color == BLACK else BLACK, False, (.05, .62, .95, .9))
        paste(f"s_{i:02d}", art, 1024 + i % 4 * 256, 1600 + i // 4 * 149, 256, 149)
    signs.weather(atlas).save("game/props/tex/signs_alley.jpg", quality=88)

    rows, rng = [], np.random.default_rng(3)
    for key, rect in rects.items():
        m, kind = Mesh(len(rows) + 900), key[0]

        def panel(w, h, d, at):
            m.box("enamel", (w, h, d), at, 0.004)
            for turn in (0, 180):
                with m.at(at, (0, turn, 0)):
                    m.box("signs_alley", (w - 0.02, h - 0.02, 0.002), (0, 0, d / 2 + 0.001), 0, rect)

        if kind == "h":
            w = rng.uniform(1.15, 1.95)
            h = w * 0.375
            panel(w, h, 0.09, (0, h / 2, 0.06))
            for x in (-w * 0.36, w * 0.36):
                m.bar("rust", (x, h, 0), (x, h + 0.02, 0.09), 0.025)
                hook(m, x, h, h + 0.14, 0.05)
            high = 2.45
        elif kind == "v":
            h = rng.uniform(1.15, 1.7)
            w = h * 128 / 448
            with m.at((0, 0, 0.09 + w / 2), (0, 90, 0)):
                panel(w, h, 0.07, (0, h / 2, 0))
            for y in (h + 0.1, -0.05):
                m.bar("rust", (0, y, 0), (0, y, w + 0.14), 0.025)
            for z in (0.16, w + 0.02):
                hook(m, 0, h, h + 0.1, z)
                hook(m, 0, -0.05, 0, z)
            m.bar("rust", (0, h + 0.4, 0), (0, h + 0.11, w * 0.8), 0.018)
            high = 2.15
        else:
            w = rng.uniform(0.5, 0.72)
            h = w * 149 / 256
            panel(w, h, 0.03, (0, h / 2, 0.02))
            high = 1.5
        name = f"sign_{key}"
        m.save("game/props", name)
        lo, hi = m.bounds()
        rows.append([name, "벽", high, *(f"{v:.2f}" for v in hi - lo), f"{hi[2]:.2f}", "아니오", m.triangles(), "추정", "골목 간판. 모양은 사진, 상호와 내용은 지어냄"])
    with open("data/props_signs.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["이름", "붙는 곳", "놓는 높이_m", "폭_m", "높이_m", "깊이_m", "벽에서 나온 길이_m", "부딪힘", "삼각형", "근거", "설명"])
        w.writerows(rows)
    print(len(rows), "종")


if __name__ == "__main__":
    main()
