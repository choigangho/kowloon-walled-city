class_name Cells
extends RefCounted
## 넓은 면을 칸마다 나눠 세운다. 한 덩어리로 두면 등 하나의 그림자에도 성채 전체를 다시 그리고,
## 한 덩어리에 닿는 등은 8개까지만 그려져(Mobile 렌더러) 나머지 등이 벽을 비추지 못한다.

## arrays는 세 점마다 삼각형 하나인 메시 자료(ARRAY_INDEX 없음). 등이 많은 성채는 작게, 바깥 동네는 크게 나눈다.
static func add(parent: Node3D, label: String, arrays: Array, material: Material, size := 12.0) -> void:
	if DisplayServer.get_name() == "headless":  # 보행 검사에는 충돌만 필요하다
		return
	var points: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
	var cells := {}
	for i in range(0, points.size(), 3):
		var key := Vector3i(((points[i] + points[i + 1] + points[i + 2]) / (3.0 * size)).floor())
		if key not in cells:
			cells[key] = PackedInt32Array()
		cells[key].append(i)
	for key: Vector3i in cells:
		var part := []
		part.resize(Mesh.ARRAY_MAX)
		for channel in Mesh.ARRAY_MAX:
			if arrays[channel] == null:
				continue
			var from = arrays[channel]
			var to = from.duplicate()
			to.resize(cells[key].size() * 3)
			var n := 0
			for i: int in cells[key]:
				to[n] = from[i]
				to[n + 1] = from[i + 1]
				to[n + 2] = from[i + 2]
				n += 3
			part[channel] = to
		var tool := SurfaceTool.new()
		tool.create_from_arrays(part)
		tool.index()
		var node := MeshInstance3D.new()
		node.name = "%s_%d_%d_%d" % [label, key.x, key.y, key.z]
		node.mesh = tool.commit()
		node.material_override = material
		parent.add_child(node)
