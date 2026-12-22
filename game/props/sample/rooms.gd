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
	"roof_1": [3.6, 1.7, 4.8, -1.0, 1.0, 0.8], "roof_2": [-3.6, 1.7, 4.6, 1.4, 1.0, 0.6],
}
## 방 이름: 폭, 깊이, 높이, 벽 재질, 바닥 재질, 조명 색
const ROOMS := {
	"home": [3.8, 2.8, 2.5, "plaster", "mosaic", Color(1.0, 0.86, 0.66)], "dumpling": [4.6, 4.0, 2.7, "tile_yellow", "mosaic", Color(0.86, 0.95, 1.0)],
	"factory": [5.4, 4.2, 2.7, "plaster", "floor", Color(1.0, 0.84, 0.62)], "dentist": [3.2, 3.0, 2.5, "tile_white", "mosaic", Color(0.88, 0.96, 1.0)],
	"shop": [3.0, 3.0, 2.7, "plaster", "floor", Color(1.0, 0.88, 0.7)], "barber": [4.2, 3.2, 2.5, "tile_blue", "mosaic", Color(0.9, 0.96, 1.0)],
	"corridor": [1.1, 8.0, 2.5, "plaster", "floor", Color(0.84, 0.95, 1.0)], "entrance": [3.2, 4.0, 2.7, "plaster", "floor", Color(0.9, 0.96, 1.0)],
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
