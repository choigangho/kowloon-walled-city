extends Node3D
## 건물 모형을 읽어 화면과 충돌로 만든다. 데이터는 tools/graybox/plan.py 가 만든다.

const PLASTERED := ["bridges"]  # 계단실처럼 안에서 보이는 면은 시멘트로 칠한다
const COLORS := {
	"walls": Color(0.62, 0.62, 0.62), "slabs": Color(0.46, 0.46, 0.46),
	"roofs": Color(0.60, 0.60, 0.55),
	"bridges": Color(0.56, 0.55, 0.51),
	"context": Color(0.30, 0.33, 0.37), "ground": Color(0.40, 0.37, 0.33),
}


func _ready() -> void:
	for group: String in COLORS:
		var material: Material
		if group in ["walls", "context"]:
			material = Roof.plain("facade")
		elif group in ["slabs", "roofs"]:
			material = Roof.plain("roof")
		else:
			material = _plain(group, COLORS[group])
		Cells.add(self, group, _arrays(group, COLORS[group]), material)
	var roof := Roof.new()
	add_child(roof)
	add_child(Facade.new())
	var town := Yamen.new()
	add_child(town)
	add_child(Backdrop.new())  # 먼 산, 바다, 공항, 아파트
	add_child(Vehicles.new())
	var body := StaticBody3D.new()
	var shape := CollisionShape3D.new()
	var faces := ConcavePolygonShape3D.new()
	faces.backface_collision = true
	faces.set_faces(load_triangles("collide"))
	shape.shape = faces
	body.collision_layer |= Look.SHELL
	body.add_child(shape)
	add_child(body)
	var alley := Alley.new()
	add_child(alley)
	alley.interior = Interior.new()
	add_child(alley.interior)
	add_child(Marks.new())  # 벽에 덧붙인 얼룩과 붙임 종이
	alley.environment = _light(alley.look)
	alley.look.interior = alley.interior
	alley.look.name = "Look"
	add_child(alley.look)
	var lamps: Array[Array] = alley.interior.lamps()
	for lamp: OmniLight3D in find_children("*", "OmniLight3D", true, false):
		lamps.append([lamp.global_position, lamp.omni_range])
	if DisplayServer.get_name() != "headless":  # 보행 검사에는 충돌만 필요하다
		await RenderingServer.frame_post_draw  # 한 번 그리기 전에 노드를 지우면 엔진이 메모리를 0.8GB 더 잡고 돌려주지 않는다
		PropKit.gather(roof.things, 24.0, lamps)
		PropKit.gather(town.things, 24.0, lamps)
		await get_tree().physics_frame  # 충돌이 자리 잡은 뒤에 고른다
		alley.look.sort_casters(self)


## 큰 파일은 plan.py가 압축해 .z로 둔다.
static func load_values(name: String) -> PackedFloat32Array:
	var packed := "res://data/%s.z" % name
	if FileAccess.file_exists(packed):
		return FileAccess.get_file_as_bytes(packed).decompress_dynamic(-1, FileAccess.COMPRESSION_DEFLATE).to_float32_array()
	return FileAccess.get_file_as_bytes("res://data/%s.bin" % name).to_float32_array()


static func load_triangles(group: String) -> PackedVector3Array:
	var values := load_values(group)
	var points := PackedVector3Array()
	points.resize(values.size() / 3)
	for i in points.size():
		points[i] = Vector3(values[i * 3], values[i * 3 + 1], values[i * 3 + 2])
	return points


