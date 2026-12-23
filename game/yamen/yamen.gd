class_name Yamen
extends Node3D
## 옛 관아(노인원)와 옆 학교, 天后廟, 社公街의 작은 사당과 우물, 성채 바깥. 데이터는 tools/yamen 의 build.py, temple.py, shrine.py 와 tools/street/build.py 가 만든다.

const FLOATS := 11
const KINDS := {
	"brick": 0, "render": 1, "cement_sheet": 2, "paving": 3, "granite": 4, "tile": 5, "tile_row": 6,
	"floor_brick": 7, "boards": 8, "soil": 9, "wood": 10, "iron": 10, "line": 10, "bark": 10,
	"asphalt": 11, "grass": 12, "tilewall": 13, "estate": 14, "footway": 15, "painted": 16, "clay": 17, "hoarding": 18,
}

var data: Dictionary
var things := Node3D.new()  # 소품. world.gd가 묶는다


func _ready() -> void:
	add_child(things)
	for place: String in ["yamen", "temple", "shrine", "shrine_west", "street"]:
		if FileAccess.file_exists("res://data/%s.json" % place):
			_build(place)
	for file: String in DirAccess.get_files_at("res://data"):  # 주변 동네. tools/around 의 스크립트가 만든다
		if file.begins_with("around_") and file.ends_with(".json"):
			_build(file.get_basename())


func _build(place: String) -> void:
	data = JSON.parse_string(FileAccess.get_file_as_string("res://data/%s.json" % place))
	_surfaces(place)
	for item: Dictionary in data.props:
		PropKit.place(things, item.prop, _v(item.at), item.yaw)
	for prop: String in data.many:
		Roof.many(self, prop, data.many[prop])
	if data.has("label"):
		_name_stone()
	var body := StaticBody3D.new()
	var shape := CollisionShape3D.new()
	var faces := ConcavePolygonShape3D.new()
	faces.backface_collision = true
	faces.set_faces(preload("res://world.gd").load_triangles(place + "_collide"))
	shape.shape = faces
	body.add_child(shape)
	add_child(body)


func _name_stone() -> void:
	var stone := Label3D.new()  # 문 위의 이름. 관아는 돌에 새긴 글(WM073), 天后廟는 현판
	stone.text = data.label.text
	stone.font_size = 64
	stone.pixel_size = data.label.size
	stone.outline_size = 0
	stone.modulate = Color(data.label.color[0], data.label.color[1], data.label.color[2])
	stone.shaded = true
	stone.position = _v(data.label.at)
	stone.rotation_degrees.y = data.label.yaw
	add_child(stone)


func _surfaces(place: String) -> void:
	if DisplayServer.get_name() == "headless":  # 보행 검사에는 충돌만 필요하다
		return
	var values := FileAccess.get_file_as_bytes("res://data/%s.bin" % place).to_float32_array()
	for part: Dictionary in data.parts:
		var arrays := []
		arrays.resize(Mesh.ARRAY_MAX)
		var points := PackedVector3Array()
		var normals := PackedVector3Array()
		var uvs := PackedVector2Array()
		var colors := PackedColorArray()
		for i in int(part.count):
			var o := (int(part.start) + i) * FLOATS
			points.append(Vector3(values[o], values[o + 1], values[o + 2]))
			normals.append(Vector3(values[o + 3], values[o + 4], values[o + 5]))
			uvs.append(Vector2(values[o + 6], values[o + 7]))
			colors.append(Color(values[o + 8], values[o + 9], values[o + 10]))
		arrays[Mesh.ARRAY_VERTEX] = points
		arrays[Mesh.ARRAY_NORMAL] = normals
		arrays[Mesh.ARRAY_TEX_UV] = uvs
		arrays[Mesh.ARRAY_COLOR] = colors
		Cells.add(self, part.material, arrays, _material(part.material), 12.0 if place in ["yamen", "temple", "shrine", "shrine_west"] else 48.0)


func _material(key: String) -> Material:
	if key == "rust_sheet":
		return Roof.sheet("zinc", false)
	if key == "mesh":
		var wire := ShaderMaterial.new()
		wire.shader = load("res://street/mesh.gdshader")
		return wire
	if key.begins_with("shop_"):  # 가게 안. shop_ 뒤가 재질 이름이다
		var room := ShaderMaterial.new()
		room.shader = load("res://street/shop.gdshader")
		Surfaces.fill(room)
		room.set_shader_parameter("layer", Surfaces.NAMES.find(key.trim_prefix("shop_")))
		return room
	if key.begins_with("sign"):  # sign은 성채 둘레, sign_south는 남쪽 상가 거리
		var board := StandardMaterial3D.new()
		board.albedo_texture = load("res://street/%s.jpg" % key.replace("sign", "signs"))
		board.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS_ANISOTROPIC
		board.roughness = 0.6
		return board
	if key in KINDS:
		var material := Roof.plain("roof")
		material.shader = load("res://yamen/yamen.gdshader")
		material.set_shader_parameter("kind", KINDS[key])
		return material
	var plain := StandardMaterial3D.new()
	plain.vertex_color_use_as_albedo = true
	plain.cull_mode = BaseMaterial3D.CULL_DISABLED
	plain.roughness = 0.12 if key == "glass" else 0.3 if key == "carpaint" else 0.8
	if key == "leaf":
		plain.backlight_enabled = true
		plain.backlight = Color(0.10, 0.16, 0.04)
	return plain


func _v(p: Array) -> Vector3:
	return Vector3(p[0], p[1], p[2])
