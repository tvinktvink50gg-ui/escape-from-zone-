#version 150
uniform sampler2D Src; uniform vec2 Dir; in vec2 uv; out vec4 o;
void main() { vec3 s = texture(Src, uv).rgb * .1964; s += (texture(Src, uv + Dir * 1.4118).rgb + texture(Src, uv - Dir * 1.4118).rgb) * .2969; s += (texture(Src, uv + Dir * 3.2941).rgb + texture(Src, uv - Dir * 3.2941).rgb) * .0945; s += (texture(Src, uv + Dir * 5.1765).rgb + texture(Src, uv - Dir * 5.1765).rgb) * .0104; o = vec4(s, 1.); }
