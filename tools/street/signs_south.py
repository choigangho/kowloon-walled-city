"""성채 남쪽 상가 거리의 간판 그림. 가로 48장, 세로 72장. 그리는 법은 signs.py와 같고 업종과 색만 다르다.

업종은 1980년대 九龍城의 식당, 식료품, 옷, 전당포 거리를 생각해 고른 것(추정)이고, 상호는 모두 지어냈다.
결과: game/street/signs_south.jpg, tools/street/signs_south.json
"""
import json
import random
from pathlib import Path

from PIL import Image

import signs
from signs import BLACK, BLUE, CREAM, GOLD, NAVY, RED, WHITE, YELLOW, tall, weather, wide

GREEN, BROWN = (28, 92, 58), (86, 44, 24)
NAMES = "金滿 興隆 永盛 大發 新光 華豐 榮記 祥利 百樂 麗華 合興 泰昌 順景 富臨 美香 錦綸 萬家 東昇 雙喜 和記 彩虹 廣興 昌隆 源發 文華 天香".split()
UNDER = {
    "茶餐廳": ["咖啡 奶茶 三文治 粉麵", "早餐 午餐 常餐"], "酒家": ["筵席 小菜 點心", "喜慶筵席 隨意小酌"], "燒臘": ["燒鵝 乳豬 叉燒 油雞"], "粥麵": ["雲吞麵 牛腩 及第粥"],
    "海鮮": ["生猛海鮮 即點即蒸"], "士多": ["汽水 香煙 雜貨"], "辦館": ["洋酒 罐頭 糧油"], "米舖": ["絲苗 糯米 花生油"], "參茸": ["人參 鹿茸 燕窩"], "藥房": ["中西成藥 化妝用品"],
    "五金": ["鐵閘 水喉 電線"], "洋服": ["度身訂造 西裝"], "鞋公司": ["男女皮鞋 童鞋"], "時裝": ["男女時裝 批發零沽"], "理髮": ["電髮 剪髮 洗頭"], "洗衣": ["乾洗 濕洗 快捷"],
    "影相": ["證件快相 沖曬"], "鐘錶": ["修理鐘錶 眼鏡"], "電器": ["電視 雪櫃 冷氣機"], "傢俬": ["床褥 梳化 摺枱"], "地產": ["樓宇買賣 租務"], "大押": ["金銀首飾 鐘錶"],
    "文具": ["書簿 文具 玩具"], "餅家": ["麵包 西餅 禮餅"], "涼茶": ["廿四味 五花茶"], "金行": ["足金首飾"], "泰國雜貨": ["香料 魚露 椰子"], "潮州菜館": ["滷鵝 凍蟹 蠔餅"],
}
WEIGHT = {"茶餐廳": 5, "酒家": 2, "燒臘": 3, "粥麵": 3, "士多": 3, "藥房": 3, "時裝": 3, "潮州菜館": 3, "泰國雜貨": 2, "五金": 2, "電器": 2, "地產": 2}
LOOKS = [(WHITE, RED, BLACK)] * 5 + [(RED, WHITE, YELLOW)] * 4 + [(YELLOW, RED, BLACK)] * 3 + [(GREEN, WHITE, YELLOW)] * 3 + [(CREAM, BLACK, RED)] * 3 + [(BLUE, WHITE, YELLOW)] * 3 + [(BROWN, GOLD, WHITE), (BLACK, GOLD, WHITE), (NAVY, WHITE, YELLOW), (WHITE, BLUE, RED), (WHITE, GREEN, RED)]


def main():
    signs.pick, signs.LOOKS = random.Random(1986), LOOKS
    signs.UNDER.update(UNDER)
    deck = [t for t in UNDER for _ in range(WEIGHT.get(t, 1))]
    front = (deck * 2)[:48]
    size, rects = 4096, {"h": [], "v": [], "업종": front}
    atlas = Image.new("RGB", (size, size), (90, 86, 76))
    for key, count, columns, w, h, top, make in (("h", 48, 6, 682, 256, 0, lambda i: wide([front[i]], UNDER, NAMES)), ("v", 72, 24, 170, 682, 2048, lambda i: tall([t for t in deck if len(t) < 4], NAMES, True))):
        for i in range(count):
            x, y = (i % columns) * w, top + (i // columns) * h
            atlas.paste(make(i), (x, y))
            rects[key].append([round(q / size, 5) for q in (x + 2, y + 2, x + w - 2, y + h - 2)])
    weather(atlas).save(signs.ROOT / "game/street/signs_south.jpg", quality=86)
    (Path(__file__).parent / "signs_south.json").write_text(json.dumps(rects, ensure_ascii=False))


if __name__ == "__main__":
    main()
