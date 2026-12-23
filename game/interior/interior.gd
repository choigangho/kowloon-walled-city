class_name Interior
extends Node3D
## 계단실과 위층 복도. 면은 tools/graybox/plan.py, 물건은 tools/interior/build.py 가 만든다.

const FADE := 1.2  # 문턱을 넘으며 안쪽 밝기로 바뀌는 거리
const PIECE := 1.5  # 조명이 닿는 수를 줄이려고 면을 이 크기로 나눈다

const SIGHT := 32.0  # 벽에 둘러싸여 이보다 멀리서는 보이지 않는다
const BLOCK := Vector3(12.0, 13.5, 12.0)  # 한 번에 만들고 치우는 덩어리
const AHEAD := 38.0  # 보이기 전에 미리 만드는 거리. 물건의 크기만큼 여유를 둔다
const BEHIND := 46.0  # 이보다 멀어지면 치운다
const SLICE := 3000  # 걷는 동안 한 프레임에 만드는 데 쓰는 시간(마이크로초)

var data: Dictionary
var rooms: Array[Dictionary] = []
var values: PackedFloat32Array
var parts: Array = []
var uses := {}
var materials := {}  # 집마다, 계단실은 건물마다 하나씩
var scenes := {}  # 치운 물건을 다시 놓을 때 파일을 또 읽지 않게 들고 있는다
var blocks := {}  # 자리마다 {bounds, jobs, node, done}
var queue: Array[Vector3i] = []
var checked := Vector3.INF


func _ready() -> void:
	data = JSON.parse_string(FileAccess.get_file_as_string("res://data/interior.json"))
	for room: Dictionary in data.rooms:
		var points := PackedVector2Array()
		for p: Array in room.poly:
			points.append(Vector2(p[0], p[1]))
		rooms.append({"poly": points, "low": float(room.low), "high": float(room.high)})
	var bare := DisplayServer.get_name() == "headless"
	if not bare:  # 보행 검사에는 충돌만 필요하다
		values = preload("res://world.gd").load_values("inside")
		parts = JSON.parse_string(FileAccess.get_file_as_string("res://data/inside.json"))
		uses = _uses()
		for i in parts.size():
			var from := int(parts[i].start) * 4
			var box := AABB(Vector3(values[from], values[from + 1], values[from + 2]), Vector3.ZERO)
			for o in range(from, from + int(parts[i].count) * 4, 4):
				box = box.expand(Vector3(values[o], values[o + 1], values[o + 2]))
			_plan(box, _part.bind(i))
	for item: Dictionary in data.props:
		_plan(AABB(_v(item.at), Vector3.ZERO), _prop.bind(item))
		if item.prop not in scenes:
			scenes[item.prop] = load(PropKit.FOLDER + item.prop + ".gltf")
	var wires := {}
	for i in data.cables.size():
		var c: Array = data.cables[i]
		var box := AABB(_v(c[0]), Vector3.ZERO).expand(_v(c[1]))
		_group(wires, box, [i, true])
	for i in data.hoses.size():
		var box := AABB(_v(data.hoses[i][0][0]), Vector3.ZERO)
		for p: Array in data.hoses[i][0]:
			box = box.expand(_v(p))
		_group(wires, box, [i, false])
	if not bare:
		for key: Vector3i in wires:
			_plan(wires[key].box, _wires.bind(wires[key].list))
	_windows()
	if bare:
		for key: Vector3i in blocks:
			_build(key, INF)


## 걷는 곳 둘레만 만들어 둔다. 성채 전체를 한꺼번에 두면 메모리를 몇 GB 더 쓴다.
func _process(_delta: float) -> void:
	var camera := get_viewport().get_camera_3d()
	if camera == null or DisplayServer.get_name() == "headless":
		return
	var at := camera.global_position
	if at.distance_to(checked) > 1.0:
		checked = at
		queue.clear()
		for key: Vector3i in blocks:
			var block: Dictionary = blocks[key]
			var away := _away(block.bounds, at)
			if away > BEHIND:
				if block.node:
					block.node.queue_free()
					block.node = null
					block.done = 0
			elif block.done < block.jobs.size():
				if away < SIGHT + 2.0:  # 바로 보일 곳은 기다리지 않고 만든다
					_build(key, INF)
				elif away < AHEAD or block.node:
					queue.append(key)
	var until := Time.get_ticks_usec() + SLICE
	while queue and Time.get_ticks_usec() < until:
		if _build(queue[0], until):
			queue.pop_front()


