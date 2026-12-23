shader_type spatial;
render_mode depth_draw_never;
// 벽에 붙은 종이, 글씨, 덧바른 자국. 빛을 받는다. UV2.x는 진하기, UV2.y는 벽이 보는 방향(라디안).
uniform sampler2D papers : source_color, filter_linear_mipmap_anisotropic, repeat_disable;
uniform sampler2D papers_n : hint_normal, filter_linear_mipmap_anisotropic, repeat_disable;

void vertex() {
	NORMAL = vec3(sin(UV2.y), 0.0, cos(UV2.y));
	TANGENT = vec3(NORMAL.z, 0.0, -NORMAL.x);
	BINORMAL = vec3(0.0, 1.0, 0.0);
}

void fragment() {
	vec4 sheet = texture(papers, UV);
	ALBEDO = sheet.rgb * 0.62; // 골목 벽과 밝기를 맞춘다
	ALPHA = sheet.a * UV2.x;
	NORMAL_MAP = texture(papers_n, UV).rgb;
	ROUGHNESS = 0.92;
	SPECULAR = 0.25;
}
