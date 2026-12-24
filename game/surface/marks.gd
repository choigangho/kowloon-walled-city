class_name Marks
extends Node3D
## 벽에 덧붙인 얼룩, 녹물, 붙임 종이, 글씨. 그림은 tools/surface/decals.py, 자리는 tools/surface/place.py 가 만든다.

const BLOCK := 10.0  # 한 번에 만들고 치우는 칸
const SIGHT := [60.0, 32.0]  # 골목, 실내에서 보이는 거리
const AHEAD := 10.0  # 보이기 전에 미리 만드는 거리
const BEHIND := 16.0  # 이만큼 더 멀어지면 치운다
const JUMP := 3.0  # 한 번에 이보다 멀리 옮기면(시작할 때, 시점을 바꿀 때) 보이는 칸을 기다리지 않고 만든다
const LOOK := 120  # 한 프레임에 살피는 칸. 모두 살피는 데 14프레임쯤 걸린다
const LEAST := [8, 66]  # 메시 하나의 가장 적은 점과 순서. 게임이 커진 뒤에는 64바이트가 안 되는 버퍼 하나를 만드는 데 1ms 넘게 걸려(그보다 크면 0.02ms) 작은 종이도 이만큼 채운다
const SLICE := 2000  # 걷는 동안 한 프레임에 만드는 데 쓰는 시간(마이크로초)

const WORN: Array[String] = ["ac_", "win_", "window_steel", "cage_", "balcony_", "pipe_", "home_door", "home_open", "gate_", "shutter", "door_", "awning_", "vent_", "fan_exhaust", "mailboxes", "gas_cylinder", "carton"]  # 많이 되풀이되는 소품

enum { LIT, LAYER, INDOOR, BOX, AT = 9, POINTS, ORDER }

var values: PackedByteArray
var parts: Array
var blocks := {}  # 칸마다 {bounds, list, node, done}
var queue: Array[Vector4i] = []  # 만들 칸. 곧 보일 것이 뒤에 있다
var stale: Array[Node3D] = []  # 치울 조각
var keys: Array = []
var turn := 0  # 다음에 살필 칸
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
			blocks[key] = {"bounds": box, "list": [], "node": null, "done": 0, "gap": INF, "waiting": false}
		blocks[key].bounds = blocks[key].bounds.merge(box)
		blocks[key].list.append(i)
	keys = blocks.keys()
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
	if camera == null:
		return
	var until := Time.get_ticks_usec() + SLICE
	var jumped := camera.global_position.distance_to(checked) > JUMP
	checked = camera.global_position
	_look(keys.size() if jumped else LOOK, jumped)
	while queue and Time.get_ticks_usec() < until:
		var block: Dictionary = blocks[queue[-1]]
		if not block.waiting or _fill(block, until):
			block.waiting = false
			queue.pop_back()
	while stale and Time.get_ticks_usec() < until:
		stale.pop_back().free()


## 칸을 차례로 살펴 멀어진 것은 치우고, 가까워진 것은 곧 보일 것이 먼저 만들어지게 줄을 세운다.
func _look(count: int, jumped: bool) -> void:
	var added := false
	for i in count:
		turn = (turn + 1) % keys.size()
		var key: Vector4i = keys[turn]
		var block: Dictionary = blocks[key]
		var bounds: AABB = block.bounds
		block.gap = checked.distance_to(checked.clamp(bounds.position, bounds.end)) - SIGHT[key.w]
		if block.gap > BEHIND:
			block.waiting = false
			if block.node:
				stale.append(block.node)
				stale.append_array(block.node.get_children())  # 뒤에서부터 치우므로 조각을 다 치운 뒤에 칸을 치운다
				block.node.visible = false
				block.node = null
				block.done = 0
		elif block.done < block.list.size():
			if jumped and block.gap < 0.0:
				_fill(block, INF)
				block.waiting = false
			elif block.gap < AHEAD and not block.waiting:
				block.waiting = true
				queue.append(key)
				added = true
	if added:
		queue.sort_custom(func(a: Vector4i, b: Vector4i) -> bool: return blocks[a].gap > blocks[b].gap)


## 칸을 until까지 만든다. 다 만들면 true.
func _fill(block: Dictionary, until: float) -> bool:
	if block.node == null:
		block.node = Node3D.new()
		add_child(block.node)
	while block.done < block.list.size():
		_build(block.node, parts[block.list[block.done]])
		block.done += 1
		if Time.get_ticks_usec() > until:
			break
	return block.done == block.list.size()


func _build(parent: Node3D, part: Array) -> void:
	var at := int(part[AT])
	var points := int(part[POINTS])
	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	var spots := values.slice(at, at + points * 12).to_vector3_array()
	var uv := values.slice(at + points * 12, at + points * 20).to_vector2_array()
	var uv2 := values.slice(at + points * 20, at + points * 28).to_vector2_array()  # 진하기, 벽이 보는 방향
	var order := values.slice(at + points * 28, at + points * 28 + int(part[ORDER]) * 4).to_int32_array()
	while spots.size() < LEAST[0]:
		spots.append(spots[0])  # 경계 상자가 커지지 않게 있는 점을 되풀이한다
	uv.resize(spots.size())
	uv2.resize(spots.size())
	order.resize(maxi(order.size(), LEAST[1]))  # 늘어난 자리는 0이라 넓이가 없는 삼각형이 된다
	arrays[Mesh.ARRAY_VERTEX] = spots
	arrays[Mesh.ARRAY_TEX_UV] = uv
	arrays[Mesh.ARRAY_TEX_UV2] = uv2
	arrays[Mesh.ARRAY_INDEX] = order
	var node := MeshInstance3D.new()
	node.mesh = ArrayMesh.new()
	node.mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	node.material_override = materials[int(part[LIT])]
	node.layers = int(part[LAYER])
	node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	node.visibility_range_end = SIGHT[int(part[INDOOR])]
	parent.add_child(node)