static func _away(box: AABB, at: Vector3) -> float:
	return at.distance_to(at.clamp(box.position, box.end))


## 상자의 가운데가 속한 덩어리에 만들 일을 적어 둔다.
func _plan(box: AABB, job: Callable) -> void:
	var key := Vector3i((box.get_center() / BLOCK).floor())
	if key not in blocks:
		blocks[key] = {"bounds": box, "jobs": [], "node": null, "done": 0}
	blocks[key].bounds = blocks[key].bounds.merge(box)
	blocks[key].jobs.append(job)


func _group(wires: Dictionary, box: AABB, wire: Array) -> void:
	var key := Vector3i((box.get_center() / BLOCK).floor())
	if key not in wires:
		wires[key] = {"box": box, "list": []}
	wires[key].box = wires[key].box.merge(box)
	wires[key].list.append(wire)


## 덩어리를 until까지 만든다. 다 만들면 true.
func _build(key: Vector3i, until: float) -> bool:
	var block: Dictionary = blocks[key]
	if block.node == null:
		block.node = Node3D.new()
		add_child(block.node)
	while block.done < block.jobs.size():
		block.jobs[block.done].call(block.node)
		block.done += 1
		if Time.get_ticks_usec() > until:
			break
	return block.done == block.jobs.size()


func _prop(parent: Node3D, item: Dictionary) -> void:
	var node := PropKit.place(parent, item.prop, _v(item.at), item.yaw)
	if item.has("home"):
		_belong(node, 1 << (2 + int(data.homes[int(item.home)].level) % 3))
	else:  # 복도와 계단실의 등은 같은 층의 집만 비춘다
		for lamp: OmniLight3D in node.find_children("*", "OmniLight3D", true, false):
			lamp.light_cull_mask = 1 | 7 << 5 | 1 << (2 + _level(item.at[1]) % 3)
	for lamp: OmniLight3D in node.find_children("*", "OmniLight3D", true, false):
		lamp.omni_range = minf(lamp.omni_range, 4.0 if lamp.light_cull_mask & 1 == 0 else 5.0)
		lamp.distance_fade_enabled = true
		lamp.distance_fade_begin = 16.0
		lamp.distance_fade_shadow = 14.0
		lamp.distance_fade_length = 4.0
	for mesh: MeshInstance3D in node.find_children("*", "MeshInstance3D", true, false):
		mesh.visibility_range_end = SIGHT
		if item.prop in ["lamp_bulb", "lamp_shade", "lamp_ring", "lamp_milk", "lamp_factory"]:  # 소켓과 갓이 천장에 둥근 그림자를 크게 만들지 않게
			mesh.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF


## 전선과 관
func _wires(parent: Node3D, list: Array) -> void:
	var node := Node3D.new()
	parent.add_child(node)
	var cables := []
	var hoses := []
	for wire: Array in list:
		if wire[1]:
			var c: Array = data.cables[wire[0]]
			cables.append_array(PropKit.cable_strands(_v(c[0]), _v(c[1]), int(c[2]), c[3], c[4], wire[0] + 1))
			continue
		var h: Array = data.hoses[wire[0]]
		var points := PackedVector3Array()
		for p: Array in h[0]:
			points.append(_v(p))
		hoses.append(PropKit.hose_strand(points, h[1], Color(h[2][0], h[2][1], h[2][2])))
	PropKit.bundle(node, cables, 0.75)
	PropKit.bundle(node, hoses, 0.4)
	for mesh: MeshInstance3D in node.get_children():
		mesh.visibility_range_end = SIGHT


## 높이가 속한 층
func _level(height: float) -> int:
	var best := 0
	var gap := INF
	for home: Dictionary in data.homes:
		var up := height - float(home.z)
		if up > -0.3 and up < gap:
			gap = up
			best = int(home.level)
	return best


## 집 안의 등은 같은 층의 집과 복도만 비춘다. 한 면에 닿는 등은 8개까지만 그려지기 때문이다.
func _belong(node: Node3D, layer: int) -> void:
	for mesh: MeshInstance3D in node.find_children("*", "MeshInstance3D", true, false):
		mesh.layers = layer
	for lamp: OmniLight3D in node.find_children("*", "OmniLight3D", true, false):
		lamp.light_cull_mask = layer | layer << 3
		if lamp.position.z > 0.1 and lamp.light_color.b > lamp.light_color.r:  # 형광등: 벽 한 곳만 하얗게 타지 않게 방 쪽으로 내고 조금 낮춘다
			lamp.position += Vector3(0, -0.12, 0.38)
			lamp.light_energy = 1.15
			lamp.omni_attenuation = 0.9
			lamp.light_color = Color(0.88, 0.96, 0.94)


