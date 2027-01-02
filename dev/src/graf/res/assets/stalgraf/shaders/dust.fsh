in vec2 uv; in vec4 tint; flat in int kind; in float lift; in vec3 rel; out vec4 color;
float h2(vec2 p) { p = fract(p * vec2(0.1031, 0.1030)); p += dot(p, p.yx + 33.33); return fract((p.x + p.y) * p.x); }
void main() {
    float r = length(uv), a = tint.a; if (kind == 0) a *= smoothstep(1.0, 0.2, r); else if (kind == 1) { float e = (1.0 - uv.x * uv.x) * (0.85 + 0.15 * cos(uv.x * 9.0)); if (abs(uv.y) > e) discard; a *= 1.0; } else a *= smoothstep(1.0, 0.0, r) * smoothstep(0.0, 1.4, lift);
    vec3 c = tint.rgb; if (kind == 1) { c *= 0.85 + 0.3 * smoothstep(0.10, 0.0, abs(uv.y)); float f = sg_fogAt(length(rel), rel.y); c = mix(c, sg_sky(normalize(vec3(rel.x, 0.0, rel.z))), f); } if (a < 0.004) discard; color = vec4(c, a + (h2(gl_FragCoord.xy) - 0.5) / 255.0);
}
