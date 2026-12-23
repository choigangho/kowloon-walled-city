shader_type spatial;
render_mode cull_disabled, depth_draw_opaque;
// 차창. 비스듬히 볼수록 하늘이 비쳐 안이 덜 보인다.

#include "res://vehicles/sky.gdshaderinc"

void fragment() {
	vec3 n = normalize((INV_VIEW_MATRIX * vec4(NORMAL, 0.0)).xyz);
	vec3 eye = normalize((INV_VIEW_MATRIX * vec4(VIEW, 0.0)).xyz);
	float fresnel = 0.09 + 0.75 * pow(1.0 - abs(dot(n, eye)), 4.0);
	ALBEDO = vec3(0.012, 0.018, 0.017);
	ROUGHNESS = 0.06;
	EMISSION = around(reflect(-eye, n), 0.05) * fresnel;
	ALPHA = clamp(0.38 + fresnel, 0.0, 1.0);
}
