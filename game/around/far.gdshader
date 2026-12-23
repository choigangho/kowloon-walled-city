shader_type spatial;
render_mode cull_back;
// 옥상에서 보이는 먼 배경. tools/around/far.py가 만든 모양에 창, 풀, 먼 안개를 입힌다.
// 벽의 UV는 (벽을 따라 잰 m, 바닥에서 잰 m). 멀어서 한 칸이 화소보다 작아지면 평균색으로 바꿔 어른거림을 막는다.

uniform int kind = 0;  // 0 칠한 면, 1 지붕, 2 판상 아파트, 3 탑상 아파트, 4 연립, 5 공장 띠창, 6 사무실, 7 땅, 8 바다, 9 나무
uniform sampler2D land_map : source_color, filter_linear_mipmap_anisotropic, repeat_disable;
uniform vec3 haze_color : source_color = vec3(0.735, 0.765, 0.775);
uniform float haze_near = 0.0009;  // 가까운 동네의 안개(alley.gd)와 이어지는 값
uniform float haze_reach = 380.0;
uniform float haze_far = 0.000055;

varying vec3 spot;

float hash(vec2 p) {
	vec3 q = fract(vec3(p.xyx) * 0.1031);
	q += dot(q, q.yzx + 33.33);
	return fract((q.x + q.y) * q.z);
}

float noise(vec2 p) {
	vec2 i = floor(p), f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	return mix(mix(hash(i), hash(i + vec2(1, 0)), f.x), mix(hash(i + vec2(0, 1)), hash(i + vec2(1, 1)), f.x), f.y);
}

float cloud(vec2 p) {
	return noise(p) * 0.5 + noise(p * 2.1 + 7.3) * 0.28 + noise(p * 4.3 + 1.7) * 0.22;
}

// x가 한 주기(size) 안에서 from~to 사이에 있는 비율. w는 화소 크기
float band(float x, float size, float from, float to, float w) {
	float t = fract(x / size), s = max(w / size, 0.001);
	float sharp = smoothstep(from - s, from + s, t) * (1.0 - smoothstep(to - s, to + s, t));
	return mix(sharp, to - from, clamp(s * 1.6 - 0.35, 0.0, 1.0));
}

