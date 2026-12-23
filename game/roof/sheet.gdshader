shader_type spatial;
render_mode cull_disabled;
// 골함석과 판자. UV는 m 단위이고 골은 V 방향으로 뻗는다.
uniform sampler2D tex : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D rust : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D grime : filter_linear_mipmap_anisotropic, repeat_enable;
uniform bool planks = false;
uniform float gain = 2.0; // 바탕 그림의 밝기를 몇 배로 쓸지
uniform float worn = 1.0; // 녹의 양
uniform float even = 0.0; // 바탕 그림의 무늬를 얼마나 고르게 할지

void vertex() {
	TANGENT = abs(NORMAL.y) > 0.7 ? vec3(1.0, 0.0, 0.0) : normalize(cross(vec3(0.0, 1.0, 0.0), NORMAL));
	BINORMAL = cross(NORMAL, TANGENT);
}

void fragment() {
	vec3 blot = texture(grime, UV * 0.31).rgb;
	vec3 color = mix(texture(tex, UV * 0.9).rgb, vec3(0.1), even) * COLOR.rgb * gain;
	float pitch = planks ? 0.15 : 0.076;
	float wave = UV.x / pitch;
	float fine = clamp(1.0 - fwidth(wave) * 1.4, 0.0, 1.0); // 멀리서는 골이 뭉개져 어른거리지 않게 한다
	float slope;
	if (planks) {
		float gap = smoothstep(0.46, 0.49, abs(fract(wave) - 0.5));
		color *= mix(1.0, 0.25, gap * fine) * mix(0.75, 1.15, fract(sin(floor(wave) * 91.7) * 437.5));
		slope = 0.0;
	} else {
		slope = cos(wave * TAU) * 0.75 * fine;
		color *= mix(1.0, 0.75 + 0.35 * sin(wave * TAU), fine);
		float sheet = abs(fract(UV.x / 0.78) - 0.5);
		color *= mix(0.6, 1.0, smoothstep(0.5, 0.49, sheet));
		color = mix(color, texture(rust, UV * 0.8).rgb * 0.8, smoothstep(0.50, 0.66, blot.r * 0.7 + blot.b * 0.3) * worn);
	}
	float streak = texture(grime, vec2(UV.x * 0.7, UV.y * 0.06)).b;
	color *= mix(1.0, 0.45, smoothstep(0.45, 0.95, streak) * 0.8);
	ALBEDO = color * 0.8;
	ROUGHNESS = 0.8;
	SPECULAR = 0.35;
	NORMAL = normalize(NORMAL + TANGENT * slope);
}
