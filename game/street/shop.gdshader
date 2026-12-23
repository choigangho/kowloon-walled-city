shader_type spatial;
render_mode cull_disabled;
// 길가 가게 안의 벽, 바닥, 천장. 면마다 재질 하나를 쓰고 COLOR가 칠 색이다. 업종마다 고르는 표는 tools/around/south.py의 WALLS에 있다.
// UV.x는 벽을 따라 잰 거리(가게마다 32m씩 어긋남), 벽의 UV.y는 바닥에서 잰 높이(m).
#include "res://surface/surface.gdshaderinc"
uniform int layer = 10;
varying flat vec3 face;
varying flat float seed;

void vertex() {
	face = NORMAL;
	seed = floor(UV.x / 32.0);
	TANGENT = abs(NORMAL.y) > 0.7 ? vec3(1.0, 0.0, 0.0) : normalize(cross(vec3(0.0, 1.0, 0.0), NORMAL));
	BINORMAL = cross(NORMAL, TANGENT);
}

void fragment() {
	bool upright = abs(face.y) < 0.7;
	bool tiled = (layer >= 5 && layer <= 7) || layer == 9 || layer >= 15;
	vec2 at = upright ? vec2(UV.x, -UV.y) : UV;
	vec3 blot = texture(grime, at * 0.23).rgb;
	vec3 speck = texture(grime, at * 0.97).rgb;
	Layer s;
	if (tiled) {
		s = take(layer, at); // 타일은 바닥에서 줄을 맞춘다
	} else {
		s = spread(layer, at, seed);
	}
	if (layer == 7) { // 잔타일은 한 그림에 여러 색을 입힌다. 홍콩의 紙皮石은 짙은 녹색과 흰색이 흔했다
		s.color = vec3(dot(s.color, vec3(0.30, 0.45, 0.25))) * 2.6 * COLOR.rgb;
	} else if (layer == 10) {
		s.color *= COLOR.rgb * 1.12;
		float chip = blot.r * 0.40 + speck.b * 0.32 + speck.g * 0.28;
		float limit = mix(0.95, 0.80, random(seed + 0.2));
		Layer bare = spread(0, at, seed + 1.0);
		bare.color *= 1.25;
		s = blend(s, bare, smoothstep(limit, limit + 0.006, chip));
		s.color *= 1.0 - 0.45 * smoothstep(0.012, 0.0, abs(chip - limit)); // 들뜬 가장자리의 그늘
	} else {
		if (layer == 1 || layer == 3) { // 골목 벽보다 덜 상하게, 새로 바른 칠을 섞는다
			Layer fresh = spread(10, at, seed + 2.0);
			fresh.color *= vec3(0.80, 0.78, 0.68);
			s = blend(s, fresh, 0.55);
		}
		s.color *= COLOR.rgb;
	}
	if (upright) {
		float damp = smoothstep(0.45, 0.0, UV.y - 0.3 * blot.r);
		s.color *= mix(vec3(1.0), vec3(0.50, 0.47, 0.38), damp * (tiled ? 0.4 : 0.75));
		s.color *= mix(1.0, 0.80, smoothstep(0.55, 0.0, abs(UV.y - 1.05)) * blot.g * (tiled ? 0.4 : 1.0)); // 손이 닿는 높이의 때
		float streak = mix(texture(grime, vec2(at.x * 0.8, at.y * 0.05)).b, texture(grime, vec2(at.x * 0.31 + 0.4, at.y * 0.09)).b, 0.5);
		s.color *= mix(1.0, 0.7, smoothstep(0.55, 0.95, streak) * 0.5);
		s.color *= mix(0.9, 1.06, blot.r);
	} else {
		s.color *= mix(0.72, 1.06, blot.r);
	}
	ALBEDO = s.color * 0.78;
	ROUGHNESS = s.rough;
	SPECULAR = 0.35;
	NORMAL_MAP = bump_map(s.bump);
	NORMAL_MAP_DEPTH = 1.0;
}
