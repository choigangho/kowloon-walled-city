class_name PropKit
extends RefCounted
## 골목 소품을 놓고, 두 점 사이에 전선 다발과 호스를 늘어뜨린다.
## 소품 목록과 치수는 data/props.csv, props_indoor.csv, props_facade.csv, props_rooms.csv, props_more.csv, props_south.csv, props_roof.csv, props_variety.csv, 모델은 tools/props 의 props.py, indoor.py, facade.py, rooms.py, more.py, south.py, roof.py, variety.py 가 만든다.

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
	"junk_furniture", "junk_bags", "junk_rubble",
	# 종류를 늘린 셋째 묶음(data/props_variety.csv)
	"pipe_soil_flanged", "pipe_soil_loop", "pipe_soil_comb", "pipe_soil_hatch", "pipe_soil_wye", "pipe_soil_clay", "pipe_soil_spiked", "pipe_soil_encased", "pipe_soil_flex", "pipe_gas", "pipe_hoses", "pipe_flue", "pipe_zigzag",
	"pipe_soil_offset", "pipe_soil_vent", "pipe_soil_twin", "pipe_soil_trap", "pipe_soil_pvc", "pipe_soil_boxed",
	"pipe_soil_clamped", "pipe_rain", "pipe_water_maze", "pipe_lagged", "gate_grille", "gate_glazed", "gate_tin",
	"gate_accordion", "door_half", "door_riveted", "door_curtained", "shutter_mesh", "shutter_boards",
	"home_door_louvre", "home_door_mesh", "home_door_diamond", "home_door_glass", "home_door_patched", "stools_stacked",
	"home_door_poles", "home_door_double", "home_door_half", "home_door_panels", "home_door_broken", "home_door_expanded", "home_door_porthole", "home_door_office", "home_door_circles", "home_door_pipes", "home_door_folding", "home_door_cloth", "home_door_sheet", "home_door_bolted", "home_door_news", "home_door_transom", "home_door_rail", "home_door_sunray", "home_door_slats",
	"pails_stacked", "crates_bottles", "tins_oil", "gas_pair", "stove_coal", "sink_lane", "sink_stone", "foam_planters",
	"planter_drum", "trolley_sack", "drum_cable", "lumber_lean", "pipes_lean", "bench_plank", "chair_mended",
	"basket_coal", "trays_bread", "mop_bucket", "bags_market", "tray_fish", "signboard_a", "fan_broken",
	# 집, 가게, 공장 셋째 묶음(data/props_more.csv)과 방 안에도 놓는 둘째 묶음, 가게 앞 소품
	"bed_net", "bed_triple", "bed_cage", "bed_divan", "bed_canvas", "bed_floor", "bed_platform",
	"wardrobe_mirror", "wardrobe_vinyl", "wardrobe_slide", "chests_camphor", "dresser", "drawers_plastic",
	"rail_curtain", "crates_shelf", "shelf_angle", "bookcase", "divider_rack", "tv_console", "tv_trolley",
	"hifi_stand", "phone_stand", "kitchen_clay", "kitchen_unit", "kitchen_table", "sink_stand", "fridge_double",
	"fridge_small", "rice_dispenser", "table_oilcloth", "table_flap", "table_low", "table_dinette",
	"table_blackwood", "sofa_slat", "sofa_vinyl", "deckchair", "chair_rocking", "bench_long", "stools_stack",
	"altar_ancestor", "washer_top", "sewing_electric", "ironing", "aquarium", "bags_tartan", "luggage_stack",
	"papers_bundle", "crates_bottles_jar", "laundry_basket", "tricycle", "baby_walker", "shoe_cabinet", "water_urn",
	"jerrycans", "bin_pedal", "sacks_rice", "plant_rubber", "plant_kumquat", "tins_dried", "work_flowers",
	"work_garment", "work_boxes", "toilet_seat", "toilet_step", "eatery_round", "wok_range", "sink_triple",
	"fridge_glass", "condiment_table", "pots_soup", "scale_person", "trolley_medicine", "screen_folding",
	"steriliser", "bench_denture", "dentist_chair_vinyl", "school_desk_steel", "teacher_desk", "table_kinder",
	"organ_reed", "bookcase_school", "desk_steel", "cabinet_file", "safe_iron", "counter_herb", "drawers_herb",
	"jars_wine", "table_pulse", "mahjong_square", "trolley_tea", "barber_mirror", "barber_chair_pump",
	"trolley_barber", "sink_shampoo", "freezer_chest", "jars_sweets", "rack_magazines", "eggs_crates",
	"counter_tobacco", "cloth_bolts", "shelf_grocer", "fan_drum", "trolley_hand", "trolley_flat", "compressor",
	"drums_oil", "scale_platform", "sink_work", "rack_angle", "mincer_meat", "vat_fishball", "table_fishball",
	"freezer_work", "roller_dough", "steam_cabinet", "cutter_noodle", "trays_noodle", "kettle_candy",
	"table_candy_cool", "wrapper_candy", "sheeter_pastry", "proofer", "block_chop", "vat_scald",
	"cabinet_smoke", "press_vertical", "shelf_moulds", "rack_dolls", "bench_paint", "plungers_pile",
	"press_rubber", "lathe_metal", "drill_press", "shear_metal", "welding_set", "rack_sheet", "loom_power",
	"sewing_row", "bolts_factory", "press_steam", "knitter_flat", "winder_cone", "cutting_table", "saw_table",
	"bench_carpenter", "slitter_paper", "oven_deck", "bench_noodle", "mill_wet", "pots_burner",
	"dentist_unit_round", "shelf_office", "cafe_booth", "cafe_bar", "cake_case", "rice_bins", "bench_waiting",
	"market_rack"]


