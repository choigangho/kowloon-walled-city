shader_type spatial;
// 골목 바닥. 구역마다 구운 그림(물길, 판석, 젖은 자리) 위에 그 구역의 바닥 재질을 겹친다(surfaces.gd의 ZONES).
#include "res://surface/surface.gdshaderinc"
uniform sampler2D baked : source_color, filter_linear_mipmap_anisotropic;
uniform sampler2D baked_n : hint_normal, filter_linear_mipmap_anisotropic;
uniform sampler2D baked_r : filter_linear_mipmap_anisotropic;
uniform vec4 crop = vec4(1.0, 1.0, 0.0, 0.0); // 가까운 바닥은 조각 그림만 읽는다(floor.gd)
uniform int main_layer = 14;
uniform int part_layer = 13;
uniform float part_share = 0.57;
uniform bool slabs = true; // 구운 그림의 판석 줄눈을 남긴다
varying vec2 at;

// 화강석은 줄눈이 이어져야 하므로 섞지 않는다.
Layer ground(int layer, vec2 spot, float seed) {
	return layer == 21 ? take(layer, spot) : spread(layer, spot, seed);
}

void vertex() {
	at = VERTEX.xz;
	UV = UV * crop.xy + crop.zw;
}

void fragment() {
	vec3 wide = texture(grime, at * 0.083).rgb;
	Layer rough_part = ground(part_layer, at, 3.0);
	Layer smooth_part = ground(main_layer, at, 5.0);
	Layer s = blend(smooth_part, rough_part, smoothstep(0.97 - part_share, 1.03 - part_share, wide.r + 0.12 * (texture(grime, at * 0.8).g - 0.5)));
	vec2 bump = texture(baked_n, UV).rg * 2.0 - 1.0;
	vec3 base = texture(baked, UV).rgb;
	if (!slabs) { // 폭 25cm쯤으로 뭉개 판석 줄눈은 지우고 때와 물길만 남긴다
		vec2 texel = vec2(textureSize(baked, 0));
		float dense = length(dFdx(UV) * texel) / max(length(dFdx(at)), 1e-6);
		float lod = max(log2(dense * 0.25), 0.0);
		base = textureLod(baked, UV, lod).rgb;
		bump = textureLod(baked_n, UV, lod).rg * 2.0 - 1.0;
	}
	ALBEDO = base * mix(vec3(1.0), s.color / 0.20, 0.85);
	// 낮은 곳에는 물이 고이고(pool) 그 둘레는 젖어 있다(film)
	float low = 0.5 * texture(baked_r, UV).g + 0.5 * texture(grime, at * 0.33).r + 0.10 * (texture(grime, at * 1.7).g - 0.5);
	float pool = smoothstep(0.50, 0.42, low);
	float film = smoothstep(0.72, 0.45, low);
	ALBEDO *= mix(1.0, 0.42, max(pool, film * 0.75));
	NORMAL_MAP = bump_map((bump + s.bump) * mix(1.25, 0.10, pool)); // 고인 물은 잔잔하고, 젖은 곳은 알갱이에 불빛이 자잘하게 부서진다
	NORMAL_MAP_DEPTH = 1.0;
	ROUGHNESS = mix(mix(clamp(s.rough, 0.6, 1.0), 0.30, film), 0.05, pool);
	SPECULAR = 0.5;
}
