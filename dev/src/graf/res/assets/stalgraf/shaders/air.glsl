// воздух: цвета горизонта и зенита считает процессор (Air.java: Рэлей + Ми вдоль пяти лучей), здесь только смешение — дёшево для любой видеокарты
uniform vec4 sg_Sun;    // куда солнце (или луна), сила прямого света 0…1
uniform vec3 sg_SunC;   // цвет сияния вокруг солнца
uniform vec3 sg_H0;     // горизонт от солнца
uniform vec3 sg_H1;     // горизонт к солнцу
uniform vec3 sg_Z;      // зенит
uniform vec4 sg_Fog;    // конец видимости, густота, туман у земли, высота земли от камеры
vec3 sg_sky(vec3 d) {
    float m = max(dot(d, sg_Sun.xyz), 0.0); vec2 a = normalize(d.xz + vec2(1e-5)), b = normalize(sg_Sun.xz + vec2(1e-5));
    float k = 0.5 + 0.5 * dot(a, b); k *= k; float u = clamp(d.y, 0.0, 1.0); vec3 c = mix(mix(sg_H0, sg_H1, k), sg_Z, 1.0 - pow(1.0 - u, 3.2));
    return c + sg_SunC * (0.30 * pow(m, 6.0) + 0.55 * pow(m, 48.0));
}
float sg_fogAt(float dist, float dy) {
    float x = dist / max(sg_Fog.x, 1.0), t = sg_Fog.y * pow(max(x, 0.0), 1.45);
    float h = sg_Fog.w, a = clamp((0.0 - h) / 10.0, -3.0, 8.0), b = clamp((dy - h) / 10.0, -3.0, 8.0), q = abs(a - b) < 0.05 ? exp(-a) : (exp(-min(a, b)) - exp(-max(a, b))) / abs(a - b);
    t += sg_Fog.z * min(q, 3.0) * dist / 70.0; return max(1.0 - exp(-t), smoothstep(0.86, 1.0, x));
}
