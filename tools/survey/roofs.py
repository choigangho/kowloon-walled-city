"""남쪽 하늘에서 찍은 항공사진(ref/fl_7c52766f.jpg)을 옥상 높이의 평면으로 펴고, 옥상마다 색과 어수선한 정도를 읽는다.

tools/graybox/plan.py 다음에 tools/survey 에서 실행한다. 사진과 편 그림은 저장소에 올리지 않는다(work/ 에만 둔다).
입력: ref/fl_7c52766f.jpg(1024x691), ../graybox/work/rooms.json, ../../data/roof_marks.csv(편 그림을 눈으로 보고 적은 물건 자리)
결과: ../../data/roof_marks.csv 의 색 칸, ../../data/roof_grid.csv(4m 칸마다 0~1로 적은 어수선함, 풀, 천), work/roofs.png

사진기 자리(CAMERA)는 POINTS와 남쪽 줄, 북동쪽 옥상 모서리 18점을 함께 맞춰 찾았다. 관아와 학교 지붕, 농구장, 남쪽 벽 아래처럼
자리를 아는 점의 어긋남은 평균 약 1m, 옥상 모서리에서는 큰 곳이 5m쯤이다. 옥상 높이도 추정이라 안쪽 옥상의 물건 자리는 2~4m 틀릴 수 있다.
"""
import csv
import json
import os
import sys

import cv2
import numpy as np
from scipy.spatial.transform import Rotation
from shapely import from_wkt

DATA = "../../data/"
CAMERA = [-3.57502, 0.90265, -3.42722, 192.46914, -66.61349, 357.14992, 1707.41978, 718.45894, -212.1704, 0.91584, -0.06978]
# 확인용 점: 사진(u, v)과 측량 좌표(x, y, 해발)
POINTS = [(475, 235, 142.5, 179.0, 17.4), (495, 227, 147.7, 180.2, 20.0), (517, 234, 153.0, 181.5, 17.4), (458, 222, 137.3, 179.4, 17.5), (523, 320, 160.0, 161.0, 14.5), (580, 317, 173.4, 164.3, 14.5),
          (525, 288, 158.1, 169.1, 16.5), (544, 288, 162.2, 170.1, 16.5), (563, 290, 166.8, 171.2, 16.5), (580, 291, 170.7, 172.2, 16.5), (305.7, 609, 140.6, 82.6, 8.0), (321.5, 609, 143.7, 81.9, 8.0),
          (996, 569, 276.7, 132.5, 6.5), (665, 600, 208.4, 104.4, 6.5)]


def project(q, points):
    """q: 회전 셋(zxy), 사진기 자리 셋, 초점 거리, 사진 가운데 둘, 세로 배율, 둥근 왜곡."""
    p = (np.asarray(points, float) - q[3:6]) @ Rotation.from_euler("zxy", q[:3]).as_matrix().T
    a, b = p[:, 0] / p[:, 2], p[:, 1] / p[:, 2]
    r = 1 + q[10] * (a * a + b * b)
    return np.c_[q[7] + q[6] * a * r, q[8] + q[6] * q[9] * b * r]


def main():
    os.makedirs("work", exist_ok=True)
    photo = cv2.imread("ref/fl_7c52766f.jpg")
    gap = np.hypot(*(project(CAMERA, [p[2:] for p in POINTS]) - [p[:2] for p in POINTS]).T)
    print("아는 점의 어긋남(화소, 약 4화소가 1m) 평균", gap.mean().round(1), "최대", gap.max().round(1))
    roofs = json.load(open("../graybox/work/rooms.json"))["roofs"]
    S, W, H = 8, 290, 275
    grid_x, grid_y = (np.full((H * S, W * S), -1, np.float32) for _ in range(2))
    for roof in roofs:
        mask = np.zeros((H * S, W * S), np.uint8)
        ring = [(x * S, (H - y) * S) for x, y, *_ in from_wkt(roof["poly"]).exterior.coords]
        cv2.fillPoly(mask, [np.round(ring).astype(np.int32)], 1)
        v, u = np.nonzero(mask)
        at = project(CAMERA, np.c_[(u + 0.5) / S, H - (v + 0.5) / S, np.full(len(u), roof["z"])])
        grid_x[v, u], grid_y[v, u] = at.T
    flat = cv2.remap(photo, grid_x, grid_y, cv2.INTER_CUBIC, borderMode=cv2.BORDER_CONSTANT)
    seen = (grid_x >= 1) & (grid_x < photo.shape[1] - 2) & (grid_y >= 1) & (grid_y < photo.shape[0] - 2)
    cv2.imwrite("work/roofs.png", flat)

    # 물건 자리의 색. 사진이 누렇고 밝아 가장 밝은 흰 지붕을 흰색으로 본다.
    white = np.percentile(flat[seen], 99, axis=0)
    rows = list(csv.DictReader(open(DATA + "roof_marks.csv", encoding="utf-8-sig")))
    for r in rows:
        x, y, half = float(r["x"]), float(r["y"]), max(0.3, min(float(r["폭"]), float(r["깊이"])) * 0.25)
        cut = np.s_[int((H - y - half) * S):int((H - y + half) * S), int((x - half) * S):int((x + half) * S)]
        inside = flat[cut][seen[cut]]
        r["색"] = "#%02x%02x%02x" % tuple(int(c) for c in np.clip(np.median(inside, 0) / white * 235, 0, 235)[::-1]) if len(inside) else ""
    with open(DATA + "roof_marks.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, ["종류", "x", "y", "폭", "깊이", "각도", "색", "메모"])
        w.writeheader()
        w.writerows(rows)

    # 칸마다 어수선함(잔무늬의 세기), 풀(푸른 화소의 몫), 천(희거나 붉은 조각의 몫)
    light, a, b = cv2.split(cv2.cvtColor(flat.astype(np.float32) / 255, cv2.COLOR_BGR2LAB))
    soft = cv2.GaussianBlur(light, (0, 0), 2)
    rough = np.sqrt(np.maximum(cv2.blur(soft * soft, (11, 11)) - cv2.blur(soft, (11, 11)) ** 2, 0))
    green = (a < -3.5) & (b > 6) & (light < 62) & (light > 18)
    cloth = ((light > 78) & (rough > 4)) | ((a > 14) & (light > 35))
    out, step = [], 4
    for y in range(56, 272, step):
        for x in range(12, 284, step):
            cut = np.s_[(H - y - step) * S:(H - y) * S, x * S:(x + step) * S]
            ok = seen[cut]
            if ok.mean() > 0.15:
                out.append([x + step / 2, y + step / 2, round(float(np.clip((rough[cut][ok].mean() - 3) / 7, 0, 1)), 2), round(float(green[cut][ok].mean()), 2), round(float(cloth[cut][ok].mean()), 2)])
    with open(DATA + "roof_grid.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["x", "y", "어수선함", "풀", "천"])
        w.writerows(out)
    values = np.array(out)[:, 2:]
    print("칸", len(out), "평균", values.mean(0).round(2), "물건", len(rows), "색 없음", sum(not r["색"] for r in rows))


if __name__ == "__main__":
    sys.exit(main())
