#version 150
#moj_import <fog.glsl>
// люди, снаряжение и руки: кости считает видеокарта
in vec3 Position; in vec2 UV0; in vec3 Normal; in vec4 Bone; in vec4 Weight; in vec3 Delta;
uniform sampler2D Sampler1; uniform sampler2D Sampler2;
uniform mat4 ModelViewMat; uniform mat4 ProjMat; uniform mat3 IViewRotMat; uniform int FogShape;
uniform mat4 Pose; uniform mat3 NormalPose; uniform vec4 Bones[96]; uniform vec4 Joint[6]; uniform vec4 Bend[6]; uniform vec4 Deltas; uniform vec4 Spot; uniform vec4 Mode;
out float vertexDistance; out vec4 lightMapColor; out vec4 overlayColor; out vec2 texCoord0; out vec3 vNormal; out vec3 vPos;

float ss(float a, float b, float x) { float t = clamp((x - a) / (b - a), 0.0, 1.0); return t * t * (3.0 - 2.0 * t); }
void main() {
    int b0 = int(Bone.x + 0.5); vec3 src = Position + Delta * (Mode.x > 0.5 ? 0.0 : b0 == 2 ? Deltas.x : b0 == 3 ? Deltas.y : Deltas.z);
    if (Mode.y > 0.5 && src.y < 1e5) { // борода и нос — внутрь маски
        float up = -(src.y + 0.0219) / 0.003086, fw = -(src.z + 0.0125) / 0.003086, pull = 0.17 * ss(9.5, 6.5, up) * ss(-3.5, -1.0, up) * ss(0.0, 4.0, fw);
        if (Mode.y > 1.5) pull = max(pull, 0.10 * ss(17.5, 15.5, up) * ss(-3.5, -1.0, up) * ss(0.0, 4.0, fw)); src.xz *= 1.0 - pull;
    }
    vec3 P = vec3(0.0), N = vec3(0.0);
    for (int i = 0; i < 4; i++) {
        float w = Weight[i]; if (w < 0.002) continue; int k = int(Bone[i] + 0.5); vec3 p = src, n = Normal;
        if (Mode.x < 0.5 && k < 6) { // локоть и колено гнутся плавно
            p -= Joint[k].xyz; float be = Bend[k].x;
            if (abs(be) > 0.001) { float q = be * clamp((p.y - Joint[k].w + Bend[k].y) / (2.0 * Bend[k].y), 0.0, 1.0), c = cos(q), s = sin(q), y = p.y - Joint[k].w; p = vec3(p.x, Joint[k].w + y * c - p.z * s, y * s + p.z * c); n = vec3(n.x, n.y * c - n.z * s, n.y * s + n.z * c); }
        }
        vec4 h = vec4(p, 1.0), r0 = Bones[k * 3], r1 = Bones[k * 3 + 1], r2 = Bones[k * 3 + 2]; P += w * vec3(dot(r0, h), dot(r1, h), dot(r2, h)); N += w * vec3(dot(r0.xyz, n), dot(r1.xyz, n), dot(r2.xyz, n));
    }
    vec4 v = Pose * vec4(P, 1.0); gl_Position = ProjMat * ModelViewMat * v; vPos = v.xyz; vNormal = NormalPose * N;
    vertexDistance = fog_distance(ModelViewMat, IViewRotMat * v.xyz, FogShape);
    lightMapColor = texelFetch(Sampler2, ivec2(Spot.xy) / 16, 0); overlayColor = texelFetch(Sampler1, ivec2(Spot.zw), 0); texCoord0 = UV0;
}
