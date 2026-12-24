class_name Surfaces
## 벽, 바닥, 천장 재질 그림을 한 묶음으로 올린다. 그림은 tools/surface/textures.py 가 그린다.

enum { RENDER, LIMEWASH, ROUGHCAST, DRIP, CREAM, TILE_WHITE, TILE_FLOWER, TILE_PINK, MARBLE, BOARDS, PAINT, STIPPLE, SLAB, BROKEN, WORN, MOSAIC, DOTS, SMALL, TEAL, BRICK, TILE_GREEN, GRANITE, SCORED, PATCHED }

const NAMES: Array[String] = ["render", "limewash", "roughcast", "drip", "cream", "tile_white", "tile_flower", "tile_pink", "marble", "boards", "paint", "stipple", "slab", "floor_broken", "floor_worn", "floor_mosaic", "floor_dots", "floor_small", "teal", "brick", "tile_green", "floor_granite", "floor_scored", "floor_patched"]
# 골목 구역마다의 벽과 바닥. 어느 구역에 무엇이 많았는지는 추정이고, 재질마다의 근거는 docs/surfaces.md에 있다. 이웃한 구역끼리 다르게 골랐다.
# wall: 벽 재질과 비율. low: 벽 아래쪽에 두른 띠의 재질과 비율. tone: 벽의 색조. floor: 바닥 재질 둘. share: 둘째 재질이 덮는 비율. slabs: 구운 그림의 판석 줄눈을 남긴다.
const ZONES := {
	"": {"wall": [[RENDER, 0.32], [LIMEWASH, 0.25], [DRIP, 0.16], [ROUGHCAST, 0.11], [CREAM, 0.09], [TILE_WHITE, 0.07]], "low": [PAINT, 0.0], "tone": Color(1.0, 1.0, 1.0), "floor": [WORN, BROKEN], "share": 0.57, "slabs": true},
	"_west": {"wall": [[CREAM, 0.44], [ROUGHCAST, 0.24], [LIMEWASH, 0.16], [BRICK, 0.12], [RENDER, 0.04]], "low": [TEAL, 0.25], "tone": Color(1.05, 1.0, 0.92), "floor": [SCORED, WORN], "share": 0.22, "slabs": false},
	"_west2": {"wall": [[DRIP, 0.36], [TILE_WHITE, 0.24], [CREAM, 0.20], [TEAL, 0.14], [RENDER, 0.06]], "low": [TILE_WHITE, 0.0], "tone": Color(1.06, 1.05, 1.0), "floor": [PATCHED, WORN], "share": 0.22, "slabs": false},
	"_south": {"wall": [[TEAL, 0.42], [DRIP, 0.22], [LIMEWASH, 0.18], [BOARDS, 0.12], [RENDER, 0.06]], "low": [TILE_GREEN, 0.15], "tone": Color(0.98, 1.0, 0.98), "floor": [PATCHED, BROKEN], "share": 0.22, "slabs": false},
	"_south2": {"wall": [[LIMEWASH, 0.46], [ROUGHCAST, 0.20], [BRICK, 0.20], [DRIP, 0.10], [RENDER, 0.04]], "low": [TILE_GREEN, 0.20], "tone": Color(1.05, 1.02, 0.95), "floor": [GRANITE, WORN], "share": 0.22, "slabs": false},
	"_south3": {"wall": [[BRICK, 0.30], [CREAM, 0.34], [LIMEWASH, 0.28], [RENDER, 0.08]], "low": [PAINT, 0.0], "tone": Color(1.05, 0.99, 0.92), "floor": [GRANITE, BROKEN], "share": 0.22, "slabs": false},
	"_yamen": {"wall": [[LIMEWASH, 0.44], [BRICK, 0.26], [CREAM, 0.22], [RENDER, 0.08]], "low": [PAINT, 0.0], "tone": Color(1.02, 1.0, 0.96), "floor": [GRANITE, BROKEN], "share": 0.22, "slabs": false},
	"_east": {"wall": [[BRICK, 0.34], [ROUGHCAST, 0.20], [BOARDS, 0.16], [RENDER, 0.16], [DRIP, 0.14]], "low": [TEAL, 0.20], "tone": Color(0.98, 0.95, 0.90), "floor": [BROKEN, SCORED], "share": 0.22, "slabs": false},
	"_kwong": {"wall": [[CREAM, 0.36], [DRIP, 0.32], [TEAL, 0.24], [RENDER, 0.08]], "low": [TILE_GREEN, 0.40], "tone": Color(0.96, 0.93, 0.86), "floor": [SCORED, BROKEN], "share": 0.22, "slabs": false},
	"_kwong2": {"wall": [[TEAL, 0.34], [TILE_WHITE, 0.16], [LIMEWASH, 0.26], [ROUGHCAST, 0.24]], "low": [TILE_GREEN, 0.10], "tone": Color(1.0, 1.0, 0.96), "floor": [WORN, PATCHED], "share": 0.22, "slabs": false},
	"_north": {"wall": [[LIMEWASH, 0.36], [CREAM, 0.30], [BRICK, 0.18], [DRIP, 0.16]], "low": [TILE_GREEN, 0.35], "tone": Color(1.06, 1.0, 0.92), "floor": [GRANITE, SCORED], "share": 0.22, "slabs": false},
	"_north2": {"wall": [[CREAM, 0.34], [DRIP, 0.28], [TILE_WHITE, 0.18], [TEAL, 0.20]], "low": [TILE_GREEN, 0.15], "tone": Color(1.04, 1.02, 0.96), "floor": [SCORED, PATCHED], "share": 0.22, "slabs": false},
	"_east2": {"wall": [[ROUGHCAST, 0.44], [CREAM, 0.28], [BRICK, 0.20], [RENDER, 0.08]], "low": [TEAL, 0.30], "tone": Color(1.0, 0.98, 0.94), "floor": [BROKEN, WORN], "share": 0.22, "slabs": false},
}

