class_name Look
extends Node
## 화면의 느낌: 해상도, 비침 상자, 등 둘레의 뿌연 공기, 먼지, 햇빛. 값은 기준 골목에서 맞춘 것이고 docs/look.md에 적혀 있다.

const LINES := 480  # 3D를 그리는 세로 줄 수. 창 크기로 늘려 보여 준다
const HIDDEN := 1 << 15  # 비침 상자에는 찍히지 않는 것(뿌연 공기, 먼지, 햇빛)의 층
const SUNLIT := 1 << 16  # 햇빛이 닿아 햇빛 그림자를 만드는 것의 층
const SHELL := 1 << 7  # 건물 껍데기의 충돌 층. 햇빛이 막히는지 이것만 보고 정한다
const AIR := 0.007  # 등 둘레 공기가 뿌연 정도

# 비침 상자. 둘레를 한 번 찍어 두고 비침과 되튄 빛에 함께 쓴다.
const REACH := 26.0  # 골목에서 상자를 두는 거리
const ROOM := 9.0  # 건물 안에서 상자를 두는 거리
const MOST := 48  # 한꺼번에 두는 상자. 엔진이 담는 수(64)보다 적어야 다시 찍지 않는다
const STRENGTH := [2.6, 0.8]  # 골목, 건물 안. 밝은 방에서 세면 소품이 허옇게 뜬다
const TAKES := 16  # 상자 하나를 찍는 데 걸리는 프레임(여섯 면과 흐린 단계)
const FAINT := 1000.0  # 번지는 폭이 이만큼 넓으면 아무 데도 비치지 않는다. 다 찍힐 때까지 이렇게 숨긴다
const RISE := 0.6  # 다 찍힌 상자가 나타나는 시간(초)

const RAYS := 32  # 햇빛 드는 곳이 보이는지 살피는 방향의 수
const FAR := 70.0

var sun: DirectionalLight3D
var attributes := CameraAttributesPractical.new()
var interior: Interior
var spots: Array[Dictionary] = []  # 골목에서 상자를 둘 자리 {at, turn, size}
var boxes := {}  # 자리마다 {node, state, count, blend}. state는 기다림, 찍는 중, 나타남
var checked := Vector3.INF
var looked := Vector3.INF
var ray := 0
var turn := 0  # 다음에 살필 상자
var dark := 0  # 햇빛 드는 곳을 못 본 채 살핀 방향의 수
var inside := 0.0
var power := 0.0  # 뿌연 공기의 세기
var sheet := ColorRect.new()  # 마무리 셰이더를 거는 판
var sorting := false  # 햇빛 그림자를 만들 것을 고르는 중인지
var pace := 2000  # 한 프레임에 고르기에 쓰는 시간(마이크로초)
var until := 0  # 이번 프레임에 고르기를 멈출 때
var shine := 1.0  # 햇빛의 세기

static var _halos := {}  # 빛깔마다의 재질
static var _dust: ArrayMesh
static var _ball: SphereMesh
static var _seen := {}

enum { WAITING, TAKING, SHOWN }


func _ready() -> void:
	if DisplayServer.get_name() == "headless":
		set_process(false)
		set_physics_process(false)
		return
	_resize()
	get_viewport().size_changed.connect(_resize)
	get_viewport().use_debanding = true
	attributes.exposure_multiplier = 2.0  # 어두운 곳의 단계가 띠로 보이지 않게 밝게 그린다.
	attributes.dof_blur_far_distance = 9.0
	attributes.dof_blur_far_transition = 14.0
	var layer := CanvasLayer.new()
	layer.layer = -1
	sheet.set_anchors_preset(Control.PRESET_FULL_RECT)
	sheet.mouse_filter = Control.MOUSE_FILTER_IGNORE
	sheet.material = ShaderMaterial.new()
	sheet.material.shader = load("res://look/post.gdshader")
	sheet.material.set_shader_parameter("lines", float(LINES))
	layer.add_child(sheet)
	add_child(layer)


