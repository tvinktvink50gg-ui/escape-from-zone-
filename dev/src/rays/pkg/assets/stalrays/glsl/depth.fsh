#version 150
// расстояние от глаза до точки, блоки; небо — 100000
uniform sampler2D Depth; uniform mat4 Inv; in vec2 uv; out vec4 o;
void main() { float d = texture(Depth, uv).r; if (d >= .9999999) { o = vec4(1e5); return; } vec4 p = Inv * vec4(vec3(uv, d) * 2. - 1., 1.), n = Inv * vec4(uv * 2. - 1., -1., 1.); o = vec4(length(p.xyz / p.w)); }
