in vec3 sg_Pos;
in vec2 sg_Light;
flat in uint sg_Mat;
in vec4 sg_W0;
in vec4 sg_W1;
in vec3 sg_N;
in vec4 sg_Fg;          // цвет воздуха за точкой и сколько его: считается в углах граней, так дешевле в разы
in vec2 sg_Nz;          // крупные и средние пятна земли — тоже в углах
uniform vec4 sg_On;     // воздух, мокрое 0…1, дождь 0…1, рельеф картинок
uniform vec2 sg_Grade;  // яркость, чистота цвета
uniform vec2 sg_On2;    // отражения, земля готова
uniform sampler2DArray sg_TexC;
uniform sampler2DArray sg_TexN;

vec3 sg_SunTint() { float l = max(dot(sg_SunC, vec3(0.3, 0.59, 0.11)), 1e-3); return mix(vec3(1.0), sg_SunC / l, 0.45); }
vec3 sg_bumpN = vec3(0.0, 1.0, 0.0);      // нормаль точки после рельефа
float sg_hole = 0.0;                      // впадина: там собирается вода

// один материал по трём осям: верх — видом сверху, склон — с боков; почти всегда хватает одной выборки
void sg_tri(float layer, vec3 p, vec3 dx, vec3 dy, vec3 n, vec3 w, float sc, inout vec4 col, inout vec3 nrm, float k) {
    vec4 c = vec4(0.0); vec3 b = vec3(0.0); p *= sc; dx *= sc; dy *= sc;
    if (w.y > 0.0) { vec3 t = textureGrad(sg_TexN, vec3(p.xz, layer), dx.xz, dy.xz).rgb; c += vec4(textureGrad(sg_TexC, vec3(p.xz, layer), dx.xz, dy.xz).rgb, t.b) * w.y; t.rg = t.rg * 2.0 - 1.0; b += vec3(t.r, 0.0, t.g) * w.y; }
    if (w.x > 0.0) { vec3 t = textureGrad(sg_TexN, vec3(p.zy, layer), dx.zy, dy.zy).rgb; c += vec4(textureGrad(sg_TexC, vec3(p.zy, layer), dx.zy, dy.zy).rgb, t.b) * w.x; t.rg = t.rg * 2.0 - 1.0; b += vec3(0.0, t.g, t.r) * w.x; }
    if (w.z > 0.0) { vec3 t = textureGrad(sg_TexN, vec3(p.xy, layer), dx.xy, dy.xy).rgb; c += vec4(textureGrad(sg_TexC, vec3(p.xy, layer), dx.xy, dy.xy).rgb, t.b) * w.z; t.rg = t.rg * 2.0 - 1.0; b += vec3(t.r, t.g, 0.0) * w.z; }
    col += vec4(c.rgb, c.a + 0.15) * k; nrm += b * k;
}
vec4 sg_ground() {
    vec3 p = sg_Pos + sg_Cam.xyz, dx = dFdx(sg_Pos), dy = dFdy(sg_Pos), n = normalize(sg_N);
    vec3 fl = cross(dx, dy); fl = abs(fl) / max(length(fl), 1e-12); vec3 w = pow(fl.y < 0.15 ? fl : abs(n), vec3(5.0)); w /= w.x + w.y + w.z; w = max(w - 0.12, 0.0); w /= w.x + w.y + w.z;
    float big = sg_Nz.x, mid = sg_Nz.y, dist = length(sg_Pos);
    float W[9]; W[0] = sg_W0.x; W[1] = 0.0; W[2] = sg_W0.y; W[3] = sg_W0.z; W[4] = sg_W0.w; W[5] = sg_W1.x; W[6] = sg_W1.y; W[7] = sg_W1.z; W[8] = sg_W1.w;
    // карта смешения: луг ↔ мох крупными пятнами, проплешины грунта, на крутом склоне трава сползает до земли
    float g = W[0], mo = smoothstep(0.42, 0.62, big) * 0.85, bare = smoothstep(0.60, 0.74, mid) * 0.55 + smoothstep(0.86, 0.70, n.y) * 0.9; bare = min(bare, 1.0);
    W[3] += g * bare; g *= 1.0 - bare; W[1] = g * mo; W[0] = g * (1.0 - mo);
    W[3] += W[2] * smoothstep(0.62, 0.78, mid) * 0.6; W[2] *= 1.0 - smoothstep(0.62, 0.78, mid) * 0.6;
    // переход по высоте: камешки торчат из травы, а не растворяются
    float top = 0.0; for (int i = 0; i < 9; i++) top = max(top, W[i]);
    vec4 sum = vec4(0.0); vec3 nr = vec3(0.0); float tot = 0.0, hs = 0.0;
    for (int i = 0; i < 9; i++) {
        if (W[i] < 0.06) continue; vec4 c = vec4(0.0); vec3 b = vec3(0.0); sg_tri(float(i), p, dx, dy, n, w, i == 8 ? 0.17 : 0.25, c, b, 1.0);
        if (i == 5) c.rgb *= vec3(0.70, 0.68, 0.64);                             // щебень на снимке почти белый
        float q = W[i] > 0.97 ? 1.0 : pow(max(W[i] * 1.35 + (c.a - 0.5) * 0.75 - (top - 0.25) * 0.55, 0.004), 2.5); sum += c * q; nr += b * q; tot += q;
    }
    sum /= max(tot, 1e-4); nr /= max(tot, 1e-4); float far = clamp(1.25 - dist / 46.0, 0.0, 1.0);
    sg_bumpN = normalize(n + nr * (0.95 * far)); sg_hole = clamp(1.0 - sum.a * 1.35, 0.0, 1.0) * 0.6 + 0.4 * smoothstep(0.55, 0.35, mid);
    vec3 col = sum.rgb * (0.80 + 0.40 * big) * (0.90 + 0.20 * mid) * mix(1.0, 0.62 + 0.76 * sum.a, 0.55 * far);                          // пятна и тень в ямках
    col *= mix(vec3(1.0), vec3(1.05, 1.0, 0.92), (big - 0.5) * 1.2);
    return vec4(col, 1.0);
}
vec4 sg_base(vec2 uv, float bias) {
    if ((sg_Mat & 8u) != 0u && sg_On2.y > 0.5) return sg_ground();
    vec3 n = cross(dFdx(sg_Pos), dFdy(sg_Pos)); float l = length(n); n = l > 1e-9 ? n / l : vec3(0.0, 1.0, 0.0); if (dot(n, sg_Pos) > 0.0) n = -n; sg_bumpN = n;
    vec4 c = texture(u_BlockTex, uv, bias);
#ifndef USE_FRAGMENT_DISCARD
    // рельеф стен из самой картинки: яркость рядом стоящих точек — высота
    if (sg_On.w > 0.0) {
        float fade = clamp(1.3 - length(sg_Pos) / 22.0, 0.0, 1.0) * sg_On.w;
        if (fade > 0.01) {
            vec2 px = 1.0 / vec2(textureSize(u_BlockTex, 0)), dux = dFdx(uv), duy = dFdy(uv); vec3 dpx = dFdx(sg_Pos), dpy = dFdy(sg_Pos); float det = dux.x * duy.y - dux.y * duy.x, lod = log2(max(length(dux / px), length(duy / px)) + 1e-6);
            if (abs(det) > 1e-14 && lod < 1.0) {
                fade *= clamp(1.0 - lod, 0.0, 1.0); const vec3 Y = vec3(0.3, 0.59, 0.11); float h = dot(c.rgb, Y), hu = dot(texture(u_BlockTex, uv + vec2(px.x, 0.0), bias).rgb, Y), hv = dot(texture(u_BlockTex, uv + vec2(0.0, px.y), bias).rgb, Y);
                vec3 T = normalize(dpx * duy.y - dpy * dux.y) * sign(det), B = normalize(dpy * dux.x - dpx * duy.x) * sign(det); vec2 g = clamp(vec2(hu - h, hv - h) / max(h, 0.12), -0.5, 0.5); sg_bumpN = normalize(n - (T * g.x + B * g.y) * 1.1 * fade);
            }
        }
    }
#endif
    return c;
}
vec3 sg_mirror(vec3 r) {                                     // что отражается: небо, а у самого горизонта — тёмная полоса леса
    r.y = abs(r.y); vec3 s = sg_sky(r); float e = 0.10 + 0.07 * sg_noise(vec2(atan(r.x, r.z) * 9.0, 1.0)); return mix(s * vec3(0.30, 0.33, 0.27), s, smoothstep(e - 0.05, e + 0.05, r.y));
}
float sg_ripple(vec2 p, float t) {                           // круги от капель
    vec2 i = floor(p), f = fract(p) - 0.5; float s = sg_h2(i), a = fract(t * 1.1 + s), r = length(f + (vec2(sg_h2(i + 3.1), sg_h2(i + 9.7)) - 0.5) * 0.5); return sin((r - a * 0.5) * 42.0) * smoothstep(0.06, 0.0, abs(r - a * 0.42)) * (1.0 - a);
}
vec3 sg_grade(vec3 c) {                                      // болотная желтизна → зелень: у «оливкового» убираем красное, добавляем зелёного и синего; кирпич, ржавчина и серое не трогаются
    float y = dot(c, vec3(0.3, 0.59, 0.11)), hi = max(c.r, max(c.g, c.b)) + 1e-4, yb = (c.g - c.b) / hi, ol = smoothstep(0.24, 0.42, yb) * smoothstep(-0.16, 0.0, (c.g - c.r) / hi), gr = smoothstep(0.24, 0.10, yb) * smoothstep(0.0, 0.05, yb), k = sg_Grade.y;
    c *= mix(vec3(1.0), vec3(0.90, 1.04, 0.98), ol * k) * mix(vec3(1.0), vec3(0.995, 0.985, 1.06), gr * k); float y2 = dot(c, vec3(0.3, 0.59, 0.11)); c = mix(vec3(y2), c, 1.0 + 0.16 * k); c = max(c, 0.0) * sg_Grade.x; return c / (1.0 + max(0.0, y * sg_Grade.x - 0.72) * 0.6);
}
vec4 sg_final(vec4 c, float dist) {
    vec3 v = normalize(sg_Pos), p = sg_Pos + sg_Cam.xyz, n = sg_bumpN; float sky = clamp(sg_Light.y * 1.0667 - 0.0667, 0.0, 1.0), open = smoothstep(0.55, 0.95, sky); bool water = (sg_Mat & 16u) != 0u, pud = (sg_Mat & 32u) != 0u, land = (sg_Mat & 8u) != 0u;
    vec3 ng = land ? normalize(sg_N) : normalize(cross(dFdx(sg_Pos), dFdy(sg_Pos))); if (dot(ng, v) > 0.0 && !land) ng = -ng;
    // свет по рельефу: небо сверху, солнце сбоку; там, где солнца не видно, — только небо
    if (!water) {
        float sun = sg_Sun.w * open, a = 0.5 + 0.5 * n.y, b = 0.5 + 0.5 * ng.y, s1 = max(dot(n, sg_Sun.xyz), 0.0), s0 = max(dot(ng, sg_Sun.xyz), 0.0);
        float lit = land ? mix(0.74, 1.0, a) * (1.0 + sun * (s1 - 0.55) * 0.9) : 1.0 + (a - b) * 0.55 + (s1 - s0) * (0.35 + 0.6 * sun); c.rgb *= clamp(lit, 0.35, 1.6);
        if (sun > 0.0) c.rgb *= mix(vec3(1.0), sg_SunTint(), sun * (land ? s1 : s0));
    }
    if (!water) c.rgb = sg_grade(c.rgb);
    if (sg_On2.x > 0.5) {
        if (water) {
            if (ng.y > 0.5) {
                float t = sg_Cam.w; vec2 q = p.xz; float e = 0.35; vec2 o = vec2(e, 0.0);
                #define SG_WV(x) (sg_noise((x) * 0.55 + vec2(t * 0.35, t * 0.12)) * 0.6 + sg_noise((x) * 1.7 + vec2(-t * 0.5, t * 0.44)) * 0.28 + sg_noise((x) * 4.3 + vec2(t * 0.9, -t * 0.7)) * 0.10)
                float h = SG_WV(q), fl = clamp(1.2 - dist / 90.0, 0.12, 1.0); vec2 g = vec2(SG_WV(q + o.xy) - h, SG_WV(q + o.yx) - h) * 0.42 * fl;
                if (sg_On.z > 0.02 && dist < 26.0) { float r = sg_ripple(q * 1.6, t) + sg_ripple(q * 2.3 + 5.0, t * 1.2); g += r * 0.10 * sg_On.z * normalize(vec2(sg_h2(floor(q * 1.6)) - 0.5, sg_h2(floor(q * 1.6) + 4.0) - 0.5) + 1e-3); }
                vec3 m = normalize(vec3(-g.x, 1.0, -g.y)); float f = 0.02 + 0.98 * pow(1.0 - max(dot(m, -v), 0.0), 5.0); vec3 r = reflect(v, m); float lum = clamp(dot(c.rgb, vec3(0.4)) * 2.2, 0.0, 1.0);
                vec3 deep = vec3(0.135, 0.158, 0.120) * (0.35 + 1.4 * dot(sg_Z, vec3(0.33))) * max(sky, 0.15), up = sg_mirror(r) * max(open, sky * 0.35); float glint = pow(max(dot(r, sg_Sun.xyz), 0.0), 260.0) * sg_Sun.w * 1.6;
                c.rgb = mix(deep, up, f) + sg_SunC * glint * open; c.a = mix(0.93, 1.0, f);
            }
        } else {
            // мокрое: темнеет, а в ямках стоит вода
            float wet = clamp(sg_On.y * 1.14 - 0.14, 0.0, 1.0) * open * smoothstep(-0.2, 0.5, ng.y), pool = 0.0;
            if (ng.y > 0.80 && (sg_On.y > 0.2 || pud)) { float q = sg_fbm(p.xz * 0.33 + 40.0), lv = mix(0.86, 0.50, sg_On.y); pool = smoothstep(lv, lv + 0.07, q + (land ? sg_hole * 0.22 - 0.12 : 0.0)) * smoothstep(0.985, 0.998, ng.y) * step(0.02, sg_On.y) * open; if (pud) pool = max(pool, 1.0) * max(open, 0.3); }
            if (wet > 0.01 || pool > 0.0) {
                vec3 m = normalize(mix(n, vec3(0.0, 1.0, 0.0), pool)); if (pool > 0.3 && sg_On.z > 0.02 && dist < 22.0) m = normalize(m + vec3(sg_ripple(p.xz * 2.1, sg_Cam.w), 0.0, sg_ripple(p.zx * 2.6 + 3.0, sg_Cam.w * 1.1)) * 0.13 * sg_On.z);
                float f = 0.02 + 0.98 * pow(1.0 - max(dot(m, -v), 0.0), 5.0), gl = mix(0.30 * wet, 1.0, pool); c.rgb *= 1.0 - 0.34 * wet * (1.0 - pool) - 0.50 * pool; c.rgb += sg_mirror(reflect(v, m)) * f * gl * open;
                c.rgb += sg_SunC * pow(max(dot(reflect(v, m), sg_Sun.xyz), 0.0), pool > 0.5 ? 220.0 : 28.0) * sg_Sun.w * open * gl * 0.8;
            }
            if ((sg_Mat & 64u) != 0u && c.a < 0.98) { float f = 0.04 + 0.96 * pow(1.0 - abs(dot(ng, v)), 5.0); vec3 r = reflect(v, ng); c.rgb = mix(c.rgb, sg_mirror(r) * max(sky, 0.1), f * (1.0 - c.a * 0.4)); c.a = max(c.a, f); }
        }
    }
    if (sg_On.x > 0.5) { c.rgb = mix(c.rgb, sg_Fg.rgb, sg_Fg.a); if (water) c.a = mix(c.a, 1.0, sg_Fg.a); }
    return c;
}
