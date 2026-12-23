class_name Surfaces
## 벽, 바닥, 천장 재질 그림을 한 묶음으로 올린다. 그림은 tools/surface/textures.py 가 그린다.

enum { RENDER, LIMEWASH, ROUGHCAST, DRIP, CREAM, TILE_WHITE, TILE_FLOWER, TILE_PINK, MARBLE, BOARDS, PAINT, STIPPLE, SLAB, BROKEN, WORN, MOSAIC, DOTS, SMALL }

const NAMES: Array[String] = ["render", "limewash", "roughcast", "drip", "cream", "tile_white", "tile_flower", "tile_pink", "marble", "boards", "paint", "stipple", "slab", "floor_broken", "floor_worn", "floor_mosaic", "floor_dots", "floor_small"]
# 골목 벽의 비율. 사진에서 가장 많이 보이는 것은 칠하지 않은 시멘트와 일어난 석회칠이다. 비율은 추정이다.
const ALLEY := [[RENDER, 0.32], [LIMEWASH, 0.25], [DRIP, 0.16], [ROUGHCAST, 0.11], [CREAM, 0.09], [TILE_WHITE, 0.07]]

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
static func alley_wall(value: float) -> float:
	var total := 0.0
	for pair: Array in ALLEY:
		if value < total + pair[1]:
			return pair[0] + clampf((value - total) / pair[1], 0.01, 0.98)
		total += pair[1]
	return RENDER + 0.5