func _resize() -> void:
	get_viewport().scaling_3d_scale = minf(1.0, float(LINES) / get_viewport().get_visible_rect().size.y)


## 골목 가운데 선 위의 자리. ground는 그 둘레의 땅 높이
func lane(a: Vector2, b: Vector2, ground: Callable) -> void:
	var count := maxi(1, roundi(a.distance_to(b) / 3.6))
	for i in count:
		var at := a.lerp(b, (i + 0.5) / count)
		var middle := Vector3(at.x, ground.call(at) + 2.3, at.y)
		if spots.any(func(s: Dictionary) -> bool: return middle.distance_to(s.at) < 1.6):
			continue
		spots.append({"at": middle, "turn": atan2(b.x - a.x, b.y - a.y), "size": Vector3(3.4, 5.6, a.distance_to(b) / count + 2.4), "from": Vector3(0, -0.7, 0), "blend": 1.0, "power": STRENGTH[0]})


## 매 프레임 골목과 건물 안의 정도를 받는다.
func mood(depth: float, room: float) -> void:
	inside = depth
	if not is_processing():  # 화면 없이 도는 검사
		return
	var blur := depth * (1.0 - shine)  # 거리나 옥상이 내다보이는 곳은 흐리지 않는다
	attributes.dof_blur_far_enabled = blur > 0.0
	attributes.dof_blur_amount = 0.05 * blur
	sheet.material.set_shader_parameter("cool", 1.0 - room)
	var now := AIR * depth * (1.0 - room)  # 방 안에서는 벽 너머 골목의 등이 비쳐 보이지 않게
	if now != power:
		power = now
		for material: ShaderMaterial in _halos.values():
			material.set_shader_parameter("power", power)


func _process(delta: float) -> void:
	var camera := get_viewport().get_camera_3d()
	if camera == null:
		return
	var at := camera.global_position
	if at.distance_to(checked) > 1.0:
		checked = at
		_choose(at)
	_take(camera, delta)
	var want := 1.0 if inside < 1.0 or dark < RAYS else 0.0
	shine = move_toward(shine, want, delta / 0.6)
	if sun.light_energy != 1.35 * shine:
		sun.light_energy = 1.35 * shine
		sun.visible = shine > 0.0


## 지금 보이는 상자가 모두 찍혀 나타났는지. 화면을 찍는 검사가 기다린다.
func settled(camera: Camera3D) -> bool:
	return not sorting and boxes.values().all(func(box: Dictionary) -> bool: return box.rise >= 1.0 or not box.seen or not _visible(camera, box.node))


# ---- 비침 상자

func _choose(at: Vector3) -> void:
	var near := []  # [거리, 이름, 자리]
	for i in spots.size() if inside > 0.0 else 0:
		var away: float = at.distance_to(spots[i].at)
		if away < REACH:
			near.append([away, i, spots[i]])
	for room: Dictionary in interior.around(at, ROOM) if inside > 0.0 else []:
		if not room.has("spots"):
			room.spots = _room(room)
		for i in room.spots.size():
			near.append([at.distance_to(room.spots[i].at), "%d.%d" % [room.id, i], room.spots[i]])
	near.sort_custom(func(a: Array, b: Array) -> bool: return a[0] < b[0])
	var keep := {}
	for one: Array in near.slice(0, MOST):
		keep[one[1]] = true
		if one[1] not in boxes:
			boxes[one[1]] = _box(one[2])
			boxes[one[1]].seen = _clear(at, one[2].at)
	for key: Variant in boxes.keys():
		if key not in keep:
			boxes[key].node.queue_free()
			boxes.erase(key)


