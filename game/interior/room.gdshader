shader_type spatial;
render_mode cull_disabled;
// 계단실과 복도의 벽, 바닥, 천장, 계단. UV2.x는 바닥(계단은 디딤판)에서 잰 높이(m).
// 아래쪽 띠를 짙게 칠한 시멘트 벽이 바래고 벗겨진 모습이다. 띠의 색과 높이는 추정이다.
uniform sampler2D plaster : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D plaster_n : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D grime : filter_linear_mipmap_anisotropic, repeat_enable;
instance uniform vec3 upper = vec3(0.70, 0.70, 0.62);
instance uniform vec3 lower = vec3(0.24, 0.38, 0.33);
instance uniform float band = 1.15;
instance uniform float ground = 0.0; // 0 시멘트, 1 모자이크 타일, 2 네모 타일
instance uniform float kept = 0.0; // 1이면 칠이 덜 벗겨진 벽
uniform sampler2D mosaic : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D tiles : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
varying vec3 world;
varying vec3 face;

void vertex() {
	world = VERTEX;
	face = NORMAL;
	vec3 along = abs(NORMAL.y) > 0.7 ? vec3(1.0, 0.0, 0.0) : normalize(cross(vec3(0.0, 1.0, 0.0), NORMAL));
	TANGENT = along;
	BINORMAL = cross(NORMAL, along);
	UV = abs(NORMAL.y) > 0.7 ? VERTEX.xz : vec2(dot(VERTEX, along) + dot(NORMAL.xz, vec2(3.7, 1.9)), -VERTEX.y);
}

void fragment() {
	float up = face.y;
	vec3 blot = texture(grime, UV * 0.23).rgb;
	vec3 speck = texture(grime, UV * 0.97).rgb;
	float base = texture(plaster, UV * 0.7).g / 0.42;
	vec3 color;
	float peeled = 0.0;
	float rough = 0.9;
	bool raw = UV2.x < -20.0; // 계단 옆과 챌면은 칠하지 않은 시멘트
	if (up > 0.7 || raw) { // 바닥과 디딤판: 닳은 시멘트
		color = vec3(0.30, 0.29, 0.265) * mix(0.65, 1.25, blot.r) * mix(0.8, 1.15, speck.g) * mix(1.0, base, 0.5);
		float wet = smoothstep(0.66, 0.86, blot.b);
		color *= mix(1.0, 0.5, wet);
		rough = mix(0.85, 0.3, wet);
		if (ground > 0.5 && !raw) {
			vec3 tile = ground > 1.5 ? texture(tiles, UV * 0.7).rgb * vec3(0.85, 0.70, 0.55) : texture(mosaic, UV * 1.1).rgb;
			color = tile * mix(0.45, 1.0, blot.r) * mix(0.8, 1.0, speck.g);
			rough = 0.45;
		}
	} else {
		float h = mod(UV2.x + 0.002, 2.7);
		float damp;
		vec3 paint;
		if (up < -0.7) {
			paint = upper * 0.85;
			damp = smoothstep(0.52, 0.85, blot.b);
			h = 2.0;
		} else {
			float edge = band + 0.012 * (speck.r - 0.5);
			paint = mix(lower, upper, smoothstep(edge - 0.004, edge + 0.004, h));
			paint = mix(paint, lower * 0.45, smoothstep(0.022, 0.016, abs(h - edge - 0.03)) * 0.8);
			damp = max(smoothstep(0.55, 0.0, h - 0.35 * blot.r), 0.55 * smoothstep(0.62, 0.9, blot.b));
			// 손이 닿는 높이에 밴 때
			paint *= mix(1.0, 0.72, smoothstep(0.55, 0.0, abs(h - 1.05)) * mix(0.3, 1.0, blot.g));
		}
		paint *= mix(0.80, 1.10, blot.r) * mix(1.0, base, 0.5);
		vec3 bare = vec3(0.40, 0.385, 0.35) * mix(0.72, 1.2, speck.g) * mix(1.0, base, 0.7);
		float chip = blot.r * 0.42 + speck.b * 0.32 + speck.g * 0.26 + 0.09 * smoothstep(0.9, 0.0, h);
		peeled = smoothstep(0.685, 0.715, chip - 0.085 * kept);
		color = mix(paint, bare, peeled);
		float streak = mix(texture(grime, vec2(UV.x * 0.8, UV.y * 0.05)).b, texture(grime, vec2(UV.x * 0.31 + 0.4, UV.y * 0.09)).b, 0.5);
		color *= mix(1.0, 0.5, smoothstep(0.5, 0.95, streak) * 0.6);
		color *= mix(vec3(1.0), vec3(0.46, 0.45, 0.38), damp * 0.85);
		rough = mix(0.8, 0.5, damp * 0.7);
	}
	ALBEDO = color * 0.72;
	ROUGHNESS = rough;
	SPECULAR = 0.35;
	NORMAL_MAP = texture(plaster_n, UV * 0.7).rgb;
	NORMAL_MAP_DEPTH = mix(0.2, 0.5, peeled);
}
