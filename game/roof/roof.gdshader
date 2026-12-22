shader_type spatial;
render_mode cull_disabled;
// 옥상 바닥과 난간, 시멘트로 지은 옥상 집. 비에 씻겨 얼룩진 시멘트에 방수칠과 이끼가 남았다. COLOR는 벽 색.
uniform sampler2D plaster : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D plaster_n : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D grime : filter_linear_mipmap_anisotropic, repeat_enable;
varying vec3 face;

void vertex() {
	face = NORMAL;
	vec3 along = abs(NORMAL.y) > 0.7 ? vec3(1.0, 0.0, 0.0) : normalize(cross(vec3(0.0, 1.0, 0.0), NORMAL));
	TANGENT = along;
	BINORMAL = cross(NORMAL, along);
	UV = abs(NORMAL.y) > 0.7 ? VERTEX.xz : vec2(dot(VERTEX, along) + dot(NORMAL.xz, vec2(3.7, 1.9)), -VERTEX.y);
}

void fragment() {
	vec3 wide = texture(grime, UV * 0.061).rgb;
	vec3 blot = texture(grime, UV * 0.27 + 0.37).rgb;
	vec3 speck = texture(grime, UV * 1.3).rgb;
	float base = texture(plaster, UV * 0.6).g / 0.42;
	vec3 color;
	float rough = 0.95;
	if (abs(face.y) > 0.7) {
		vec3 cement = vec3(0.27, 0.255, 0.215);
		vec3 tar = vec3(0.105, 0.105, 0.095);
		vec3 moss = vec3(0.115, 0.125, 0.06);
		float felt = smoothstep(0.50, 0.56, wide.r * 0.75 + blot.r * 0.25); // 방수칠을 한 곳
		color = mix(cement, tar, felt * 0.8);
		color = mix(color, moss, smoothstep(0.62, 0.85, blot.b * 0.6 + wide.b * 0.4) * 0.75);
		color *= mix(0.6, 1.25, blot.g) * mix(0.8, 1.15, speck.g);
		float wet = smoothstep(0.74, 0.80, wide.b * 0.7 + blot.r * 0.3);
		color *= mix(1.0, 0.45, wet);
		rough = mix(0.95, 0.12, wet);
		// 시멘트를 나눠 바른 이음매
		vec2 joint = abs(fract(UV / vec2(2.9, 2.3) + 0.02 * (speck.rg - 0.5)) - 0.5);
		color *= mix(0.55, 1.0, smoothstep(0.5, 0.488, max(joint.x, joint.y)));
	} else {
		color = pow(COLOR.rgb, vec3(1.7)) * 0.85 * mix(0.75, 1.12, blot.r) * mix(1.0, base, 0.6);
		float streak = mix(texture(grime, vec2(UV.x * 0.9, UV.y * 0.05)).b, texture(grime, vec2(UV.x * 0.33 + 0.4, UV.y * 0.09)).b, 0.5);
		color *= mix(1.0, 0.32, smoothstep(0.42, 0.9, streak) * 0.85);
		color = mix(color, vec3(0.25, 0.235, 0.20) * base, smoothstep(0.66, 0.70, blot.r * 0.5 + speck.b * 0.5));
	}
	ALBEDO = color * 0.85;
	ROUGHNESS = rough;
	SPECULAR = 0.3;
	NORMAL_MAP = texture(plaster_n, UV * 0.6).rgb;
	NORMAL_MAP_DEPTH = 0.5;
}
