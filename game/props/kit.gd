class_name PropKit
extends RefCounted
## 골목 소품을 놓고, 두 점 사이에 전선 다발과 호스를 늘어뜨린다.
## 소품 목록과 치수는 data/props.csv, props_indoor.csv, props_facade.csv, props_rooms.csv, props_south.csv, props_roof.csv, 모델은 tools/props 의 props.py, indoor.py, facade.py, rooms.py, south.py, roof.py 가 만든다.

const FOLDER := "res://props/"
## 몸이 부딪히는 소품. 벽에 얇게 붙은 것은 벽 충돌로 충분해 뺐다.
const SOLID := ["pipe_soil", "pipe_soil_branch", "pipe_bundle", "cage_balcony", "railing", "gate_slat", "gate_scissor",
	"shutter", "door_sheet", "basket_pile", "tub_blue", "barrel_red", "water_cans",
	# 실내와 옥상(data/props_indoor.csv)
	"bin_broom", "shoe_rack", "carton_stack", "bicycle", "water_yoke", "gas_cylinder", "rubbish_heap", "bed_bunk",
	"wardrobe", "tv_drawers", "kitchen_counter", "table_meal", "bench_candy", "bench_dumpling", "cold_store",
	"sack_stack", "crates_basins", "noodle_machine", "noodle_rack", "press_plastic", "boiler", "tray_rack", "dentist_chair",
	"dentist_unit", "denture_case", "counter_glass", "shop_shelves", "medicine_drawers", "barber_chair", "mahjong_table",
	"tank_steel", "tank_round", "antenna_cluster", "roof_junk", "roof_garden", "fence_mesh", "roof_seat",
	# 건물 겉면(data/props_facade.csv)
	"pipe_soil_wires", "pipe_pair_slim", "pipe_cross", "pipe_soil_mended", "gate_white", "gate_folded", "shutter_brown",
	"gate_leaf_dark", "home_door_perf", "home_door_teal", "home_door_bars", "home_door_planks", "balcony_heart",
	"balcony_arch", "balcony_tarp", "balcony_room", "balcony_slab",
	# 집, 가게, 공장 둘째 묶음(data/props_rooms.csv)
	"bed_iron", "bed_loft", "bed_board", "crib", "sofa_print", "armchair_wood", "chair_rattan", "chair_folding",
	"table_round", "table_tea", "desk_study", "sewing_treadle", "wardrobe_arch", "closet_steel", "chest_tall",
	"cabinet_glass", "cupboard_mesh", "tv_legs", "fridge_home", "washer_tub", "kitchen_slab", "kitchen_stand",
	"toilet_tank", "basin_mirror", "bathtub", "wash_tub", "altar_floor", "barber_station", "barber_chair_old",
	"hair_dryer", "dentist_chair_drill", "exam_couch", "doctor_desk", "eatery_table", "noodle_counter", "roast_window",
	"counter_wood", "drinks_cooler", "herb_jars", "bird_stand", "office_desk", "school_desk", "bench_wrap",
	"sacks_plastic", "bench_candy_long", "roast_oven", "pig_rail", "sausage_rack", "sausage_stuffer", "steamer_stack",
	"oven_brick", "dough_mixer", "press_wheel", "bench_metal", "spinning_frame", "yarn_shelf", "paper_winder",
	"paper_stack", "bench_toys", "grinder_plastic",
	# 社公街와 大井街의 가게와 공장(data/props_south.csv)
	"front_barber", "standpipe", "bench_rulers", "timber_lean", "bench_fish", "tank_hose", "candy_tins",
	# 옥상(data/props_roof.csv)
	"antenna_mast", "tank_brick", "tank_stand", "tank_drums", "poles_laundry", "poles_pile", "planter_long",
	"junk_furniture", "junk_bags", "junk_rubble"]


## 벽에 붙는 소품은 원점이 벽면이고 +Z가 골목 쪽이다. yaw는 도 단위.
static func place(parent: Node3D, prop: String, at: Vector3, yaw := 0.0) -> Node3D:
	var node: Node3D = (load(FOLDER + prop + ".gltf") as PackedScene).instantiate()
	node.position = at
	node.rotation_degrees.y = yaw
	parent.add_child(node)
	if prop in SOLID:
		_block(node)
	if prop == "lamp_tube":
		_lamp(node, Vector3(0, -0.05, 0.22), Color(0.80, 0.94, 1.0), 1.5, 6.5)
	elif prop == "lamp_tube_short":
		_lamp(node, Vector3(0, -0.05, 0.2), Color(0.80, 0.94, 1.0), 1.1, 5.0)
	elif prop == "lamp_bulb":
		_lamp(node, Vector3(0, -0.48, 0), Color(1.0, 0.70, 0.38), 0.8, 4.0)
	elif prop == "front_barber":
		_lamp(node, Vector3(-0.33, 1.95, 0.5), Color(0.88, 0.96, 1.0), 0.8, 4.0)
	return node


## 두 점 사이의 전선 다발. 굵기와 처짐을 조금씩 다르게 해 한 메시로 만든다.
static func cables(parent: Node3D, from: Vector3, to: Vector3, count: int, spread := 0.12, sag := 0.25, seed_value := 1) -> MeshInstance3D:
	return _finish(parent, cable_strands(from, to, count, spread, sag, seed_value), 0.75)


