#version 150
uniform sampler2D Src; in vec2 uv; out vec4 o;
void main() { vec2 p = 1. / vec2(textureSize(Src, 0)); vec3 c = (texture(Src, uv + p * vec2(-1, -1)).rgb + texture(Src, uv + p * vec2(1, -1)).rgb + texture(Src, uv + p * vec2(-1, 1)).rgb + texture(Src, uv + p).rgb) * .25; float m = max(c.r, max(c.g, c.b)); o = vec4(c * smoothstep(.84, 1., m), 1.); }