static var _color: Texture2DArray
static var _detail: Texture2DArray


## 셰이더에 재질 묶음과 얼룩 그림을 넣는다.
static func fill(material: ShaderMaterial) -> void:
	if _color == null:
		_color = _stack("")
		_detail = _stack("_d")
	material.set_shader_parameter("surface_color", _color)
	material.set_shader_parameter("surface_detail", _detail)
	material.set_shader_parameter("grime", load("res://alley/grime.png"))


static func _stack(suffix: String) -> Texture2DArray:
	var images: Array[Image] = []
	for key in NAMES:
		var image := (load("res://surface/%s%s.jpg" % [key, suffix]) as Texture2D).get_image()
		image.generate_mipmaps()
		images.append(image)
	var stack := Texture2DArray.new()
	stack.create_from_images(images)
	return stack


## 같은 벽이면 늘 같은 0~1 값. 면이 놓인 평면과 건물 색으로 정하므로 자료를 바꾸지 않아도 된다.
static func chance(normal: Vector3, at: Vector3, color: Color) -> float:
	var plane := roundi(normal.dot(at) * 2.0)
	var turn := roundi(atan2(normal.x, normal.z) * 8.0)
	return float(posmod(hash([plane, turn, roundi(color.r / color.g * 50.0), roundi(color.b / color.g * 50.0)]), 100000)) / 100000.0


## 골목 벽 한 면의 재질. 정수 부분이 재질 번호, 소수 부분이 무늬를 어긋나게 하는 값이다.
static func alley_wall(zone: String, value: float) -> float:
	var total := 0.0
	for pair: Array in ZONES[zone].wall:
		if value < total + pair[1]:
			return pair[0] + clampf((value - total) / pair[1], 0.01, 0.98)
		total += pair[1]
	return RENDER + 0.5