## 등의 빛: 자리, 색, 세기, 닿는 거리. 등 하나에 빛은 하나이고, 전구가 여럿이어도 늘리지 않는다(그림자가 가장 느리다).
## 천장 등의 빛은 갓 바로 밑에 두고 z를 0으로 적는다.
const COOL := Color(0.80, 0.94, 1.0)
const LAMPS := {
	"lamp_tube": [Vector3(0, -0.05, 0.22), COOL, 1.5, 6.5],
	"lamp_tube_short": [Vector3(0, -0.05, 0.2), COOL, 1.1, 5.0],
	"lamp_tube_guard": [Vector3(0, -0.12, 0.24), COOL, 1.4, 6.0],
	"lamp_tube_shade": [Vector3(0, -0.12, 0.24), COOL, 1.4, 6.0],
	"lamp_tube_up": [Vector3(0, 0.3, 0.22), COOL, 1.4, 6.0],
	"lamp_enamel": [Vector3(0, -0.16, 0.36), Color(1.0, 0.78, 0.48), 1.2, 5.0],
	"lamp_bulkhead": [Vector3(0, 0, 0.26), Color(1.0, 0.82, 0.56), 1.1, 5.0],
	"lamp_bulb_arm": [Vector3(0, -0.26, 0.24), Color(1.0, 0.70, 0.38), 1.1, 5.0],
	"lamp_bulb": [Vector3(0, -0.48, 0), Color(1.0, 0.70, 0.38), 0.8, 4.0],
	"lamp_shade": [Vector3(0, -0.6, 0), Color(1.0, 0.76, 0.48), 0.9, 4.5],
	"lamp_milk": [Vector3(0, -0.6, 0), Color(1.0, 0.76, 0.48), 0.9, 4.5],
	"lamp_factory": [Vector3(0, -0.6, 0), Color(1.0, 0.76, 0.48), 0.9, 4.5],
	"lamp_ring": [Vector3(0, -0.46, 0), Color(0.86, 0.96, 1.0), 1.0, 4.5],
	"front_barber": [Vector3(-0.33, 1.95, 0.5), Color(0.88, 0.96, 1.0), 0.8, 4.0],
	# 실내 등 넷째 묶음(tools/props/lights_more.py)
	"lamp_lantern": [Vector3(0, -0.66, 0), Color(1.0, 0.80, 0.55), 0.85, 4.5],
	"lamp_drum": [Vector3(0, -0.56, 0), Color(1.0, 0.68, 0.40), 0.85, 4.5],
	"lamp_arms": [Vector3(0, -0.42, 0), Color(1.0, 0.82, 0.58), 1.05, 4.5],
	"lamp_square": [Vector3(0, -0.3, 0), Color(0.96, 0.97, 0.90), 1.1, 4.5],
	"lamp_dome": [Vector3(0, -0.32, 0), Color(1.0, 0.88, 0.70), 1.0, 4.5],
	"lamp_lotus": [Vector3(0, -0.54, 0), Color(1.0, 0.66, 0.56), 0.85, 4.5],
	"lamp_straw": [Vector3(0, -0.6, 0), Color(1.0, 0.72, 0.40), 0.85, 4.5],
	"lamp_tin": [Vector3(0, -0.6, 0), Color(1.0, 0.74, 0.44), 0.8, 4.0],
	"lamp_paper": [Vector3(0, -0.58, 0), Color(1.0, 0.70, 0.36), 0.75, 4.0],
	"lamp_tap": [Vector3(0, -0.66, 0), Color(1.0, 0.72, 0.42), 0.85, 4.0],
	"lamp_beads": [Vector3(0, -0.58, 0), Color(1.0, 0.84, 0.62), 0.95, 4.5],
	"lamp_market": [Vector3(0, -0.66, 0), Color(1.0, 0.56, 0.38), 1.05, 4.5],
	"lamp_string": [Vector3(0, -0.4, 0), Color(1.0, 0.74, 0.44), 1.15, 5.0],
	"lamp_trough": [Vector3(0, -0.5, 0), Color(0.88, 0.97, 0.97), 1.2, 5.0],
	"lamp_batten": [Vector3(0, -0.3, 0), Color(0.84, 0.95, 1.0), 1.2, 5.0],
	"lamp_wellglass": [Vector3(0, -0.58, 0), Color(1.0, 0.84, 0.58), 0.9, 4.5],
	"lamp_pulley": [Vector3(0, -0.66, 0), Color(1.0, 0.78, 0.50), 0.95, 4.5],
	"lamp_louvre": [Vector3(0, -0.3, 0), Color(0.90, 0.98, 0.98), 1.2, 5.0],
	"lamp_tulip": [Vector3(0, 0.1, 0.42), Color(1.0, 0.80, 0.56), 0.95, 4.5],
	"lamp_moon": [Vector3(0, 0.05, 0.42), Color(1.0, 0.86, 0.66), 1.0, 4.5],
	"lamp_scissor": [Vector3(0, -0.32, 0.5), Color(1.0, 0.78, 0.50), 0.95, 4.5],
	"lamp_clamp": [Vector3(0, -0.14, 0.42), Color(1.0, 0.80, 0.52), 1.0, 4.5],
	"lamp_twin": [Vector3(0, -0.05, 0.22), Color(0.84, 0.95, 0.96), 1.2, 5.0],
	"lamp_halo": [Vector3(0, 0.0, 0.42), Color(1.0, 0.93, 0.80), 1.05, 4.5],
	"lamp_porcelain": [Vector3(0, -0.04, 0.4), Color(1.0, 0.70, 0.38), 0.9, 4.5],
	"lamp_jar": [Vector3(0, -0.04, 0.4), Color(1.0, 0.80, 0.52), 0.95, 4.5],
	"lamp_pelmet": [Vector3(0, -0.2, 0.36), Color(1.0, 0.92, 0.78), 1.15, 5.0],
	# 복도 등(tools/props/hall_more.py)
	"lamp_cage": [Vector3(0, -0.56, 0), Color(1.0, 0.74, 0.44), 0.8, 4.0],
	"lamp_coil": [Vector3(0, -0.58, 0), Color(1.0, 0.70, 0.38), 0.8, 4.0],
	"lamp_block": [Vector3(0, -0.29, 0), Color(1.0, 0.72, 0.42), 0.85, 4.5],
	"lamp_split": [Vector3(0.1, -0.52, 0), Color(1.0, 0.72, 0.40), 0.8, 4.0],
	"lamp_fluted": [Vector3(0, -0.5, 0), Color(1.0, 0.84, 0.60), 0.95, 4.5],
	"lamp_colander": [Vector3(0, -0.56, 0), Color(1.0, 0.60, 0.40), 0.85, 4.5],
	"lamp_bottle": [Vector3(0, -0.52, 0), Color(0.96, 0.86, 0.58), 0.75, 4.0],
	"lamp_driptin": [Vector3(0, -0.48, 0), Color(1.0, 0.70, 0.38), 0.85, 4.0],
	"lamp_box": [Vector3(0, -0.52, 0), Color(1.0, 0.88, 0.66), 0.9, 4.5],
	"lamp_par": [Vector3(0, -0.36, -0.16), Color(1.0, 0.86, 0.64), 1.0, 4.5],
	"lamp_eye": [Vector3(0, -0.06, 0.36), Color(1.0, 0.80, 0.54), 1.0, 4.5],
	"lamp_vent": [Vector3(0, -0.06, 0.34), Color(1.0, 0.86, 0.62), 0.85, 4.0],
	"lamp_board": [Vector3(-0.07, 0.0, 0.42), Color(1.0, 0.72, 0.42), 0.9, 4.5],
	"lamp_pipefit": [Vector3(0, -0.32, 0.26), Color(1.0, 0.76, 0.46), 0.95, 4.5],
	"lamp_mini": [Vector3(0, -0.06, 0.24), COOL, 0.8, 4.0],
	"lamp_loop": [Vector3(0, -0.05, 0.3), Color(0.84, 0.94, 1.0), 1.1, 5.0],
	"lamp_ribbed": [Vector3(0, -0.05, 0.36), Color(1.0, 0.92, 0.76), 1.0, 4.5],
	"lamp_candles": [Vector3(0, 0.06, 0.34), Color(1.0, 0.32, 0.18), 0.8, 3.5],
	"lamp_lid": [Vector3(0, -0.06, 0.36), Color(1.0, 0.74, 0.44), 1.0, 4.5],
	"lamp_upright": [Vector3(0.06, -0.15, 0.26), COOL, 1.1, 5.0],
}


