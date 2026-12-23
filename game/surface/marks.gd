class_name Marks
extends Node3D
## 벽에 덧붙인 얼룩, 녹물, 붙임 종이, 글씨. 그림은 tools/surface/decals.py, 자리는 tools/surface/place.py 가 만든다.

const BLOCK := 10.0  # 한 번에 만들고 치우는 칸
const SIGHT := [60.0, 32.0]  # 골목, 실내에서 보이는 거리
const AHEAD := 4.0  # 보이기 전에 미리 만드는 거리
const BEHIND := 10.0  # 이만큼 더 멀어지면 치운다

const WORN: Array[String] = ["ac_", "win_", "window_steel", "cage_", "balcony_", "pipe_", "home_door", "home_open", "gate_", "shutter", "door_", "awning_", "vent_", "fan_exhaust", "mailboxes", "gas_cylinder", "carton"]  # 많이 되풀이되는 소품

enum { LIT, LAYER, INDOOR, BOX, AT = 9, POINTS, ORDER }

var values: PackedByteArray
var parts: Array
var blocks := {}  # 칸마다 {bounds, list, node, indoor}
var materials: Array[ShaderMaterial] = []
var checked := Vector3.INF


static var _wear: ShaderMaterial


## 같은 소품도 자리마다 다르게 낡아 보이게 한다. 무늬를 세계 좌표로 정해, 한꺼번에 그리는 묶음에도 그대로 쓸 수 있다.
static func wear(node: Node3D, prop: String) -> void:
	if DisplayServer.get_name() == "headless" or not WORN.any(func(p: String) -> bool: return prop.begins_with(p)):
		return
	if _wear == null:
		_wear = ShaderMaterial.new()
		_wear.shader = load("res://surface/wear.gdshader")
		_wear.render_priority = -1
		_wear.set_shader_parameter("grime", load("res://alley/grime.png"))
		_wear.set_shader_parameter("gain", _gain())
	for mesh: MeshInstance3D in node.find_children("*", "MeshInstance3D", true, false):
		mesh.material_overlay = _wear


static func _gain() -> float:
	return 2.0 if RenderingServer.get_current_rendering_method() == "mobile" else 1.0


func _ready() -> void:
	if DisplayServer.get_name() == "headless" or not FileAccess.file_exists("res://data/marks.json"):  # 충돌이 없어 보행 검사에는 필요 없다
		set_process(false)
		return
	var data: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://data/marks.json"))
	values = FileAccess.get_file_as_bytes("res://data/marks.z").decompress(int(data.size), FileAccess.COMPRESSION_DEFLATE)
	parts = data.parts
	for i in parts.size():
		var p: Array = parts[i]
		var box := AABB(Vector3(p[BOX], p[BOX + 1], p[BOX + 2]), Vector3(p[BOX + 3], p[BOX + 4], p[BOX + 5]))
		var key := Vector4i(Vector3i((box.get_center() / BLOCK).floor()).x, floori(box.get_center().y / BLOCK), floori(box.get_center().z / BLOCK), int(p[INDOOR]))
		if key not in blocks:
			blocks[key] = {"bounds": box, "list": [], "node": null}
		blocks[key].bounds = blocks[key].bounds.merge(box)
		blocks[key].list.append(i)
	for shader: String in ["stain", "paper"]:
		var material := ShaderMaterial.new()
		material.shader = load("res://surface/%s.gdshader" % shader)
		materials.append(material)
	materials[0].set_shader_parameter("stains", load("res://surface/stains.jpg"))
	materials[0].set_shader_parameter("trims", load("res://surface/trims.jpg"))
	materials[0].set_shader_parameter("gain", _gain())
	materials[0].render_priority = -1  # 종이 위에도 때가 앉는다
	materials[1].set_shader_parameter("papers", load("res://surface/papers.png"))
	materials[1].set_shader_parameter("papers_n", load("res://surface/papers_n.jpg"))
	materials[1].render_priority = -2


func _process(_delta: float) -> void:
	var camera := get_viewport().get_camera_3d()
	if camera == null or camera.global_position.distance_to(checked) < 1.0:
		return
	checked = camera.global_position
	for key: Vector4i in blocks:
		var block: Dictionary = blocks[key]
		var bounds: AABB = block.bounds
		var away := checked.distance_to(checked.clamp(bounds.position, bounds.end))
		if block.node == null and away < SIGHT[key.w] + AHEAD:
			block.node = Node3D.new()
			for i: int in block.list:
				_build(block.node, parts[i])
			add_child(block.node)
		elif block.node and away > SIGHT[key.w] + BEHIND:
			block.node.queue_free()
			block.node = null


func _build(parent: Node3D, part: Array) -> void:
	var at := int(part[AT])
	var points := int(part[POINTS])
	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = values.slice(at, at + points * 12).to_vector3_array()
	arrays[Mesh.ARRAY_TEX_UV] = values.slice(at + points * 12, at + points * 20).to_vector2_array()
	arrays[Mesh.ARRAY_TEX_UV2] = values.slice(at + points * 20, at + points * 28).to_vector2_array()  # 진하기, 벽이 보는 방향
	arrays[Mesh.ARRAY_INDEX] = values.slice(at + points * 28, at + points * 28 + int(part[ORDER]) * 4).to_int32_array()
	var node := MeshInstance3D.new()
	node.mesh = ArrayMesh.new()
	node.mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	node.material_override = materials[int(part[LIT])]
	node.layers = int(part[LAYER])
	node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	node.visibility_range_end = SIGHT[int(part[INDOOR])]
	parent.add_child(node)
