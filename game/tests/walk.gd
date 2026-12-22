extends SceneTree
## 실제 충돌로 모든 계단실과 위층 연결을 왕복한다.
## godot --headless --fixed-fps 60 --path game --script res://tests/walk.gd -- 몫 전체몫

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
		if i % parts != part:
			continue
		var points := _points(routes[i], data.h)
		await _walk(points, "%s 가기" % _label(routes[i]))
		points.reverse()
		await _walk(points, "%s 오기" % _label(routes[i]))
	print("몫 %d: 실패 %d, 걸은 거리 %.0fm" % [part, failures, distance])
	quit(mini(failures, 1))


func _label(route: Dictionary) -> String:
	return "%s %s-%s" % [route.id, route.a, route.b] if route.kind == "link" else "계단실 %s" % route.id


func _points(route: Dictionary, height: float) -> Array[Vector3]:
	var out: Array[Vector3] = []
	if route.kind == "link":
		for p: Array in route.path:
			out.append(_at(p, route.level * height))
		return out
	var ground: Array = route.ground.duplicate()
	ground.reverse()
	for p: Array in ground:
		out.append(_at(p, 0.0))
	for level in int(route.floors):
		var z := level * height
		out.append(_at(route.st[0], z))
		out.append(_at(route.st[1], z + height / 2))
		out.append(_at(route.st[2], z + height / 2))
		out.append(_at(route.st[3], z + height))
	out.append(_at(route.start, route.floors * height))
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
		if limit <= 0 or absf(player.position.y - target.y) > 0.35:
			failures += 1
			for c in player.get_slide_collision_count():
				var hit := player.get_slide_collision(c)
				print("  닿음 ", hit.get_position(), " 법선 ", hit.get_normal())
			print("막힘: %s, 지점 %d/%d, 목표 %s, 지금 %s" % [label, i, points.size() - 1, target, player.position])
			return
		distance += points[i - 1].distance_to(target)
