class_name Vehicles
extends Node3D
## 길가에 선 차와 길 위의 차. 모델은 tools/vehicles/models.py, 자리는 tools/vehicles/build.py 가 만든다.
##
## 지금은 모두 서 있다. 움직일 때는 AnimatableBody3D인 차를 옮기고 roll()로 바퀴를 굴리면 된다.
## 차로는 data/vehicles.json의 lanes에 진행 방향 순서로, 길 위의 차는 meta "lane", "along"에 적혀 있다.

const FOLDER := "res://vehicles/"
const PLATES := 32
## 재질 이름: [비침 세기, 정면 반사, 거칠기, 먼지]
const LOOKS := {
	"tint": [1.0, 0.05, 0.30, 1.0], "band": [1.0, 0.05, 0.30, 1.0], "matt": [0.35, 0.03, 0.75, 0.5],
	"rubber": [0.15, 0.02, 0.9, 0.0], "chrome": [1.0, 0.55, 0.18, 0.4], "lens": [1.0, 0.08, 0.12, 0.3], "seat": [0.1, 0.02, 0.9, 0.0],
	"art": [0.8, 0.045, 0.35, 0.8],
}

static var _models: Dictionary
static var _materials := {}

var lanes: Dictionary


func _ready() -> void:
	if not FileAccess.file_exists("res://data/vehicles.json"):
		return
	var data: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://data/vehicles.json"))
	lanes = data.lanes
	for i in data.cars.size():
		var item: Dictionary = data.cars[i]
		var car := make(item.kind, int(item.color), int(item.plate))
		var t: Array = item.at
		car.transform = Transform3D(Vector3(t[3], t[4], t[5]), Vector3(t[6], t[7], t[8]), Vector3(t[9], t[10], t[11]), Vector3(t[0], t[1], t[2]))
		car.name = "%s_%d" % [item.kind, i]
		if item.has("lane"):
			car.set_meta("lane", item.lane)
			car.set_meta("along", item.along)
		add_child(car)
		roll(car, float(i) * 0.37, deg_to_rad(item.get("steer", 0.0)))


## 차 한 대. 원점은 앞뒤 바퀴 가운데의 길바닥이고 -Z가 앞이다.
static func make(kind: String, color := 0, plate := 0) -> AnimatableBody3D:
	if _models.is_empty():
		_models = JSON.parse_string(FileAccess.get_file_as_string(FOLDER + "models.json"))
	var info: Dictionary = _models[kind]
	var body := AnimatableBody3D.new()
	body.sync_to_physics = false
	for s: Array in info.solid:  # 뒤, 앞, 반너비, 아래, 위
		var shape := CollisionShape3D.new()
		var solid := BoxShape3D.new()
		solid.size = Vector3(s[2] * 2.0, s[4] - s[3], s[1] - s[0])
		shape.shape = solid
		shape.position = Vector3(0.0, (s[3] + s[4]) / 2.0, -(s[0] + s[1]) / 2.0)
		body.add_child(shape)
	body.set_meta("base", info.base)
	body.set_meta("radius", info.radius)
	if DisplayServer.get_name() == "headless":  # 보행 검사에는 충돌만 필요하다
		return body
	var model: Node3D = (load(FOLDER + kind + ".gltf") as PackedScene).instantiate()
	model.name = "model"
	body.add_child(model)
	var pair: Array = info.colors[color % info.colors.size()]
	for part: MeshInstance3D in model.find_children("*", "MeshInstance3D", true, false):
		var wheel := part.name.begins_with("wheel")
		for i in part.mesh.get_surface_count():
			var key := part.mesh.surface_get_material(i).resource_name
			var material := _material(key, pair, plate, wheel)
			if material:
				part.set_surface_override_material(i, material)
	return body


## 바퀴를 angle만큼 굴리고 앞바퀴를 steer만큼 꺾는다(라디안). 간 거리 / meta "radius" = angle.
static func roll(car: Node3D, angle: float, steer := 0.0) -> void:
	var model := car.get_node_or_null("model")
	if model == null:
		return
	for key: String in ["wheel_fl", "wheel_fr", "wheel_rl", "wheel_rr"]:
		var wheel: Node3D = model.get_node(key)
		wheel.basis = Basis(Vector3.UP, steer if key[6] == "f" else 0.0) * Basis(Vector3.RIGHT, -angle)


static func _material(key: String, pair: Array, plate: int, wheel: bool) -> Material:
	if key == "glass":
		if not _materials.has(key):
			var glass := ShaderMaterial.new()
			glass.shader = load(FOLDER + "glass.gdshader")
			_materials[key] = glass
		return _materials[key]
	if key == "plate":
		var row := posmod(plate, PLATES)
		var name_ := "plate%d" % row
		if not _materials.has(name_):
			var board := StandardMaterial3D.new()
			board.albedo_texture = load(FOLDER + "plates.jpg")
			board.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS_ANISOTROPIC
			board.roughness = 0.5
			board.uv1_offset = Vector3(0.0, float(row) / PLATES, 0.0)
			_materials[name_] = board
		return _materials[name_]
	if not LOOKS.has(key):
		return null
	var tint := Color.WHITE
	if key == "tint" or key == "band":
		var c: Array = pair[0 if key == "tint" else 1]
		tint = Color(c[0], c[1], c[2])
	var id := "%s%s%s" % [key, tint.to_html(), wheel]
	if not _materials.has(id):
		var look: Array = LOOKS[key]
		var paint := ShaderMaterial.new()
		paint.shader = load(FOLDER + "paint.gdshader")
		paint.set_shader_parameter("tint", tint)
		paint.set_shader_parameter("gloss", look[0])
		paint.set_shader_parameter("mirror", look[1])
		paint.set_shader_parameter("rough", look[2])
		if key == "art":
			paint.set_shader_parameter("picture", load(FOLDER + "art.jpg"))
		paint.set_shader_parameter("dust", 0.35 if wheel else look[3])
		_materials[id] = paint
	return _materials[id]
