class_name Backdrop
extends Node3D
## 옥상에서 보이는 먼 배경: 산, 바다, 공항, 먼 아파트. 데이터는 tools/around/far.py가 만든다. 충돌은 동네와 맞붙은 땅에만 있다.

const KINDS: Array[String] = ["far_plain", "far_roof", "far_slab", "far_tower", "far_low", "far_ribbon", "far_glass", "far_land", "far_sea", "far_leaf"]  # 순서는 far.gdshader의 kind


func _ready() -> void:
	if not FileAccess.file_exists("res://data/far.json"):
		return
	var body := StaticBody3D.new()
	var shape := CollisionShape3D.new()
	var faces := ConcavePolygonShape3D.new()
	faces.backface_collision = true
	faces.set_faces(preload("res://world.gd").load_triangles("far_collide"))
	shape.shape = faces
	body.add_child(shape)
	add_child(body)
	if DisplayServer.get_name() == "headless":  # 보행 검사에는 충돌만 필요하다
		return
	var info: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://data/far.json"))
	var bytes := FileAccess.get_file_as_bytes("res://data/far.bin").decompress(int(info.size), FileAccess.COMPRESSION_GZIP)
	var at := 0
	for part: Dictionary in info.parts:
		var n := int(part.points)
		var arrays := []
		arrays.resize(Mesh.ARRAY_MAX)
		arrays[Mesh.ARRAY_VERTEX] = bytes.slice(at, at + n * 12).to_vector3_array()
		arrays[Mesh.ARRAY_NORMAL] = bytes.slice(at + n * 12, at + n * 24).to_vector3_array()
		arrays[Mesh.ARRAY_TEX_UV] = bytes.slice(at + n * 24, at + n * 32).to_vector2_array()
		arrays[Mesh.ARRAY_COLOR] = bytes.slice(at + n * 32, at + n * 48).to_color_array()
		at += n * 48
		arrays[Mesh.ARRAY_INDEX] = bytes.slice(at, at + int(part.corners) * 4).to_int32_array()
		at += int(part.corners) * 4
		var mesh := ArrayMesh.new()
		mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
		var node := MeshInstance3D.new()
		node.mesh = mesh
		_show(node, part.material)
	_trees(bytes.slice(at).to_float32_array(), int(info.trees))


## 나무 덩어리: 자리 3, 폭, 높이, 방향, 밝기
func _trees(values: PackedFloat32Array, count: int) -> void:
	var ball := SphereMesh.new()
	ball.radius = 1.0
	ball.height = 2.0
	ball.radial_segments = 7
	ball.rings = 3
	var many := MultiMesh.new()
	many.transform_format = MultiMesh.TRANSFORM_3D
	many.use_colors = true
	many.mesh = ball
	many.instance_count = count
	for i in count:
		var o := i * 7
		var size := Vector3(values[o + 3], values[o + 4], values[o + 3])
		var turn := Basis(Vector3.UP, deg_to_rad(values[o + 5])) * Basis.from_scale(size)
		many.set_instance_transform(i, Transform3D(turn, Vector3(values[o], values[o + 1], values[o + 2])))
		many.set_instance_color(i, Color(values[o + 6] / 1.3, 1.0, 1.0))
	var node := MultiMeshInstance3D.new()
	node.multimesh = many
	_show(node, "far_leaf")


func _show(node: GeometryInstance3D, kind: String) -> void:
	var material := ShaderMaterial.new()
	material.shader = load("res://around/far.gdshader")
	material.set_shader_parameter("kind", KINDS.find(kind))
	if kind == "far_land":
		material.set_shader_parameter("land_map", load("res://data/far_land.png"))
	node.name = kind
	node.material_override = material
	node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(node)
