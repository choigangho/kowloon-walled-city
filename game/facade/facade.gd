class_name Facade
extends Node3D
## 성채 바깥에서 보이는 외벽의 2층 이상. 데이터는 tools/facade/build.py 가 만들고, 같은 칸을 쓰는 주변 동네 건물의 자리는 around_*_facade.bin 에서 읽는다. 아직 굽지 않았으면 그림 외벽만 보인다.

const FLOATS := 14  # 꼭짓점: 자리 3, 방향 3, UV 2, 재질과 색 자리 2, 색 4
const ITEM := 11  # 칸: 모양 번호, 자리 3, 벽 방향 2, 폭과 높이 배율, 벽 색, 철물 색, 난수
const CHUNK := 32.0


func _ready() -> void:
	if DisplayServer.get_name() == "headless":  # 걸어서 닿지 않는 높이라 충돌이 없다
		return
	if not FileAccess.file_exists("res://data/facade.json"):
		return
	var data: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://data/facade.json"))
	var meshes := _meshes(data.meshes)
	var values := FileAccess.get_file_as_bytes("res://data/facade.bin").to_float32_array()
	for file: String in DirAccess.get_files_at("res://data"):
		if file.begins_with("around_") and file.ends_with("_facade.bin"):
			values.append_array(FileAccess.get_file_as_bytes("res://data/" + file).to_float32_array())
	var groups := {}
	for o in range(0, values.size(), ITEM):
		var key := Vector3i(int(values[o]), floori(values[o + 1] / CHUNK), floori(values[o + 3] / CHUNK))
		if key not in groups:
			groups[key] = PackedInt32Array()
		groups[key].append(o)
	for key: Vector3i in groups:
		var spots: PackedInt32Array = groups[key]
		var multi := MultiMesh.new()
		multi.transform_format = MultiMesh.TRANSFORM_3D
		multi.use_custom_data = true
		multi.mesh = meshes[key.x]
		multi.instance_count = spots.size()
		for i in spots.size():
			var o := spots[i]
			var along := Vector3(values[o + 4], 0, values[o + 5])
			var basis := Basis(along * values[o + 6], Vector3(0, values[o + 7], 0), along.cross(Vector3.UP))
			multi.set_instance_transform(i, Transform3D(basis, Vector3(values[o + 1], values[o + 2], values[o + 3])))
			multi.set_instance_custom_data(i, Color(values[o + 8], values[o + 9], values[o + 10]))
		var node := MultiMeshInstance3D.new()
		node.multimesh = multi
		add_child(node)


func _meshes(parts: Array) -> Array[ArrayMesh]:
	var materials: Array[ShaderMaterial] = []
	for shader: String in ["facade", "facade_bars"]:  # 가는 쇠막대는 두 번째 면에 따로 그린다
		var material := ShaderMaterial.new()
		material.shader = load("res://facade/%s.gdshader" % shader)
		for key: String in ["plaster", "plaster_n", "zinc", "rust"]:
			material.set_shader_parameter(key, load("res://props/tex/%s.jpg" % key))
		material.set_shader_parameter("grime", load("res://alley/grime.png"))
		materials.append(material)
	var file := FileAccess.open("res://data/facade_mesh.bin", FileAccess.READ)
	var result: Array[ArrayMesh] = []
	for part: Dictionary in parts:
		var mesh := ArrayMesh.new()
		for k in part.surfaces.size():
			var size: Array = part.surfaces[k]
			if size[1] == 0:
				continue
			mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, _arrays(file, int(size[0]), int(size[1])))
			mesh.surface_set_material(mesh.get_surface_count() - 1, materials[k])
		result.append(mesh)
	return result


## 꼭짓점은 자리, 방향, UV, 재질과 색 자리, 색 순서로 따로 모여 있다. 반정밀도 실수를 그림으로 여겨 한꺼번에 바꾼다. 하나씩 읽으면 종류가 많아 오래 걸린다.
func _arrays(file: FileAccess, vertices: int, indices: int) -> Array:
	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	var image := Image.create_from_data(FLOATS, vertices, false, Image.FORMAT_RH, file.get_buffer(vertices * FLOATS * 2))
	image.convert(Image.FORMAT_RF)
	var bytes := image.get_data()
	var size := vertices * 4
	arrays[Mesh.ARRAY_VERTEX] = bytes.slice(0, size * 3).to_vector3_array()
	arrays[Mesh.ARRAY_NORMAL] = bytes.slice(size * 3, size * 6).to_vector3_array()
	arrays[Mesh.ARRAY_TEX_UV] = bytes.slice(size * 6, size * 8).to_vector2_array()
	arrays[Mesh.ARRAY_TEX_UV2] = bytes.slice(size * 8, size * 10).to_vector2_array()
	arrays[Mesh.ARRAY_COLOR] = bytes.slice(size * 10, size * 14).to_color_array()
	var order := PackedInt32Array()
	bytes = file.get_buffer(indices * 2)
	order.resize(indices)
	for i in indices:
		order[i] = bytes.decode_u16(i * 2)
	arrays[Mesh.ARRAY_INDEX] = order
	return arrays
