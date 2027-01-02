#version 150
// лучи: шаги вдоль взгляда, на каждом — светит ли сюда солнце
#include volume
uniform sampler2D Dist; uniform mat4 Inv; uniform vec3 Sun, Col, Par, Cam; uniform int Steps; uniform float Time; in vec2 uv; out vec4 o;
float h3(vec3 p) { p = fract(p * vec3(.1031, .1030, .0973)); p += dot(p, p.yxz + 33.33); return fract((p.x + p.y) * p.z); }
float noise(vec3 p) { vec3 i = floor(p), f = fract(p); f = f * f * (3. - 2. * f); return mix(mix(mix(h3(i), h3(i + vec3(1, 0, 0)), f.x), mix(h3(i + vec3(0, 1, 0)), h3(i + vec3(1, 1, 0)), f.x), f.y), mix(mix(h3(i + vec3(0, 0, 1)), h3(i + vec3(1, 0, 1)), f.x), mix(h3(i + vec3(0, 1, 1)), h3(i + vec3(1, 1, 1)), f.x), f.y), f.z); }
void main() {
    if (Par.x <= .001) { o = vec4(0); return; }
    vec4 q = Inv * vec4(uv * 2. - 1., 1., 1.); vec3 dir = normalize(q.xyz / q.w); float d0 = texture(Dist, uv).r, far = min(d0, Size.x * .5 - 4.), c = dot(dir, Sun), j = fract(52.9829189 * fract(dot(gl_FragCoord.xy, vec2(.06711056, .00583715))));
    float hg = (1. - .6 * .6) / pow(1. + .6 * .6 - 2. * .6 * c, 1.5) * .25, out_ = .06 + 1.1 * hg + .8 * pow(max(c, 0.), 20.), ins = .55 + .9 * hg;   // к солнцу ярче
    vec3 s = vec3(0); float tau = 0., pt = 0.;
    for (int i = 0; i < Steps; i++) {
        float k = (float(i) + j) / float(Steps), t = far * k * (.35 + .65 * k), dt = far * (.35 + 1.3 * k) / float(Steps); vec3 p = dir * t, l = light(p); float in_ = 1. - l.y;     // in_ — в помещении: пыль плотнее
        float q_ = smoothstep(.12, .6, in_), dens = mix(.0032, .15, q_) * (1. + Par.y), ph = mix(out_, ins, q_); if (l.x > .02) { float n = noise((p + Cam) * .45 + vec3(Time * .05, Time * -.03, Time * .04)); dens *= .55 + .9 * n; }
        tau += dens * dt * mix(.25, .6, q_); s += ph * l.x * l.z * dens * dt * exp(-tau);
    }
    s *= Col * Par.x * (d0 > 9e4 ? .9 : 1.35); o = vec4(s * vec3(1.06, 1., .90) / (1. + .55 * s), 1.);
}
