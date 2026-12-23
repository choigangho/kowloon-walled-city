shader_type spatial;
render_mode cull_back;
// 차체 도장, 도금, 등. 이 게임은 하늘 반사를 끄고 있어(골목이 밝아지므로) 차에만 하늘과 건물의 반사를 계산해 더한다.

uniform vec3 tint : source_color = vec3(1.0);
uniform float gloss = 1.0; // 비치는 세기
uniform float mirror = 0.045; // 정면에서 비치는 비율
uniform float rough = 0.32;
uniform float dust = 1.0; // 아래쪽 흙먼지
uniform sampler2D picture : source_color, hint_default_white, filter_linear_mipmap_anisotropic; // 글자판
varying vec3 local;

#include "res://vehicles/sky.gdshaderinc"

float noise(vec3 p) {
	vec3 i = floor(p), f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	vec4 a = vec4(i.x, i.x + 1.0, i.y, i.y + 1.0);
	vec4 low = fract(sin(vec4(a.x + a.z * 57.0, a.y + a.z * 57.0, a.x + a.w * 57.0, a.y + a.w * 57.0) + i.z * 113.0) * 43758.5);
	vec4 high = fract(sin(vec4(a.x + a.z * 57.0, a.y + a.z * 57.0, a.x + a.w * 57.0, a.y + a.w * 57.0) + (i.z + 1.0) * 113.0) * 43758.5);
	vec4 m = mix(low, high, f.z);
	return mix(mix(m.x, m.y, f.x), mix(m.z, m.w, f.x), f.y);
}

void vertex() {
	local = VERTEX;
}

void fragment() {
	vec3 base = COLOR.rgb * tint * texture(picture, UV).rgb;
	float spot = noise(local * 4.0) * 0.6 + noise(local * 17.0) * 0.4;
	float dirt = dust * (smoothstep(0.95, 0.25, local.y) * (0.25 + 0.5 * spot) + 0.10 * spot);
	ALBEDO = mix(base, vec3(0.20, 0.17, 0.13), dirt * 0.75);
	ROUGHNESS = mix(rough, 0.9, dirt);
	SPECULAR = 0.5;
	vec3 n = normalize((INV_VIEW_MATRIX * vec4(NORMAL, 0.0)).xyz);
	vec3 eye = normalize((INV_VIEW_MATRIX * vec4(VIEW, 0.0)).xyz);
	float fresnel = mirror + (1.0 - mirror) * pow(1.0 - clamp(dot(n, eye), 0.0, 1.0), 5.0) * 0.6;
	vec3 seen = around(reflect(-eye, n), rough) * fresnel * gloss * (1.0 - dirt);
	EMISSION = seen * mix(vec3(1.0), COLOR.rgb, clamp(mirror * 2.0 - 0.1, 0.0, 1.0));
}
