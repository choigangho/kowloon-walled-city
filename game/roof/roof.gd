class_name Roof
extends Node3D
## 옥상의 판잣집, 빨래, 물탱크, 안테나. 데이터는 tools/roof/build.py 가 만든다.

const FLOATS := 11

static var ladders: Array[Dictionary] = []  # 오르내릴 수 있는 사다리: 벽 밑 자리, 높이, 벽에서 나오는 방향

var data: Dictionary


func _ready() -> void:
	data = JSON.parse_string(FileAccess.get_file_as_string("res://data/roof.json"))
	ladders.clear()
	for l: Array in data.get("ladders", []):
		ladders.append({"foot": Vector3(l[0], l[1], l[2]), "high": l[3], "out": Vector3(l[4], 0, l[5])})
	_surfaces()
	for item: Dictionary in data.props:
		var node := PropKit.place(self, item.prop, _v(item.at), item.yaw)
		if item.has("tall"):
			node.scale.y = item.tall
		if item.has("long"):  # 틈의 길이에 맞춘 널
			node.scale.z = item.long
	for i in data.cables.size():
		var c: Array = data.cables[i]
		PropKit.cables(self, _v(c[0]), _v(c[1]), int(c[2]), c[3], c[4], i + 1)
	for prop: String in data.many:
		many(self, prop, data.many[prop])
	var body := StaticBody3D.new()
	for s: Array in data.solids:
		var shape := CollisionShape3D.new()
		var box := BoxShape3D.new()
		box.size = _v(s[1])
		shape.shape = box
		shape.position = _v(s[0])
		shape.rotation_degrees.y = s[2]
		body.add_child(shape)
	add_child(body)


## 걸어서 갈 수 없는 옥상의 물건은 한꺼번에 그린다.
static func many(parent: Node3D, prop: String, spots: Array) -> void:
	var groups := {}
	for s: Array in spots:
		var key := Vector2i(floori(s[0] / 30.0), floori(s[2] / 30.0))
		if key not in groups:
			groups[key] = []
		groups[key].append(Transform3D(Basis(Vector3.UP, deg_to_rad(s[3])), Vector3(s[0], s[1], s[2])))
	var scene: Node3D = (load(PropKit.FOLDER + prop + ".gltf") as PackedScene).instantiate()
	for mesh: MeshInstance3D in scene.find_children("*", "MeshInstance3D", true, false):
		for key: Vector2i in groups:
			var multi := MultiMesh.new()
			multi.transform_format = MultiMesh.TRANSFORM_3D
			multi.mesh = mesh.mesh
			multi.instance_count = groups[key].size()
			for i: int in groups[key].size():
				multi.set_instance_transform(i, groups[key][i] * mesh.transform)
			var node := MultiMeshInstance3D.new()
			node.multimesh = multi
			node.material_override = mesh.material_override
			parent.add_child(node)
	scene.free()


func _surfaces() -> void:
	if DisplayServer.get_name() == "headless":  # 보행 검사에는 충돌만 필요하다
		return
	var values := FileAccess.get_file_as_bytes("res://data/roof.bin").to_float32_array()
	var cloth := StandardMaterial3D.new()
	cloth.vertex_color_use_as_albedo = true
	cloth.cull_mode = BaseMaterial3D.CULL_DISABLED
	cloth.roughness = 0.95
	cloth.backlight_enabled = true
	cloth.backlight = Color(0.12, 0.12, 0.12)
	var materials := {"cement": plain("roof"), "sheet": sheet("zinc", false), "wood": sheet("wood", true), "cloth": cloth, "tin": sheet("zinc", false)}
	materials.tin.set_shader_parameter("gain", 8.0)  # 항공사진에서 읽은 지붕 색. 햇빛에 바랜 밝은 함석
	materials.tin.set_shader_parameter("worn", 0.4)
	materials.tin.set_shader_parameter("even", 0.65)
	for part: Dictionary in data.parts:
		var arrays := []
		arrays.resize(Mesh.ARRAY_MAX)
		var points := PackedVector3Array()
		var normals := PackedVector3Array()
		var uvs := PackedVector2Array()
		var colors := PackedColorArray()
		for i in int(part.count):
			var o := (int(part.start) + i) * FLOATS
			points.append(Vector3(values[o], values[o + 1], values[o + 2]))
			normals.append(Vector3(values[o + 3], values[o + 4], values[o + 5]))
			uvs.append(Vector2(values[o + 6], values[o + 7]))
			colors.append(Color(values[o + 8], values[o + 9], values[o + 10]))
		arrays[Mesh.ARRAY_VERTEX] = points
		arrays[Mesh.ARRAY_NORMAL] = normals
		arrays[Mesh.ARRAY_TEX_UV] = uvs
		arrays[Mesh.ARRAY_COLOR] = colors
		var mesh := ArrayMesh.new()
		mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
		var node := MeshInstance3D.new()
		node.mesh = mesh
		node.material_override = materials[part.material]
		add_child(node)


## 시멘트 계열 재질. key는 이 폴더의 셰이더 이름(roof, facade)
static func plain(key: String) -> ShaderMaterial:
	var material := ShaderMaterial.new()
	material.shader = load("res://roof/%s.gdshader" % key)
	material.set_shader_parameter("plaster", load("res://props/tex/plaster.jpg"))
	material.set_shader_parameter("plaster_n", load("res://props/tex/plaster_n.jpg"))
	material.set_shader_parameter("grime", load("res://alley/grime.png"))
	return material


static func sheet(key: String, planks: bool) -> ShaderMaterial:
	var material := ShaderMaterial.new()
	material.shader = load("res://roof/sheet.gdshader")
	material.set_shader_parameter("tex", load("res://props/tex/%s.jpg" % key))
	material.set_shader_parameter("rust", load("res://props/tex/rust.jpg"))
	material.set_shader_parameter("grime", load("res://alley/grime.png"))
	material.set_shader_parameter("planks", planks)
	return material


func _v(p: Array) -> Vector3:
	return Vector3(p[0], p[1], p[2])
