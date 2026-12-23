shader_type spatial;
render_mode cull_disabled;
// 아직 안쪽까지 만들지 않은 건물의 외벽. 층마다 창, 철창, 막은 발코니, 에어컨을 그림으로 그린다.
// 창의 자리와 종류는 지어낸 것이다. COLOR.r은 건물 번호, UV2는 (땅, 옥상) 해발.
uniform sampler2D plaster : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D grime : filter_linear_mipmap_anisotropic, repeat_enable;
varying vec3 face;
varying float height;

float hash(vec3 p) {
	p = fract(p * vec3(0.1031, 0.1130, 0.0973));
	p += dot(p, p.yzx + 33.33);
	return fract((p.x + p.y) * p.z);
}

float inside(vec2 p, vec2 low, vec2 high, vec2 soft) {
	vec2 a = smoothstep(low - soft, low + soft, p) * smoothstep(high + soft, high - soft, p);
	return a.x * a.y;
}

void vertex() {
	face = NORMAL;
	height = VERTEX.y;
	vec3 along = abs(NORMAL.y) > 0.7 ? vec3(1.0, 0.0, 0.0) : normalize(cross(vec3(0.0, 1.0, 0.0), NORMAL));
	UV = abs(NORMAL.y) > 0.7 ? VERTEX.xz : vec2(dot(VERTEX, along) + dot(NORMAL.xz, vec2(3.7, 1.9)), -VERTEX.y);
}

void fragment() {
	vec3 blot = texture(grime, UV * 0.17).rgb;
	vec3 speck = texture(grime, UV * 0.9).rgb;
	float base = texture(plaster, UV * 0.5).g / 0.42;
	float id = round(COLOR.r * 255.0) / 255.0 * 997.0; // 보간된 값이 화소마다 조금씩 달라 두 색이 섞이지 않게 저장된 값으로 되돌린다
	float rough = 0.95;
	vec3 color;
	if (abs(face.y) > 0.7) {
		color = mix(vec3(0.24, 0.23, 0.195), vec3(0.10, 0.10, 0.09), smoothstep(0.4, 0.65, blot.r));
		color = mix(color, vec3(0.115, 0.125, 0.06), smoothstep(0.6, 0.9, blot.b) * 0.6) * mix(0.7, 1.2, speck.g);
	} else {
		float pick = hash(vec3(id, 3.0, 7.0));
		vec3 paint = pick < 0.35 ? vec3(0.62, 0.60, 0.52) : pick < 0.6 ? vec3(0.52, 0.56, 0.52) : pick < 0.8 ? vec3(0.70, 0.70, 0.66) : vec3(0.58, 0.50, 0.42);
		color = pow(paint, vec3(1.6)) * vec3(0.95, 0.9, 0.8) * mix(0.7, 1.1, blot.r) * mix(1.0, base, 0.5);
		float streak = mix(texture(grime, vec2(UV.x * 0.5, UV.y * 0.04)).b, texture(grime, vec2(UV.x * 0.23 + 0.4, UV.y * 0.07)).b, 0.5);
		color *= mix(1.0, 0.35, smoothstep(0.4, 0.9, streak) * 0.8);
		float storey = (UV2.y - height) / 2.7;
		float bay = UV.x / 2.3;
		vec3 cell = vec3(floor(bay), floor(storey), id);
		vec2 p = vec2(fract(bay) * 2.3, (1.0 - fract(storey)) * 2.7); // 칸 안에서 왼쪽과 바닥에서 잰 거리
		vec2 soft = max(fwidth(vec2(UV.x, UV.y)) * 0.7, vec2(0.004));
		float roll = hash(cell);
		float wall = step(0.0, storey) * step(UV2.x + 2.6, height);
		color *= mix(1.0, 0.6, inside(p, vec2(-1.0, 2.52), vec2(9.0, 2.62), soft) * wall); // 층 사이 보
		vec3 frame = hash(cell + 5.0) < 0.6 ? vec3(0.12, 0.25, 0.20) : vec3(0.45, 0.44, 0.40);
		if (wall > 0.5 && roll < 0.86) {
			bool wide = roll < 0.34;
			vec2 low = wide ? vec2(0.12, 0.35) : vec2(0.55, 0.9);
			vec2 high = wide ? vec2(2.18, 2.3) : vec2(1.7, 2.1);
			float hole = inside(p, low, high, soft);
			vec2 pane = abs(fract((p - low) / (high - low) * vec2(wide ? 4.0 : 3.0, wide ? 3.0 : 2.0)) - 0.5);
			float bars = smoothstep(0.42, 0.46, max(pane.x, pane.y));
			vec3 glass = mix(vec3(0.02, 0.025, 0.03), vec3(0.16, 0.19, 0.21), hash(cell + floor(vec3((p - low) * 2.2, 0.0)) + 9.0) * 0.8);
			glass = hash(cell + 2.0) < 0.3 ? mix(glass, vec3(0.45, 0.42, 0.36), 0.6) : glass; // 커튼
			vec3 fill = mix(glass, frame, bars);
			fill *= mix(1.0, 0.35, smoothstep(high.y - 0.35, high.y, p.y)); // 위 턱의 그늘
			if (wide) {
				float cage = smoothstep(0.36, 0.44, abs(fract(p.x / 0.13) - 0.5)) + smoothstep(0.44, 0.48, abs(fract(p.y / 0.6) - 0.5));
				float near = clamp(1.0 - fwidth(p.x / 0.13), 0.0, 1.0);
				fill = mix(fill, vec3(0.30, 0.27, 0.22), clamp(cage, 0.0, 1.0) * near * 0.8 + (1.0 - near) * 0.25);
				fill = mix(fill, frame * mix(0.5, 1.0, blot.r) * mix(0.75, 1.1, speck.g), step(p.y, 0.9) * step(hash(cell + 7.0), 0.6)); // 발코니 아래쪽 판
			}
			color = mix(color, fill, hole);
			rough = mix(rough, 0.35, hole * 0.6);
			color *= mix(1.0, 0.55, inside(p, vec2(low.x, low.y - 0.5), vec2(high.x, low.y), soft) * (0.4 + 0.6 * speck.b));
			if (hash(cell + 13.0) < 0.35) { // 에어컨
				float unit = inside(p, vec2(1.72, 1.55), vec2(2.2, 1.9), soft);
				color = mix(color, vec3(0.55, 0.54, 0.49) * mix(0.6, 1.0, step(0.4, fract(p.y / 0.05))), unit);
				color *= mix(1.0, 0.5, inside(p, vec2(1.72, 0.7), vec2(2.2, 1.55), soft) * speck.r);
			}
		}
		float pipe = inside(vec2(p.x, 0.5), vec2(0.02, 0.0), vec2(0.11, 1.0), soft) * step(hash(vec3(cell.x, 1.0, id)), 0.45);
		color = mix(color, vec3(0.14, 0.12, 0.10) * mix(0.8, 2.0, smoothstep(0.02, 0.07, p.x)), pipe * wall);
	}
	ALBEDO = color * 0.85;
	ROUGHNESS = rough;
	SPECULAR = 0.3;
}