## 집 안쪽 벽의 뿌연 창. 밖이 골목이나 옆 건물이라 희미하게만 밝다.
func _windows() -> void:
	var tool := SurfaceTool.new()
	tool.begin(Mesh.PRIMITIVE_TRIANGLES)
	for pane: Array in data.panes:
		for i: int in [0, 1, 2, 0, 2, 3]:
			tool.add_vertex(_v(pane[i]))
	var material := StandardMaterial3D.new()
	material.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	material.albedo_color = Color(0.17, 0.20, 0.21)
	material.cull_mode = BaseMaterial3D.CULL_DISABLED
	var node := MeshInstance3D.new()
	node.mesh = tool.commit()
	node.material_override = material
	node.name = "Panes"
	add_child(node)


## 그 자리가 건물 안이면 1, 문 밖으로 멀어질수록 0
func depth(at: Vector3) -> float:
	var best := FADE
	var flat := Vector2(at.x, at.z)
	for room in rooms:
		var up := maxf(maxf(room.low - at.y, at.y - room.high), 0.0)
		if up >= best:
			continue
		var side := 0.0
		if not Geometry2D.is_point_in_polygon(flat, room.poly):
			side = INF
			for i: int in room.poly.size():
				side = minf(side, flat.distance_to(Geometry2D.get_closest_point_to_segment(flat, room.poly[i - 1], room.poly[i])))
		best = minf(best, maxf(up, side))
	return 1.0 - best / FADE


## 방이나 계단실 한 층의 벽, 바닥, 천장
func _part(parent: Node3D, number: int) -> void:
	var part: Dictionary = parts[number]
	var pieces := {}
	var base := values[int(part.start) * 4 + 1] - values[int(part.start) * 4 + 3]
	var level := int(part.home) >= 0  # 바닥이 평평한 방은 높이를 점마다 적지 않아 버퍼를 아낀다(엔진 한도 262,144개)
	for i in range(int(part.start), int(part.start) + int(part.count), 3):
		var p: Array[Vector3] = []
		var heights: Array[Vector2] = []
		for j: int in [0, 2, 1]:  # Godot은 시계 방향이 앞면
			var o := (i + j) * 4
			p.append(Vector3(values[o], values[o + 1], values[o + 2]))
			heights.append(Vector2(values[o + 3], 0))
			level = level and absf(values[o + 1] - values[o + 3] - base) < 0.002
		var middle := (p[0] + p[1] + p[2]) / 3.0
		var key := Vector2i(floori(middle.x / PIECE), floori(middle.z / PIECE))
		if key not in pieces:
			pieces[key] = [PackedVector3Array(), PackedVector3Array(), PackedVector2Array()]
		var normal := (p[2] - p[0]).cross(p[1] - p[0]).normalized()
		for j in 3:
			pieces[key][0].append(p[j])
			pieces[key][1].append(normal)
			pieces[key][2].append(heights[j])
	var home := int(part.home)
	var key_of: String = part.id if home < 0 else str(home)
	var look := key_of + (" %.2f" % base if level else "")
	if look not in materials:
		var made := ShaderMaterial.new()
		made.shader = load("res://interior/room.gdshader")
		Surfaces.fill(made)
		_finish(made, hash(key_of), data.paint[part.id] if home < 0 else data.homes[home].paint, "stairs" if home < 0 else uses.get(home, "home"))
		if level:
			made.set_shader_parameter("level", true)
			made.set_shader_parameter("base", base)
		materials[look] = made
	var layer := 1 << (2 + int(part.level) % 3)
	for key: Vector2i in pieces:
		var arrays := []
		arrays.resize(Mesh.ARRAY_MAX)
		arrays[Mesh.ARRAY_VERTEX] = pieces[key][0]
		arrays[Mesh.ARRAY_NORMAL] = pieces[key][1]
		if not level:
			arrays[Mesh.ARRAY_TEX_UV2] = pieces[key][2]
		var mesh := ArrayMesh.new()
		mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
		var node := MeshInstance3D.new()
		node.mesh = mesh
		node.material_override = materials[look]
		node.layers = layer if home >= 0 else 1 | layer << 3
		node.visibility_range_end = SIGHT
		parent.add_child(node)


