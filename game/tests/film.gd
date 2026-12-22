extends SceneTree
## B06 골목 입구에서 4층 높이까지 올라가 위층 연결로 B05를 지나는 길을 실제 이동으로 찍는다.
## xvfb-run godot --path game --fixed-fps 24 --write-movie 파일.avi --script res://tests/film.gd

var player: CharacterBody3D
var points: Array[Vector3] = []
var index := 1
var heading := Vector3.FORWARD


func _initialize() -> void:
	_run.call_deferred()


func _run() -> void:
	var main: Node = load("res://main.tscn").instantiate()
	root.add_child(main)
	player = main.get_node("Player")
	player.set_physics_process(false)
	# GPU 없는 곳에서도 찍을 수 있게 그림자와 계단 현상 줄이기를 끈다.
	root.msaa_3d = Viewport.MSAA_DISABLED
	for light in main.find_children("*", "DirectionalLight3D", true, false):
		light.shadow_enabled = false
	var data: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://data/route.json"))
	var stair: Dictionary
	for r: Dictionary in data.routes:
		if r.id == "B06":
			stair = r
	var h: float = data.h
	var ground: Array = stair.ground.duplicate()
	ground.reverse()
	for p: Array in ground:
		_add(p, 0.0)
	for level in 4:
		for i in 4:
			_add(stair.st[i], (level + [0.0, 0.5, 0.5, 1.0][i]) * h)
	var here := "B06"
	for next: String in ["B05", "B09"]:
		for r: Dictionary in data.routes:
			if r.kind == "link" and r.level == 4 and [r.a, r.b] in [[here, next], [next, here]]:
				var path: Array = r.path.duplicate()
				if r.a != here:
					path.reverse()
				for p: Array in path:
					_add(p, 4 * h)
				here = next
				break
	print("도착할 곳 ", here, " 점 ", points.size())
	player.position = points[0] + Vector3.UP * 0.05
	heading = (points[2] - points[0]).normalized()
	while index < points.size():
		await physics_frame
		var gap := points[index] - player.position
		gap.y = 0
		if gap.length() < 0.12:
			index += 1
			continue
		player.step(gap.normalized() * minf(2.3, gap.length() * 60.0), 1.0 / 60.0)
		var ahead := points[mini(index + 1, points.size() - 1)] - player.position if gap.length() < 0.5 else points[index] - player.position
		ahead.y = 0
		if ahead.length() > 0.2:
			heading = heading.slerp(ahead.normalized(), 0.07).normalized()
		player.rotation.y = atan2(-heading.x, -heading.z)
	quit()


func _add(p: Array, y: float) -> void:
	points.append(Vector3(p[0] - 90.0, y, -(p[1] - 150.0)))
