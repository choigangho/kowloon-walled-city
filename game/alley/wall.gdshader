shader_type spatial;
// 골목 벽: 칠한 시멘트에 습기, 빗물 자국, 벗겨진 칠을 입힌다. COLOR.rgb는 벽 색, UV2.x는 땅에서 높이(m).
uniform sampler2D plaster : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D plaster_n : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D grime : filter_linear_mipmap_anisotropic, repeat_enable;

void vertex() {
	vec3 along = abs(NORMAL.y) > 0.9 ? vec3(1.0, 0.0, 0.0) : cross(vec3(0.0, 1.0, 0.0), NORMAL);
	TANGENT = along;
	BINORMAL = cross(NORMAL, along);
}

void fragment() {
	float h = UV2.x;
	vec3 blot = texture(grime, UV * 0.21).rgb;
	vec3 speck = texture(grime, UV * 0.9).rgb;
	float streak = mix(texture(grime, vec2(UV.x * 0.8, UV.y * 0.05)).b, texture(grime, vec2(UV.x * 0.31 + 0.4, UV.y * 0.09)).b, 0.5);
	float base = texture(plaster, UV * 0.7).g / 0.42;
	vec3 paint = COLOR.rgb * mix(0.82, 1.12, blot.r) * mix(1.0, base, 0.55);
	vec3 bare = vec3(0.43, 0.41, 0.375) * mix(0.75, 1.2, speck.g) * mix(1.0, base, 0.7);
	float edge = blot.r * 0.40 + speck.b * 0.34 + speck.g * 0.26 + 0.10 * smoothstep(1.0, 0.0, h);
	float peeled = smoothstep(0.70, 0.74, edge);
	vec3 color = mix(paint, bare, peeled);
	color *= mix(1.0, 0.45, smoothstep(0.45, 0.95, streak) * 0.7);
	float damp = smoothstep(0.75, 0.0, h - 0.5 * blot.r);
	color *= mix(vec3(1.0), vec3(0.40, 0.41, 0.36), damp);
	color *= mix(0.72, 1.0, speck.b);
	ALBEDO = color * 0.72;
	ROUGHNESS = mix(0.92, 0.45, damp * 0.8);
	SPECULAR = 0.35;
	NORMAL_MAP = texture(plaster_n, UV * 0.7).rgb;
	NORMAL_MAP_DEPTH = mix(0.35, 0.8, peeled);
	AO = mix(0.35, 1.0, smoothstep(2.0, 24.0, h));
	AO_LIGHT_AFFECT = 0.0;
}
