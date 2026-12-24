"""색만 칠한 소품에 입히는 때(dirt.png, 색에 곱함)와 거칠기(dirt_r.png). 벽에 쓰는 때 그림을 회색으로 모아 만든다."""
import numpy as np
from PIL import Image

grey = np.asarray(Image.open("game/alley/grime.png").convert("RGB"), float).mean(2, keepdims=True) / 255
for name, tone, base in [("dirt", [1.09, 1.07, 1.034], [0.105, 0.103, 0.099]), ("dirt_r", [-0.924] * 3, [0.931] * 3)]:  # 살짝 누런 때, 때가 짙은 곳일수록 거칠게
    Image.fromarray((np.clip(grey * tone + base, 0, 1) * 255).round().astype(np.uint8)).save(f"game/look/{name}.png")
