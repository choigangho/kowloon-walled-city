class_name Wires
## 골목 머리 위 전선 뭉치. 종류마다 구조가 다르다. 자리는 tools/alley/build.py, 구역마다 쓰는 종류는 data/wires.json이 정한다.
##
## 함수는 모두 가닥 [점, 굵기, 면 수, 색]의 목록을 돌려준다. 세우는 일은 PropKit이 맡는다.

const SPAN := 3.0  # 메시 하나의 길이. 길면 등이 8개를 넘게 닿아 일부가 꺼진다
const ALONG: Array[String] = ["tangle", "trunk", "wall", "rails", "hoses", "garland", "twin"]  # 골목을 따라가는 것. 나머지는 가로지르는 것
const ROPE := Color(0.42, 0.38, 0.28)
const IRON := Color(0.11, 0.07, 0.05)


## 골목을 따라가는 길. 자리는 길이 u(m), 옆(+가 오른쪽), 위로 정한다.
class Way:
	var points: PackedVector3Array
	var sides := PackedVector3Array()
	var marks := PackedFloat32Array([0.0])

	func _init(path: PackedVector3Array) -> void:
		points = path
		var last := points.size() - 1
		for i in points.size():
			var along := points[mini(i + 1, last)] - points[maxi(i - 1, 0)]
			sides.append(Vector3(along.x, 0, along.z).normalized().cross(Vector3.UP))
			if i:
				marks.append(marks[-1] + points[i].distance_to(points[i - 1]))

	func at(u: float, side := 0.0, up := 0.0) -> Vector3:
		var i := clampi(marks.bsearch(u) - 1, 0, points.size() - 2)
		var t := clampf((u - marks[i]) / maxf(0.001, marks[i + 1] - marks[i]), 0.0, 1.0)
		return points[i].lerp(points[i + 1], t) + sides[i].lerp(sides[i + 1], t) * side + Vector3.UP * up


## 뭉치 하나를 메시로 나눌 가닥 목록들. wall은 벽까지의 거리로, 벽이 오른쪽이면 +, 왼쪽이면 -.
static func build(kind: String, path: PackedVector3Array, wall: float, count: int, seed_value: int) -> Array:
	var rng := RandomNumberGenerator.new()
	rng.seed = seed_value
	if kind not in ALONG:
		return _round([{"spiral": _spiral, "knot": _knot, "fan": _fan}[kind].call(path, count, rng)])
	var way := Way.new(path)
	var spans := maxi(1, roundi(way.marks[-1] / SPAN))
	var lines := []  # 가닥의 성질. 메시가 나뉘어도 같은 가닥이 끊기지 않고 이어진다
	for i in count:
		lines.append([rng.randf(), rng.randf(), rng.randf(), rng.randf() * TAU, rng.randf() * TAU, rng.randf_range(0.7, 1.4)])
	var make: Callable = {"tangle": _tangle, "trunk": _trunk, "wall": _wall, "rails": _rails, "hoses": _hoses, "garland": _garland, "twin": _twin}[kind]
	var out := []
	for k in spans:
		out.append(make.call(way, way.marks[-1] * k / spans, way.marks[-1] * (k + 1) / spans, wall, lines, rng))
	return _round(out)


## 둥근 줄의 면 수를 굵기에 맞춘다. 6면보다 적은 것은 가는 끈과 각진 쇠라 그대로 둔다.
static func _round(groups: Array) -> Array:
	for strands: Array in groups:
		for strand: Array in strands:
			if strand[2] >= 6:
				strand[2] = clampi(roundi(100.0 * sqrt(strand[1])), 6, 12)
	return groups


static func _dark(chance: float) -> Color:
	var tone := 0.01 + 0.03 * fposmod(chance * 7.0, 1.0) if chance < 0.88 else 0.08 + 0.8 * (chance - 0.88)
	return Color(tone, tone, tone * 1.05)


## 길이마다 천천히 흔들리는 값(-1~1)
static func _sway(line: Array, u: float, turn := 0.0) -> float:
	return 0.6 * sin(u * line[5] * 1.7 + line[3] + turn) + 0.4 * sin(u * line[5] * 3.9 + line[4] + turn * 2.0)


## 걸린 곳 사이에서 처지는 정도(0~1)
static func _drop(t: float) -> float:
	return 4.0 * t * (1.0 - t)


