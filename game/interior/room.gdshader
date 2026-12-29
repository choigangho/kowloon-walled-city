shader_type spatial;
render_mode cull_disabled;
// 계단실, 복도, 집 안의 벽과 바닥과 천장. rise는 바닥(계단은 디딤판)에서 잰 높이(m). 바닥이 평평한 방은 base에서 재고, 나머지는 UV2.x에 적혀 있다.
// 어떤 재질을 쓰는지는 interior.gd가 방의 쓰임새를 보고 정한다. 재질마다 본 사진은 docs/surfaces.md에 있다.
#include "res://surface/surface.gdshaderinc"
uniform vec3 upper = vec3(0.70, 0.70, 0.62);
uniform vec3 lower = vec3(0.24, 0.38, 0.33);
uniform float band = 1.15; // 아래쪽 띠의 높이. 0이면 띠가 없다
uniform int wall_high = 10; // 띠 위쪽 재질
uniform int wall_low = 10; // 띠 재질
uniform int wall_side = -1; // 몇몇 벽에만 쓰는 재질. -1이면 없다
uniform int ceiling = 12;
uniform int ground = 14;
uniform float wear = 0.5; // 0 새로 칠함, 1 많이 벗겨짐
uniform float soot = 0.0; // 바닥과 벽 아래에 앉은 검은 때
uniform float seed = 0.0;
uniform bool level = false; // 바닥이 평평한 방
uniform float base = 0.0; // 그 바닥의 높이
varying float rise;
varying flat vec3 face;

void vertex() {
	face = NORMAL;
	rise = level ? VERTEX.y - base : UV2.x;
	vec3 along = abs(NORMAL.y) > 0.7 ? vec3(1.0, 0.0, 0.0) : normalize(cross(vec3(0.0, 1.0, 0.0), NORMAL));
	TANGENT = along;
	BINORMAL = cross(NORMAL, along);
	UV = abs(NORMAL.y) > 0.7 ? VERTEX.xz : vec2(dot(VERTEX, along) + dot(NORMAL.xz, vec2(3.7, 1.9)), -VERTEX.y);
}

bool tiled(int layer) {
	return (layer >= 5 && layer <= 7) || layer == 9 || layer >= 15;
}

Layer coat(int layer, vec2 at, float height, float n, vec3 tint) {
	if (tiled(layer)) {
		return take(layer, layer == 9 ? at + floor(n * 9.0) * 0.16 : vec2(at.x, -height)); // 타일은 바닥이나 띠에서 줄을 맞춘다
	}
	Layer s = spread(layer, at, n);
	if (layer == 10) {
		s.color *= tint * 1.12;
	} else if (layer == 1 || layer == 3) {
		s.color *= mix(vec3(1.0), tint / 0.62, 0.8);
	}
	return s;
}

