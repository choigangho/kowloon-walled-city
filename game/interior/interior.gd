class_name Interior
extends Node3D
## 계단실과 위층 복도. 면은 tools/graybox/plan.py, 물건은 tools/interior/build.py 가 만든다.

const FADE := 1.2  # 문턱을 넘으며 안쪽 밝기로 바뀌는 거리
const PIECE := 1.5  # 조명이 닿는 수를 줄이려고 면을 이 크기로 나눈다

const SIGHT := 32.0  # 벽에 둘러싸여 이보다 멀리서는 보이지 않는다
const BLOCK := Vector3(12.0, 13.5, 12.0)  # 한 번에 만들고 치우는 덩어리
const AHEAD := 44.0  # 보이기 전에 미리 만드는 거리. 물건의 크기만큼 여유를 둔다
const BEHIND := 52.0  # 이보다 멀어지면 치운다
const SLICE := 3000  # 걷는 동안 한 프레임에 세우고 치우는 데 쓰는 시간(마이크로초)
const SWEEP := 1500  # 세울 것이 밀려도 치우는 데는 이만큼 쓴다. 치우지 못하면 메모리가 계속 는다
static var WORKERS := maxi(1, OS.get_processor_count() / 2)  # 한꺼번에 계산하는 덩어리 수. 스레드를 다 쓰면 엔진이 화면을 그리려고 기다린다
const HURRY := 8000  # 곧 보일 것이 밀려 있을 때. 한꺼번에 세워 멈칫하는 것보다 낫다

var data: Dictionary
var rooms: Array[Dictionary] = []
var values: PackedFloat32Array
var parts: Array = []
var uses := {}
var materials := {}  # 집마다, 계단실은 건물마다 하나씩
var scenes := {}  # 치운 물건을 다시 놓을 때 파일을 또 읽지 않게 들고 있는다
var blocks := {}  # 자리마다 {bounds, jobs, node, task, made, next}. jobs는 [미리 계산, 세우기]. 다른 스레드가 made에 점과 면을 계산해 두고, 본 스레드가 next부터 조금씩 세운다
var queue: Array[Vector3i] = []
var running: Array[Dictionary] = []  # 계산 중인 덩어리
var trash: Array[Node] = []  # 치우는 중인 덩어리
var checked := Vector3.INF
var close: Array[Dictionary] = []  # listed 둘레의 방. 매 프레임 수천 곳을 훑지 않게 추려 둔다
var listed := Vector3.INF
var cells := {}  # 칸마다의 방
var levels := {}  # 높이(5cm 단위)마다의 층


func _ready() -> void:
	data = JSON.parse_string(FileAccess.get_file_as_string("res://data/interior.json"))
	for room: Dictionary in data.rooms:
		var points := PackedVector2Array()
		for p: Array in room.poly:
			points.append(Vector2(p[0], p[1]))
		var box := AABB(Vector3(points[0].x, room.low, points[0].y), Vector3(0, room.high - room.low, 0))
		for p in points:
			box = box.expand(Vector3(p.x, room.low, p.y))
		rooms.append({"poly": points, "low": float(room.low), "high": float(room.high), "box": box, "id": rooms.size()})
		var key := Vector3i((box.get_center() / BLOCK).floor())
		if key not in cells:
			cells[key] = []
		cells[key].append(rooms[-1])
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
			_plan(box, _shape.bind(i), _part.bind(i))
	for item: Dictionary in data.props:
		_plan(AABB(_v(item.at), Vector3.ZERO), Callable(), _prop.bind(item))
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
			_plan(wires[key].box, _strands.bind(wires[key].list), _wires)
	_windows()
	if bare:
		for block: Dictionary in blocks.values():
			for job: Array in block.jobs:
				job[1].call(self, null)


## 걷는 곳 둘레만 만들어 둔다. 성채 전체를 한꺼번에 두면 메모리를 몇 GB 더 쓴다.
func _process(_delta: float) -> void:
	var camera := get_viewport().get_camera_3d()
	if camera == null or DisplayServer.get_name() == "headless":
		return
	var at := camera.global_position
	if at.distance_to(checked) > 1.0:
		var jumped := at.distance_to(checked) > 10.0
		var sure := AHEAD if jumped else SIGHT + 1.0  # 처음이거나 자리를 건너뛰면 둘레를 다 만들고 시작한다
		checked = at
		queue.clear()
		var near: Array[Vector3i] = []  # 기다리지 않고 바로 보일 곳
		for key: Vector3i in blocks:
			var block: Dictionary = blocks[key]
			var away := _away(block.bounds, at)
			if away > BEHIND:
				_clear(block)
			elif away < AHEAD or block.node:
				if block.node == null:
					block.node = Node3D.new()
					add_child(block.node)
				if block.next < block.jobs.size():
					if away < sure:
						near.append(key)
					else:
						queue.append(key)
		if jumped:
			for node in trash:
				node.free()
			trash.clear()
			for key in near:
				_start(blocks[key])
		for key in near:
			_stand(blocks[key], INF)
		queue.sort_custom(func(a: Vector3i, b: Vector3i) -> bool: return _away(blocks[a].bounds, at) > _away(blocks[b].bounds, at))  # 가까운 것이 끝에
	var hurry := queue and _away(blocks[queue[-1]].bounds, at) < AHEAD - 4.0
	var until: float = Time.get_ticks_usec() + (HURRY if hurry else SLICE)
	running = running.filter(func(block: Dictionary) -> bool: return block.task >= 0 and not WorkerThreadPool.is_task_completed(block.task))
	for i in range(queue.size() - 1, -1, -1):
		if running.size() >= WORKERS:
			break
		_start(blocks[queue[i]])
	for i in range(queue.size() - 1, -1, -1):
		if Time.get_ticks_usec() > until:
			break
		if _stand(blocks[queue[i]], until):
			queue.remove_at(i)
	until = maxf(until, Time.get_ticks_usec() + SWEEP)
	while trash and Time.get_ticks_usec() < until:
		var last: Node = trash[-1]
		if last.get_child_count():
			last.get_child(-1).free()
		else:
			last.free()
			trash.pop_back()


