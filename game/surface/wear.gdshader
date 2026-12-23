shader_type spatial;
render_mode unshaded, blend_mul, depth_draw_never, shadows_disabled, fog_disabled;
// 되풀이되는 소품 위에 한 번 더 그려 자리마다 다르게 바래고 녹슬고 때가 끼게 한다. 무늬는 세계 좌표로 정한다.
uniform sampler2D grime : filter_linear_mipmap_anisotropic, repeat_enable;
uniform float gain = 2.0; // stain.gdshader와 같은 까닭
varying vec3 at;
varying vec3 face;
varying flat vec3 self;

float random(float n) {
	return fract(sin(n * 91.345 + 3.7) * 4375.85);
}

void vertex() {
	at = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	face = MODEL_NORMAL_MATRIX * NORMAL;
	vec3 home = floor(MODEL_MATRIX[3].xyz * 50.0 + 0.5);
	float n = random(dot(home, vec3(0.137, 0.311, 0.071)));
	self = vec3(n, random(n * 7.0), random(n * 13.0));
}

void fragment() {
	vec2 uv = abs(face.y) > 0.7 ? at.xz : vec2(abs(face.x) > abs(face.z) ? at.z : at.x, -at.y);
	vec2 slide = self.xy * 7.0;
	vec3 blot = texture(grime, uv * 0.33 + slide).rgb;
	vec3 speck = texture(grime, uv * 1.6 + slide).rgb;
	float streak = texture(grime, vec2(uv.x * 1.7, uv.y * 0.11) + slide).b;
	vec3 color = mix(vec3(0.80, 0.80, 0.78), vec3(1.16, 1.14, 1.08), self.z) * mix(0.82, 1.14, blot.r); // 물건마다 바랜 정도
	float dirt = smoothstep(0.50, 0.90, streak * 0.55 + blot.b * 0.45) * mix(0.25, 0.8, self.y);
	color *= mix(vec3(1.0), vec3(0.34, 0.32, 0.26), dirt);
	float rust = smoothstep(0.74, 0.86, blot.g * 0.6 + speck.g * 0.4 + 0.16 * (self.x - 0.5)) * 0.75;
	color *= mix(vec3(1.0), vec3(0.62, 0.36, 0.20), rust);
	ALBEDO = clamp(color, 0.0, 1.9) * gain;
}
