extends CharacterBody3D
## 1인칭 이동. WASD 이동, Shift 달리기, 마우스 시선, Esc 마우스 풀기, R 처음 자리로, F 손전등.

const WALK := 2.2
const RUN := 4.5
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
	velocity.x = flat.x
	velocity.z = flat.z
	velocity.y = 0.0 if is_on_floor() else velocity.y - 9.8 * delta
	move_and_slide()
