"""골목 바닥 그림을 멀리서 쓸 작은 그림과, 가까이 왔을 때만 읽는 조각으로 나눠 적는다. build.py가 부른다.

전부 원래 크기로 올리면 그림 메모리를 4GB 넘게 쓴다. 게임은 화면에서 작은 그림보다 촘촘히 보이는 거리에서만 조각을 읽는다(game/alley/floor.gd).
결과: game/alley/floor*.jpg(1/4 크기), game/data/floor*.bin(조각 JPEG를 이어 붙인 것). 자리는 parts의 crop, pics에 적는다.
"""
import io

import numpy as np
from PIL import Image

QUALITY = {"floor": 88, "floor_n": 90, "floor_r": 85}
SMALL = 4  # 작은 그림은 가로세로 이만큼 줄인다. floor.gd의 COARSE와 같다
STEP, MARGIN = 32, 16  # 조각의 모서리를 맞추는 화소와 둘레 여유. 줄인 단계(mipmap)에서도 원래 그림과 화소가 겹친다


def write(file, sheets, parts, vertices):
    """sheets는 이름마다 구역 전체의 그림(uint8), vertices는 parts의 start가 가리키는 꼭짓점."""
    high, wide = [n // 2 for n in sheets["floor"].shape[:2]]
    for name, sheet in sheets.items():
        for i in range(4):
            row, col = (i // 2) * high, (i % 2) * wide
            quarter = Image.fromarray(sheet[row : row + high, col : col + wide])
            quarter.resize((round(wide / SMALL), round(high / SMALL)), Image.BOX).save(f"game/alley/{name}{file}_{i}.jpg", quality=95)
    with open(f"game/data/floor{file}.bin", "wb") as out:
        for part in parts:
            if not part["material"].startswith("floor_"):
                continue
            i = int(part["material"][-1])
            uv = vertices[part["start"] : part["start"] + part["count"], 6:8]
            shift = np.array([(i % 2) * wide, (i // 2) * high])
            low = np.floor((uv.min(0) * (wide, high) + shift - MARGIN) / STEP).astype(int) * STEP
            size = np.ceil((uv.max(0) * (wide, high) + shift + MARGIN) / STEP).astype(int) * STEP - low
            rows, cols = [np.clip(np.arange(low[k], low[k] + size[k]), 0, sheets["floor"].shape[1 - k] - 1) for k in (1, 0)]
            pics = [out.tell()]
            for name, sheet in sheets.items():
                data = io.BytesIO()
                Image.fromarray(sheet[np.ix_(rows, cols)]).save(data, "JPEG", quality=QUALITY[name])
                out.write(data.getvalue())
                pics.append(data.tell())
            # 조각 안의 자리 = 원래 UV * crop[0:2] + crop[2:4]
            part["crop"] = [float(v) for v in (*(np.array([wide, high]) / size), *((shift - low) / size))]
            part["pics"] = pics  # 파일 안의 시작 자리, 색·요철·거칠기의 길이
