extends Node3D
## 실내·옥상 소품을 확인하는 견본 방들. 실제 방이 아니며 배치는 지어낸 것이다.
## show_only 로 방 하나씩 짓는다.

## 방 이름_번호: 카메라 x, y, z, 바라보는 x, y, z
const VIEWS := {
	"home_1": [1.0, 1.6, 2.7, -0.7, 0.95, 0.3], "home_2": [-1.6, 1.55, 0.95, 1.4, 1.0, 1.9],
	"dumpling_1": [2.0, 1.6, 3.7, -0.8, 0.95, 0.4], "dumpling_2": [-1.4, 1.55, 3.6, 1.6, 0.95, 0.6],
	"factory_1": [2.4, 1.6, 3.8, -0.9, 0.85, 0.7], "factory_2": [-1.2, 1.6, 4.0, 1.0, 0.9, 0.6],
	"dentist_1": [1.45, 1.55, 2.8, -0.4, 0.85, 0.5], "shop_1": [1.3, 1.55, 2.85, -0.4, 1.0, 0.2],
	"barber_1": [1.7, 1.6, 3.1, -0.4, 0.7, 0.9],
	"corridor_1": [-0.1, 1.5, 7.3, 0.05, 1.15, 3.0], "corridor_2": [-0.1, 1.5, 4.6, 0.1, 1.2, 0.0],
	"entrance_1": [0.9, 1.6, 3.95, -0.1, 0.75, 1.2],
	"home2_1": [1.7, 1.55, 2.95, -0.7, 0.9, 0.3], "home2_2": [-1.8, 1.55, 2.9, 1.5, 0.9, 0.5],
	"home3_1": [1.6, 1.55, 2.9, -0.7, 0.9, 0.3], "home3_2": [-1.6, 1.55, 2.9, 1.5, 0.9, 0.7],
	"home4_1": [1.2, 1.55, 2.5, -0.5, 0.75, 0.3], "bath_1": [0.8, 1.6, 2.5, -0.3, 0.8, 0.2],
	"kitchen_1": [0.9, 1.6, 2.7, -0.5, 0.9, 0.2], "barber2_1": [1.6, 1.55, 3.0, -0.4, 0.95, 0.4],
	"dentist2_1": [1.4, 1.55, 2.9, -0.3, 0.9, 0.5], "clinic_1": [1.5, 1.55, 3.1, -0.5, 0.85, 0.5],
	"eatery_1": [2.0, 1.6, 3.8, -0.6, 0.9, 0.5], "shop2_1": [1.6, 1.55, 3.3, -0.4, 1.0, 0.3],
	"school_1": [1.7, 1.6, 3.9, -0.4, 0.95, 0.4], "office_1": [1.1, 1.55, 2.6, -0.4, 0.85, 0.2],
	"wrap_1": [1.9, 1.6, 3.3, -0.6, 0.9, 0.4], "candy_1": [1.9, 1.6, 3.2, -0.4, 0.8, 0.3],
	"roast_1": [2.1, 1.6, 3.9, -0.6, 0.95, 0.6], "sausage_1": [1.8, 1.6, 3.4, -0.4, 0.9, 0.5],
	"bakery_1": [2.1, 1.6, 3.8, -0.5, 0.9, 0.6], "metal_1": [1.9, 1.6, 3.5, -0.4, 0.8, 0.5],
	"spinning_1": [2.2, 1.6, 3.8, -0.5, 0.85, 0.6], "paper_1": [2.2, 1.6, 3.8, -0.5, 0.75, 0.6],
	"toys_1": [1.9, 1.6, 3.5, -0.4, 0.75, 0.6],
	"roof_1": [3.6, 1.7, 4.8, -1.0, 1.0, 0.8], "roof_2": [-3.6, 1.7, 4.6, 1.4, 1.0, 0.6],
}
## 방 이름: 폭, 깊이, 높이, 벽 재질, 바닥 재질, 조명 색
const ROOMS := {
	"home": [3.8, 2.8, 2.5, "plaster", "mosaic", Color(1.0, 0.86, 0.66)], "dumpling": [4.6, 4.0, 2.7, "tile_yellow", "mosaic", Color(0.86, 0.95, 1.0)],
	"factory": [5.4, 4.2, 2.7, "plaster", "floor", Color(1.0, 0.84, 0.62)], "dentist": [3.2, 3.0, 2.5, "tile_white", "mosaic", Color(0.88, 0.96, 1.0)],
	"shop": [3.0, 3.0, 2.7, "plaster", "floor", Color(1.0, 0.88, 0.7)], "barber": [4.2, 3.2, 2.5, "tile_blue", "mosaic", Color(0.9, 0.96, 1.0)],
	"corridor": [1.1, 8.0, 2.5, "plaster", "floor", Color(0.84, 0.95, 1.0)], "entrance": [3.2, 4.0, 2.7, "plaster", "floor", Color(0.9, 0.96, 1.0)],
	"home2": [4.2, 3.2, 2.6, "plaster", "mosaic", Color(1.0, 0.86, 0.66)], "home3": [4.0, 3.2, 2.6, "plaster", "floor", Color(1.0, 0.9, 0.74)],
	"home4": [3.0, 2.7, 2.4, "plaster", "floor", Color(1.0, 0.82, 0.6)], "bath": [2.4, 2.7, 2.5, "tile_blue", "mosaic", Color(0.9, 0.96, 1.0)],
	"kitchen": [2.6, 3.0, 2.6, "tile_white", "mosaic", Color(0.9, 0.96, 1.0)], "barber2": [3.8, 3.2, 2.6, "tile_white", "mosaic", Color(0.9, 0.96, 1.0)],
	"dentist2": [3.4, 3.1, 2.5, "tile_blue", "mosaic", Color(0.88, 0.96, 1.0)], "clinic": [3.6, 3.3, 2.5, "plaster", "mosaic", Color(0.9, 0.96, 1.0)],
	"eatery": [4.6, 4.0, 2.7, "tile_yellow", "mosaic", Color(1.0, 0.9, 0.74)], "shop2": [3.8, 3.5, 2.7, "plaster", "floor", Color(1.0, 0.88, 0.7)],
	"school": [4.4, 4.3, 2.7, "plaster", "floor", Color(0.92, 0.97, 1.0)], "office": [2.8, 2.8, 2.5, "plaster", "mosaic", Color(0.92, 0.97, 1.0)],
	"wrap": [4.4, 3.5, 2.6, "tile_white", "mosaic", Color(0.86, 0.95, 1.0)], "candy": [4.4, 3.4, 2.6, "plaster", "floor", Color(0.9, 0.96, 1.0)],
	"roast": [5.0, 4.1, 2.7, "tile_white", "floor", Color(1.0, 0.84, 0.62)], "sausage": [4.2, 3.6, 2.6, "tile_white", "floor", Color(0.88, 0.96, 1.0)],
	"bakery": [5.0, 4.0, 2.7, "plaster", "floor", Color(1.0, 0.84, 0.62)], "metal": [4.4, 3.7, 2.6, "plaster", "floor", Color(0.9, 0.96, 1.0)],
	"spinning": [5.0, 4.0, 2.7, "plaster", "floor", Color(0.9, 0.96, 1.0)], "paper": [5.0, 4.0, 2.7, "plaster", "floor", Color(0.9, 0.96, 1.0)],
	"toys": [4.4, 3.7, 2.6, "plaster", "floor", Color(0.9, 0.96, 1.0)],
	"roof": [8.0, 5.0, 0.0, "plaster", "roofdeck", Color.WHITE],
}
## 벽 물건: 이름, 벽(n 안쪽, w 왼쪽, e 오른쪽), 벽을 따라 놓는 자리[, 높이]. 바닥 물건: 이름, x, z[, 돌림[, 높이]]
const ITEMS := {
	"home": [["bed_bunk", "n", -0.9], ["tv_drawers", "n", 0.55], ["wardrobe", "n", 1.42], ["kitchen_counter", "e", 1.9], ["shelf_kitchen", "e", 1.9, 1.4],
		["altar_home", "w", 1.25, 1.55], ["clothes_rail", "w", 2.2, 1.8], ["clock_calendar", "n", 0.5, 1.72], ["table_meal", -0.35, 1.75, 15.0],
		["fan_ceiling", 0.3, 1.6, 0.0, 2.5], ["fan_desk", -1.62, 1.1, 60.0], ["slippers", "w", 2.4]],
	"dumpling": [["cold_store", "w", 1.4], ["bench_dumpling", "n", 0.35], ["sack_stack", "e", 2.7], ["crates_basins", 0.95, 2.6, 20.0], ["switchboard", "e", 1.1, 1.65],
		["fan_ceiling", 0.0, 2.2, 0.0, 2.7], ["clock_calendar", "n", -0.4, 1.75], ["shelf_kitchen", "n", 1.4, 1.5]],
	"factory": [["bench_candy", -1.5, 1.3, 12.0], ["press_plastic", 0.4, 0.55, 0.0], ["noodle_machine", 1.7, 1.9, -60.0], ["noodle_rack", "e", 0.75], ["tray_rack", "w", 2.9],
		["ladder_wood", "n", -2.1], ["carton_stack", -2.2, 0.45, 5.0], ["switchboard", "n", 1.6, 1.5], ["sack_stack", "e", 3.2]],
	"dentist": [["dentist_chair", -0.1, 1.2, 28.0], ["dentist_unit", 0.95, 0.75, -12.0], ["denture_case", "w", 1.1], ["clock_calendar", "n", -0.7, 1.65], ["fan_ceiling", 0.0, 1.7, 0.0, 2.5]],
	"shop": [["shop_shelves", "n", -0.6], ["medicine_drawers", "w", 2.0], ["counter_glass", 0.1, 1.35, 0.0], ["shop_shelves", "e", 1.0], ["birdcage", -0.6, 1.7, 0.0, 2.7], ["carton_stack", 0.9, 0.3, 0.0]],
	"barber": [["barber_chair", -1.3, 0.95, 35.0], ["barber_chair", -0.2, 0.95, 20.0], ["mahjong_table", 1.05, 1.2, 10.0], ["fan_ceiling", 0.0, 1.6, 0.0, 2.5], ["clock_calendar", "n", 0.8, 1.6]],
	"corridor": [["shoe_rack", "w", 5.6], ["slippers", "w", 4.9], ["umbrella_hooks", "w", 4.3, 1.55], ["cartons_folded", "e", 4.4], ["dustpan_mop", "e", 5.7], ["laundry_across", 0.0, 3.4, 0.0, 2.3],
		["laundry_across", 0.0, 1.7, 180.0, 2.3], ["gate_slat", "w", 2.6], ["shoe_rack", "e", 2.4], ["bin_broom", 0.22, 1.2, -40.0], ["laundry_line", "e", 6.4, 2.2], ["lamp_tube", "w", 5.2, 2.4], ["lamp_tube", "e", 1.2, 2.4]],
	"entrance": [["bicycle", -0.5, 2.2, 12.0], ["boiler", -0.4, 0.65, 0.0], ["gas_cylinder", 1.2, 0.5, 30.0], ["rubbish_heap", 1.0, 2.0, 0.0], ["water_yoke", -0.4, 3.0, 12.0], ["birdcage", 0.9, 1.0, 0.0, 2.7], ["bin_broom", 1.25, 1.2, 0.0]],
	# 둘째 묶음(data/props_rooms.csv)
	"home2": [["bed_iron", "n", -1.05], ["tv_legs", "n", 0.45], ["wardrobe_arch", "n", 1.45], ["sofa_print", "e", 2.0], ["table_tea", 1.0, 1.95, 90.0], ["sewing_treadle", "w", 1.6],
		["picture_landscape", "e", 2.0, 1.6], ["pictures_wall", "n", -0.9, 1.6], ["fan_stand", 0.85, 0.95, -20.0], ["shelf_luggage", "w", 1.6, 1.95], ["chandelier", 0.0, 1.5, 0.0, 2.6]],
	"home3": [["bed_loft", "n", -1.0], ["cabinet_glass", "n", 0.62], ["fridge_home", "n", 1.6], ["desk_study", "e", 1.35], ["closet_steel", "w", 1.75], ["chest_tall", "e", 2.4],
		["table_round", 0.0, 1.95, 20.0], ["chair_rattan", -1.2, 2.55, 120.0], ["altar_floor", "w", 2.7]],
	"home4": [["bed_board", "n", -0.5], ["crib", "e", 1.6], ["armchair_wood", "n", 0.95], ["shelf_luggage", "n", -0.5, 1.8], ["fan_desk", -1.2, 1.5, 60.0]],
	"bath": [["toilet_tank", "n", -0.6], ["bathtub", "e", 0.75], ["heater_gas", "n", 0.5, 1.35], ["basin_mirror", "w", 1.5]],
	"kitchen": [["kitchen_slab", "n", -0.4], ["utensil_rail", "n", -0.4, 1.72], ["kitchen_stand", "e", 1.5], ["cupboard_mesh", "n", 0.88], ["washer_tub", "w", 1.6], ["heater_gas", "w", 1.6, 1.4], ["wash_tub", 0.1, 1.6, 20.0]],
	"barber2": [["barber_station", "n", -0.8], ["barber_chair_old", -1.1, 1.15, 30.0], ["barber_chair_old", -0.2, 1.15, 15.0], ["hair_dryer", 1.05, 0.7, -25.0], ["basin_mirror", "w", 2.3], ["chair_folding", 1.4, 1.7, -80.0]],
	"dentist2": [["dentist_chair_drill", -0.2, 1.35, 25.0], ["chart_teeth", "n", -0.7, 1.6], ["medicine_cabinet", "n", 0.75, 1.3], ["basin_mirror", "w", 1.0], ["chair_folding", 1.25, 1.2, -70.0]],
	"clinic": [["exam_couch", "n", -0.7], ["medicine_cabinet", "n", 1.1, 1.3], ["doctor_desk", 0.85, 1.25, -20.0], ["basin_mirror", "w", 2.2], ["fan_stand", 1.45, 0.45, -20.0]],
	"eatery": [["noodle_counter", "n", -1.2], ["roast_window", 0.35, 0.4, 0.0], ["drinks_cooler", 1.6, 0.65, -15.0], ["eatery_table", -1.0, 2.1, 15.0], ["eatery_table", 0.9, 2.2, 50.0], ["fan_ceiling", 0.0, 2.2, 0.0, 2.7]],
	"shop2": [["herb_jars", "n", -0.9], ["counter_wood", -0.5, 1.3, 0.0], ["bird_stand", 1.1, 0.6, -15.0], ["drinks_cooler", 1.2, 1.7, -60.0], ["picture_landscape", "w", 1.9, 1.6]],
	"school": [["blackboard", "n", 0.0, 1.45], ["school_desk", -1.2, 1.5, 0.0], ["school_desk", 0.1, 1.5, 0.0], ["school_desk", -1.2, 2.6, 0.0], ["school_desk", 0.1, 2.6, 0.0], ["office_desk", "n", 1.6], ["fan_ceiling", 0.0, 2.2, 0.0, 2.7]],
	"office": [["office_desk", "n", -0.6], ["chair_folding", -0.6, 0.85, 180.0], ["closet_steel", "n", 0.75], ["pictures_wall", "w", 1.4, 1.6]],
	"wrap": [["bench_wrap", "n", -0.9], ["shelf_ply", "n", 1.0, 1.75], ["sacks_plastic", "n", 1.25], ["fan_stand", 0.35, 0.6, 20.0]],
	"candy": [["bench_candy_long", "n", -0.6], ["shelf_ply", "n", -0.6, 1.75], ["sacks_plastic", "e", 1.6], ["carton_stack", 1.3, 0.4, 0.0]],
	"roast": [["roast_oven", -1.5, 0.95, 15.0], ["pig_rail", 0.6, 0.6, 0.0], ["pig_rail", 0.9, 1.6, -8.0], ["crates_basins", -0.5, 2.3, 20.0]],
	"sausage": [["sausage_stuffer", "n", -1.1], ["sausage_rack", 0.6, 0.5, 0.0], ["sausage_rack", 1.4, 1.5, -70.0]],
	"bakery": [["oven_brick", "n", -1.4], ["dough_mixer", 0.1, 0.9, 25.0], ["steamer_stack", 1.4, 0.7, -10.0], ["tray_rack", "e", 2.2], ["sacks_plastic", "w", 2.6]],
	"metal": [["bench_metal", "n", -1.0], ["press_wheel", 0.75, 0.95, -15.0], ["press_wheel", -1.0, 2.1, 20.0], ["switchboard", "n", 1.6, 1.5]],
	"spinning": [["spinning_frame", -0.9, 0.7, 0.0], ["spinning_frame", -0.7, 1.9, 0.0], ["yarn_shelf", "n", 1.6]],
	"paper": [["paper_winder", -1.0, 1.1, 20.0], ["paper_stack", "n", 1.2]],
	"toys": [["bench_toys", -0.8, 1.1, 10.0], ["grinder_plastic", 1.1, 0.6, -10.0], ["carton_stack", 1.6, 1.5, 80.0]],
	"roof": [["tank_steel", -2.6, 0.9, 0.0], ["tank_round", -0.9, 0.8, 0.0], ["antenna_cluster", 1.0, 1.0, 0.0], ["antenna_cluster", 3.0, 0.8, 150.0], ["roof_junk", 1.8, 2.6, 25.0], ["roof_garden", -2.4, 2.6, 80.0],
		["roof_seat", -0.6, 2.8, -20.0], ["fence_mesh", -3.0, 0.05, 0.0], ["fence_mesh", -1.0, 0.05, 0.0], ["fence_mesh", 1.0, 0.05, 0.0], ["fence_mesh", 3.0, 0.05, 0.0]],
}


