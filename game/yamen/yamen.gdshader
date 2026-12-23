shader_type spatial;
render_mode cull_disabled;
// 옛 관아와 학교의 재질. UV는 m 단위이고 COLOR는 칠 색이다.
uniform int kind = 0; // 0 벽돌, 1 회칠한 벽돌, 2 골 시멘트판, 3 콘크리트 바닥, 4 화강석, 5 기와 골, 6 기와 줄, 7 벽돌 바닥, 8 서까래 널, 9 흙, 10 칠한 나무와 쇠, 11 아스팔트, 12 풀밭, 13 타일 벽, 14 길 건너 아파트, 15 보도, 16 칠한 콘크리트 벽, 17 드러난 흙과 마사토(밝은 흙), 18 칠한 골함석
uniform sampler2D plaster : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D plaster_n : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D grime : filter_linear_mipmap_anisotropic, repeat_enable;
varying float height;

float hash(vec2 p) {
	vec3 q = fract(vec3(p.xyx) * vec3(0.1031, 0.1030, 0.0973));
	q += dot(q, q.yzx + 33.33);
	return fract((q.x + q.y) * q.z);
}

// 넓은 땅에서 같은 무늬가 되풀이되어 보이지 않게, 자리마다 어긋난 두 장을 섞는다
vec3 wide(vec2 uv, float scale) {
	float k = texture(grime, uv * 0.013).r * 0.7 + texture(grime, uv * 0.0031 + 0.37).g * 0.3;
	float l = k * 14.0;
	float i = floor(l);
	vec2 p = uv * scale;
	vec2 dx = dFdx(p), dy = dFdy(p);
	vec3 a = textureGrad(grime, p + sin(vec2(3.0, 7.0) * i), dx, dy).rgb;
	vec3 b = textureGrad(grime, p + sin(vec2(3.0, 7.0) * (i + 1.0)), dx, dy).rgb;
	return mix(a, b, smoothstep(0.2, 0.8, fract(l)));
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
	if (kind == 3 || kind == 9 || kind == 11 || kind == 12 || kind == 15 || kind == 17) {
		blot = wide(UV, 0.19);
	}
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
		color *= vec3(0.50, 0.49, 0.485) * mix(1.0, 0.88 + 0.16 * sin(wave * TAU), fine) * mix(0.85, 1.1, blot.r) * mix(1.0, base, 0.5);
		float lap = abs(fract(UV.y / 1.5) - 0.5);
		color *= mix(0.55, 1.0, smoothstep(0.5, 0.485, lap)) * mix(0.9, 1.08, hash(floor(vec2(UV.x / 0.95, UV.y / 1.5))));
		color *= mix(vec3(1.0), vec3(0.55, 0.52, 0.47), smoothstep(0.5, 0.95, streak) * 0.6);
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
	} else if (kind == 11) {
		vec3 fine = texture(grime, UV * 2.7).rgb;
		color *= vec3(0.200, 0.196, 0.186) * mix(0.82, 1.15, fine.g) * mix(0.88, 1.06, blot.r) * mix(0.93, 1.05, hash(floor(UV * 90.0)));
		vec2 slab = floor(UV / vec2(3.7, 6.1));
		float patch = step(0.84, hash(slab + 3.0)); // 땜질한 네모 자리
		color *= mix(1.0, 0.80, patch);
		vec3 vein = texture(grime, UV * 0.31 + 0.2).rgb;
		float crack = smoothstep(0.010, 0.0, abs(vein.g - 0.5)) * step(0.55, blot.b);
		color *= mix(1.0, 0.55, crack);
		float oil = smoothstep(0.70, 0.88, wide(UV + 0.6, 0.55).r) * 0.5;
		color *= mix(1.0, 0.55, oil);
		rough = mix(0.92, 0.55, oil);
	} else if (kind == 15) { // 보도: 작은 콘크리트 판
		color *= vec3(0.235, 0.228, 0.208) * mix(0.84, 1.08, blot.r) * mix(0.85, 1.12, speck.g) * mix(0.9, 1.06, hash(floor(UV / 0.9)));
		vec2 joint = abs(fract(UV / 0.9) - 0.5);
		vec2 wide = fwidth(UV / 0.9) + 0.006;
		float gap = max(smoothstep(0.5 - wide.x * 1.5, 0.5 - wide.x * 0.5, joint.x), smoothstep(0.5 - wide.y * 1.5, 0.5 - wide.y * 0.5, joint.y));
		color *= mix(1.0, 0.78, gap * clamp(1.2 - max(wide.x, wide.y) * 8.0, 0.0, 1.0));
		float stain = smoothstep(0.6, 0.85, texture(grime, UV * 0.41 + 0.3).r);
		color *= mix(1.0, 0.82, stain);
		rough = mix(0.9, 0.6, stain);
	} else if (kind == 12) {
		float worn = smoothstep(0.45, 0.7, blot.r * 0.6 + speck.b * 0.4);
		vec3 blade = texture(grime, UV * 3.3).rgb;
		color *= mix(vec3(0.075, 0.105, 0.035) * mix(0.5, 1.5, blade.g), vec3(0.22, 0.17, 0.11), worn) * mix(0.7, 1.15, blot.b);
	} else if (kind == 13) {
		vec2 cell = UV / 0.1;
		vec2 soft = fwidth(cell) * 0.7 + 0.01;
		vec2 gap = smoothstep(vec2(0.47) - soft, vec2(0.47) + soft, abs(fract(cell) - 0.5));
		float joint = max(gap.x, gap.y) * clamp(1.3 - max(soft.x, soft.y) * 2.0, 0.2, 1.0);
		color *= mix(vec3(0.62, 0.62, 0.58) * mix(0.9, 1.05, hash(floor(cell))), vec3(0.16, 0.15, 0.13), joint);
		color *= mix(1.0, 0.45, smoothstep(0.45, 0.9, streak) * 0.8);
		rough = mix(0.28, 0.85, joint);
		bump = 0.05;
	} else if (kind == 14) {
		// 난간 복도 안쪽 벽. UV.y는 옥상에서 0, 아래로 음수. 칸마다 문 하나와 살창 하나, 위에 환기창
		vec2 cell = vec2(UV.x / 3.2, -UV.y / 2.75);
		vec2 p = fract(cell);
		vec2 soft = fwidth(cell) * 0.7 + 0.002;
		vec2 id = floor(cell);
		vec3 paint = color * vec3(0.80, 0.78, 0.70) * mix(0.8, 1.08, blot.r) * mix(1.0, 0.6, smoothstep(0.45, 0.9, streak) * 0.7);
		#define PART(x0, x1, y0, y1) (smoothstep(x0 - soft.x, x0 + soft.x, p.x) * smoothstep(x1 + soft.x, x1 - soft.x, p.x) * smoothstep(y0 - soft.y, y0 + soft.y, p.y) * smoothstep(y1 + soft.y, y1 - soft.y, p.y))
		float door = PART(0.60, 0.86, 0.24, 1.0);
		float pane = PART(0.10, 0.50, 0.30, 0.66);
		float vent = PART(0.60, 0.86, 0.10, 0.21);
		float bars = smoothstep(0.35, 0.5, abs(fract(p.x * 28.0) - 0.5)) * (1.0 - smoothstep(0.02, 0.08, fwidth(p.x)));
		vec3 deep = mix(vec3(0.05, 0.06, 0.06), vec3(0.42, 0.38, 0.24), step(0.86, hash(id + 7.0)) * 0.6);
		vec3 leaf = mix(vec3(0.07, 0.15, 0.12), vec3(0.20, 0.11, 0.07), step(0.5, hash(id)));
		deep = mix(deep, vec3(0.30, 0.31, 0.29), bars * 0.7);
		deep = mix(deep, mix(leaf, vec3(0.28, 0.29, 0.27), bars * 0.5), door);
		float open = max(door, max(pane, vent));
		color = mix(paint, deep, open);
		bump = 0.1;
	} else if (kind == 16) { // 아파트의 칠한 벽: 고르게 칠한 위에 옅은 빗물 자국
		color *= vec3(0.70, 0.69, 0.65) * mix(0.90, 1.05, blot.r) * mix(0.95, 1.03, speck.g);
		color *= mix(vec3(1.0), vec3(0.66, 0.64, 0.59), smoothstep(0.50, 0.95, streak) * 0.55);
		bump = 0.12;
	} else if (kind == 17) {
		vec3 clod = wide(UV + 0.3, 0.93);
		color *= vec3(0.72, 0.68, 0.62) * mix(0.72, 1.12, clod.g) * mix(0.75, 1.1, blot.r) * mix(0.88, 1.08, wide(UV, 0.021).g);
	} else if (kind == 18) {
		float wave = UV.x / 0.12;
		float fine = clamp(1.0 - fwidth(wave) * 1.4, 0.0, 1.0);
		slope = cos(wave * TAU) * 0.5 * fine;
		color *= vec3(0.78) * mix(1.0, 0.9 + 0.12 * sin(wave * TAU), fine) * mix(0.85, 1.05, blot.r);
		float low = smoothstep(0.55, 0.0, UV.y) * 0.5 + 0.25;
		color = mix(color, vec3(0.20, 0.10, 0.055), smoothstep(0.62, 0.9, streak * 0.6 + speck.b * 0.4 + low * 0.25) * 0.85);
		rough = 0.6;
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
