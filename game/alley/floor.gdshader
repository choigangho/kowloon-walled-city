shader_type spatial;
// 골목 바닥. 구역마다 구운 그림(물길, 판석, 젖은 자리) 위에 깨지고 덧바른 시멘트의 잔결을 겹친다(WM031, GW17592).
#include "res://surface/surface.gdshaderinc"
uniform sampler2D baked : source_color, filter_linear_mipmap_anisotropic;
uniform sampler2D baked_n : hint_normal, filter_linear_mipmap_anisotropic;
uniform sampler2D baked_r : filter_linear_mipmap_anisotropic;
uniform vec4 crop = vec4(1.0, 1.0, 0.0, 0.0); // 가까운 바닥은 조각 그림만 읽는다(floor.gd)
varying vec2 at;

void vertex() {
	at = VERTEX.xz;
	UV = UV * crop.xy + crop.zw;
}

void fragment() {
	vec3 wide = texture(grime, at * 0.083).rgb;
	Layer rough_part = spread(13, at, 3.0);
	Layer smooth_part = spread(14, at, 5.0);
	Layer s = blend(smooth_part, rough_part, smoothstep(0.40, 0.46, wide.r + 0.12 * (texture(grime, at * 0.8).g - 0.5)));
	float wet = smoothstep(0.55, 0.2, texture(baked_r, UV).g);
	vec2 bump = texture(baked_n, UV).rg * 2.0 - 1.0;
	vec3 base = texture(baked, UV).rgb;
	ALBEDO = base * mix(vec3(1.0), s.color / 0.20, 0.85);
	// 젖은 바닥도 알갱이는 물 위로 드러나 불빛이 자잘하게 부서진다
	NORMAL_MAP = bump_map(bump + s.bump * mix(1.0, 0.55, wet));
	NORMAL_MAP_DEPTH = 1.0;
	ROUGHNESS = clamp(texture(baked_r, UV).g + 0.22 * (s.rough - 0.75) + 0.10 * wet * (wide.g - 0.3), 0.07, 1.0);
	SPECULAR = 0.6;
}
