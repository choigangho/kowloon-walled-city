shader_type spatial;
// 등 둘레 공기가 뿌옇게 빛나는 양. 등에서 멀수록 거리의 제곱으로 어두워지는 빛을 눈길을 따라 더한 값을 식으로 바로 구한다.
render_mode unshaded, blend_add, cull_front, depth_test_disabled, depth_draw_never, shadows_disabled, fog_disabled;
uniform sampler2D depth_tex : hint_depth_texture, filter_nearest;
uniform vec3 tint = vec3(0.8, 0.94, 1.0);
uniform float power = 0.0;
uniform float radius = 3.0;
varying vec3 spot;

void vertex() {
	spot = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	vec3 way = normalize(spot - CAMERA_POSITION_WORLD);
	vec4 p = INV_PROJECTION_MATRIX * vec4(SCREEN_UV * 2.0 - 1.0, texture(depth_tex, SCREEN_UV).r, 1.0);
	float far = length(p.xyz / p.w);
	vec3 lamp = NODE_POSITION_WORLD - CAMERA_POSITION_WORLD;
	float middle = dot(lamp, way);
	float side = max(dot(lamp, lamp) - middle * middle, 0.0);
	float half_way = sqrt(max(radius * radius - side, 0.0));
	float from = max(middle - half_way, 0.0);
	float to = min(middle + half_way, far);
	float d = sqrt(side + 0.05);
	float sum = to > from ? (atan((to - middle) / d) - atan((from - middle) / d)) / d : 0.0;
	float soft = max(1.0 - side / (radius * radius), 0.0);
	ALBEDO = tint * power * sum * soft * soft * smoothstep(20.0, 14.0, length(lamp));
}
