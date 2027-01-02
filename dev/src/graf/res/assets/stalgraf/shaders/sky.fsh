in vec3 dir; out vec4 color;
uniform vec4 T;   // время, пасмурность, дождь, облака
uniform vec4 P;   // камера x, z; день; луна
float h2(vec2 p) { p = fract(p * vec2(0.1031, 0.1030)); p += dot(p, p.yx + 33.33); return fract((p.x + p.y) * p.x); }
float ns(vec2 p) { vec2 i = floor(p), f = fract(p); f = f * f * f * (f * (f * 6.0 - 15.0) + 10.0); return mix(mix(h2(i), h2(i + vec2(1, 0)), f.x), mix(h2(i + vec2(0, 1)), h2(i + vec2(1, 1)), f.x), f.y); }
const mat2 M = mat2(0.80, 0.60, -0.60, 0.80);
float cloud(vec2 p, int n) { float a = 0.5, s = 0.0; for (int i = 0; i < n; i++) { s += a * ns(p); p = M * p * 2.07 + 13.7; a *= 0.5; } return s; }
void main() {
    vec3 d = normalize(dir); float up = max(d.y, 0.0), m = max(dot(d, sg_Sun.xyz), 0.0); vec3 c = sg_sky(vec3(d.x, max(d.y, 0.0), d.z)); float hide = 0.0;
    if (T.w > 0.5 && d.y > 0.0) {
        float hz = smoothstep(0.015, 0.20, d.y); vec2 q = d.xz / (d.y + 0.27) * 1.5; vec2 w = vec2(T.x * 0.0055, T.x * 0.0021);
        // нижний слой: тяжёлые рваные тучи; плотность к солнцу — тень внутри облака
        vec2 p = q * 1.25 + w + P.xy * 0.0007 + 31.0; p += 0.55 * vec2(ns(p * 0.9 + 4.0), ns(p * 0.9 + 9.0)); float cov = mix(0.50, 0.24, T.y), e = cloud(p, 5), k = smoothstep(cov, cov + 0.26, e);
        vec2 toSun = normalize(sg_Sun.xz + 1e-4) * 0.16; float t = cloud(p + toSun, 3), dens = smoothstep(cov, cov + 0.55, e), side = clamp((e - t) * 2.6 + 0.5, 0.0, 1.0);
        float top = cloud(q * 0.42 + w * 0.5 + 77.0, 3), veil = smoothstep(0.38, 0.72, top) * mix(0.35, 0.8, T.y);                             // верхний слой — ровная пелена
        vec3 lit = sg_H0 * 1.16 + sg_SunC * (0.16 * (1.0 - T.y) + 0.20 * pow(m, 5.0)), dark = mix(sg_H0, sg_Z, 0.55) * mix(0.66, 0.50, T.z);
        c = mix(c, mix(sg_H0 * 1.06, sg_Z, 0.25) + sg_SunC * 0.10 * pow(m, 4.0), veil * hz); vec3 cl = mix(lit, dark, clamp(dens * 0.95 - side * 0.45 + 0.12, 0.0, 1.0)); cl += sg_SunC * pow(m, 12.0) * (1.0 - dens) * 0.45; c = mix(c, cl, k * hz * 0.94); hide = max(k * 0.95, veil * 0.6) * hz;
    }
    float sun = smoothstep(0.99962, 0.99978, m); if (P.w > 0.0) { float mn = smoothstep(0.9993, 0.9996, m); c += vec3(0.75, 0.80, 0.85) * mn * P.w * (1.0 - hide) * (0.75 + 0.25 * ns(d.xz * 90.0)); } else c += sg_SunC * sun * (1.0 - hide * 0.98) * 1.2;
    if (P.z < 0.35 && d.y > 0.02) { vec3 g = d * 170.0; vec3 i = floor(g); float s = h2(i.xy + i.z * 17.3); if (s > 0.9965) { vec3 f = fract(g) - 0.5; c += vec3(0.9, 0.95, 1.0) * smoothstep(0.35, 0.0, length(f)) * (0.35 - P.z) * 2.2 * (1.0 - hide) * (1.0 - T.y * 0.6) * smoothstep(0.02, 0.3, d.y) * (0.7 + 0.3 * sin(T.x * 3.0 + s * 9000.0)); } }
    c += (h2(gl_FragCoord.xy) - 0.5) / 255.0; color = vec4(c, 1.0);                                        // без полос на ровном небе
}
