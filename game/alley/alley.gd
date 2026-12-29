class_name Alley
extends Node3D
## 구역의 골목을 실제 모습으로 세운다. 데이터는 tools/alley/build.py 가 만든다.

const FLOATS := 12
const ZONES: Array[String] = ["", "_east", "_yamen", "_kwong", "_kwong2", "_north", "_north2", "_south", "_south2", "_south3", "_west", "_west2", "_east2"]  # tools/alley/build.py 가 만든 구역
const AREAS: Array[AABB] = [  # 골목 안쪽 분위기를 쓰는 범위
	AABB(Vector3(-29.0, 6.0, -26.0), Vector3(50.0, 18.0, 55.0)),
	AABB(Vector3(16.0, 6.0, -41.0), Vector3(37.5, 18.0, 79.0)),
]
const WIDE := 2.4  # 옛 관아 둘레처럼 마당이 붙은 곳은 상자 대신 골목 가운데 선에서 이만큼까지
const FADE := 4.0

var data: Dictionary
var lines: Array[PackedVector2Array] = []
var close: Array[PackedVector2Array] = []  # listed 둘레의 가운데 선 토막
var listed := Vector2.INF
var environment: Environment
var interior: Interior
var ground := AlleyFloor.new()
var look := Look.new()
var land := {}  # 벽 밑의 땅 높이. 1m 칸마다


func _ready() -> void:
	add_child(ground)
	for zone in ZONES:
		_build(zone)


func _build(zone: String) -> void:
	data = JSON.parse_string(FileAccess.get_file_as_string("res://data/alley%s.json" % zone))
	if zone not in ["", "_east"]:
		for lane: Array in data.lanes:
			var line := PackedVector2Array()
			for p: Array in lane:
				line.append(Vector2(p[0], p[1]))
			lines.append(line)
	_surfaces(zone)
	for lane: Array in data.lanes if DisplayServer.get_name() != "headless" else []:
		for i in lane.size() - 1:
			look.lane(Vector2(lane[i][0], lane[i][1]), Vector2(lane[i + 1][0], lane[i + 1][1]), _land)
	for item: Dictionary in data.props:
		_prop(item)
	for lamp: OmniLight3D in find_children("*", "OmniLight3D", true, false):  # 멀리 있는 형광등은 끈다
		lamp.distance_fade_enabled = true
		lamp.distance_fade_begin = 22.0
		lamp.distance_fade_shadow = 16.0
		lamp.distance_fade_length = 6.0
		lamp.light_cull_mask = 0xFFFFF & ~(7 << 8)  # 건물 안 복도의 물건은 빼서 등 한도를 아낀다(interior.gd)
		if not lamp.has_meta("glow"):
			lamp.set_meta("glow", true)
			Look.glow(lamp)
	for i in data.cables.size():
		var c: Array = data.cables[i]
		PropKit.cables(self, _v(c[0]), _v(c[1]), int(c[2]), c[3], c[4], i + 1)
	for wire: Array in data.get("wires", []):
		var path := PackedVector3Array()
		for p: Array in wire[1]:
			path.append(_v(p))
		for strands: Array in Wires.build(wire[0], path, wire[2], int(wire[3]), int(wire[4])):
			PropKit.strand_mesh(self, PropKit._finish(strands), 0.4)
	for i in data.hoses.size():
		var points := PackedVector3Array()
		for p: Array in data.hoses[i]:
			points.append(_v(p))
		PropKit.hose(self, points, 0.011 + 0.003 * (i % 3), [Color(0.10, 0.13, 0.11), Color(0.22, 0.22, 0.2), Color(0.07, 0.10, 0.14), Color(0.2, 0.17, 0.12)][i % 4])
	for bar: Array in data.bars:
		PropKit.hose(self, PackedVector3Array([_v(bar[0]), _v(bar[1])]), 0.017, Color(0.13, 0.085, 0.06))
	for sheet: Dictionary in data.sheets:
		_sheet(sheet)
	_occluder()


## 벽 뒤에 있는 것은 그리지 않게 한다. 골목이 좁고 굽어 있어 그릴 양이 많이 준다.
func _occluder() -> void:
	var points := PackedVector3Array()
	var order := PackedInt32Array()
	for wall: Array in data.hides:
		var first := points.size()
		for p: Array in wall:
			points.append(_v(p))
		for i: int in [0, 1, 2, 0, 2, 3]:
			order.append(first + i)
	var occluder := ArrayOccluder3D.new()
	occluder.set_arrays(points, order)
	var node := OccluderInstance3D.new()
	node.occluder = occluder
	add_child(node)


