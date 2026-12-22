"""측량도 그림에서 벽 선을 읽는 공통 함수. 그림은 저장소에 없는 tools/survey/ref/에 둔다."""
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage as nd

Image.MAX_IMAGE_PIXELS = None
REF = Path(__file__).parent / "ref"
STEP = 0.02


def sheet(name):
    image = nd.gaussian_filter(np.asarray(Image.open(REF / name).convert("L")).astype(np.float32), 1.2)
    scale = 300 / image.shape[1]
    return lambda p: nd.map_coordinates(image, [(300 - p[:, 1]) / scale, (p[:, 0] - 0.995) / scale], order=1, mode="nearest") < 128


def lines(sample, at, normal, low, high):
    """벽에 수직으로 훑어 만난 선들의 (가운데, 굵기)."""
    t = np.arange(low, high, STEP)
    dark = sample(np.array(at) + t[:, None] * np.array(normal))
    label, _ = nd.label(dark)
    return [((s.start + s.stop) / 2 * STEP + low, (s.stop - s.start) * STEP) for (s,) in nd.find_objects(label)]