## 벽에 붙는 소품은 원점이 벽면이고 +Z가 골목 쪽이다. yaw는 도 단위.
static func place(parent: Node3D, prop: String, at: Vector3, yaw := 0.0) -> Node3D:
	var node: Node3D = (load(FOLDER + prop + ".gltf") as PackedScene).instantiate()
	node.position = at
	node.rotation_degrees.y = yaw
	parent.add_child(node)
	Marks.wear(node, prop)
	Look.weather(node, prop)
	if prop in SOLID:
		_block(node)
	if prop in LAMPS:
		_lamp.callv([node] + LAMPS[prop])
	return node


## 두 점 사이의 전선 다발. 굵기와 처짐을 조금씩 다르게 해 한 메시로 만든다.
static func cables(parent: Node3D, from: Vector3, to: Vector3, count: int, spread := 0.12, sag := 0.25, seed_value := 1) -> MeshInstance3D:
	return strand_mesh(parent, _finish(cable_strands(from, to, count, spread, sag, seed_value)), 0.4)


## 천장에 매단 물 호스나 관. points를 부드럽게 잇는다.
static func hose(parent: Node3D, points: PackedVector3Array, radius := 0.012, color := Color(0.20, 0.23, 0.20)) -> MeshInstance3D:
	return strand_mesh(parent, _finish([hose_strand(points, radius, color)]), 0.4)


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
		var radius := rng.randf_range(0.004, 0.013)
		out.append([points, radius, _sides(radius), Color(tone, tone, tone * 1.05)])
	return out


