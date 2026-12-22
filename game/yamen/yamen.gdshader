shader_type spatial;
render_mode cull_disabled;
// 옛 관아와 학교의 재질. UV는 m 단위이고 COLOR는 칠 색이다.
uniform int kind = 0; // 0 벽돌, 1 회칠한 벽돌, 2 골 시멘트판, 3 콘크리트 바닥, 4 화강석, 5 기와 골, 6 기와 줄, 7 벽돌 바닥, 8 서까래 널, 9 흙, 10 칠한 나무와 쇠
uniform sampler2D plaster : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D plaster_n : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D grime : filter_linear_mipmap_anisotropic, repeat_enable;
varying float height;

float hash(vec2 p) {
	vec3 q = fract(vec3(p.xyx) * vec3(0.1031, 0.1030, 0.0973));
	q += dot(q, q.yzx + 33.33);
	return fract((q.x + q.y) * q.z);
}

void vertex() {
	height = VERTEX.y;
	TANGENT = abs(NORMAL.y) > 0.7 ? vec3(1.0, 0.0, 0.0) : normalize(cross(vec3(0.0, 1.0, 0.0), NORMAL));
	BINORMAL = cross(NORMAL, TANGENT);
}

// 길이쌓기 벽돌. rgb는 색, a는 줄눈이면 1
vec4 bricks(vec2 uv, vec2 size) {
	vec2 cell = uv / size;
	cell.x += 0.5 * mod(floor(cell.y), 2.0);
	vec2 id = floor(cell);
	vec2 p = (fract(cell) - 0.5) * size;
	vec2 soft = fwidth(uv) * 0.7 + 0.001;
	vec2 gap = smoothstep(size * 0.5 - 0.005 - soft, size * 0.5 - 0.005 + soft, abs(p));
	float joint = max(gap.x, gap.y) * clamp(1.4 - max(soft.x, soft.y) * 40.0, 0.35, 1.0);
	float tone = hash(id);
	vec3 color = mix(vec3(0.125, 0.125, 0.12), vec3(0.25, 0.245, 0.23), tone);
	color = mix(color, vec3(0.27, 0.19, 0.14), step(0.88, hash(id + 41.0)) * 0.7);
	return vec4(color, joint);
}

void fragment() {
	vec3 blot = texture(grime, UV * 0.19).rgb;
	vec3 speck = texture(grime, UV * 0.93).rgb;
	float base = texture(plaster, UV * 0.6).g / 0.42;
	vec3 color = COLOR.rgb;
	float rough = 0.9;
	float bump = 0.3;
	float slope = 0.0;
	float streak = mix(texture(grime, vec2(UV.x * 0.6, UV.y * 0.05)).b, texture(grime, vec2(UV.x * 0.27 + 0.4, UV.y * 0.08)).b, 0.5);
	if (kind == 0) {
		vec4 b = bricks(UV, vec2(0.25, 0.072));
		color *= mix(b.rgb * mix(0.75, 1.2, speck.g), vec3(0.33, 0.31, 0.27) * mix(0.6, 1.0, speck.r), b.a);
		color *= mix(1.0, 0.25, smoothstep(0.5, 0.95, streak) * 0.8); // 빗물에 검게 물든 자국(WM078)
	} else if (kind == 1) {
		vec4 b = bricks(UV, vec2(0.25, 0.072));
		vec3 paint = color * vec3(0.60, 0.585, 0.53) * mix(0.75, 1.1, blot.r) * mix(1.0, base, 0.5);
		float off = smoothstep(0.70, 0.725, blot.r * 0.45 + speck.b * 0.3 + speck.g * 0.25);
		color = mix(paint, mix(b.rgb, vec3(0.40, 0.38, 0.34), b.a) * 0.9, off);
		color *= mix(1.0, 0.34, smoothstep(0.42, 0.9, streak) * 0.8);
	} else if (kind == 2) {
		float wave = UV.x / 0.146;
		float fine = clamp(1.0 - fwidth(wave) * 1.4, 0.0, 1.0);
		slope = cos(wave * TAU) * 0.6 * fine;
		color *= vec3(0.40, 0.41, 0.41) * mix(1.0, 0.82 + 0.25 * sin(wave * TAU), fine) * mix(0.65, 1.15, blot.r) * mix(1.0, base, 0.5);
		float lap = abs(fract(UV.y / 1.5) - 0.5);
		color *= mix(0.55, 1.0, smoothstep(0.5, 0.485, lap)) * mix(0.9, 1.08, hash(floor(vec2(UV.x / 0.95, UV.y / 1.5))));
		color *= mix(vec3(1.0), vec3(0.40, 0.38, 0.32), smoothstep(0.42, 0.9, streak) * 0.85);
	} else if (kind == 3) {
		color *= vec3(0.33, 0.32, 0.29) * mix(0.55, 1.2, blot.r) * mix(0.8, 1.15, speck.g) * mix(1.0, base, 0.5);
		vec2 joint = abs(fract(UV / vec2(2.4, 2.9)) - 0.5);
		color *= mix(0.5, 1.0, smoothstep(0.5, 0.494, max(joint.x, joint.y)));
		color = mix(color, vec3(0.07, 0.085, 0.045), smoothstep(0.62, 0.9, blot.b) * 0.65);
		float wet = smoothstep(0.62, 0.8, texture(grime, UV * 0.11 + 0.3).r);
		color *= mix(1.0, 0.6, wet);
		rough = mix(0.9, 0.42, wet);
	} else if (kind == 4) {
		color *= vec3(0.50, 0.47, 0.41) * mix(0.8, 1.15, texture(grime, UV * 3.1).g) * mix(0.6, 1.1, blot.r);
		rough = 0.75;
	} else if (kind == 5) {
		color *= vec3(0.15, 0.13, 0.115) * mix(0.6, 1.3, speck.g);
	} else if (kind == 6) {
		float ring = fract(UV.y / 0.23);
		color *= vec3(0.30, 0.285, 0.26) * mix(0.55, 1.2, blot.r) * mix(0.7, 1.1, speck.g) * mix(0.55, 1.0, smoothstep(0.0, 0.12, ring));
		color = mix(color, vec3(0.055, 0.055, 0.05), smoothstep(0.42, 0.8, streak) * 0.75);
	} else if (kind == 7) {
		vec4 b = bricks(UV, vec2(0.30, 0.30));
		color *= mix(b.rgb * vec3(1.35, 1.1, 0.9) * mix(0.7, 1.1, speck.g), vec3(0.12, 0.11, 0.10), b.a) * mix(0.6, 1.2, blot.r) * 1.6;
		rough = 0.7;
	} else if (kind == 8) {
		float plank = abs(fract(UV.x / 0.24) - 0.5);
		color *= mix(vec3(0.13, 0.085, 0.06), vec3(0.55, 0.40, 0.29) * mix(0.7, 1.1, speck.g), smoothstep(0.17, 0.19, plank));
	} else if (kind == 9) {
		color *= vec3(0.13, 0.10, 0.07) * mix(0.6, 1.3, speck.g) * mix(0.7, 1.2, blot.r);
	} else {
		color *= mix(0.6, 1.15, speck.g) * mix(0.75, 1.1, blot.r);
		rough = 0.65;
		bump = 0.1;
	}
	ALBEDO = color * 0.95;
	ROUGHNESS = rough;
	SPECULAR = 0.35;
	if (abs(slope) > 0.0) {
		NORMAL = normalize(NORMAL + TANGENT * slope);
	} else {
		NORMAL_MAP = texture(plaster_n, UV * 0.6).rgb;
		NORMAL_MAP_DEPTH = bump;
	}
}
