uniform vec4 sg_Cam;    // камера по модулю 4096, время
float sg_h2(vec2 p) { p = fract(p * vec2(0.1031, 0.1030)); p += dot(p, p.yx + 33.33); return fract((p.x + p.y) * p.x); }
float sg_noise(vec2 p) { vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f); return mix(mix(sg_h2(i), sg_h2(i + vec2(1, 0)), f.x), mix(sg_h2(i + vec2(0, 1)), sg_h2(i + vec2(1, 1)), f.x), f.y); }
float sg_fbm(vec2 p) { return sg_noise(p) * 0.55 + sg_noise(p * 2.17 + 7.1) * 0.28 + sg_noise(p * 4.6 + 3.7) * 0.17; }