## 둥근 줄을 몇 면으로 나눌지. 여섯에서 열두 면까지, 가까이서 봐도 각이 보이지 않을 만큼만
static func _sides(radius: float) -> int:
	return clampi(roundi(100.0 * sqrt(radius)), 6, 12)


static func hose_strand(points: PackedVector3Array, radius: float, color: Color) -> Array:
	var curve := Curve3D.new()
	for i in points.size():
		var before := points[maxi(i - 1, 0)]
		var after := points[mini(i + 1, points.size() - 1)]
		var pull := (after - before) / 6.0
		curve.add_point(points[i], -pull, pull)
	return [curve.tessellate(4, 3), radius, _sides(radius), color]


## 가닥을 2.5m 칸마다 모아 메시 하나가 될 자료로 만든다. 하나마다 따로 만들면 수만 개가 되어 엔진의 그리기 자원 한도를 넘는다.
static func bundle(strands: Array) -> Array:
	var cells := {}  # 자리마다 [가닥, 점 수]의 목록
	for strand: Array in strands:
		var points: PackedVector3Array = strand[0]
		var key := Vector3i(((points[0] + points[-1]) / 5.0).floor())
		var size: int = points.size() * strand[2]
		if not cells.has(key):
			cells[key] = [[[], 0]]
		if cells[key][-1][1] and cells[key][-1][1] + size > 6000:  # 메시 하나가 크면 세우는 순간 멈칫한다
			cells[key].append([[], 0])
		cells[key][-1][0].append(strand)
		cells[key][-1][1] += size
	var meshes := []
	for lists: Array in cells.values():
		for list: Array in lists:
			meshes.append(_finish(list[0]))
	return meshes


## 메시 하나가 될 점과 면. SurfaceTool로 만든 것과 모양이 같고 훨씬 빨리 만들어진다.
class Strands:
	var vertices := PackedVector3Array()
	var normals := PackedVector3Array()
	var colors := PackedColorArray()
	var indices := PackedInt32Array()