func _box(spot: Dictionary) -> Dictionary:
	var node := ReflectionProbe.new()
	node.visible = false
	node.position = spot.at
	node.rotation.y = spot.turn
	node.size = spot.size
	node.origin_offset = spot.from
	node.box_projection = true
	node.interior = true
	node.ambient_mode = ReflectionProbe.AMBIENT_ENVIRONMENT
	node.intensity = spot.power
	node.max_distance = 14.0
	node.cull_mask = 0xFFFFF & ~HIDDEN
	node.update_mode = ReflectionProbe.UPDATE_ONCE
	node.blend_distance = FAINT
	add_child(node)
	return {"node": node, "state": WAITING, "count": 0, "rise": 0.0, "blend": spot.blend}


## 상자는 화면에 들어와야 찍히고, 한 프레임에 한 면씩만 찍힌다. 찍는 동안은 쓰레기 값이 비치므로 가까운 것부터 하나씩 숨긴 채 찍는다.
func _take(camera: Camera3D, delta: float) -> void:
	var busy: Dictionary
	var next: Dictionary
	var best := INF
	for box: Dictionary in boxes.values():
		if box.state == SHOWN:
			if box.rise < 1.0:
				var t := minf(1.0, delta / RISE + box.rise)
				box.rise = t
				box.node.blend_distance = box.blend / maxf(t, 0.01)  # 비치는 정도는 폭의 제곱에 반비례한다
			continue
		if not _visible(camera, box.node):
			continue
		if box.state == TAKING:
			busy = box
		else:
			var away: float = camera.global_position.distance_to(box.node.position) + (0.0 if box.seen else 100.0)  # 벽 뒤의 것은 나중에
			if away < best:
				best = away
				next = box
	if busy:
		busy.count += 1
		if busy.count >= TAKES:
			busy.state = SHOWN
	elif next:
		next.state = TAKING
		next.node.visible = true


func _clear(from: Vector3, to: Vector3) -> bool:
	return sun.get_world_3d().direct_space_state.intersect_ray(PhysicsRayQueryParameters3D.create(from, to)).is_empty()


func _visible(camera: Camera3D, node: ReflectionProbe) -> bool:
	var half := node.size / 2.0
	for plane in camera.get_frustum():
		var normal := node.global_basis.inverse() * plane.normal
		if plane.distance_to(node.global_position) > half.dot(normal.abs()):
			return false
	return true


## 방 하나에 둘 상자. 긴 복도는 5m쯤씩 나누고, 사진기는 벽에서 가장 먼 곳에 둔다.
func _room(room: Dictionary) -> Array[Dictionary]:
	var poly: PackedVector2Array = room.poly
	var along := Vector2.RIGHT
	var longest := 0.0
	for i in poly.size():
		var edge := poly[i] - poly[i - 1]
		if edge.length() > longest:
			longest = edge.length()
			along = edge.normalized()
	var turn := Transform2D(along.angle(), Vector2.ZERO)
	var flat := turn.affine_inverse() * poly
	var whole := _frame(flat)
	var count := maxi(1, ceili(whole.size.x / 6.0))
	var list: Array[Dictionary] = []
	for i in count:
		var cut := Rect2(whole.position + Vector2(whole.size.x * i / count, 0), Vector2(whole.size.x / count, whole.size.y))
		var corners := PackedVector2Array([cut.position, cut.position + Vector2(cut.size.x, 0), cut.end, cut.position + Vector2(0, cut.size.y)])
		for piece in Geometry2D.intersect_polygons(flat, corners):
			var area := _frame(piece)
			var best := Vector2.INF
			var room_left := 0.15  # 벽에 붙은 자리는 쓰지 않는다
			for u in range(1, 8):
				for v in range(1, 8):
					var p := area.position + area.size * Vector2(u, v) / 8.0
					if not Geometry2D.is_point_in_polygon(p, piece):
						continue
					var gap := INF
					for k in piece.size():
						gap = minf(gap, p.distance_to(Geometry2D.get_closest_point_to_segment(p, piece[k - 1], piece[k])))
					if gap > room_left + 0.01:
						room_left = gap
						best = p
			if best == Vector2.INF:
				continue
			var middle := turn * area.get_center()
			var high: float = room.high - room.low
			var center := Vector3(middle.x, (room.low + room.high) / 2.0, middle.y)
			var lens := turn * best
			var yaw := -along.angle()
			var from := Basis(Vector3.UP, yaw).inverse() * Vector3(lens.x - middle.x, 0.1 * high, lens.y - middle.y)
			list.append({"at": center, "turn": yaw, "size": Vector3(area.size.x, high, area.size.y) + Vector3.ONE * 0.4, "from": from, "blend": 0.2, "power": STRENGTH[1]})
	return list