## 집 번호마다의 쓰임새. 보행 길에 적힌 것(R001이 0번 집)을 읽는다.
func _uses() -> Dictionary:
	const USES := {"치과": "dentist", "진료소": "dentist", "만두": "food", "어묵": "food", "국수": "food", "소시지": "food", "돼지구이": "food", "식당": "food", "사탕": "candy", "빵": "candy", "이발소": "barber",
			"가게": "shop", "한약방": "shop", "부동산": "home", "학교": "home", "집": "home", "마작": "home"}
	var uses := {}
	for route: Dictionary in JSON.parse_string(FileAccess.get_file_as_string("res://data/route.json")).routes:
		if route.kind == "home":
			uses[int(route.id.substr(1)) - 1] = USES.get(route.use, "workshop")
	return uses


## 방 하나의 벽, 바닥, 천장 재질. 작업장과 치과는 그곳을 찍은 사진을 따르고, 살림집과 계단실은 추정이다.
func _finish(material: ShaderMaterial, number: int, paint: Array, use: String) -> void:
	var dice := RandomNumberGenerator.new()
	dice.seed = number
	var look := {"upper": Vector3(paint[0][0], paint[0][1], paint[0][2]), "lower": Vector3(paint[1][0], paint[1][1], paint[1][2]), "band": float(paint[2]), "seed": dice.randf() * 40.0, "wear": dice.randf_range(0.25, 1.0)}
	match use:
		"dentist":  # GW19655: 분홍 잔타일, 뿜칠 천장, 자주색 바닥
			look.merge({"wall_high": Surfaces.PAINT, "wall_low": Surfaces.TILE_PINK, "band": 1.45, "ceiling": Surfaces.STIPPLE, "ground": Surfaces.DOTS, "wear": 0.0}, true)
		"food":  # fl_29e947bf: 꽃무늬 타일과 돌무늬 판, 모자이크 바닥
			look.merge({"wall_high": Surfaces.PAINT, "wall_low": Surfaces.TILE_FLOWER, "band": [1.8, 2.25, 2.4][dice.randi() % 3], "wall_side": Surfaces.MARBLE, "ground": Surfaces.MOSAIC, "wear": dice.randf_range(0.0, 0.35)}, true)
		"candy":  # fl_cba328dd: 물때가 흐른 흰 벽, 널판 칸막이, 때에 덮인 잔타일
			look.merge({"wall_high": Surfaces.DRIP, "band": 0.0, "wall_side": Surfaces.BOARDS, "ground": Surfaces.SMALL, "soot": 1.0}, true)
		"workshop":
			look.merge({"wall_high": [Surfaces.LIMEWASH, Surfaces.RENDER, Surfaces.DRIP][dice.randi() % 3], "band": 0.0, "ground": Surfaces.WORN, "soot": 0.55}, true)
		"barber":
			look.merge({"wall_low": [Surfaces.TILE_WHITE, Surfaces.TILE_PINK, Surfaces.PAINT][dice.randi() % 3], "band": 1.3, "ground": [Surfaces.MOSAIC, Surfaces.DOTS][dice.randi() % 2], "wear": dice.randf_range(0.0, 0.4)}, true)
		"shop":
			look.merge({"wall_high": [Surfaces.DRIP, Surfaces.PAINT][dice.randi() % 2], "wall_side": [Surfaces.BOARDS, -1][dice.randi() % 2], "ground": [Surfaces.SMALL, Surfaces.WORN, Surfaces.MOSAIC][dice.randi() % 3], "soot": 0.3}, true)
		"stairs":
			var kind := dice.randf()
			if kind > 0.55:
				look.merge({"wall_high": Surfaces.LIMEWASH if kind > 0.8 else Surfaces.DRIP}, true)
				if kind > 0.9:
					look.band = 0.0
			look.merge({"ground": Surfaces.WORN})
		_:
			var kind := dice.randf()
			if kind < 0.25:
				look.wall_side = Surfaces.BOARDS
			elif kind < 0.45:
				look.wall_high = Surfaces.DRIP
			elif kind < 0.55:
				look.wall_high = Surfaces.LIMEWASH
			look.ground = [[Surfaces.WORN], [Surfaces.MOSAIC, Surfaces.SMALL], [Surfaces.DOTS, Surfaces.WORN]][int(paint[3])][dice.randi() % (1 if int(paint[3]) == 0 else 2)]
			look.wear = dice.randf_range(0.0, 0.8)
			look.ceiling = [Surfaces.SLAB, Surfaces.SLAB, Surfaces.PAINT, Surfaces.STIPPLE][dice.randi() % 4]
	for key: String in look:
		material.set_shader_parameter(key, look[key])


func _v(p: Array) -> Vector3:
	return Vector3(p[0], p[1], p[2])
