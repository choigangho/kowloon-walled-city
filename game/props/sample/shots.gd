extends SceneTree
## 견본 골목과 소품 낱개 사진을 찍는다.
## xvfb-run godot --path game --script res://props/sample/shots.gd -- 저장할폴더 [alley|facade|rooms|sheet] [소품 이름 ...]

const VIEWS := {
	"alley_1": [0.15, 1.55, 0.2, -0.1, 1.75, -6.0], "alley_2": [-0.2, 1.55, -5.0, 0.15, 1.9, -11.0],
	"alley_3": [0.2, 1.55, -10.2, -0.1, 1.8, -16.0], "alley_4": [0.35, 1.5, -13.4, -0.9, 1.75, -15.8],
}


func _initialize() -> void:
	_run.call_deferred()


func _run() -> void:
	var args := OS.get_cmdline_user_args()
	var camera := Camera3D.new()
	camera.near = 0.04
	root.add_child(camera)
	camera.current = true
	if args.size() < 2 or args[1] == "alley":
		root.add_child((load("res://props/sample/alley.tscn") as PackedScene).instantiate())
		camera.fov = 72
		for key: String in VIEWS:
			var v: Array = VIEWS[key]
			camera.position = Vector3(v[0], v[1], v[2])
			camera.look_at(Vector3(v[3], v[4], v[5]))
			await _save("%s/%s.png" % [args[0], key])
	elif args[1] == "facade":
		var facade: Node3D = (load("res://props/sample/facade.tscn") as PackedScene).instantiate()
		root.add_child(facade)
		camera.fov = 55
		for key: String in facade.VIEWS:
			var v: Array = facade.VIEWS[key]
			camera.position = Vector3(v[0], v[1], v[2])
			camera.look_at(Vector3(v[3], v[4], v[5]))
			await _save("%s/%s.png" % [args[0], key])
	elif args[1] == "rooms":
		var rooms: Node3D = (load("res://props/sample/rooms.tscn") as PackedScene).instantiate()
		root.add_child(rooms)
		camera.fov = 78
		for key: String in rooms.VIEWS:
			if args.size() > 2 and not key.left(-2) in args.slice(2):
				continue
			var v: Array = rooms.VIEWS[key]
			rooms.show_only(key.left(-2))
			camera.position = Vector3(v[0], v[1], v[2])
			camera.look_at(Vector3(v[3], v[4], v[5]))
			await _save("%s/%s.png" % [args[0], key])
	else:
		await _sheet(camera, args[0], args.slice(2))
	quit()


func _sheet(camera: Camera3D, folder: String, only: PackedStringArray) -> void:
	var environment := Environment.new()
	environment.background_mode = Environment.BG_COLOR
	environment.background_color = Color(0.42, 0.42, 0.41)
	environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	environment.ambient_light_color = Color(0.95, 0.95, 0.95)
	environment.ambient_light_energy = 0.9
	environment.tonemap_mode = Environment.TONE_MAPPER_FILMIC
	camera.environment = environment
	var sun := DirectionalLight3D.new()
	sun.rotation_degrees = Vector3(-42, 38, 0)
	sun.light_energy = 2.6
	sun.shadow_enabled = true
	root.add_child(sun)
	root.size = Vector2i(400, 400)
	camera.fov = 30
	for file in DirAccess.get_files_at("res://props"):
		if not file.ends_with(".gltf") or (only and not file.get_basename() in only):
			continue
		var node: Node3D = (load("res://props/" + file) as PackedScene).instantiate()
		root.add_child(node)
		var mesh: MeshInstance3D = node.find_children("*", "MeshInstance3D", true, false)[0]
		var box := mesh.get_aabb()
		var direction := Vector3(0.62, 0.7 if file.begins_with("antenna") else 0.28, 1).normalized()
		camera.position = box.get_center() + direction * box.size.length() * 1.75
		camera.look_at(box.get_center())
		await _save("%s/%s.png" % [folder, file.get_basename()])
		node.free()


func _save(path: String) -> void:
	# 셰이더가 뒤에서 만들어지는 동안에는 일부 재질이 어둡게 찍혀, 실제 시간으로 기다린다.
	await create_timer(1.5).timeout
	await process_frame
	root.get_texture().get_image().save_png(path)
