"""구역 건물 윤곽을 읽는다. 측량도에서 뽑은 원래 값은 data/zone.json에 그대로 두고, 다른 자료와 비교해 고친 점은 data/corrections.csv로 덮어쓴다."""
import csv
import json
import math


def buildings():
    zone = json.load(open("data/zone.json"))["buildings"]
    shapes = {b["id"]: b["poly"] for b in zone}
    for r in csv.DictReader(open("data/corrections.csv", encoding="utf-8")):
        old, new = (float(r["원래_x"]), float(r["원래_y"])), [float(r["고친_x"]), float(r["고친_y"])]
        poly = shapes[r["건물"]]
        near = [i for i, p in enumerate(poly) if math.dist(p, old) < 0.15]
        assert near, ("고칠 꼭짓점을 찾지 못함", r)
        for i in near:
            poly[i] = new
    return zone