## 골목 안에서는 하늘빛을 줄이고 안개와 번짐을 켠다. 밖으로 나가면 회색 상자 조명으로 돌아간다.
func _process(_delta: float) -> void:
	var camera := get_viewport().get_camera_3d()
	if camera == null or environment == null:
		return
	var at := camera.global_position
	var gap := INF
	for area in AREAS:
		gap = minf(gap, at.distance_to(at.clamp(area.position, area.end)))
	gap = minf(gap, _lane_gap(at))
	var room := interior.depth(at)
	var inside := maxf(clampf(1.0 - gap / FADE, 0.0, 1.0), room)
	environment.ambient_light_energy = lerpf(lerpf(0.7, 0.19, inside), 0.13, room)  # 창이 없는 건물 안은 더 어둡다
	environment.fog_density = lerpf(0.0009, 0.03, inside)
	environment.fog_light_color = Color(0.68, 0.70, 0.70).lerp(Color(0.075, 0.095, 0.10), inside)  # 밖에서는 먼 건물이 뿌옇게 보인다
	environment.glow_intensity = lerpf(0.0, 0.9, inside)
	environment.ambient_light_color = Color(0.75, 0.80, 0.88).lerp(Color(0.78, 0.78, 0.86), inside)
	environment.fog_enabled = true
	environment.glow_enabled = inside > 0.0
	environment.tonemap_exposure = lerpf(0.78, lerpf(1.6, 1.4, room), inside)
	look.mood(inside, room)


## 그 자리에 가까운 벽 밑의 땅 높이
func _land(at: Vector2) -> float:
	var best := INF
	var high := 0.0
	for x in range(-4, 5):
		for z in range(-4, 5):
			var key := Vector2i(floori(at.x) + x, floori(at.y) + z)
			var gap := at.distance_to(Vector2(key) + Vector2(0.5, 0.5))
			if gap < best and key in land:
				best = gap
				high = land[key]
	return high


func _lane_gap(at: Vector3) -> float:
	var flat := Vector2(at.x, at.z)
	if flat.distance_to(listed) > 2.0:
		listed = flat
		close.clear()
		for line in lines:
			for i in line.size() - 1:
				if flat.distance_to(Geometry2D.get_closest_point_to_segment(flat, line[i], line[i + 1])) < WIDE + FADE + 2.0:
					close.append(line.slice(i, i + 2))
	var best := INF
	for piece in close:
		best = minf(best, flat.distance_to(Geometry2D.get_closest_point_to_segment(flat, piece[0], piece[1])))
	return Vector2(maxf(0.0, best - WIDE), maxf(0.0, at.y - 24.0)).length()


func _surfaces(zone: String) -> void:
	if DisplayServer.get_name() == "headless":  # 보행 검사에는 충돌만 필요하다
		return
	var values := FileAccess.get_file_as_bytes("res://data/alley%s.bin" % zone).to_float32_array()
	var materials := {"wall": _wall(zone)}
	for i in 4:
		materials["floor_%d" % i] = _floor(zone, i)
	for part: Dictionary in data.parts:
		var count := int(part.count)
		var start := int(part.start) * FLOATS
		var points := PackedVector3Array()
		var normals := PackedVector3Array()
		var uvs := PackedVector2Array()
		var heights := PackedVector2Array()
		var colors := PackedColorArray()
		var pick := 0.0
		for i in count:
			var o := start + i * FLOATS
			points.append(Vector3(values[o], values[o + 1], values[o + 2]))
			normals.append(Vector3(values[o + 3], values[o + 4], values[o + 5]))
			uvs.append(Vector2(values[o + 6], values[o + 7]))
			colors.append(Color(values[o + 9], values[o + 10], values[o + 11]))
			if i % 6 == 0:  # 한 면은 꼭짓점 여섯 개
				if part.material == "wall":
					land[Vector2i(floori(points[i].x), floori(points[i].z))] = points[i].y - values[o + 8]
				pick = Surfaces.alley_wall(zone, Surfaces.chance(normals[i], points[i], colors[i]))
			heights.append(Vector2(values[o + 8], pick))
		var arrays := []
		arrays.resize(Mesh.ARRAY_MAX)
		arrays[Mesh.ARRAY_VERTEX] = points
		arrays[Mesh.ARRAY_NORMAL] = normals
		arrays[Mesh.ARRAY_TEX_UV] = uvs
		arrays[Mesh.ARRAY_TEX_UV2] = heights
		arrays[Mesh.ARRAY_COLOR] = colors
		var tool := SurfaceTool.new()
		tool.create_from_arrays(arrays)
		if part.material != "wall":
			tool.generate_tangents()
		tool.index()
		var node := MeshInstance3D.new()
		node.mesh = tool.commit()
		node.material_override = materials[part.material]
		if part.material == "wall":
			add_child(node)
		else:
			ground.add(node, zone, part)


