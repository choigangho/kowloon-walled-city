extends Node3D
## 건물 모형을 읽어 화면과 충돌로 만든다. 데이터는 tools/graybox/plan.py 가 만든다.

const PLASTERED := ["walls", "slabs", "bridges"]  # 계단실처럼 안에서 보이는 면은 시멘트로 칠한다
const COLORS := {
	"walls": Color(0.62, 0.62, 0.62), "slabs": Color(0.46, 0.46, 0.46),
	"bridges": Color(0.56, 0.55, 0.51),
	"context": Color(0.30, 0.33, 0.37), "ground": Color(0.40, 0.37, 0.33),
}


func _ready() -> void:
	for group: String in COLORS:
		var instance := MeshInstance3D.new()
		instance.name = group
		instance.mesh = _mesh(load_triangles(group), COLORS[group], group in PLASTERED)
		add_child(instance)
	var body := StaticBody3D.new()
	var shape := CollisionShape3D.new()
	var faces := ConcavePolygonShape3D.new()
	faces.backface_collision = true
	faces.set_faces(load_triangles("collide"))
	shape.shape = faces
	body.add_child(shape)
	add_child(body)
	var alley := Alley.new()
	add_child(alley)
	alley.interior = Interior.new()
	add_child(alley.interior)
	alley.environment = _light()


static func load_triangles(group: String) -> PackedVector3Array:
	var values := FileAccess.get_file_as_bytes("res://data/%s.bin" % group).to_float32_array()
	var points := PackedVector3Array()
	points.resize(values.size() / 3)
	for i in points.size():
		points[i] = Vector3(values[i * 3], values[i * 3 + 1], values[i * 3 + 2])
	return points


func _mesh(points: PackedVector3Array, color: Color, plastered: bool) -> ArrayMesh:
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
			colors[i + j] = Color(shade, shade, shade)
	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = vertices
	arrays[Mesh.ARRAY_COLOR] = colors
	arrays[Mesh.ARRAY_NORMAL] = normals
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	var material := StandardMaterial3D.new()
	material.albedo_color = color
	material.vertex_color_use_as_albedo = true
	material.roughness = 1.0
	material.cull_mode = BaseMaterial3D.CULL_DISABLED
	if plastered:
		material.albedo_texture = load("res://props/tex/plaster.jpg")
		material.normal_enabled = true
		material.normal_texture = load("res://props/tex/plaster_n.jpg")
		material.uv1_triplanar = true
		material.uv1_world_triplanar = true
		material.uv1_scale = Vector3(0.45, 0.3, 0.45)
		material.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS_ANISOTROPIC
		material.albedo_color = color * 1.5  # 시멘트 그림이 어두워 밝기를 맞춘다
	mesh.surface_set_material(0, material)
	return mesh


func _light() -> Environment:
	var sun := DirectionalLight3D.new()
	sun.rotation_degrees = Vector3(-58, 35, 0)
	sun.shadow_enabled = true
	sun.directional_shadow_max_distance = 120.0
	add_child(sun)
	var environment := Environment.new()
	environment.background_mode = Environment.BG_COLOR
	environment.background_color = Color(0.70, 0.76, 0.80)
	environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	environment.ambient_light_color = Color(0.75, 0.80, 0.88)
	environment.ambient_light_energy = 0.7
	var node := WorldEnvironment.new()
	environment.reflected_light_source = Environment.REFLECTION_SOURCE_DISABLED
	environment.fog_light_color = Color(0.05, 0.06, 0.065)
	environment.fog_sky_affect = 0.0
	node.environment = environment
	add_child(node)
	return environment