func _exit_tree() -> void:
	for block: Dictionary in blocks.values():
		if block.task >= 0:
			WorkerThreadPool.wait_for_task_completion(block.task)


static func _away(box: AABB, at: Vector3) -> float:
	return at.distance_to(at.clamp(box.position, box.end))


## 상자의 가운데가 속한 덩어리에 만들 일을 적어 둔다.
func _plan(box: AABB, ready: Callable, job: Callable) -> void:
	var key := Vector3i((box.get_center() / BLOCK).floor())
	if key not in blocks:
		blocks[key] = {"bounds": box, "jobs": [], "node": null, "task": -1, "made": [], "next": 0}
	blocks[key].bounds = blocks[key].bounds.merge(box)
	blocks[key].jobs.append([ready, job])


func _group(wires: Dictionary, box: AABB, wire: Array) -> void:
	var key := Vector3i((box.get_center() / BLOCK).floor())
	if key not in wires:
		wires[key] = {"box": box, "list": []}
	wires[key].box = wires[key].box.merge(box)
	wires[key].list.append(wire)


func _start(block: Dictionary) -> void:
	if block.task < 0 and block.made.is_empty():
		block.task = WorkerThreadPool.add_task(_make.bind(block), true)  # 낮은 순위는 스레드 하나만 써서 걸음을 못 따라간다
		running.append(block)


## 다른 스레드에서 돈다. 배열만 계산하고 노드와 메시는 만지지 않는다.
func _make(block: Dictionary) -> void:
	block.made = block.jobs.map(func(job: Array) -> Variant: return job[0].call() if job[0].is_valid() else null)


## 계산이 끝난 물건을 until까지 세운다. 다 세우면 true.
func _stand(block: Dictionary, until: float) -> bool:
	if block.task < 0 and block.made.is_empty():
		if until < INF:
			return false
		_make(block)
	if block.task >= 0:
		if until < INF and not WorkerThreadPool.is_task_completed(block.task):
			return false
		WorkerThreadPool.wait_for_task_completion(block.task)
		block.task = -1
	while block.next < block.jobs.size():
		if block.jobs[block.next][1].call(block.node, block.made[block.next]):  # 아직 남은 일
			if Time.get_ticks_usec() > until:
				break
			continue
		block.made[block.next] = null
		block.next += 1
		if Time.get_ticks_usec() > until:
			break
	return block.next == block.jobs.size()


func _clear(block: Dictionary) -> void:
	if block.node == null or block.task >= 0 and not WorkerThreadPool.is_task_completed(block.task):
		return
	if block.task >= 0:
		WorkerThreadPool.wait_for_task_completion(block.task)
		block.task = -1
	block.made = []
	block.next = 0
	block.node.visible = false
	trash.append(block.node)
	block.node = null


func _prop(parent: Node3D, _made: Variant, item: Dictionary) -> void:
	var node := PropKit.place(parent, item.prop, _v(item.at), item.yaw)
	if item.has("home"):
		_belong(node, 1 << (2 + int(data.homes[int(item.home)].level) % 3))
	else:  # 복도와 계단실의 등은 같은 층의 집만 비추고, 물건도 같은 층만 비춘다. 위아래 층이나 골목의 등까지 닿으면 한도 8개를 넘어 가까운 등이 빠진다
		var level := _floor(_v(item.at))
		for mesh: MeshInstance3D in node.find_children("*", "MeshInstance3D", true, false):
			mesh.layers = 1 << (8 + level % 3)
		for lamp: OmniLight3D in node.find_children("*", "OmniLight3D", true, false):
			lamp.light_cull_mask = 1 | 7 << 5 | 1 << (2 + level % 3) | 1 << (8 + level % 3)
	for lamp: OmniLight3D in node.find_children("*", "OmniLight3D", true, false):
		lamp.omni_range = minf(lamp.omni_range, 4.0 if lamp.light_cull_mask & 1 == 0 else 5.0)
		lamp.distance_fade_enabled = true
		lamp.distance_fade_begin = 16.0
		lamp.distance_fade_shadow = 14.0
		lamp.distance_fade_length = 4.0
	for mesh: MeshInstance3D in node.find_children("*", "MeshInstance3D", true, false):
		mesh.visibility_range_end = SIGHT
		if item.prop.begins_with("lamp_") and PropKit.LAMPS[item.prop][0].z == 0:  # 천장 등: 소켓과 갓이 천장에 둥근 그림자를 크게 만들지 않게
			mesh.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF


