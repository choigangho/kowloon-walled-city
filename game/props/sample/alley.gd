extends Node3D
## 소품을 확인하는 견본 골목(폭 1.8m, 길이 20m). 실제 골목이 아니며 배치는 지어낸 것이다.

const WIDTH := 1.8
const LENGTH := 20.0


func _ready() -> void:
	_shell()
	for item: Array in [
		# 왼쪽 벽: 이름, 벽을 따라 들어간 거리(m)[, 높이]
		["gate_slat", 2.0], ["awning_zinc", 2.1, 2.5], ["switch_boxes", 0.55], ["lamp_tube", 3.5, 2.55], ["cable_coil", 0.6, 2.9],
		["pipe_soil", 3.75], ["pipe_bundle", 4.4], ["door_sheet", 5.6], ["sign_v_dentist", 6.5], ["meter_board", 7.3],
		["awning_bent", 8.8], ["shutter", 9.6], ["ac_window", 11.3], ["pipe_soil_branch", 11.8], ["window_steel", 13.1],
		["sign_v_clinic", 14.0], ["gate_scissor", 15.2], ["sign_h_metal", 15.2, 2.55], ["lamp_tube", 12.6, 2.6], ["mailboxes", 16.8], ["lamp_tube", 18.2, 2.5], ["ac_caged", 17.6, 3.1]]:
		_wall(item, -1)
	for item: Array in [
		["window_steel", 1.2], ["fan_exhaust", 2.6], ["pipe_soil", 3.3], ["sign_v_bones", 4.3], ["gate_scissor", 5.6], ["sign_h_dentist", 5.6, 2.5],
		["lamp_tube", 7.0, 2.6], ["ac_window", 7.6], ["cage_window", 9.1], ["pipe_bundle", 10.3], ["door_sheet", 11.3], ["sign_h_fish", 12.7, 2.5],
		["sign_s_candy", 12.4], ["pipe_meters", 13.6], ["gate_slat", 15.4], ["awning_zinc", 15.5, 2.5], ["sign_v_barber", 17.0], ["sign_s_repair", 17.6], ["door_sheet", 18.6]]:
		_wall(item, 1)
	for item: Array in [["tub_blue", -0.58, 6.55], ["basket_pile", 0.45, 3.9], ["barrel_red", 0.62, 8.0], ["water_cans", 0.55, 10.3], ["plant_pot", 0.72, 1.9],
			["plant_pot", 0.7, 9.4], ["shrine_door", -0.9, 6.35], ["basket_pile", 0.4, 13.7]]:
		PropKit.place(self, item[0], Vector3(item[1], 0, -item[2]), 90.0 if item[0] == "shrine_door" else item[2] * 40.0)
	PropKit.place(self, "lamp_bulb", Vector3(0.1, 2.95, -9.9))
	_overhead()


func _wall(item: Array, side: int) -> void:
	var y: float = item[2] if item.size() > 2 else _height(item[0])
	PropKit.place(self, item[0], Vector3(side * WIDTH / 2, y, -item[1]), -90.0 * side)


func _height(prop: String) -> float:
	for pair: Array in [["ac_window", 2.4], ["cage_window", 2.1], ["window_steel", 1.1], ["meter_board", 1.35], ["switch_boxes", 1.35], ["fan_exhaust", 2.2],
			["awning_bent", 2.45], ["mailboxes", 1.05], ["pipe_meters", 0.5], ["sign_v", 2.15], ["sign_s", 1.45]]:
		if prop.begins_with(pair[0]):
			return pair[1]
	return 0.0


func _overhead() -> void:
	# 사진(GW17592)처럼 머리 위 한쪽으로 몰린 굵은 다발과 가로지르는 가닥들
	for i in 5:
		PropKit.cables(self, Vector3(0.25, 3.0, -i * 4.0), Vector3(0.3, 2.95, -(i + 1) * 4.0), 34, 0.2, 0.4, i + 1)
		PropKit.cables(self, Vector3(-0.5, 3.15, -i * 4.0 - 1.0), Vector3(-0.4, 3.1, -(i + 1) * 4.0 - 1.0), 12, 0.1, 0.2, i + 20)
	for i in 12:
		PropKit.cables(self, Vector3(-0.88, 2.5 + 0.1 * (i % 5), -1.2 - i * 1.6), Vector3(0.88, 2.75 + 0.09 * (i % 4), -1.9 - i * 1.6), 5, 0.12, 0.16, i + 50)
	for i in 4:
		var x := -0.15 + i * 0.09
		var points := PackedVector3Array()
		for k in 11:
			points.append(Vector3(x + 0.04 * sin(k * 1.7 + i), 3.22 - 0.09 * (k % 2) - 0.03 * i, -k * 2.0))
		PropKit.hose(self, points, 0.011 + 0.003 * (i % 3), [Color(0.10, 0.13, 0.11), Color(0.22, 0.22, 0.2), Color(0.07, 0.10, 0.14), Color(0.2, 0.17, 0.12)][i])


func _shell() -> void:
	var wall := _surface("plaster", 0.7)
	var floor_material := _surface("floor", 0.6)
	_slab(Vector3(WIDTH, 0.2, LENGTH), Vector3(0, -0.1, -LENGTH / 2), floor_material)
	for side: int in [-1, 1]:
		_slab(Vector3(0.3, 6.0, LENGTH), Vector3(side * (WIDTH / 2 + 0.15), 3, -LENGTH / 2), wall)
	for i in 7:
		_slab(Vector3(WIDTH, 0.15, 1.9 if i != 3 else 0.9), Vector3(0, 3.55 + 0.25 * (i % 2), -1.4 - i * 2.9), wall)
	_slab(Vector3(WIDTH, 6, 0.2), Vector3(0, 3, -LENGTH - 0.1), wall)
	var environment := Environment.new()
	environment.background_mode = Environment.BG_COLOR
	environment.background_color = Color(0.05, 0.06, 0.07)
	environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	environment.ambient_light_color = Color(0.55, 0.65, 0.75)
	environment.ambient_light_energy = 0.2
	environment.tonemap_mode = Environment.TONE_MAPPER_FILMIC
	environment.glow_enabled = true
	environment.glow_intensity = 0.5
	environment.fog_enabled = true
	environment.fog_light_color = Color(0.10, 0.12, 0.13)
	environment.fog_density = 0.02
	var world := WorldEnvironment.new()
	world.environment = environment
	add_child(world)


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


func _slab(size: Vector3, at: Vector3, material: Material) -> void:
	var node := MeshInstance3D.new()
	node.mesh = BoxMesh.new()
	node.mesh.size = size
	node.mesh.material = material
	node.position = at
	add_child(node)
	node.create_trimesh_collision()