void vertex() {
	spot = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	vec3 color = COLOR.rgb;
	float rough = 0.9;
	vec2 w = fwidth(UV);
	vec2 cell;
	float fade;
	if (kind >= 2 && kind <= 6) {
		float up = UV.y, lit = 0.0, glass = 0.0;
		vec3 dark = vec3(0.055, 0.055, 0.055);
		if (kind == 2) {  // 층마다 긴 복도나 발코니, 칸막이
			cell = floor(vec2(UV.x / 3.4, up / 2.75));
			fade = clamp(1.4 - max(w.x / 3.4, w.y / 2.75) * 1.5, 0.0, 1.0);
			float deep = band(up, 2.75, 0.42, 0.92, w.y) * band(UV.x, 3.4, 0.05, 0.95, w.x);
			glass = deep * mix(0.62, 0.5 + 0.45 * hash(cell), fade);
			lit = step(0.80, hash(cell + 3.1)) * band(up, 2.75, 0.34, 0.62, w.y) * fade;  // 빨래
			color *= 1.0 - 0.10 * band(UV.x, 27.2, 0.0, 0.06, w.x);
		} else if (kind == 3) {  // 세로 홈과 창
			cell = floor(vec2(UV.x / 3.0, up / 2.8));
			fade = clamp(1.4 - max(w.x / 3.0, w.y / 2.8) * 1.5, 0.0, 1.0);
			float groove = band(UV.x, 9.0, 0.36, 0.60, w.x);
			glass = max(groove * 0.62, band(up, 2.8, 0.40, 0.86, w.y) * band(UV.x, 3.0, 0.24, 0.80, w.x) * mix(0.75, 0.55 + 0.5 * hash(cell), fade));
			lit = step(0.88, hash(cell + 5.7)) * band(up, 2.8, 0.30, 0.55, w.y) * fade;
		} else if (kind == 4) {  // 집집마다 다른 창과 얼룩
			cell = floor(vec2(UV.x / 2.6, up / 2.9));
			fade = clamp(1.4 - max(w.x / 2.6, w.y / 2.9) * 1.5, 0.0, 1.0);
			glass = band(up, 2.9, 0.36, 0.82, w.y) * band(UV.x, 2.6, 0.16, 0.84, w.x) * mix(0.62, 0.35 + 0.65 * hash(cell), fade);
			lit = step(0.84, hash(cell + 9.2)) * band(up, 2.9, 0.20, 0.45, w.y) * fade;
			color *= 0.84 + 0.30 * cloud(vec2(UV.x * 0.35, up * 0.06));
		} else if (kind == 5) {
			cell = floor(vec2(UV.x / 4.5, up / 3.9));
			glass = band(up, 3.9, 0.38, 0.80, w.y) * band(UV.x, 4.5, 0.05, 0.95, w.x) * 0.75;
		} else {
			cell = floor(vec2(UV.x / 1.8, up / 3.6));
			glass = band(up, 3.6, 0.26, 0.92, w.y) * band(UV.x, 1.8, 0.10, 0.90, w.x) * 0.72;
			dark = vec3(0.13, 0.17, 0.19);
		}
		color = mix(color, dark, glass);
		color = mix(color, vec3(0.55, 0.50, 0.46) * (0.6 + 0.8 * vec3(hash(cell), hash(cell + 1.3), hash(cell + 2.9))), lit * 0.55);
		color *= mix(0.55, 1.0, smoothstep(0.0, 16.0, up));  // 아래로 갈수록 이웃 건물에 가려 어둡다
		color *= 0.93 + 0.12 * cloud(spot.xz * 0.02 + up * 0.03);
	} else if (kind == 0) {
		color *= mix(0.6, 1.0, smoothstep(0.0, 6.0, UV.y));
	} else if (kind == 1) {
		color *= 0.75 + 0.45 * cloud(spot.xz * 0.22);
	} else if (kind == 7) {
		vec2 at = vec2(spot.x + 90.0, 150.0 - spot.z);
		vec4 map = texture(land_map, vec2(at.x, -at.y) / 20000.0 + 0.5);
		if (map.a < 0.5) {
			discard;
		}
		color = map.rgb;
		float green = clamp((map.g - max(map.r, map.b * 1.25)) * 40.0 + 0.2, 0.0, 1.0);
		float hill = smoothstep(35.0, 95.0, spot.y);
		float soft = cloud(at * 0.006), fine = cloud(at * 0.05), grain = cloud(at * 0.21);
		float sharp = clamp(1.3 - fwidth(at.x) * 0.10, 0.0, 1.0);
		vec3 scrub = mix(vec3(0.045, 0.062, 0.022), vec3(0.125, 0.112, 0.055), smoothstep(0.32, 0.68, soft * 0.55 + fine * 0.45));
		scrub = mix(scrub, vec3(0.030, 0.045, 0.018), smoothstep(0.52, 0.70, cloud(at * 0.013 + 31.0)) * 0.75);  // 골짜기의 숲
		scrub = mix(scrub, vec3(0.20, 0.17, 0.125), smoothstep(0.66, 0.80, fine) * smoothstep(150.0, 330.0, spot.y) * 0.8);  // 바위
		color = mix(color, scrub, max(hill, green * 0.7) * step(map.r - map.b, 0.22));
		color *= mix(1.0, 0.70 + 0.60 * grain, sharp);
	} else if (kind == 8) {
		vec2 at = spot.xz;
		float wave = cloud(at * 0.012) * 0.6 + cloud(at * 0.10) * 0.4 * clamp(1.2 - fwidth(at.x) * 0.05, 0.0, 1.0);
		float look = clamp(dot(normalize(NORMAL), normalize(VIEW)), 0.0, 1.0);
		color = mix(vec3(0.055, 0.095, 0.095), vec3(0.34, 0.39, 0.40), pow(1.0 - look, 3.5)) * (0.86 + 0.28 * wave);
		rough = 0.65;
	} else if (kind == 9) {
		color = vec3(0.060, 0.086, 0.034) * COLOR.r * 1.3 * (0.6 + 0.8 * cloud(spot.xz * 0.6 + spot.y * 0.4));
	}
	ALBEDO = color;
	ROUGHNESS = rough;
	SPECULAR = 0.2;
	float d = length(VERTEX);
	float thick = haze_near * haze_reach * (1.0 - exp(-d / haze_reach)) + haze_far * d;
	thick *= mix(1.0, 0.72, smoothstep(60.0, 500.0, spot.y));  // 높은 산마루는 덜 뿌옇다
	FOG = vec4(haze_color, 1.0 - exp(-thick));
}
