// 성채 바깥에서 보이는 외벽의 칸. UV2는 (재질, 색 자리), COLOR는 바탕색이고 벽마다 다른 값은 INSTANCE_CUSTOM으로 받는다.
// 재질 0 시멘트, 1 칠한 철, 2 유리, 3 천, 4 잎, 5 함석, 6 어두운 안쪽. 색 순서는 tools/facade/build.py 의 COLORS와 같다.
uniform sampler2D plaster : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D plaster_n : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D zinc : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D rust : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D grime : filter_linear_mipmap_anisotropic, repeat_enable;
const vec3 PAINTS[11] = {
	vec3(0.90, 0.89, 0.84), vec3(0.85, 0.80, 0.67), vec3(0.85, 0.76, 0.52), vec3(0.65, 0.63, 0.58),
	vec3(0.82, 0.71, 0.67), vec3(0.19, 0.36, 0.28), vec3(0.42, 0.65, 0.59), vec3(0.54, 0.27, 0.20),
	vec3(0.37, 0.28, 0.21), vec3(0.34, 0.49, 0.60), vec3(0.12, 0.12, 0.12)};
const vec3 CLOTHS[8] = {
	vec3(0.80, 0.80, 0.77), vec3(0.72, 0.71, 0.67), vec3(0.42, 0.49, 0.58), vec3(0.17, 0.18, 0.24),
	vec3(0.56, 0.24, 0.21), vec3(0.70, 0.64, 0.51), vec3(0.58, 0.47, 0.50), vec3(0.33, 0.35, 0.34)};
varying flat int mat;
varying flat vec3 paint;
varying flat float seed;
varying vec3 at;
#ifdef BARS
varying float cover;
#endif

float hash(float n) {
	return fract(sin(n * 12.9898) * 43758.5453);
}

void vertex() {
#ifdef BARS
	cover = 1.0;
#endif
	mat = int(UV2.x + 0.5);
	int slot = int(UV2.y + 0.5);
#ifdef BARS
	// 화면의 한 점보다 가는 막대는 한 점 남짓으로 넓히고 넓힌 만큼 옅게 한다. 멀리서 물결무늬가 생기지 않는다.
	float radius = (UV2.y - float(slot)) / 10.0;
	if (PROJECTION_MATRIX[3][3] < 0.5) { // 그림자를 그릴 때는 그대로 둔다
		float dot_size = -(MODELVIEW_MATRIX * vec4(VERTEX, 1.0)).z * 2.0 / (abs(PROJECTION_MATRIX[1][1]) * VIEWPORT_SIZE.y);
		float wide = max(radius, dot_size * 0.75);
		VERTEX += NORMAL * (wide - radius);
		cover = radius / wide;
	}
#endif
	seed = INSTANCE_CUSTOM.b;
	vec3 tint = COLOR.rgb;
	if (slot == 1 || slot == 2) {
		vec3 base = PAINTS[int((slot == 1 ? INSTANCE_CUSTOM.r : INSTANCE_CUSTOM.g) + 0.5)];
		float light = mix(0.86, 1.1, hash(seed * 31.0 + float(slot))); // 칠한 해가 달라 조금씩 다르다
		tint *= pow(base * light, vec3(2.2));
	} else if (slot == 3) {
		tint = pow(CLOTHS[int(fract(COLOR.r * 7.0 + seed * 5.0) * 7.99)], vec3(2.2));
	} else {
		tint = pow(tint, vec3(2.2));
	}
	paint = tint;
	at = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	vec3 along = abs(NORMAL.y) > 0.7 ? vec3(1.0, 0.0, 0.0) : normalize(cross(vec3(0.0, 1.0, 0.0), NORMAL));
	TANGENT = along;
	BINORMAL = cross(NORMAL, along);
}

void fragment() {
	vec2 wide = vec2(at.x + at.z, -at.y);
	vec3 blot = texture(grime, wide * 0.17 + seed * 0.1).rgb;
	vec3 speck = texture(grime, UV * 0.9 + seed).rgb;
	float streak = mix(texture(grime, vec2(wide.x * 0.5, wide.y * 0.04)).b, texture(grime, vec2(wide.x * 1.3 + 0.4, wide.y * 0.09)).b, 0.5);
	vec3 color = paint;
	float rough = 0.93;
	if (mat == 0) {
		float base = texture(plaster, UV * 0.5 + seed).g / 0.42;
		color = min(color * mix(1.0, base, 0.6) * mix(1.12, 1.42, blot.r), vec3(0.82));
		color *= mix(1.0, 0.40, smoothstep(0.50, 0.92, streak) * 0.55); // 빗물이 흘러 검어진 줄
		color = mix(color, vec3(0.055, 0.05, 0.04), smoothstep(0.62, 0.92, blot.b * 0.6 + speck.g * 0.4) * 0.45);
		NORMAL_MAP = texture(plaster_n, UV * 0.5 + seed).rgb;
		NORMAL_MAP_DEPTH = 0.7;
	} else if (mat == 1) {
		float worn = smoothstep(0.52, 0.80, speck.r * 0.6 + blot.g * 0.4);
		color = mix(color * mix(0.7, 1.1, speck.b), texture(rust, UV * 1.7).rgb * 0.6, worn * 0.75);
		rough = 0.7;
	} else if (mat == 2) {
		color *= mix(1.2, 2.6, speck.g);
		rough = 0.12;
	} else if (mat == 3) {
		color *= mix(0.75, 1.0, speck.r);
	} else if (mat == 4) {
		color *= mix(0.5, 1.4, speck.r);
	} else if (mat == 5) {
		color *= texture(zinc, UV * 0.6 + seed).rgb / 0.4;
		color = mix(color, texture(rust, UV * 0.8 + seed).rgb * 0.7, smoothstep(0.45, 0.75, blot.r * 0.5 + speck.g * 0.5) * 0.85);
		rough = 0.75;
	}
	ALBEDO = color;
	ROUGHNESS = rough;
	SPECULAR = mat == 2 ? 0.6 : 0.3;
	BACKLIGHT = mat == 3 || mat == 4 ? color * 0.3 : vec3(0.0);
#ifdef BARS
	ALPHA = cover;
#endif
}
