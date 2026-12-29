shader_type spatial;
// 등 둘레에 떠 있는 먼지. 점 하나를 6mm 네모로 펴 늘 화면을 보게 한다. COLOR.r은 밝기.
render_mode unshaded, blend_add, cull_disabled, depth_draw_never, shadows_disabled, fog_disabled;

void vertex() {
	POSITION = PROJECTION_MATRIX * (MODELVIEW_MATRIX * vec4(VERTEX, 1.0) + vec4((UV - 0.5) * 0.006, 0.0, 0.0));
}

void fragment() {
	ALBEDO = vec3(0.8, 0.93, 1.0) * COLOR.r * smoothstep(1.0, 0.2, length(UV - 0.5) * 2.0);
}