func _frame(poly: PackedVector2Array) -> Rect2:
	var box := Rect2(poly[0], Vector2.ZERO)
	for p in poly:
		box = box.expand(p)
	return box


# ---- 햇빛

## 골목 안에서는 햇빛이 거의 들지 않는데 그림자를 매 프레임 다시 그린다. 햇빛 드는 곳이 하나도 보이지 않으면 끈다.
func _physics_process(_delta: float) -> void:
	var camera := get_viewport().get_camera_3d()
	if camera and boxes:
		turn = (turn + 1) % boxes.size()
		var box: Dictionary = boxes.values()[turn]
		box.seen = box.seen or _clear(camera.global_position, box.node.position)
	if camera == null or inside < 1.0:
		dark = 0
		return
	var at := camera.global_position
	var jumped := at.distance_to(looked) > 3.0
	looked = at
	for i in RAYS if jumped else 3:
		ray = (ray + 1) % RAYS
		dark = 0 if _sunny(at, Vector3.FORWARD.rotated(Vector3.UP, TAU * ray / RAYS)) else mini(dark + 1, RAYS)
		if jumped and dark == 0:
			break
	if jumped:
		shine = 1.0 if dark < RAYS else 0.0


## 온통 그늘에 있는 것은 햇빛 그림자를 만들어도 보이지 않으므로 뺀다. 살피기 전에는 모두 그림자를 만들고, 걸음이 멈칫하지 않게 한 프레임에 조금씩 살핀다.
func sort_casters(world: Node) -> void:
	var nodes := world.find_children("*", "GeometryInstance3D", true, false).filter(func(node: GeometryInstance3D) -> bool: return node.layers & 1 and node.cast_shadow != GeometryInstance3D.SHADOW_CASTING_SETTING_OFF)
	for node: GeometryInstance3D in nodes:
		node.layers |= SUNLIT
	sorting = true
	for node in nodes:
		if is_instance_valid(node) and not await _lit(node.global_transform * node.get_aabb()) and is_instance_valid(node):
			node.layers &= ~SUNLIT
	sorting = false


## 상자 안의 점을 0.7m쯤마다 살펴 하나라도 햇빛이 닿는지. 큰 것은 늘 닿는 것으로 본다.
func _lit(box: AABB) -> bool:
	if box.get_longest_axis_size() > 12.0:
		return true
	var steps := Vector3i((box.size / 0.7).ceil()).clampi(1, 12)
	var way := sun.global_basis.z * 250.0
	for x in range(steps.x, -1, -1):
		for y in range(steps.y, -1, -1):  # 위쪽이 햇빛을 받기 쉽다
			if Time.get_ticks_usec() > until:
				await get_tree().physics_frame
				until = Time.get_ticks_usec() + pace
			for z in steps.z + 1:
				var p := box.position + box.size * Vector3(x, y, z) / Vector3(steps)
				if sun.get_world_3d().direct_space_state.intersect_ray(PhysicsRayQueryParameters3D.create(p, p + way, SHELL)).is_empty():
					return true
	return false


func _sunny(at: Vector3, way: Vector3) -> bool:
	var space := sun.get_world_3d().direct_space_state
	var hit := space.intersect_ray(PhysicsRayQueryParameters3D.create(at, at + way * FAR))
	var far: float = at.distance_to(hit.position) - 0.1 if hit else FAR
	var away := 1.0
	while away < far:
		var p := at + way * away
		if _clear(p, p + sun.global_basis.z * 250.0):
			return true
		away += 2.0
	return false


