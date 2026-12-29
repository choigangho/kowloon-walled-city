extends SceneTree
## 정한 시점을 찍는다. xvfb-run godot --path game --script res://tests/shots.gd -- 저장할폴더 [시점 이름 앞부분]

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
	camera.far = 16000.0  # 먼 산과 바다까지
	root.add_child(camera)
	var look: Look = main.find_child("Look", true, false)
	look.pace = 1000000  # 멈칫해도 되니 햇빛 그림자 고르기를 빨리 끝낸다
	var views: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://tests/views.json"))
	var only := OS.get_cmdline_user_args()[1] if OS.get_cmdline_user_args().size() > 1 else ""
	for key: String in views:
		if not Array(only.split(",")).any(func(p: String) -> bool: return key.begins_with(p)):
			continue
		player.lamp.visible = key[0] not in "abcghjkmnqrstuvwxyz"  # 골목, 건물 안, 옥상은 손전등 없이 본다
		var v: Array = views[key]
		camera.fov = v[6]
		camera.position = Vector3(v[0], v[1], v[2])
		camera.look_at(Vector3(v[3], v[4], v[5]))
		camera.current = true
		player.lamp.global_transform = camera.global_transform
		var full := root.scaling_3d_scale
		root.scaling_3d_scale = 0.2  # 기다리는 동안은 작게 그려 시간을 아낀다
		var waited := 0
		while waited < 30 or not look.settled(camera) and waited < 1000:  # 처음 몇 프레임은 임시 셰이더로 그려져 소품이 어둡고, 비침 상자는 하나에 스무 프레임씩 걸린다
			await process_frame
			waited += 1
		root.scaling_3d_scale = full
		for i in 3:  # 쉬는 동안 다른 스레드가 셰이더를 마저 만든다. 임시 셰이더로 그린 소품은 등 빛을 못 받아 잿빛이다
			for j in 3:
				await process_frame
			OS.delay_msec(12000)
		for i in 2:
			await process_frame
		print("%s 그리기 %d, 삼각형 %d" % [key, RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME), RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_PRIMITIVES_IN_FRAME)])
		root.get_texture().get_image().save_png("%s/%s.png" % [folder, key])
	quit()
