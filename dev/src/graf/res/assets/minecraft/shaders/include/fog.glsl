#version 150

// начало = 0.4321 × конец — знак, что туман поставила «Картинка Зоны» (stalgraf, Air.fog): тогда дымка той же формы, что у мира. Иначе — как в игре.
float sg_haze(float d, float e) { float x = max(d / e, 0.0); return max(1.0 - exp(-0.85 * pow(x, 1.45)), smoothstep(0.86, 1.0, x)); }
bool sg_mine(float s, float e) { return e > 1.0 && e < 10000.0 && abs(s / e - 0.4321) < 0.0004; }

vec4 linear_fog(vec4 inColor, float vertexDistance, float fogStart, float fogEnd, vec4 fogColor) {
    if (sg_mine(fogStart, fogEnd)) return vec4(mix(inColor.rgb, fogColor.rgb, sg_haze(vertexDistance, fogEnd) * fogColor.a), inColor.a);
    if (vertexDistance <= fogStart) { return inColor; }
    float fogValue = vertexDistance < fogEnd ? smoothstep(fogStart, fogEnd, vertexDistance) : 1.0;
    return vec4(mix(inColor.rgb, fogColor.rgb, fogValue * fogColor.a), inColor.a);
}

float linear_fog_fade(float vertexDistance, float fogStart, float fogEnd) {
    if (sg_mine(fogStart, fogEnd)) return 1.0 - sg_haze(vertexDistance, fogEnd);
    if (vertexDistance <= fogStart) { return 1.0; } else if (vertexDistance >= fogEnd) { return 0.0; }
    return smoothstep(fogEnd, fogStart, vertexDistance);
}

float fog_distance(mat4 modelViewMat, vec3 pos, int shape) {
    if (shape == 0) { return length((modelViewMat * vec4(pos, 1.0)).xyz); }
    float distXZ = length((modelViewMat * vec4(pos.x, 0.0, pos.z, 1.0)).xyz); float distY = length((modelViewMat * vec4(0.0, pos.y, 0.0, 1.0)).xyz); return max(distXZ, distY);
}