func _wall(zone: String) -> ShaderMaterial:
	var material := ShaderMaterial.new()
	material.shader = load("res://alley/wall.gdshader")
	Surfaces.fill(material)
	var plan: Dictionary = Surfaces.ZONES[zone]
	material.set_shader_parameter("low_layer", plan.low[0])
	material.set_shader_parameter("low_share", plan.low[1])
	material.set_shader_parameter("tone", Vector3(plan.tone.r, plan.tone.g, plan.tone.b))
	return material


func _floor(zone: String, index: int) -> ShaderMaterial:
	var material := ShaderMaterial.new()
	material.shader = load("res://alley/floor.gdshader")
	Surfaces.fill(material)
	var plan: Dictionary = Surfaces.ZONES[zone]
	material.set_shader_parameter("main_layer", plan.floor[0])
	material.set_shader_parameter("part_layer", plan.floor[1])
	material.set_shader_parameter("part_share", plan.share)
	material.set_shader_parameter("slabs", plan.slabs)
	material.set_shader_parameter("baked", load("res://alley/floor%s_%d.jpg" % [zone, index]))
	material.set_shader_parameter("baked_n", _slim("res://alley/floor_n%s_%d.jpg" % [zone, index]))
	material.set_shader_parameter("baked_r", load("res://alley/floor_r%s_%d.jpg" % [zone, index]))
	return material


## 요철 그림은 두 색만 쓰므로 나머지를 버려 메모리를 반으로 줄인다.
func _slim(path: String) -> Texture2D:
	if DisplayServer.get_name() == "headless":
		return load(path)
	var image: Image = (load(path) as Texture2D).get_image()
	image.convert(Image.FORMAT_RG8)
	return ImageTexture.create_from_image(image)


func _prop(item: Dictionary) -> void:
	var at := _v(item.at)
	if item.prop == "crate" or item.prop == "planks":
		var holder := Node3D.new()
		holder.position = at
		holder.rotation_degrees.y = item.yaw
		add_child(holder)
		if item.prop == "crate":
			_crate(holder)
		else:
			_planks(holder)
		return
	var node := PropKit.place(self, item.prop, at, item.yaw)
	if item.prop == "gate_scissor":  # 접이문 안쪽은 불 꺼진 가게로 보이게 한다
		_box(node, Vector3(1.56, 2.14, 0.004), Vector3(0, 1.08, 0.002), _plain(Color(0.012, 0.012, 0.014)))
	if item.high:  # 머리 위 소품은 멀리서 그리지 않고 충돌도 필요 없다
		for mesh: MeshInstance3D in node.find_children("*", "MeshInstance3D", true, false):
			mesh.visibility_range_end = 60.0


## 천을 덮은 궤짝과 그 위의 붉은 통(사진 GW17592)
func _crate(holder: Node3D) -> void:
	_box(holder, Vector3(0.82, 0.62, 0.48), Vector3(0, 0.31, 0.26), _paint("wood", Color(0.7, 0.66, 0.6)))
	_cloth(holder, Vector3(0.84, 0.626, 0.5), Vector3(0, 0, 0.26))
	_solid(holder, Vector3(0.86, 1.2, 0.52), Vector3(0, 0.6, 0.26))
	var barrel: Node3D = (load("res://props/barrel_red.gltf") as PackedScene).instantiate()
	barrel.position = Vector3(0.05, 0.636, 0.27)
	holder.add_child(barrel)


