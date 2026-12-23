// 길에서 올려다본 둘레: 위는 뿌연 하늘, 옆은 어두운 건물, 아래는 길바닥
vec3 around(vec3 r, float blur) {
	float soft = 0.05 + blur * 0.5;
	float bands = 0.75 + 0.25 * sin(atan(r.x, r.z) * 9.0) * sin(atan(r.x, r.z) * 23.0);
	vec3 walls = vec3(0.20, 0.19, 0.17) * bands;
	vec3 sky = mix(vec3(0.62, 0.68, 0.72), vec3(0.34, 0.46, 0.62), clamp(r.y, 0.0, 1.0));
	vec3 c = mix(walls, sky, smoothstep(0.42 - soft, 0.42 + soft, r.y));
	return mix(vec3(0.12, 0.115, 0.105), c, smoothstep(-soft, soft, r.y));
}
