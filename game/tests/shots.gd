extends SceneTree
## 정한 시점을 찍는다. xvfb-run godot --path game --script res://tests/shots.gd -- 저장할폴더

func _initialize() -> void:
	_run.call_deferred()


func _run() -> void:
	var folder := OS.get_cmdline_user_args()[0]
	var main: Node = load("res://main.tscn").instantiate()
	root.add_child(main)
	var player: CharacterBody3D = main.get_node("Player")
	player.set_physics_process(false)
	var camera := Camera3D.new()
	camera.near = 0.04
	camera.far = 400.0
	root.add_child(camera)
	var views: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://tests/views.json"))
	for key: String in views:
		var v: Array = views[key]
		camera.fov = v[6]
		camera.position = Vector3(v[0], v[1], v[2])
		camera.look_at(Vector3(v[3], v[4], v[5]))
		camera.current = true
		player.lamp.global_transform = camera.global_transform
		for i in 4:
			await process_frame
		root.get_texture().get_image().save_png("%s/%s.png" % [folder, key])
	quit()
