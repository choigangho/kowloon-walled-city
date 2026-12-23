shader_type spatial;
render_mode cull_disabled;
// 마름모 철망. UV는 m 단위. 멀어지면 고르게 옅어진다.

void fragment() {
	vec2 p = vec2(UV.x + UV.y, UV.x - UV.y) / 0.085;
	vec2 soft = fwidth(p);
	vec2 wire = smoothstep(vec2(0.5) - 0.05 - soft, vec2(0.5) - 0.05 + soft, abs(fract(p) - 0.5));
	float near = clamp(1.2 - max(soft.x, soft.y) * 1.5, 0.0, 1.0);
	ALPHA = mix(0.16, max(wire.x, wire.y) * 0.9, near);
	ALBEDO = vec3(0.20, 0.22, 0.21);
	ROUGHNESS = 0.6;
	METALLIC = 0.3;
}
