// 재질 묶음에서 한 겹을 꺼내는 공통 부분. 번호는 surfaces.gd의 차례와 같다.
uniform sampler2DArray surface_color : filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2DArray surface_detail : filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D grime : filter_linear_mipmap_anisotropic, repeat_enable;

const float METRES[24] = { 2.4, 2.4, 0.9, 2.4, 2.4, 2.0, 1.2, 1.0, 2.4, 1.6, 2.4, 1.2, 2.4, 2.4, 2.4, 0.96, 1.0, 1.0, 2.4, 2.4, 1.0, 2.4, 2.4, 2.4 };

struct Layer {
	vec3 color;
	vec2 bump;
	float rough;
};

float random(float n) {
	return fract(sin(n * 91.345 + 3.7) * 4375.85);
}

vec3 linear_tone(vec3 c) {
	return pow(c, vec3(1.35)) * 0.92;
}

Layer take(int layer, vec2 at) {
	vec3 uv = vec3(at / METRES[layer], float(layer));
	vec3 d = texture(surface_detail, uv).rgb;
	return Layer(linear_tone(texture(surface_color, uv).rgb), d.rg * 2.0 - 1.0, d.b);
}

Layer blend(Layer a, Layer b, float t) {
	return Layer(mix(a.color, b.color, t), mix(a.bump, b.bump, t), mix(a.rough, b.rough, t));
}

// 줄눈이 없는 재질은 어긋난 두 장을 얼룩 모양으로 섞어 되풀이가 드러나지 않게 한다.
Layer spread(int layer, vec2 at, float seed) {
	vec2 slide = vec2(random(seed), random(seed + 0.31)) * 7.0;
	float mask = texture(grime, at * 0.13 + slide).r + 0.25 * (texture(grime, at * 0.71).r - 0.5);
	return blend(take(layer, at + slide), take(layer, at * vec2(-1.0, 1.0) + slide.yx + 0.7), smoothstep(0.46, 0.54, mask));
}

vec3 bump_map(vec2 bump) {
	return vec3(clamp(bump, -0.95, 0.95) * 0.5 + 0.5, 1.0);
}

// 떨어져 나간 콘크리트와 드러난 철근(fl_a3224d4c의 발코니 바닥)
Layer spall(Layer under, vec2 at, float amount) {
	float shape = texture(grime, at * 0.19).r * 0.7 + texture(grime, at * 0.9).b * 0.3;
	float hole = smoothstep(0.86 - amount, 0.875 - amount, shape);
	float halo = smoothstep(0.74 - amount, 0.88 - amount, shape);
	vec3 rust = vec3(0.23, 0.105, 0.045) * (0.6 + 0.8 * texture(grime, at * 2.3).g);
	under.color = mix(under.color, under.color * vec3(0.72, 0.52, 0.36), halo * 0.8);
	Layer core = take(13, at);
	float bar = min(abs(fract(at.x / 0.15) - 0.5) * 0.15, abs(fract(at.y / 0.21) - 0.5) * 0.21);
	core.color = mix(core.color * vec3(0.85, 0.75, 0.62), rust, smoothstep(0.016, 0.006, bar) * 0.9);
	core.rough = 0.95;
	return blend(under, core, hole);
}
