class_name AlleyFloor
extends Node3D
## 골목 바닥 그림. 멀리서는 1/4로 줄인 그림을 쓰고, 그보다 촘촘히 보이는 거리에 들면 그 조각만 원래 크기로 읽는다.
## 그림카드가 어차피 줄여서 그릴 거리에서만 작은 그림을 쓰므로 모습은 같다. 조각은 tools/alley/floor.py가 만든다.

const TEXEL := 1.0 / 110.0  # 원래 그림 한 화소의 크기(m)
const COARSE := 4.0  # 작은 그림이 줄어든 배수
const AHEAD := 5.0  # 보이기 전에 미리 읽는 거리
const KEEP := 4.0  # 이만큼 더 멀어져야 치운다
const PICTURES: Array[String] = ["baked", "baked_n", "baked_r"]

var tiles: Array[Dictionary] = []  # {node, box, file, crop, pics, far, level, want, task, images}
var waiting: Array[Dictionary] = []
var checked := Vector3.INF
var reach := 0.0


func add(node: MeshInstance3D, zone: String, part: Dictionary) -> void:
	add_child(node)
	if part.has("crop"):  # 없으면 아직 새로 굽지 않은 자료라 그림 한 장을 그대로 쓴다
		tiles.append({"node": node, "box": node.get_aabb(), "file": "res://data/floor%s.bin" % zone, "crop": part.crop, "pics": part.pics,
			"far": node.material_override, "level": 2, "want": 2, "task": -1, "images": []})


func _process(_delta: float) -> void:
	var camera := get_viewport().get_camera_3d()
	if camera == null:
		return
	var at := camera.global_position
	var now := _reach(camera)
	if at.distance_to(checked) > 1.0 or absf(now - reach) > 0.5:
		var jumped := at.distance_to(checked) > AHEAD
		checked = at
		reach = now
		for tile in tiles:
			_choose(tile, at)
		if jumped:  # 처음이거나 자리를 건너뛰었으면 바로 보이므로 기다린다
			for tile in waiting:
				_show(tile)
			waiting.clear()
	for i in range(waiting.size() - 1, -1, -1):
		if WorkerThreadPool.is_task_completed(waiting[i].task):
			_show(waiting[i])
			waiting.remove_at(i)
			break  # 한 프레임에 하나만 올려 걸음이 끊기지 않게 한다


## 작은 그림의 화소가 화면의 화소보다 커지는 거리. 화면 모서리는 가운데보다 멀리까지 촘촘히 보인다.
func _reach(camera: Camera3D) -> float:
	var size := get_viewport().get_visible_rect().size * get_viewport().get_screen_transform().get_scale() * get_viewport().scaling_3d_scale
	var half := tan(deg_to_rad(camera.fov) / 2.0)
	var corner := sqrt(1.0 + half * half * (1.0 + pow(size.x / size.y, 2.0)))
	return TEXEL * COARSE * size.y / (2.0 * half) * corner


## 0은 원래 크기, 1은 절반, 2는 작은 그림
func _choose(tile: Dictionary, at: Vector3) -> void:
	var away: float = at.distance_to(at.clamp(tile.box.position, tile.box.end)) - AHEAD
	var want := 0 if away < reach / 2.0 else 1 if away < reach else 2
	if want > tile.want and away - KEEP < reach / (2.0 if tile.want == 0 else 1.0):
		return
	if want == tile.want:
		return
	tile.want = want
	if want == 2:
		tile.node.material_override = tile.far
		tile.level = 2
	elif tile.task < 0:
		_read(tile)


func _read(tile: Dictionary) -> void:
	tile.level = tile.want
	tile.task = WorkerThreadPool.add_task(_load.bind(tile, tile.want), true)
	waiting.append(tile)


func _load(tile: Dictionary, level: int) -> void:
	var file := FileAccess.open(tile.file, FileAccess.READ)
	file.seek(int(tile.pics[0]))
	var images: Array[Image] = []
	for i in PICTURES.size():
		var image := Image.new()
		image.load_jpg_from_buffer(file.get_buffer(int(tile.pics[i + 1])))
		if i == 1:
			image.convert(Image.FORMAT_RG8)  # 요철은 두 색만 쓴다
		image.generate_mipmaps()
		if level == 1:
			image = Image.create_from_data(image.get_width() / 2, image.get_height() / 2, true, image.get_format(), image.get_data().slice(image.get_mipmap_offset(1)))
		images.append(image)
	tile.images = images


func _show(tile: Dictionary) -> void:
	WorkerThreadPool.wait_for_task_completion(tile.task)
	tile.task = -1
	var images: Array[Image] = tile.images
	tile.images = []
	if tile.want == 2:
		return
	if tile.want != tile.level:  # 읽는 사이에 거리가 바뀌었다
		tile.level = tile.want
		_load(tile, tile.want)
		images = tile.images
		tile.images = []
	var material: ShaderMaterial = tile.far.duplicate()
	for i in PICTURES.size():
		material.set_shader_parameter(PICTURES[i], ImageTexture.create_from_image(images[i]))
	material.set_shader_parameter("crop", Vector4(tile.crop[0], tile.crop[1], tile.crop[2], tile.crop[3]))
	tile.node.material_override = material


func _exit_tree() -> void:
	for tile in waiting:
		WorkerThreadPool.wait_for_task_completion(tile.task)
	waiting.clear()