## 상자 위에 덮은 천. 아랫단이 울고 길이가 들쭉날쭉하다.
func _cloth(holder: Node3D, size: Vector3, at: Vector3) -> void:
	var tool := SurfaceTool.new()
	tool.begin(Mesh.PRIMITIVE_TRIANGLES)
	var around := 64
	var rings := 9
	for r in rings:
		for i in around:
			var angle := TAU * i / around
			var edge := Vector3(clampf(cos(angle) * 1.45, -1, 1) * size.x / 2, 0, clampf(sin(angle) * 1.45, -1, 1) * size.z / 2)
			var down := maxf(0.0, (r - 3) / float(rings - 4))
			var fold := sin(angle * 9.0) * 0.5 + sin(angle * 5.0 + 1.0) * 0.5
			var out := edge.normalized() * (0.012 + 0.03 * down * (1.0 + fold))
			var length := 0.30 + 0.07 * sin(angle * 3.0 + 0.7) + 0.03 * fold
			var p := edge * minf(1.0, r / 3.0) + (out if r >= 3 else Vector3.ZERO)
			tool.set_uv(Vector2(i / float(around), down))
			tool.add_vertex(at + p + Vector3.UP * (size.y + 0.004 - down * length))
	for r in rings - 1:
		for i in around:
			var n := (i + 1) % around
			for index: int in [r * around + i, r * around + n, (r + 1) * around + i, r * around + n, (r + 1) * around + n, (r + 1) * around + i]:
				tool.add_index(index)
	tool.generate_normals()
	var node := MeshInstance3D.new()
	node.mesh = tool.commit()
	node.material_override = _plain(Color(0.50, 0.48, 0.43))
	node.material_override.cull_mode = BaseMaterial3D.CULL_DISABLED
	Look.dirty(node.material_override)
	holder.add_child(node)


## 벽에 비스듬히 기댄 판자들(사진 GW17592)
func _planks(holder: Node3D) -> void:
	var wood := _paint("wood", Color(0.62, 0.60, 0.57))
	for i in 5:
		var size := Vector3(0.2, 0.86 + 0.07 * ((i * 3) % 4), 0.022)
		var node := _box(holder, size, Vector3(-0.42 + i * 0.21, size.y * 0.45, 0.20 + 0.012 * (i % 2)), wood)
		node.rotation_degrees = Vector3(-24, 0, (i % 3 - 1) * 2.0)
	_solid(holder, Vector3(1.05, 0.9, 0.4), Vector3(0, 0.45, 0.2))


func _box(holder: Node3D, size: Vector3, at: Vector3, material: Material) -> MeshInstance3D:
	var node := MeshInstance3D.new()
	var mesh := BoxMesh.new()
	mesh.size = size
	node.mesh = mesh
	node.material_override = material
	node.position = at
	holder.add_child(node)
	return node


func _solid(holder: Node3D, size: Vector3, at: Vector3) -> void:
	var body := StaticBody3D.new()
	var shape := CollisionShape3D.new()
	var box := BoxShape3D.new()
	box.size = size
	shape.shape = box
	shape.position = at
	body.add_child(shape)
	holder.add_child(body)


func _paint(key: String, color: Color) -> StandardMaterial3D:
	var material := _plain(color)
	material.albedo_texture = load("res://props/tex/%s.jpg" % key)
	material.normal_enabled = true
	material.normal_texture = load("res://props/tex/%s_n.jpg" % key)
	return material


func _plain(color: Color) -> StandardMaterial3D:
	var material := StandardMaterial3D.new()
	material.albedo_color = color
	material.roughness = 0.9
	return material


## 머리 위에 걸친 천막. 가운데가 처지고 가장자리가 조금 운다.
func _sheet(sheet: Dictionary) -> void:
	var c: Array = sheet.corners
	var tool := SurfaceTool.new()
	tool.begin(Mesh.PRIMITIVE_TRIANGLES)
	var n := 14
	for i in n + 1:
		for k in n + 1:
			var u := float(i) / n
			var v := float(k) / n
			var p := _v(c[0]).lerp(_v(c[1]), u).lerp(_v(c[3]).lerp(_v(c[2]), u), v)
			p.y -= sheet.sag * 16.0 * u * (1.0 - u) * v * (1.0 - v) + 0.035 * sin(u * 17.0 + v * 9.0) + 0.02 * sin(v * 31.0)
			tool.set_uv(Vector2(u, v))
			tool.add_vertex(p)
	for i in n:
		for k in n:
			var a := i * (n + 1) + k
			for index: int in [a, a + 1, a + n + 1, a + 1, a + n + 2, a + n + 1]:
				tool.add_index(index)
	tool.generate_normals()
	var material := _plain(Color(sheet.color[0], sheet.color[1], sheet.color[2]))
	material.cull_mode = BaseMaterial3D.CULL_DISABLED
	Look.dirty(material)
	material.backlight_enabled = true
	material.backlight = material.albedo_color * 0.5
	var node := MeshInstance3D.new()
	node.mesh = tool.commit()
	node.material_override = material
	add_child(node)


func _v(p: Array) -> Vector3:
	return Vector3(p[0], p[1], p[2])
