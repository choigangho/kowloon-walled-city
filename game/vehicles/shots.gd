extends SceneTree
## 차 모델을 하나씩 찍는다. xvfb-run godot --path game --script res://vehicles/shots.gd -- 저장할폴더 [이름,이름] [방향 도, ...]

func _initialize() -> void:
	_run.call_deferred()


func _run() -> void:
	var args := OS.get_cmdline_user_args()
	var models: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://vehicles/models.json"))
	var world := Node3D.new()
	root.add_child(world)
	(load("res://vehicles/studio.gd") as GDScript).light(world)
	var camera := Camera3D.new()
	camera.fov = 26
	world.add_child(camera)
	var names: Array = models.keys() if args.size() < 2 or args[1] == "all" else Array(args[1].split(","))
	var turns := Array((args[2] if args.size() > 2 else "35,215").split(","))
	for key: String in names:
		var car: Node3D = Vehicles.make(key, 0, names.find(key))
		world.add_child(car)
		var long: float = models[key].front - models[key].rear
		var middle := Vector3(0, long * 0.14 + 0.1, -(models[key].front + models[key].rear) / 2.0)
		for turn: String in turns:
			var a := deg_to_rad(float(turn))
			var far := (long * 2.05 + 1.2) * 0.8
			camera.position = middle + Vector3(sin(a) * far, 1.1 + long * 0.12, -cos(a) * far)
			camera.look_at(middle)
			for i in 3:
				await process_frame
			root.get_texture().get_image().save_png("%s/%s_%s.png" % [args[0], key, turn])
		car.queue_free()
	quit()
