extends CharacterBody3D
## 1인칭 이동. WASD 이동, Shift 달리기, 마우스 시선, Esc 마우스 풀기, R 처음 자리로, F 손전등.

const WALK := 2.2
const RUN := 4.5
const LEDGE := 0.25  # 걸어서 넘는 턱의 높이
const CLIMB := 1.6  # 사다리를 오르내리는 빠르기
const START := Vector3(9.4, 15.06, -9.0)

var camera := Camera3D.new()
var lamp := SpotLight3D.new()


func _ready() -> void:
	var shape := CollisionShape3D.new()
	var capsule := CapsuleShape3D.new()
	capsule.radius = 0.22
	capsule.height = 1.65
	shape.shape = capsule
	shape.position.y = 0.825
	add_child(shape)
	floor_max_angle = deg_to_rad(52)
	floor_snap_length = 0.3
	camera.position.y = 1.52
	camera.fov = 78
	camera.near = 0.04
	camera.far = 16000.0  # 먼 산과 바다까지
	add_child(camera)
	lamp.spot_range = 14.0
	lamp.spot_angle = 68.0
	lamp.spot_angle_attenuation = 1.8
	lamp.light_energy = 1.3
	camera.add_child(lamp)
	position = START
	camera.current = true
	if DisplayServer.get_name() != "headless":
		Input.mouse_mode = Input.MOUSE_MODE_CAPTURED


func _unhandled_input(event: InputEvent) -> void:
	if event is InputEventMouseMotion and Input.mouse_mode == Input.MOUSE_MODE_CAPTURED:
		rotate_y(-event.relative.x * 0.0022)
		camera.rotation.x = clampf(camera.rotation.x - event.relative.y * 0.0022, -1.5, 1.5)
	elif event is InputEventMouseButton and event.pressed:
		Input.mouse_mode = Input.MOUSE_MODE_CAPTURED
	elif event is InputEventKey and event.pressed and not event.echo:
		match event.physical_keycode:
			KEY_ESCAPE: Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
			KEY_R: position = START
			KEY_F: lamp.visible = not lamp.visible


func _physics_process(delta: float) -> void:
	var x := float(Input.is_physical_key_pressed(KEY_D)) - float(Input.is_physical_key_pressed(KEY_A))
	var z := float(Input.is_physical_key_pressed(KEY_S)) - float(Input.is_physical_key_pressed(KEY_W))
	var direction := (basis * Vector3(x, 0, z)).normalized()
	step(direction * (RUN if Input.is_physical_key_pressed(KEY_SHIFT) else WALK), delta)
	if position.y < -10.0:
		position = START


func step(flat: Vector3, delta: float) -> void:
	if _on_ladder(flat):
		return
	velocity.x = flat.x
	velocity.z = flat.z
	velocity.y = 0.0 if is_on_floor() else velocity.y - 9.8 * delta
	var before := position
	move_and_slide()
	var wish := flat * delta
	if wish.length() > 0.001 and get_slide_collision_count() > 0 and (position - before).dot(wish.normalized()) < wish.length() * 0.2:
		_climb(before, wish)


## 발에 걸린 낮은 턱을 넘는다. 몸 너비만큼 앞에 설 수 있는 바닥이 있을 때만 그 높이로 올라선다.
func _climb(before: Vector3, wish: Vector3) -> void:
	var blocked := position
	position = before
	move_and_collide(Vector3.UP * LEDGE)
	var raised := position
	move_and_collide(wish.normalized() * 0.24)
	var ahead := (position - before).dot(wish.normalized())
	var ground := move_and_collide(Vector3.DOWN * (LEDGE + 0.05))
	if ground == null or ground.get_normal().angle_to(Vector3.UP) > floor_max_angle or ahead < 0.1 or position.y < before.y + 0.005:
		position = blocked
		return
	var top := position.y
	position = raised
	move_and_collide(Vector3.UP * minf(0.0, top + 0.01 - raised.y))
	move_and_collide(wish)


## 사다리 앞에서 벽 쪽으로 걸으면 오르고, 반대로 걸으면 내려온다. 멈추면 그 자리에 매달린다.
func _on_ladder(flat: Vector3) -> bool:
	for l: Dictionary in Roof.ladders:
		var from: Vector3 = position - l.foot
		var out := from.dot(l.out)
		var side: Vector3 = (l.out as Vector3).cross(Vector3.UP)
		if absf(from.dot(side)) > 0.4 or out < -0.3 or out > 0.6 or from.y < -0.1 or from.y > l.high + 0.15:
			continue
		var push := -flat.dot(l.out)
		if from.y < 0.1 and push <= flat.length() * 0.5 or out < 0.0 and push == 0.0:
			return false  # 아래 바닥이나 위 옥상에 서 있다
		if push > 0.0 and from.y >= l.high + 0.02 or push < 0.0 and out < 0.25:
			velocity = Vector3(flat.x, 0, flat.z)  # 난간 사이를 지난다
		else:
			var hold: Vector3 = l.out * (0.27 - out) * 5.0 - side * from.dot(side) * 5.0
			velocity = hold + Vector3.UP * CLIMB * signf(push)
		move_and_slide()
		return true
	return false