static func _ring(center: Vector3, across: Vector3, up: Vector3, radius: float, turns := 1.0, steps := 8, drift := Vector3.ZERO, squash := 1.0) -> PackedVector3Array:
	var points := PackedVector3Array()
	var total := int(steps * turns)
	for i in total + 1:
		var angle := TAU * i / steps
		points.append(center + (across * cos(angle) + up * sin(angle) * squash) * radius * (1.0 + 0.16 * sin(angle * 0.37 + squash * 9.0)) + drift * (float(i) / total - 0.5))
	return points


## 잘린 채 늘어진 끝
static func _tail(from: Vector3, length: float, rng: RandomNumberGenerator) -> PackedVector3Array:
	var lean := Vector3(rng.randf_range(-1, 1), 0, rng.randf_range(-1, 1)) * length * 0.35
	var points := PackedVector3Array()
	for i in 6:
		var t := i / 5.0
		points.append(from + lean * sin(t * 2.2) + Vector3.DOWN * length * (t - 0.25 * t * t * t))
	return points


## 엉킨 뭉치: 묶지 않고 던져 걸친 줄, 아래로 빠진 줄, 잘린 끝(사진 GW17592)
static func _tangle(way: Way, a: float, b: float, _side: float, lines: Array, rng: RandomNumberGenerator) -> Array:
	var out := []
	for line: Array in lines:
		var points := PackedVector3Array()
		for i in 13:
			var t := i / 12.0
			var u := lerpf(a, b, t)
			points.append(way.at(u, (line[0] - 0.5) * 0.36 + 0.13 * _sway(line, u), (line[1] - 0.5) * 0.3 + 0.08 * _sway(line, u, 1.3) - 0.42 * (0.3 + line[2]) * _drop(t)))
		out.append([points, 0.004 + 0.009 * line[1], 6, _dark(line[2])])
	for i in rng.randi_range(1, 3):
		var from := way.at(rng.randf_range(a, b), rng.randf_range(-0.2, 0.2), -0.3)
		out.append([_tail(from, rng.randf_range(0.12, 0.4), rng), 0.005, 5, _dark(rng.randf())])
	return out


## 동여맨 다발: 속이 찬 굵은 한 줄로 꼬아 끈으로 묶고 벽의 쇠 받침에 얹었다
static func _trunk(way: Way, a: float, b: float, wall: float, lines: Array, rng: RandomNumberGenerator) -> Array:
	var out := []
	var size := 0.009 * sqrt(lines.size()) + 0.02
	var low := func(t: float) -> float: return -0.13 * _drop(t)
	var core := PackedVector3Array()
	for i in 9:
		core.append(way.at(lerpf(a, b, i / 8.0), 0, low.call(i / 8.0)))
	out.append([core, size * 0.93, 8, Color(0.012, 0.012, 0.013)])  # 속에 든 줄은 보이지 않으므로 한 통으로 둔다
	for k in lines.size():
		var line: Array = lines[k]
		var loose: float = 0.16 * line[1] if line[0] > 0.86 else 0.0
		var points := PackedVector3Array()
		for i in 11:
			var t := i / 10.0
			var u := lerpf(a, b, t)
			var angle: float = TAU * k / lines.size() + u * 1.1 + 0.25 * _sway(line, u)
			points.append(way.at(u, cos(angle) * size, sin(angle) * size + low.call(t) - loose * absf(sin(t * TAU))))
		out.append([points, 0.006 + 0.008 * line[2], 6, _dark(line[1])])
	var ties := roundi((b - a) / 0.55)
	for i in ties:
		var t := (i + 0.5) / ties
		var u := lerpf(a, b, t)
		var ring := _ring(way.at(u, 0, low.call(t)), way.at(u, 1) - way.at(u), Vector3.UP, size + 0.011, 1.0, 10)
		out.append([ring, 0.004, 4, ROPE if i % 3 else Color(0.35, 0.10, 0.07)])
		if i % 3 == 1:
			out.append([_tail(ring[7], rng.randf_range(0.06, 0.16), rng), 0.003, 4, ROPE])
	var under := -size - 0.022
	out.append([PackedVector3Array([way.at(a, wall, under), way.at(a, -signf(wall) * (size + 0.03), under), way.at(a, -signf(wall) * (size + 0.03), under + 0.07)]), 0.011, 4, IRON])
	out.append([PackedVector3Array([way.at(a, wall, under - 0.16), way.at(a, 0, under)]), 0.008, 4, IRON])
	return out