## 천장에 매단 물 호스나 관. points를 부드럽게 잇는다.
static func hose(parent: Node3D, points: PackedVector3Array, radius := 0.012, color := Color(0.20, 0.23, 0.20)) -> MeshInstance3D:
	return _finish(parent, [hose_strand(points, radius, color)], 0.4)


## 가닥은 [점, 굵기, 면 수, 색]이다.
static func cable_strands(from: Vector3, to: Vector3, count: int, spread: float, sag: float, seed_value: int) -> Array:
	var rng := RandomNumberGenerator.new()
	rng.seed = seed_value
	var out := []
	for i in count:
		var a := from + _scatter(rng, spread)
		var b := to + _scatter(rng, spread)
		var drop := sag * rng.randf_range(0.35, 1.3)
		var wander := _scatter(rng, spread * 0.8)
		var points := PackedVector3Array()
		for k in 13:
			var t := k / 12.0
			points.append(a.lerp(b, t) + Vector3.DOWN * drop * 4.0 * t * (1.0 - t) + wander * sin(t * TAU * 1.5))
		var tone := rng.randf_range(0.01, 0.035) if rng.randf() < 0.9 else rng.randf_range(0.08, 0.2)
		out.append([points, rng.randf_range(0.004, 0.013), 6, Color(tone, tone, tone * 1.05)])
	return out


static func hose_strand(points: PackedVector3Array, radius: float, color: Color) -> Array:
	var curve := Curve3D.new()
	for i in points.size():
		var before := points[maxi(i - 1, 0)]
		var after := points[mini(i + 1, points.size() - 1)]
		var pull := (after - before) / 6.0
		curve.add_point(points[i], -pull, pull)
	return [curve.tessellate(4, 3), radius, 7, color]


## 가닥을 2.5m 칸마다 모아 메시 하나로 만든다. 하나마다 따로 만들면 수만 개가 되어 엔진의 그리기 자원 한도를 넘는다.
static func bundle(parent: Node3D, strands: Array, roughness: float) -> void:
	var cells := {}
	for strand: Array in strands:
		var points: PackedVector3Array = strand[0]
		var key := Vector3i(((points[0] + points[-1]) / 5.0).floor())
		if not cells.has(key):
			cells[key] = []
		cells[key].append(strand)
	for key: Vector3i in cells:
		_finish(parent, cells[key], roughness)


static func _scatter(rng: RandomNumberGenerator, size: float) -> Vector3:
	return Vector3(rng.randf_range(-1, 1), rng.randf_range(-1, 1), rng.randf_range(-1, 1)) * size


static func _sweep(tool: SurfaceTool, points: PackedVector3Array, radius: float, sides: int, color: Color) -> void:
	var last := points.size() - 1
	var side := Vector3.ZERO
	var rings: Array[PackedVector3Array] = []
	var normals: Array[PackedVector3Array] = []
	for i in points.size():
		var along := (points[mini(i + 1, last)] - points[maxi(i - 1, 0)]).normalized()
		if i == 0:
			side = along.cross(Vector3.UP if absf(along.y) < 0.9 else Vector3.RIGHT)
		side = (side - along * side.dot(along)).normalized()
		var up := along.cross(side)
		var ring := PackedVector3Array()
		var out := PackedVector3Array()
		for k in sides:
			var angle := TAU * k / sides
			var direction := side * cos(angle) + up * sin(angle)
			ring.append(points[i] + direction * radius)
			out.append(direction)
		rings.append(ring)
		normals.append(out)
	for i in last:
		for k in sides:
			var n := (k + 1) % sides
			for corner: Array in [[i, k], [i + 1, k], [i, n], [i, n], [i + 1, k], [i + 1, n]]:
				tool.set_color(color)
				tool.set_normal(normals[corner[0]][corner[1]])
				tool.add_vertex(rings[corner[0]][corner[1]])


static func _finish(parent: Node3D, strands: Array, roughness: float) -> MeshInstance3D:
	var tool := SurfaceTool.new()
	tool.begin(Mesh.PRIMITIVE_TRIANGLES)
	for strand: Array in strands:
		_sweep(tool, strand[0], strand[1], strand[2], strand[3])
	tool.index()
	var material := StandardMaterial3D.new()
	material.vertex_color_use_as_albedo = true
	material.roughness = roughness
	var node := MeshInstance3D.new()
	node.mesh = tool.commit()
	node.material_override = material
	parent.add_child(node)
	return node


static func _block(node: Node3D) -> void:
	var bounds := AABB()
	for mesh: MeshInstance3D in node.find_children("*", "MeshInstance3D", true, false):
		var box := mesh.get_aabb()
		bounds = box if bounds.size == Vector3.ZERO else bounds.merge(box)
	var shape := CollisionShape3D.new()
	shape.shape = BoxShape3D.new()
	shape.shape.size = bounds.size
	shape.position = bounds.get_center()
	var body := StaticBody3D.new()
	body.add_child(shape)
	node.add_child(body)


static func _lamp(node: Node3D, at: Vector3, color: Color, energy: float, reach: float) -> void:
	var light := OmniLight3D.new()
	light.position = at
	light.light_color = color
	light.light_energy = energy
	light.omni_range = reach
	light.omni_attenuation = 1.3
	light.shadow_enabled = true
	node.add_child(light)