## 전선과 관의 점과 면
func _strands(list: Array) -> Array:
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
	return [PropKit.bundle(cables), PropKit.bundle(hoses)]


## 부를 때마다 메시 하나씩 세운다. 한 덩어리를 한꺼번에 세우면 0.05초 넘게 멈춘다. 남았으면 true.
func _wires(parent: Node3D, made: Array) -> bool:
	for i in 2:
		if made[i]:
			PropKit.strand_mesh(parent, made[i].pop_back(), 0.4).visibility_range_end = SIGHT
			break
	return not (made[0].is_empty() and made[1].is_empty())


## 골목까지 비추는 복도와 계단실의 등. 아직 만들지 않은 곳도 넣는다.
func lamps() -> Array[Array]:
	var list: Array[Array] = []
	for item: Dictionary in data.props:
		if item.prop.begins_with("lamp_") and not item.has("home"):
			list.append([_v(item.at), 5.5])
	return list


## 둘레의 방
func around(at: Vector3, reach: float) -> Array[Dictionary]:
	var list: Array[Dictionary] = []
	var low := Vector3i(((at - Vector3.ONE * (reach + 6.0)) / BLOCK).floor())  # 방의 가운데가 옆 칸에 있을 수 있다
	var top := Vector3i(((at + Vector3.ONE * (reach + 6.0)) / BLOCK).floor())
	for x in range(low.x, top.x + 1):
		for y in range(low.y, top.y + 1):
			for z in range(low.z, top.z + 1):
				for room: Dictionary in cells.get(Vector3i(x, y, z), []):
					if _away(room.box, at) < reach:
						list.append(room)
	return list


## 그 자리의 방이 속한 층. 천장의 등은 높이만 보면 옆 건물의 위층으로 잘못 읽힌다
func _floor(at: Vector3) -> int:
	for room in around(at, 0.3):
		if Geometry2D.is_point_in_polygon(Vector2(at.x, at.z), room.poly):
			return _level(room.low + 0.1)
	return _level(at.y)


## 높이가 속한 층
func _level(height: float) -> int:
	var key := roundi(height * 20.0)
	if key in levels:
		return levels[key]
	var best := 0
	var gap := INF
	for home: Dictionary in data.homes:
		var up := height - float(home.z)
		if up > -0.3 and up < gap:
			gap = up
			best = int(home.level)
	levels[key] = best
	return best


## 오래 쓴 형광등의 흰빛. 상표와 나이에 따라 푸르거나 누렇거나 푸르스름하다(추정).
const TUBES: Array[Color] = [Color(0.88, 0.96, 0.94), Color(0.82, 0.93, 1.0), Color(1.0, 0.95, 0.84), Color(0.90, 1.0, 0.88)]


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
			lamp.light_color = TUBES[int(absf(node.position.x * 7.0 + node.position.z * 13.0)) % TUBES.size()]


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
	if at.distance_to(listed) > 2.0:
		listed = at
		close = rooms.filter(func(room: Dictionary) -> bool: return _away(room.box, at) < FADE + 2.0)
	for room in close:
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


## 방이나 계단실 한 층의 벽, 바닥, 천장의 점과 면: [칸마다의 메시 자료, 바닥이 평평한지, 바닥 높이]
func _shape(number: int) -> Array:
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
	var meshes := []
	for piece: Array in pieces.values():
		var arrays := []
		arrays.resize(Mesh.ARRAY_MAX)
		arrays[Mesh.ARRAY_VERTEX] = piece[0]
		arrays[Mesh.ARRAY_NORMAL] = piece[1]
		if not level:
			arrays[Mesh.ARRAY_TEX_UV2] = piece[2]
		meshes.append(arrays)
	return [meshes, level, base]


## 부를 때마다 벽 조각 하나씩 세운다. 남았으면 true.
func _part(parent: Node3D, shape: Array, number: int) -> bool:
	var part: Dictionary = parts[number]
	var level: bool = shape[1]
	var base: float = shape[2]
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
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, shape[0].pop_back())
	var node := MeshInstance3D.new()
	node.mesh = mesh
	node.material_override = materials[look]
	node.layers = layer if home >= 0 else 1 | layer << 3 | Look.SUNLIT
	node.visibility_range_end = SIGHT
	parent.add_child(node)
	return not shape[0].is_empty()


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