## 벽을 따라간 줄: 몇 가닥을 벽에 나란히 박고, 남은 길이가 아래로 늘어졌다(전시판 골목 사진 fl_8ba95c76 왼쪽 벽)
static func _wall(way: Way, a: float, b: float, wall: float, lines: Array, rng: RandomNumberGenerator) -> Array:
	var out := []
	for k in lines.size():
		var line: Array = lines[k]
		var middle := rng.randf_range(0.25, 0.75)
		var half := rng.randf_range(0.12, 0.24)
		var depth := rng.randf_range(0.12, 0.5) if rng.randf() < 0.3 else 0.0
		var points := PackedVector3Array()
		for i in 11:
			var t := i / 10.0
			var u := lerpf(a, b, t)
			var fall := depth * pow(maxf(0.0, 1.0 - absf(t - middle) / half), 0.7)
			points.append(way.at(u, -signf(wall) * minf(0.05, fall * 0.2), -0.024 * k + 0.006 * _sway(line, u) - fall))
		out.append([points, 0.005 + 0.005 * line[2], 6, _dark(line[1])])
	var clips := roundi((b - a) / 0.9)
	for i in clips:
		var u := lerpf(a, b, (i + 0.5) / clips)
		out.append([PackedVector3Array([way.at(u, wall, 0.03), way.at(u, -signf(wall) * 0.014, 0.02), way.at(u, -signf(wall) * 0.014, -0.024 * lines.size()), way.at(u, wall, -0.024 * lines.size() - 0.01)]), 0.004, 4, Color(0.3, 0.3, 0.29)])
	return out


## 나란한 굵은 줄: 천장 밑을 곧게 지나는 굵은 줄 여러 가닥(전시판 골목 사진 fl_8ba95c76 오른쪽 아래)
static func _rails(way: Way, a: float, b: float, wall: float, lines: Array, _rng: RandomNumberGenerator) -> Array:
	var out := []
	var row := ceili(lines.size() / 2.0)
	for k in lines.size():
		var line: Array = lines[k]
		var side := (k % row + 0.5) / row - 0.5
		var points := PackedVector3Array()
		for i in 7:
			var t := i / 6.0
			var u := lerpf(a, b, t)
			points.append(way.at(u, side * 0.6 + 0.02 * _sway(line, u), 0.085 * int(k / float(row)) - (0.02 + 0.09 * line[1]) * _drop(t)))
		var color := _dark(line[2] * 0.85) if line[0] < 0.75 else Color(0.13, 0.12, 0.11)
		out.append([points, 0.011 + 0.014 * line[0], 8, color])
	for up: float in [-0.035, 0.06]:
		out.append([PackedVector3Array([way.at(a, wall, up), way.at(a, -signf(wall) * 0.34, up)]), 0.013, 4, IRON])
	return out


## 물 호스 다발: 쇠 수도관 하나에 색이 다른 호스를 군데군데 묶었고 사이가 크게 처졌다
static func _hoses(way: Way, a: float, b: float, _side: float, lines: Array, rng: RandomNumberGenerator) -> Array:
	var tones: Array[Color] = [Color(0.07, 0.10, 0.08), Color(0.20, 0.20, 0.18), Color(0.06, 0.08, 0.12), Color(0.17, 0.14, 0.09), Color(0.13, 0.06, 0.05), Color(0.24, 0.25, 0.23)]
	var out := [[PackedVector3Array([way.at(a), way.at(lerpf(a, b, 0.33)), way.at(lerpf(a, b, 0.67)), way.at(b)]), 0.024, 8, Color(0.14, 0.13, 0.12)]]
	out.append([PackedVector3Array([way.at(a), way.at(a + 0.09)]), 0.033, 8, IRON])
	for k in lines.size():
		var line: Array = lines[k]
		var deep := rng.randf_range(0.06, 0.5)
		var points := PackedVector3Array()
		for i in 15:
			var t := i / 14.0
			var u := lerpf(a, b, t)
			var free := sin(t * PI)
			points.append(way.at(u, (cos(line[3]) * 0.04) + free * (0.12 * _sway(line, u) + 0.1 * (line[0] - 0.5)), sin(line[3]) * 0.04 - deep * _drop(t)))
		var color := tones[int(line[1] * 5.99)]
		out.append([points, 0.009 + 0.008 * line[2], 7, color])
		if rng.randf() < 0.35:  # 이은 자리
			out.append([points.slice(6, 8), 0.022, 7, Color(0.34, 0.33, 0.30)])
	for i in 3:
		out.append([_ring(way.at(a + 0.12 + 0.012 * i), way.at(a, 1) - way.at(a), Vector3.UP, 0.056, 1.0, 9), 0.005, 4, ROPE])
	return out


