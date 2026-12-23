shader_type spatial;
render_mode unshaded, blend_mul, depth_draw_never, shadows_disabled, fog_disabled;
// 벽 색에 곱하는 얼룩. UV2.x는 진하기, 10을 넘으면 가로로 이어지는 띠 그림을 쓴다.
uniform sampler2D stains : source_color, filter_linear_mipmap_anisotropic, repeat_disable;
uniform sampler2D trims : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform float gain = 2.0; // Mobile 렌더러는 화면 값을 반으로 줄여 적으므로 곱할 값을 두 배로 한다
varying flat float strength;

void vertex() {
	strength = UV2.x;
}

void fragment() {
	vec3 spot = texture(stains, UV).rgb;
	vec3 band = texture(trims, UV).rgb;
	bool trim = strength > 5.0;
	ALBEDO = mix(vec3(1.0), trim ? band : spot, clamp(trim ? strength - 10.0 : strength, 0.0, 1.0)) * gain;
}