func _ready() -> void:
	show_only("home")


## 방 하나만 짓고 앞의 방은 지운다.
func show_only(key: String) -> void:
	if has_node(key):
		return
	for room in get_children():
		room.free()
	_build(key)
	get_viewport().find_world_3d().environment = _environment(key == "roof")


func _build(key: String) -> void:
	var size: Array = ROOMS[key]
	var room := Node3D.new()
	room.name = key
	add_child(room)
	_shell(room, size)
	for item: Array in ITEMS[key]:
		if item[1] is String:
			var at: Vector3 = {"n": Vector3(item[2], 0, 0), "w": Vector3(-size[0] / 2, 0, item[2]), "e": Vector3(size[0] / 2, 0, item[2])}[item[1]]
			at.y = item[3] if item.size() > 3 else 0.0
			PropKit.place(room, item[0], at, {"n": 0.0, "w": 90.0, "e": -90.0}[item[1]])
		else:
			PropKit.place(room, item[0], Vector3(item[1], item[4] if item.size() > 4 else 0.0, item[2]), item[3])


func _shell(room: Node3D, size: Array) -> void:
	var width: float = size[0]
	var depth: float = size[1]
	var height: float = size[2]
	var tiles: bool = size[3].begins_with("tile")
	var wall := _surface(size[3], 0.7 if not tiles else 1.0)
	_slab(room, Vector3(width, 0.2, depth), Vector3(0, -0.1, depth / 2), _surface(size[4], 1.0 if size[4] == "mosaic" else 0.6))
	if height == 0.0:
		var sun := DirectionalLight3D.new()
		sun.rotation_degrees = Vector3(-48, 40, 0)
		sun.light_energy = 1.6
		sun.light_color = Color(1.0, 0.95, 0.86)
		sun.shadow_enabled = true
		room.add_child(sun)
		return
	for side: int in [-1, 1]:
		_slab(room, Vector3(0.2, height, depth), Vector3(side * (width / 2 + 0.1), height / 2, depth / 2), wall)
	_slab(room, Vector3(width, height, 0.2), Vector3(0, height / 2, -0.1), wall)
	_slab(room, Vector3(width, height, 0.2), Vector3(0, height / 2, depth + 0.1), wall)
	_slab(room, Vector3(width, 0.2, depth), Vector3(0, height + 0.1, depth / 2), _surface("plaster", 0.6))
	if width < 1.5:
		return
	for x: float in ([-width / 4, width / 4] if width > 4.0 else [0.0]):
		var lamp := OmniLight3D.new()
		lamp.position = Vector3(x, height - 0.45, depth * 0.6)
		lamp.light_color = size[5]
		lamp.light_energy = 1.5
		lamp.omni_range = 6.0
		lamp.shadow_enabled = true
		room.add_child(lamp)