static func _scatter(rng: RandomNumberGenerator, size: float) -> Vector3:
	return Vector3(rng.randf_range(-1, 1), rng.randf_range(-1, 1), rng.randf_range(-1, 1)) * size


## 점들을 따라 둥근 줄을 만들어 mesh에 잇는다. 이웃한 면이 점을 나눠 쓴다.
static func _sweep(mesh: Strands, points: PackedVector3Array, radius: float, sides: int, color: Color) -> void:
	var last := points.size() - 1
	var side := Vector3.ZERO
	var first := mesh.vertices.size()
	for i in points.size():
		var along := (points[mini(i + 1, last)] - points[maxi(i - 1, 0)]).normalized()
		if i == 0:
			side = along.cross(Vector3.UP if absf(along.y) < 0.9 else Vector3.RIGHT)
		side = (side - along * side.dot(along)).normalized()
		var up := along.cross(side)
		for k in sides:
			var angle := TAU * k / sides
			var direction := side * cos(angle) + up * sin(angle)
			mesh.vertices.append(points[i] + direction * radius)
			mesh.normals.append(direction)
			mesh.colors.append(color)
	for i in last:
		var a := first + i * sides
		for k in sides:
			var n := (k + 1) % sides
			for corner: int in [a + k, a + sides + k, a + n, a + n, a + sides + k, a + sides + n]:
				mesh.indices.append(corner)


static func _finish(strands: Array) -> Array:
	var mesh := Strands.new()
	for strand: Array in strands:
		_sweep(mesh, strand[0], strand[1], strand[2], strand[3])
	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = mesh.vertices
	arrays[Mesh.ARRAY_NORMAL] = mesh.normals
	arrays[Mesh.ARRAY_COLOR] = mesh.colors
	arrays[Mesh.ARRAY_INDEX] = mesh.indices
	return arrays


static func strand_mesh(parent: Node3D, arrays: Array, roughness: float) -> MeshInstance3D:
	var material := StandardMaterial3D.new()
	material.vertex_color_use_as_albedo = true
	material.roughness = roughness
	var node := MeshInstance3D.new()
	node.mesh = ArrayMesh.new()
	if arrays[Mesh.ARRAY_INDEX]:
		node.mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	node.material_override = material
	parent.add_child(node)
	return node


## 가까이 있는 같은 소품을 한 번에 그리게 묶는다. 물건이 늘어도 그리는 횟수가 적게 는다.
## 한 묶음에 닿는 등이 8개를 넘으면 나머지 등이 꺼져 보이므로(Mobile 렌더러) 그런 곳은 묶지 않는다. lamps는 [자리, 닿는 거리]
static func gather(parent: Node3D, size: float, lamps: Array[Array]) -> void:
	var groups := {}
	for mesh: MeshInstance3D in parent.find_children("*", "MeshInstance3D", true, false):
		if not mesh.mesh.resource_path.contains(".gltf"):  # 그 자리에서만 쓰는 면과 전선
			continue
		var cell := Vector3i((mesh.global_position / size).floor())
		var key := [mesh.mesh, cell, mesh.material_override, mesh.material_overlay, mesh.layers, mesh.cast_shadow, mesh.visibility_range_end]
		if key not in groups:
			groups[key] = []
		groups[key].append(mesh)
	for key: Array in groups:
		var list: Array = groups[key]
		if list.size() < 2:
			continue
		var box: AABB = list[0].global_transform * list[0].get_aabb()
		for mesh: MeshInstance3D in list:
			box = box.merge(mesh.global_transform * mesh.get_aabb())
		if lamps.filter(func(l: Array) -> bool: return l[0].distance_to(l[0].clamp(box.position, box.end)) < l[1]).size() > 8:
			continue
		var multi := MultiMesh.new()
		multi.transform_format = MultiMesh.TRANSFORM_3D
		multi.mesh = key[0]
		multi.instance_count = list.size()
		var node := MultiMeshInstance3D.new()
		node.multimesh = multi
		node.material_override = key[2]
		node.material_overlay = key[3]
		node.layers = key[4]
		node.cast_shadow = key[5]
		if key[6] > 0.0:  # 묶음의 가운데부터 재므로 그만큼 늘린다
			node.visibility_range_end = key[6] + size
		for i in list.size():
			multi.set_instance_transform(i, list[i].global_transform)
			list[i].free()
		parent.add_child(node)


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