void fragment() {
	vec2 slide = vec2(random(seed + 0.7), random(seed + 0.9)) * 5.0;
	vec3 blot = texture(grime, UV * 0.23 + slide).rgb;
	vec3 speck = texture(grime, UV * 0.97 + slide).rgb;
	Layer s;
	float wet = 0.0; // 물이 밴 벽은 번들거린다
	bool raw = rise < -20.0; // 계단 옆과 챌면은 칠하지 않은 시멘트
	if (face.y > 0.7) {
		if (tiled(ground)) {
			s = take(ground, UV);
			s.color *= mix(0.62, 1.05, blot.r);
			s.color *= mix(1.0, 0.75, smoothstep(0.55, 0.9, speck.b) * 0.6);
		} else {
			s = spread(ground, UV, seed);
			s.color *= mix(0.72, 1.15, blot.r);
			float spill = smoothstep(0.72, 0.90, blot.b);
			s.color *= mix(1.0, 0.55, spill);
			s.rough = mix(s.rough, 0.28, spill);
			s.bump *= mix(1.0, 0.5, spill);
		}
		float black = soot * smoothstep(0.24, 0.40, blot.r * 0.6 + speck.g * 0.4);
		s.color = mix(s.color, vec3(0.018, 0.016, 0.013), black * 0.93);
		s.bump *= 1.0 - 0.7 * black;
	} else if (raw) {
		s = spread(0, UV, seed);
		s.color *= mix(0.7, 1.1, blot.r);
	} else if (face.y < -0.7) {
		if (ceiling == 12) {
			s = spall(spread(12, UV, seed), UV + slide, mix(-0.10, 0.08, wear));
			s.color *= mix(vec3(1.0), upper / 0.7, 0.6);
		} else {
			s = spread(ceiling, UV, seed);
			s.color *= ceiling == 10 ? upper * 1.1 : vec3(1.0);
		}
		s.color *= mix(vec3(1.0), vec3(0.50, 0.42, 0.30), smoothstep(0.62, 0.92, blot.b) * 0.8);
	} else {
		float h = mod(rise + 0.002, 2.7);
		float side = random(floor(atan(face.x, face.z) * 2.0 + 0.27) + seed * 3.0);
		int high = wall_high;
		int low = wall_low;
		float top = band;
		if (wall_side >= 0 && side < 0.38) {
			high = wall_side;
			low = wall_side;
			top = 0.0;
		}
		float edge = top + (tiled(low) ? 0.0 : 0.012 * (speck.r - 0.5) + 0.02 * (blot.g - 0.5));
		bool below = h < edge;
		int layer = below ? low : high;
		vec3 tint = below ? lower : upper;
		s = coat(layer, UV, h, seed + side, tint);
		if (layer == 7 && h < 0.30) { // 분홍 타일 아래의 짙은 걸레받이 두 줄
			s = take(6, vec2(UV.x, -h));
			s.color = vec3(0.035, 0.03, 0.03) * (0.7 + 0.6 * s.color.g);
		}
		if (layer == 10) { // 벗겨진 칠. 밑에 예전 칠이 띠처럼 드러나고 그 안은 시멘트다
			float chip = blot.r * 0.40 + speck.b * 0.32 + speck.g * 0.28 + 0.09 * smoothstep(0.9, 0.0, h);
			float limit = mix(0.92, 0.66, wear);
			vec3 old = mix(vec3(0.42, 0.50, 0.44), vec3(0.60, 0.52, 0.40), random(seed + 0.4));
			s.color = mix(s.color, old * mix(0.7, 1.0, speck.r), smoothstep(limit - 0.030, limit - 0.024, chip));
			Layer bare = spread(0, UV, seed + 1.0);
			bare.color *= 1.25;
			float gone = smoothstep(limit, limit + 0.006, chip);
			s = blend(s, bare, gone);
			s.color *= 1.0 - 0.45 * smoothstep(0.012, 0.0, abs(chip - limit)); // 들뜬 가장자리의 그늘
		}
		// 띠의 경계선과 타일 윗단
		s.color *= top > 0.0 ? mix(1.0, 0.5, smoothstep(0.014, 0.004, abs(h - edge)) * 0.8) : 1.0;
		// 손이 닿는 높이에 밴 때
		s.color *= mix(1.0, 0.74, smoothstep(0.55, 0.0, abs(h - 1.05)) * mix(0.2, 1.0, blot.g) * (tiled(layer) ? 0.4 : 1.0));
		float damp = max(smoothstep(0.50, 0.0, h - 0.35 * blot.r), 0.6 * smoothstep(0.66, 0.92, blot.b));
		s.color *= mix(vec3(1.0), vec3(0.48, 0.46, 0.37), damp * (tiled(layer) ? 0.45 : 0.85));
		float streak = mix(texture(grime, vec2(UV.x * 0.8, UV.y * 0.05) + slide).b, texture(grime, vec2(UV.x * 0.31 + 0.4, UV.y * 0.09) + slide).b, 0.5);
		s.color *= mix(1.0, 0.55, smoothstep(0.52, 0.95, streak) * 0.55);
		wet = max(damp * 0.7, smoothstep(0.45, 0.8, streak) * 0.4);
		s.color *= mix(vec3(1.0), vec3(0.42, 0.36, 0.28), soot * smoothstep(0.35, 0.75, blot.g) * 0.75);
		s.color *= mix(0.88, 1.08, blot.r);
	}
	ALBEDO = s.color * 0.68;
	ROUGHNESS = mix(s.rough, 0.24, wet * 0.85);
	SPECULAR = 0.5;
	NORMAL_MAP = bump_map(s.bump);
	NORMAL_MAP_DEPTH = 1.0;
}
