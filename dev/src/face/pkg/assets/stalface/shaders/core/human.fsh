#version 150
#moj_import <fog.glsl>
uniform sampler2D Sampler0; uniform sampler2D Sampler3; uniform vec4 ColorModulator; uniform float FogStart; uniform float FogEnd; uniform vec4 FogColor;
uniform vec3 Light0_Direction; uniform vec3 Light1_Direction; uniform vec4 Tint; uniform vec4 Detail; // Detail: рельеф, повторов на картинку, блеск, 0 кожа / 1 ткань
in float vertexDistance; in vec4 lightMapColor; in vec4 overlayColor; in vec2 texCoord0; in vec3 vNormal; in vec3 vPos; in float vCut;
out vec4 fragColor;
void main() {
    if (vCut < 0.0) discard;
    vec4 color = texture(Sampler0, texCoord0); if (color.a < 0.1) discard;
    vec3 N = normalize(vNormal), V = -normalize(vPos); float gloss = Detail.z;
    if (Detail.x > 0.0) { // поры и нити: высота из повторяющейся картинки качает нормаль
        vec2 uv = texCoord0 * Detail.y; vec4 t = texture(Sampler3, uv); float h = Detail.w > 0.5 ? t.g : t.r, lod = length(fwidth(uv)) * 512.0, k = Detail.x * clamp(1.6 - lod * 0.45, 0.0, 1.0);
        if (k > 0.0) {
            vec3 dx = dFdx(vPos), dy = dFdy(vPos), r1 = cross(dy, N), r2 = cross(N, dx); float det = dot(dx, r1); vec3 g = sign(det) * (dFdx(h) * r1 + dFdy(h) * r2);
            vec3 b = abs(det) * N - k * 0.0016 * g; float l = length(b); if (l > 1e-12) N = b / l; color.rgb *= 1.0 + (h - (Detail.w > 0.5 ? 0.55 : 0.62)) * 0.30 * k;
        }
    }
    float a = max(0.0, dot(Light0_Direction, N)), c = max(0.0, dot(Light1_Direction, N)); vec3 light = vec3(min(1.0, (a + c) * 0.6 + 0.4));
    if (Detail.w < 0.5 && gloss > 0.0) { vec3 soft = clamp(vec3((dot(Light0_Direction, N) + 0.35) / 1.35, (dot(Light0_Direction, N) + 0.12) / 1.12, dot(Light0_Direction, N)), 0.0, 1.0) + clamp(vec3((dot(Light1_Direction, N) + 0.35) / 1.35, (dot(Light1_Direction, N) + 0.12) / 1.12, dot(Light1_Direction, N)), 0.0, 1.0); light = mix(light, min(vec3(1.0), soft * 0.6 + 0.4), 0.55); } // свет чуть проходит сквозь кожу
    float spec = pow(max(dot(N, normalize(Light0_Direction + V)), 0.0), 22.0) + 0.6 * pow(max(dot(N, normalize(Light1_Direction + V)), 0.0), 22.0), rim = pow(1.0 - max(dot(N, V), 0.0), 4.0);
    color *= vec4(light, 1.0) * Tint * ColorModulator; color.rgb += (spec + rim * 0.35) * gloss;
    color.rgb = mix(overlayColor.rgb, color.rgb, overlayColor.a); color *= lightMapColor;
    fragColor = linear_fog(color, vertexDistance, FogStart, FogEnd, FogColor);
}
