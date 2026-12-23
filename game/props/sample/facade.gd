extends Node3D
## 겉면 소품을 확인하는 견본 벽(폭 13m, 5층). 실제 건물이 아니며 배치는 지어낸 것이다.

const FLOOR := 2.7
const VIEWS := {
	"facade_all": [0.0, 7.0, 13.6, 0.0, 6.7, 0.0], "facade_low": [-2.2, 3.4, 6.2, -3.4, 3.0, 0.0],
	"facade_mid": [2.4, 7.2, 6.6, 3.4, 6.6, 0.0], "facade_up": [-1.5, 1.6, 4.6, -3.4, 8.5, 0.0],
}
## 층마다 [소품, 가로 자리, 층 바닥에서의 높이]
const ROWS := [
	[["gate_white", -5.0, 0], ["awning_canvas", -5.0, 2.35], ["box_red", -3.6, 1.4], ["shutter_brown", -2.2, 0], ["gate_folded", 0.2, 0],
		["awning_stripe", 0.2, 2.3], ["gate_leaf_dark", 2.2, 0], ["lamp_tube_short", 2.2, 2.35], ["home_door_bars", 3.8, 0], ["home_door_teal", 5.2, 0]],
	[["balcony_heart", -4.6, 0.1], ["win_ac", -2.2, 0.95], ["cage_arch", 0.1, 0.75], ["win_floral", 2.0, 0.95], ["balcony_tarp", 4.7, 0.1]],
	[["cage_mesh", -5.2, 0.75], ["win_teal_open", -3.5, 0.95], ["win_wide_teal", -1.5, 0.9], ["ac_slots", 0.2, 1.4], ["cage_lattice", 1.8, 0.75], ["win_cream", 3.6, 0.95], ["cage_blue", 5.2, 0.75]],
	[["balcony_arch", -4.6, 0.1], ["win_lattice", -2.2, 0.95], ["rack_plants", 0.1, 0.8], ["ac_brown", 1.6, 1.4], ["balcony_room", 4.6, 0.1]],
	[["cage_white", -5.2, 0.75], ["win_ochre", -3.7, 0.95], ["win_wide_board", -1.6, 0.9], ["win_rust", 0.4, 0.95], ["cage_shut", 2.3, 0.75], ["win_louvre", 4.0, 0.95], ["cage_heart", 5.4, 0.75]],
]


func _ready() -> void:
	var wall := StandardMaterial3D.new()
	wall.albedo_texture = load("res://props/tex/plaster.jpg")
	wall.normal_enabled = true
	wall.normal_texture = load("res://props/tex/plaster_n.jpg")
	wall.uv1_triplanar = true
	wall.uv1_scale = Vector3.ONE * 0.5
	_slab(Vector3(13.4, FLOOR * 5 + 0.6, 0.3), Vector3(0, FLOOR * 2.5 + 0.3, -0.15), wall)
	_slab(Vector3(13.4, 0.2, 6), Vector3(0, -0.1, 3), wall)
	for level in ROWS.size():
		_slab(Vector3(13.4, 0.14, 0.12), Vector3(0, level * FLOOR, 0.06), wall)
		for item: Array in ROWS[level]:
			PropKit.place(self, item[0], Vector3(item[1], level * FLOOR + item[2], 0))
		for pipe: Array in [["pipe_soil_wires", -2.95], ["pipe_pair_slim", -0.95 if level != 2 and level != 4 else -0.15], ["pipe_cross", 2.85], ["cable_riser", 6.45], ["pipe_soil_mended", -6.5]]:
			if level == 0 and pipe[0] == "pipe_soil_wires":
				continue  # 1층은 셔터 자리
			PropKit.place(self, pipe[0], Vector3(pipe[1], level * FLOOR, 0))
	PropKit.place(self, "rack_shirts", Vector3(-1.5, 3 * FLOOR - 0.35, 0))
	PropKit.place(self, "rack_bare", Vector3(0.2, 3 * FLOOR + 0.35, 0))
	PropKit.place(self, "antenna_wall", Vector3(1.2, 4 * FLOOR + 1.6, 0))
	for k in 4:
		PropKit.cables(self, Vector3(-6.5, FLOOR * (k + 1) - 0.12, 0.2), Vector3(6.5, FLOOR * (k + 1) - 0.05, 0.2), 6, 0.06, 0.12, k)
	var environment := Environment.new()
	environment.background_mode = Environment.BG_COLOR
	environment.background_color = Color(0.62, 0.65, 0.66)
	environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	environment.ambient_light_color = Color(0.86, 0.92, 1.0)
	environment.ambient_light_energy = 0.55
	environment.tonemap_mode = Environment.TONE_MAPPER_FILMIC
	var world := WorldEnvironment.new()
	world.environment = environment
	add_child(world)
	var sun := DirectionalLight3D.new()
	sun.rotation_degrees = Vector3(-48, 32, 0)
	sun.light_energy = 1.9
	sun.light_color = Color(1.0, 0.95, 0.86)
	sun.shadow_enabled = true
	sun.directional_shadow_max_distance = 40
	add_child(sun)


func _slab(size: Vector3, at: Vector3, material: Material) -> void:
	var node := MeshInstance3D.new()
	node.mesh = BoxMesh.new()
	node.mesh.size = size
	node.material_override = material
	node.position = at
	add_child(node)
