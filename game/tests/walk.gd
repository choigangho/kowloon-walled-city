extends SceneTree
## 실제 충돌로 모든 계단실과 위층 연결을 왕복한다.
## godot --headless --fixed-fps 60 --path game --script res://tests/walk.gd -- 몫 전체몫 [종류나 번호, 쉼표로 여럿]

const SPEED := 3.0

var player: CharacterBody3D
var failures := 0
var distance := 0.0


func _initialize() -> void:
	_run.call_deferred()


func _run() -> void:
	var args := OS.get_cmdline_user_args()
	var part := int(args[0]) if args.size() > 1 else 0
	var parts := int(args[1]) if args.size() > 1 else 1
	var main: Node = load("res://main.tscn").instantiate()
	root.add_child(main)
	player = main.get_node("Player")
	player.set_physics_process(false)
	await physics_frame
	await physics_frame
	var data: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://data/route.json"))
	var routes: Array = data.routes
	for i in routes.size():
		if i % parts != part or args.size() > 2 and not _picked(routes[i], args[2].split(",")):
			continue
		var points := _points(routes[i])
		await _walk(points, "%s 가기" % _label(routes[i]))
		points.reverse()
		await _walk(points, "%s 오기" % _label(routes[i]))
	print("몫 %d: 실패 %d, 걸은 거리 %.0fm" % [part, failures, distance])
	quit(mini(failures, 1))


func _picked(route: Dictionary, names: PackedStringArray) -> bool:
	return route.kind in names or route.id in names or route.get("house", "") in names


func _label(route: Dictionary) -> String:
	match route.kind:
		"link": return "%s %s-%s" % [route.id, route.a, route.b]
		"stair": return "계단실 %s" % route.id
		"hall": return "복도 %s" % route.id
		"home": return "%s %s %s" % [route.use, route.id, route.house]
		"front": return "골목 문 %s %s" % [route.id, route.house]
		"yamen": return "관아 %s" % route.id
		"temple": return "天后廟 %s" % route.id
		"street": return "바깥 %s" % route.id
		"around": return "주변 %s" % route.id
		"roof": return "옥상 %s %s-%s" % [route.id, route.a, route.b]
	return "골목 %s" % route.id


func _points(route: Dictionary) -> Array[Vector3]:
	var out: Array[Vector3] = []
	for p: Array in route.pts:
		out.append(_at(p, p[2]))
	return out


func _at(p: Array, y: float) -> Vector3:
	return Vector3(p[0] - 90.0, y, -(p[1] - 150.0))


func _walk(points: Array[Vector3], label: String) -> void:
	player.position = points[0] + Vector3.UP * 0.05
	player.velocity = Vector3.ZERO
	await physics_frame
	for i in range(1, points.size()):
		var target := points[i]
		var limit := int((points[i - 1].distance_to(target) / SPEED + 1.0) * 60.0 * 1.5)
		while limit > 0:
			var gap := target - player.position
			gap.y = 0.0
			if gap.length() < 0.07:
				break
			player.step(gap.normalized() * minf(SPEED, gap.length() * 60.0), 1.0 / 60.0)
			limit -= 1
			await physics_frame
		for wait in 30:  # 가파른 계단을 내려오다 잠깐 떠 있을 수 있어, 높이를 재기 전에 제자리에서 내려앉게 한다
			if limit <= 0 or absf(player.position.y - target.y) <= 0.35:
				break
			player.step(Vector3.ZERO, 1.0 / 60.0)
			await physics_frame
		if limit <= 0 or absf(player.position.y - target.y) > 0.35:
			failures += 1
			for c in player.get_slide_collision_count():
				var hit := player.get_slide_collision(c)
				print("  닿음 ", hit.get_position(), " 법선 ", hit.get_normal())
			print("막힘: %s, 지점 %d/%d, 목표 %s, 지금 %s" % [label, i, points.size() - 1, target, player.position])
			return
		distance += points[i - 1].distance_to(target)
