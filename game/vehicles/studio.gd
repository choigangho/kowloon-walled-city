extends RefCounted
## 차 모델을 찍을 때 쓰는 빛과 길바닥. 게임과 같은 해와 하늘을 쓴다(game/world.gd의 _light).

static func light(parent: Node3D) -> void:
	var sun := DirectionalLight3D.new()
	sun.rotation_degrees = Vector3(-58, 35, 0)
	sun.shadow_enabled = true
	sun.light_color = Color(1.0, 0.93, 0.80)
	sun.light_energy = 1.35
	sun.directional_shadow_max_distance = 60.0
	parent.add_child(sun)
	var node := WorldEnvironment.new()
	var environment := Environment.new()
	environment.background_mode = Environment.BG_COLOR
	environment.background_color = Color(0.62, 0.65, 0.66)
	environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	environment.ambient_light_color = Color(0.75, 0.80, 0.88)
	environment.ambient_light_energy = 0.7
	node.environment = environment
	parent.add_child(node)
	var floor_ := MeshInstance3D.new()
	floor_.mesh = PlaneMesh.new()
	floor_.mesh.size = Vector2(200, 200)
	var asphalt := StandardMaterial3D.new()
	asphalt.albedo_color = Color(0.36, 0.35, 0.33)
	asphalt.roughness = 1.0
	floor_.material_override = asphalt
	parent.add_child(floor_)