## 늘어뜨린 줄: 벽의 고리마다 걸려 고리 사이가 깊이 처지고, 남은 줄은 고리에 감아 걸었다
static func _garland(way: Way, a: float, b: float, wall: float, lines: Array, rng: RandomNumberGenerator) -> Array:
	var out := []
	var bays := maxi(1, roundi((b - a) / 1.3))
	for bay in bays:
		var from := lerpf(a, b, float(bay) / bays)
		var to := lerpf(a, b, float(bay + 1) / bays)
		var deep := rng.randf_range(0.14, 0.46)
		for line: Array in lines:
			var points := PackedVector3Array()
			for i in 9:
				var t := i / 8.0
				var u := lerpf(from, to, t)
				points.append(way.at(u, (line[0] - 0.5) * 0.07 + 0.03 * _sway(line, u) * sin(t * PI), (line[1] - 0.5) * 0.03 - deep * (0.65 + 0.5 * line[2]) * _drop(t)))
			out.append([points, 0.004 + 0.006 * line[1], 6, _dark(line[2])])
		var hook := way.at(from)
		out.append([PackedVector3Array([way.at(from, wall, 0.05), way.at(from, 0, 0.0), way.at(from, -signf(wall) * 0.05, -0.02), way.at(from, -signf(wall) * 0.06, 0.03)]), 0.006, 4, IRON])
		if rng.randf() < 0.4:
			var radius := rng.randf_range(0.09, 0.15)
			var along := (way.at(from + 0.1) - way.at(from - 0.1)).normalized() if from > 0.1 else (way.at(from + 0.1) - hook).normalized()
			var color := _dark(rng.randf_range(0.6, 1.0))
			out.append([_ring(hook + Vector3.DOWN * radius, along, Vector3.UP, radius, rng.randi_range(3, 5), 12, (way.at(from, 1) - hook) * 0.06, rng.randf_range(0.95, 1.3)), 0.006, 5, color])
	return out


## 꼬인 두 줄: 천으로 싼 옛 전선 두 가닥을 꼬아 흰 사기 애자에 걸었다
static func _twin(way: Way, a: float, b: float, wall: float, lines: Array, _rng: RandomNumberGenerator) -> Array:
	var out := []
	var bays := maxi(1, roundi((b - a) / 1.5))
	var steps := bays * 32
	for k in lines.size():
		var line: Array = lines[k]
		var color := Color(0.16, 0.11, 0.07).lerp(Color(0.05, 0.045, 0.04), line[0])
		for half in 2:
			var points := PackedVector3Array()
			for i in steps + 1:
				var u := lerpf(a, b, float(i) / steps)
				var angle := TAU * u / 0.19 + PI * half
				points.append(way.at(u, cos(angle) * 0.0055, -0.075 * k + sin(angle) * 0.0055 - (0.015 + 0.05 * line[1]) * _drop(fposmod(float(i) / steps * bays, 1.0))))
			out.append([points, 0.0045, 4, color])
		for bay in bays:
			var u := lerpf(a, b, float(bay) / bays)
			for ring: Array in [[1.0, 0.009, 0.02], [0.012, -0.014, 0.017]]:  # 벽 쪽 목과 바깥 머리
				out.append([PackedVector3Array([way.at(u, signf(wall) * minf(absf(wall), ring[0]), -0.075 * k), way.at(u, signf(wall) * ring[1], -0.075 * k)]), ring[2], 8, Color(0.62, 0.61, 0.56)])
	return out


static func _between(from: Vector3, to: Vector3, steps: int, sag: float) -> PackedVector3Array:
	var points := PackedVector3Array()
	for i in steps + 1:
		points.append(from.lerp(to, float(i) / steps) + Vector3.DOWN * sag * _drop(float(i) / steps))
	return points


