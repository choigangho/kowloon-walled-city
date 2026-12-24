shader_type spatial;
// 골목 벽. 면마다 구역에 정한 재질(surfaces.gd의 ZONES) 가운데 하나를 쓴다. COLOR.rgb는 건물 색, UV2.x는 땅에서 높이(m), UV2.y는 재질 번호+어긋남.
#include "res://surface/surface.gdshaderinc"
uniform int low_layer = 10; // 벽 아래쪽에 두른 띠의 재질
uniform float low_share = 0.0;
uniform vec3 tone = vec3(1.0);
varying flat float pick;
varying flat float down;

void vertex() {
	vec3 along = abs(NORMAL.y) > 0.9 ? vec3(1.0, 0.0, 0.0) : cross(vec3(0.0, 1.0, 0.0), NORMAL);
	TANGENT = along;
	BINORMAL = cross(NORMAL, along);
	pick = UV2.y;
	down = NORMAL.y;
}

void fragment() {
	float h = UV2.x;
	int layer = int(pick);
	float least = layer == 5 ? 0.12 : 0.55; // 타일만 매끈하다
	float seed = pick * 17.0;
	vec2 slide = vec2(random(seed + 0.7), random(seed + 0.9)) * 5.0;
	vec3 blot = texture(grime, UV * 0.21 + slide).rgb;
	vec3 speck = texture(grime, UV * 0.9 + slide).rgb;
	float column = mix(texture(grime, vec2(UV.x * 0.8, UV.y * 0.05) + slide).b, texture(grime, vec2(UV.x * 0.31 + 0.4, UV.y * 0.09) + slide).b, 0.5);
	Layer s;
	if (down < -0.9) { // 덮인 통로와 내민 층의 밑면
		s = spall(spread(12, UV, seed), UV + slide, 0.10);
		h = max(h, 2.0);
	} else if (layer == 5) { // 흰 타일은 1층 벽에만 붙이고 위는 칠한 벽이다
		float top = 2.15 + 0.1 * floor(random(seed + 0.2) * 5.0);
		s = spread(3, UV, seed);
		if (h < top) {
			s = take(5, UV + floor(slide * 5.0) * 0.2);
			s.color *= mix(1.0, 0.55, smoothstep(0.35, 0.9, column) * 0.8);
		}
		s.color *= mix(1.0, 0.45, smoothstep(0.03, 0.0, abs(h - top)));
	} else {
		s = layer == 9 ? take(9, UV + slide) : spread(layer, UV, seed); // 널은 결이 이어져야 한다
		if (layer != 0) { // 아래쪽과 군데군데를 시멘트로 덧바른 자국
			float edge = h - mix(-0.4, 1.15, random(seed + 0.5)) - 0.35 * (blot.r - 0.5) - 0.05 * speck.g;
			float mend = max(smoothstep(0.012, -0.012, edge), smoothstep(0.80, 0.81, texture(grime, UV * vec2(0.11, 0.15) + slide.yx).r * 0.92 + 0.08 * speck.g));
			s = blend(s, spread(0, UV + 1.3, seed + 2.0), mend);
		}
		if (random(seed + 0.4) < low_share) { // 허리 높이까지 두른 칠이나 잔타일
			float top = 0.95 + 0.1 * floor(random(seed + 0.6) * 6.0);
			Layer band = low_layer == 20 ? take(20, UV + slide) : spread(low_layer, UV, seed + 4.0);
			s = blend(s, band, smoothstep(0.006, -0.006, h - top - (low_layer == 20 ? 0.0 : 0.02 * (speck.g - 0.5))));
			s.color *= mix(1.0, 0.5, smoothstep(0.025, 0.0, abs(h - top)));
			least = low_layer == 20 && h < top ? 0.12 : least;
		}
	}
	s.color *= tone;
	// 건물마다 조금씩 다른 색조
	s.color *= mix(vec3(1.0), COLOR.rgb / 0.65, layer == 5 ? 0.25 : 0.7);
	s.color *= mix(0.78, 1.14, blot.r);
	// 빗물이 흘러내린 검은 이끼. 크림색 벽에서 특히 넓게 번진다.
	float plume = smoothstep(layer == 4 ? 0.40 : 0.55, 0.95, column * 0.75 + 0.25 * blot.b);
	s.color = mix(s.color, s.color * vec3(0.30, 0.31, 0.26), plume * 0.85);
	// 쇠붙이에서 흘러내린 녹물
	float rust = smoothstep(0.80, 0.97, texture(grime, vec2(UV.x * 1.35, UV.y * 0.035) + slide.yx).g) * smoothstep(0.52, 0.8, texture(grime, UV * 0.16 + slide.yx).b);
	s.color = mix(s.color, vec3(0.20, 0.095, 0.04), rust * 0.6);
	float damp = smoothstep(0.85, 0.0, h - 0.6 * blot.r) * step(-0.9, down);
	s.color *= mix(vec3(1.0), vec3(0.36, 0.38, 0.31), damp);
	ALBEDO = s.color * 0.87;
	// 물이 흘러내린 자국과 축축한 아래쪽은 번들거린다
	float wet = clamp(max(smoothstep(0.45, 0.8, column) * 0.6, damp), 0.0, 1.0);
	ROUGHNESS = mix(clamp(s.rough * 0.95, least, 1.0), 0.24, wet * 0.85);
	SPECULAR = 0.5;
	NORMAL_MAP = bump_map(s.bump * mix(1.15, 0.8, wet));
	NORMAL_MAP_DEPTH = 1.0;
	AO = mix(0.35, 1.0, smoothstep(2.0, 24.0, UV2.x));
	AO_LIGHT_AFFECT = 0.0;
}
