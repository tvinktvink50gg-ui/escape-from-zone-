#version 150
// сборка: тень и солнечное пятно на поверхности, лучи, свечение, спокойная плёночная картинка
#include volume
uniform sampler2D Src, Dist, Rays, Glow; uniform mat4 Inv, Fwd; uniform vec3 Sun, Col; uniform vec4 Par; uniform vec2 Px; uniform int View; uniform float Gam; in vec2 uv; out vec4 o;
vec3 at(vec2 p, float d) { vec4 q = Inv * vec4(p * 2. - 1., 1., 1.); return normalize(q.xyz / q.w) * d; }
void main() {
    vec4 src = texture(Src, uv); vec3 c = src.rgb; float d = texture(Dist, uv).r;
    if (d < 9e4 && Par.x > .001) {
        vec3 P = at(uv, d); vec2 X = vec2(Px.x, 0), Y = vec2(0, Px.y); float r = texture(Dist, uv + X).r, l = texture(Dist, uv - X).r, u = texture(Dist, uv + Y).r, b = texture(Dist, uv - Y).r;
        vec3 dx = abs(r - d) < abs(l - d) ? at(uv + X, r) - P : P - at(uv - X, l), dy = abs(u - d) < abs(b - d) ? at(uv + Y, u) - P : P - at(uv - Y, b); vec3 N = normalize(cross(dx, dy)); if (dot(N, P) > 0.) N = -N;
        if (View == 2) { o = vec4(N * .5 + .5, 1.); return; }
        vec3 L = light(P + N * .5); if (View == 1) { o = vec4(L, 1.); return; } float face = smoothstep(-.02, .28, dot(N, Sun)), lit = L.x * mix(face, 1., .12), k = L.z * Par.x;
        // на улице в тени — холоднее и темнее; на солнце — теплее; в помещении солнечное пятно ярко ложится на пол
        float sky = smoothstep(.72, 1., L.y); vec3 sh = mix(vec3(1), vec3(.50, .56, .69), sky * (1. - lit));
        // насколько игра притемнила место при таком свете неба (та же формула и ползунок яркости) — солнце это возвращает
        float f = L.y / (4. - 3. * L.y), m = 1. / max(mix(f, 1. - pow(1. - f, 4.), Gam), .14); vec3 sn = mix(vec3(1), (.25 + Col * .88) * min(m, 5.), lit); c *= mix(vec3(1), sh * sn, k);
    }
    // лучи посчитаны в половинном размере: берём соседей с тем же расстоянием
    vec2 hp = 1. / vec2(textureSize(Rays, 0)); vec3 s = vec3(0); float w = 1e-4, dd = min(d, 200.); for (int i = 0; i < 4; i++) { vec2 p = uv + hp * (vec2(i & 1, i >> 1) - .5); float q = min(texture(Dist, p).r, 200.), k = 1. / (.02 + abs(q - dd) / (.5 + dd * .1)); s += texture(Rays, p).rgb * k; w += k; } s /= w;
    if (View == 3) { o = vec4(s, 1.); return; }
    c = c + s * (1. - .8 * clamp(c, 0., 1.));
    c += texture(Glow, uv).rgb * .20 * Par.y * (1. - .5 * c);
    // плёнка: мягкие света, чуть плотнее тени, виньетка
    vec3 g = c * (1. + .10 * c); g = mix(g, g / (1. + max(g - .78, 0.) * .9), 1.); float lum = dot(g, vec3(.2126, .7152, .0722)); g = mix(vec3(lum), g, 1.05); g = mix(g, g * g * (3. - 2. * g), .16); vec2 v = uv - .5; g *= 1. - dot(v, v) * .30; c = mix(c, g, clamp(Par.z, 0., 1.));
    float n = fract(52.9829189 * fract(dot(gl_FragCoord.xy, vec2(.06711056, .00583715)))); o = vec4(c + (n - .5) / 255., src.a);
}
