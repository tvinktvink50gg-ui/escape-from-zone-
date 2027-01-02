#version 150
// сглаживание с учётом расстояния: луч не затекает на передний план
uniform sampler2D Src, Dist; uniform vec2 Dir; in vec2 uv; out vec4 o;
void main() { float d0 = min(texture(Dist, uv).r, 200.), w = 0.; vec3 s = vec3(0); for (int i = -5; i <= 5; i++) { vec2 p = uv + Dir * float(i); float d = min(texture(Dist, p).r, 200.), k = exp(-float(i * i) / 11.) * exp(-abs(d - d0) / (.35 + d0 * .07)); s += texture(Src, p).rgb * k; w += k; } o = vec4(s / w, 1.); }