func _arrays(group: String, color: Color) -> Array:
	var points := load_triangles(group)
	var look := FileAccess.get_file_as_bytes("res://data/%s_look.bin" % group).to_float32_array()  # 외벽만 있다
	var bounds := PackedVector2Array()
	bounds.resize(points.size())
	# 데이터는 반시계 방향이 바깥쪽이고 Godot은 시계 방향이 앞면이라 두 점을 바꾼다.
	var vertices := points.duplicate()
	var normals := PackedVector3Array()
	var colors := PackedColorArray()
	normals.resize(points.size())
	colors.resize(points.size())
	for i in range(0, points.size(), 3):
		vertices[i + 1] = points[i + 2]
		vertices[i + 2] = points[i + 1]
		var normal := (points[i + 1] - points[i]).cross(points[i + 2] - points[i]).normalized()
		# 회색뿐인 모형에서 면이 구분되도록 향한 쪽에 따라 밝기를 조금 바꾼다.
		var shade := 0.78 + 0.22 * normal.dot(Vector3(0.75, 0.25, 0.6))
		for j in 3:
			normals[i + j] = normal
			if look:
				colors[i + j] = Color(look[i], 0, 0)
				bounds[i + j] = Vector2(look[i + 1], look[i + 2])
			elif group in ["slabs", "roofs"]:
				colors[i + j] = color
			else:
				colors[i + j] = Color(shade, shade, shade)
	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = vertices
	arrays[Mesh.ARRAY_COLOR] = colors
	arrays[Mesh.ARRAY_NORMAL] = normals
	arrays[Mesh.ARRAY_TEX_UV2] = bounds
	return arrays


func _plain(group: String, color: Color) -> StandardMaterial3D:
	var material := StandardMaterial3D.new()
	material.albedo_color = color
	material.vertex_color_use_as_albedo = true
	material.roughness = 1.0
	material.cull_mode = BaseMaterial3D.CULL_DISABLED
	if group in PLASTERED:
		material.albedo_texture = load("res://props/tex/plaster.jpg")
		material.normal_enabled = true
		material.normal_texture = load("res://props/tex/plaster_n.jpg")
		material.uv1_triplanar = true
		material.uv1_world_triplanar = true
		material.uv1_scale = Vector3(0.45, 0.3, 0.45)
		material.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS_ANISOTROPIC
		material.albedo_color = color * 1.5  # 시멘트 그림이 어두워 밝기를 맞춘다
	return material


func _light(look: Look) -> Environment:
	var sun := DirectionalLight3D.new()
	sun.rotation_degrees = Vector3(-58, 35, 0)
	sun.shadow_enabled = true
	sun.light_color = Color(1.0, 0.93, 0.80)
	sun.light_energy = 1.35
	sun.directional_shadow_max_distance = 120.0
	sun.layers = Look.HIDDEN  # 비침 상자는 그림자 없이 찍으므로 햇빛이 벽을 뚫고 들지 않게 뺀다
	sun.shadow_caster_mask = Look.SUNLIT  # 그늘에만 있는 것과 집, 복도의 물건은 햇빛 그림자를 만들지 않는다
	look.sun = sun
	add_child(sun)
	var environment := Environment.new()
	var sky := ProceduralSkyMaterial.new()  # 뿌연 여름 하늘
	sky.sky_top_color = Color(0.40, 0.53, 0.68)
	sky.sky_horizon_color = Color(0.74, 0.77, 0.78)
	sky.ground_horizon_color = Color(0.74, 0.77, 0.78)
	sky.ground_bottom_color = Color(0.52, 0.46, 0.38)
	sky.sky_curve = 0.12
	environment.sky = Sky.new()
	environment.sky.sky_material = sky
	environment.background_mode = Environment.BG_SKY
	environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	environment.ambient_light_color = Color(0.75, 0.80, 0.88)
	environment.ambient_light_energy = 0.7
	var node := WorldEnvironment.new()
	environment.reflected_light_source = Environment.REFLECTION_SOURCE_DISABLED
	environment.fog_light_color = Color(0.05, 0.06, 0.065)
	environment.fog_sky_affect = 0.0
	environment.tonemap_mode = Environment.TONE_MAPPER_FILMIC
	environment.tonemap_white = 3.0
	node.environment = environment
	node.camera_attributes = look.attributes
	add_child(node)
	return environment
