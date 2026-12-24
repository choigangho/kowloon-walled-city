shader_type canvas_item;
// 작게 그린 화면을 키운 뒤 색을 조금 만진다: 약한 윤곽 강조, 옅은 알갱이, 조금 뺀 채도, 살짝 뜬 검정, 어두운 가장자리, 백열등의 주황빛.
uniform sampler2D screen : hint_screen_texture, filter_linear, repeat_disable;
uniform float lines = 480.0;
uniform float cool = 1.0; // 푸르스름한 색조. 백열등이 많은 건물 안에서는 0

void fragment() {
	vec2 px = vec2(SCREEN_PIXEL_SIZE.x / SCREEN_PIXEL_SIZE.y, 1.0) / min(lines, 1.0 / SCREEN_PIXEL_SIZE.y);
	vec3 c = texture(screen, SCREEN_UV).rgb;
	vec3 round_it = (texture(screen, SCREEN_UV + vec2(px.x, 0.0)).rgb + texture(screen, SCREEN_UV - vec2(px.x, 0.0)).rgb + texture(screen, SCREEN_UV + vec2(0.0, px.y)).rgb + texture(screen, SCREEN_UV - vec2(0.0, px.y)).rgb) * 0.25;
	vec3 g = c + (c - round_it) * 0.35;
	float light = dot(g, vec3(0.3, 0.6, 0.1));
	g = mix(g, g * vec3(0.94, 1.02, 1.0), 0.7 * cool);
	g = mix(vec3(light), g, 0.92) + 0.012;
	// 밝은 백열등 빛은 화면에 낼 때 누렇게 바래므로 주황 쪽으로 되돌린다. 푸른 형광등 빛은 그대로 둔다
	g -= vec3(0.0, 0.18, 0.09) * clamp(g.r - g.b, 0.0, 1.0) * smoothstep(0.3, 0.75, light);
	g += (fract(sin(dot(floor(SCREEN_UV / px), vec2(12.99, 78.23))) * 43758.5) - 0.5) * 0.012 * (1.0 - light);
	vec2 q = SCREEN_UV - 0.5;
	COLOR = vec4(g * (1.0 - 0.35 * dot(q, q)), 1.0);
}