## 감아 묶은 줄: 팽팽한 쇠줄에 전선을 얹고 가는 줄로 감았다. 감고 남은 끝이 삐죽삐죽하다(사진 fl_a3224d4c 양옆)
static func _spiral(path: PackedVector3Array, count: int, rng: RandomNumberGenerator) -> Array:
	var from := path[0]
	var to := path[1]
	var along := (to - from).normalized()
	var side := along.cross(Vector3.UP).normalized()
	var up := side.cross(along)
	var length := from.distance_to(to)
	var steps := maxi(4, roundi(length / 0.3))
	var out := [[_between(from, to, steps, 0.06), 0.004, 5, Color(0.36, 0.36, 0.35)]]
	for i in count:
		var angle := TAU * i / count
		var push := (side * cos(angle) + up * sin(angle)) * 0.011
		out.append([_between(from + push, to + push, steps, 0.06), rng.randf_range(0.006, 0.009), 6, _dark(rng.randf()) if i else Color(0.42, 0.40, 0.33)])
	var wrap := PackedVector3Array()
	var turns := length / 0.15
	for i in int(turns * 6) + 1:
		var t := i / (turns * 6)
		var angle := TAU * i / 6.0
		wrap.append(from.lerp(to, t) + Vector3.DOWN * 0.06 * _drop(t) + (side * cos(angle) + up * sin(angle)) * 0.024)
	out.append([wrap, 0.0025, 4, ROPE])
	for i in int(length / 0.28):
		var t := (i + rng.randf_range(0.2, 0.8)) * 0.28 / length
		var root := from.lerp(to, t) + Vector3.DOWN * 0.06 * _drop(t)
		var angle := rng.randf_range(0, TAU)
		out.append([PackedVector3Array([root, root + (side * cos(angle) + up * sin(angle)) * rng.randf_range(0.05, 0.1) + along * 0.02]), 0.0025, 4, ROPE])
	return out


## 가로지르는 뭉치: 벽에서 벽으로 낮게 건너며 가운데서 둥글게 감긴 줄. 흰 줄이 섞였다(사진 WM031 가운데)
static func _knot(path: PackedVector3Array, count: int, rng: RandomNumberGenerator) -> Array:
	var from := path[0]
	var to := path[1]
	var along := (to - from).normalized()
	var side := along.cross(Vector3.UP).normalized()
	var shade := func() -> Color: return Color(0.36, 0.36, 0.33) * rng.randf_range(0.5, 1.2) if rng.randf() < 0.4 else _dark(rng.randf())
	var out := []
	var sag := rng.randf_range(0.14, 0.3)
	for i in count:
		var lean := side * rng.randf_range(-0.22, 0.22)
		var points := _between(from + side * rng.randf_range(-0.05, 0.05) + Vector3.UP * rng.randf_range(-0.04, 0.04), to + side * rng.randf_range(-0.12, 0.12) + Vector3.UP * rng.randf_range(-0.12, 0.12), 9, sag * rng.randf_range(0.4, 1.3))
		var phase := rng.randf_range(0, TAU)
		for k in range(1, 9):
			points[k] += lean * sin(k / 9.0 * PI) + Vector3.UP * 0.05 * sin(k * 1.3 + phase)
		out.append([points, rng.randf_range(0.004, 0.01), 6, shade.call()])
	for i in rng.randi_range(2, 4):
		var t := rng.randf_range(0.25, 0.75)
		var radius := rng.randf_range(0.08, 0.19)
		var tilt := along.rotated(Vector3.UP, rng.randf_range(-0.9, 0.9))
		var center := from.lerp(to, t) + Vector3.DOWN * (sag * _drop(t) + radius * 0.6)
		out.append([_ring(center, tilt, Vector3.UP.rotated(tilt, rng.randf_range(-0.6, 0.6)), radius, rng.randf_range(1.6, 3.4), 11, side * 0.09, rng.randf_range(0.55, 1.15)), rng.randf_range(0.004, 0.007), 5, shade.call()])
	for i in rng.randi_range(1, 3):
		var t := rng.randf_range(0.2, 0.8)
		out.append([_tail(from.lerp(to, t) + Vector3.DOWN * sag * _drop(t), rng.randf_range(0.1, 0.35), rng), 0.004, 5, shade.call()])
	return out


## 부챗살: 벽의 한 점에서 맞은편 여러 곳으로 갈라지는 가는 줄(전시판 골목 사진 fl_8ba95c76 오른쪽 위). path의 첫 점이 모인 곳
static func _fan(path: PackedVector3Array, _count: int, rng: RandomNumberGenerator) -> Array:
	var out := []
	for i in range(1, path.size()):
		var color := Color(0.40, 0.36, 0.26) * rng.randf_range(0.5, 1.1) if i % 3 else _dark(rng.randf())
		out.append([_between(path[0], path[i], 7, rng.randf_range(0.01, 0.14)), rng.randf_range(0.0035, 0.006), 5, color])
	var along := path[path.size() >> 1] - path[0]
	along.y = 0.0
	along = along.normalized()
	for i in 3:
		out.append([_ring(path[0] + along * 0.02 * i, along.cross(Vector3.UP), Vector3.UP, 0.035 + 0.012 * i, 1.0, 9), 0.005, 4, ROPE])
	out.append([PackedVector3Array([path[0] - along * 0.06, path[0] + along * 0.05]), 0.012, 6, IRON])
	return out