# ---- 등 둘레의 공기

## 골목의 등에 뿌연 공기와 먼지를 단다.
static func glow(lamp: OmniLight3D) -> void:
	if DisplayServer.get_name() == "headless":
		return
	if _ball == null:
		_ball = SphereMesh.new()
		_ball.radius = 3.05
		_ball.height = 6.1
		_ball.radial_segments = 24
		_ball.rings = 12
		_dust = _specks()
	var tint := Color(lamp.light_color.r * lamp.light_energy, lamp.light_color.g * lamp.light_energy, lamp.light_color.b * lamp.light_energy)
	if tint not in _halos:
		var made := ShaderMaterial.new()
		made.shader = load("res://look/halo.gdshader")
		made.set_shader_parameter("tint", Vector3(tint.r, tint.g, tint.b))
		_halos[tint] = made
	for mesh: Mesh in [_ball, _dust]:
		var node := MeshInstance3D.new()
		node.mesh = mesh
		node.layers = HIDDEN
		node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		if mesh == _ball:
			node.material_override = _halos[tint]
			node.visibility_range_end = 20.0
		else:
			node.rotation.y = lamp.global_position.x * 3.0
			node.visibility_range_end = 9.0
		lamp.add_child(node)


## 등 둘레에 떠 있는 먼지. 등에 가까울수록 밝다.
static func _specks() -> ArrayMesh:
	var dice := RandomNumberGenerator.new()
	dice.seed = 5
	var points := PackedVector3Array()
	var uvs := PackedVector2Array()
	var colors := PackedColorArray()
	for i in 160:
		var p := Vector3(dice.randfn(0.0, 0.9), dice.randfn(-0.6, 0.8), dice.randfn(0.0, 0.9))
		var lit := dice.randf_range(0.1, 0.5) / (0.4 + p.length_squared())
		for corner: Vector2 in [Vector2.ZERO, Vector2.RIGHT, Vector2.ONE, Vector2.ZERO, Vector2.ONE, Vector2.DOWN]:
			points.append(p)
			uvs.append(corner)
			colors.append(Color(minf(lit, 1.0), 0, 0))
	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = points
	arrays[Mesh.ARRAY_TEX_UV] = uvs
	arrays[Mesh.ARRAY_COLOR] = colors
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	var material := ShaderMaterial.new()
	material.shader = load("res://look/dust.gdshader")
	mesh.surface_set_material(0, material)
	return mesh


# ---- 소품

## 색만 칠한 소품 재질에 때와 잔 요철을 입힌다. 고른 색 그대로면 비침이 매끈해 플라스틱처럼 보인다.
static func weather(node: Node3D, prop: String) -> void:
	if prop in _seen or DisplayServer.get_name() == "headless":
		return
	_seen[prop] = true
	for part: MeshInstance3D in node.find_children("*", "MeshInstance3D", true, false):
		for i in part.mesh.get_surface_count():
			var material := part.mesh.surface_get_material(i) as StandardMaterial3D
			if material and material.resource_name in ["plain", "cloth"]:
				dirty(material)


static func dirty(material: StandardMaterial3D) -> void:
	if DisplayServer.get_name() == "headless":
		return
	material.detail_enabled = true
	material.detail_albedo = load("res://look/dirt.png")
	material.detail_blend_mode = BaseMaterial3D.BLEND_MODE_MUL
	material.uv1_triplanar = true
	material.uv1_scale = Vector3.ONE * 0.9
	material.roughness_texture = load("res://look/dirt_r.png")
	material.roughness_texture_channel = BaseMaterial3D.TEXTURE_CHANNEL_GREEN
	material.normal_enabled = true
	material.normal_texture = load("res://props/tex/plaster_n.jpg")
	material.normal_scale = 0.35
	material.albedo_color *= Color(1.4, 1.4, 1.4)