func _environment(outside: bool) -> Environment:
	var environment := Environment.new()
	environment.background_mode = Environment.BG_COLOR
	environment.background_color = Color(0.62, 0.68, 0.72) if outside else Color(0.05, 0.06, 0.07)
	environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	environment.ambient_light_color = Color(0.7, 0.78, 0.85)
	environment.ambient_light_energy = 0.6 if outside else 0.3
	environment.tonemap_mode = Environment.TONE_MAPPER_FILMIC
	return environment


func _surface(key: String, tiles_per_metre: float) -> StandardMaterial3D:
	var material := StandardMaterial3D.new()
	material.albedo_texture = load("res://props/tex/%s.jpg" % key)
	material.normal_enabled = true
	material.normal_texture = load("res://props/tex/%s_n.jpg" % key)
	material.roughness_texture = load("res://props/tex/%s_orm.jpg" % key)
	material.roughness_texture_channel = BaseMaterial3D.TEXTURE_CHANNEL_GREEN
	material.uv1_triplanar = true
	material.uv1_world_triplanar = true
	material.uv1_scale = Vector3.ONE * tiles_per_metre
	return material


func _slab(room: Node3D, size: Vector3, at: Vector3, material: Material) -> void:
	var node := MeshInstance3D.new()
	node.mesh = BoxMesh.new()
	node.mesh.size = size
	node.mesh.material = material
	node.position = at
	room.add_child(node)
	node.create_trimesh_collision()
