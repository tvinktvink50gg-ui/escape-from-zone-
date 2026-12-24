#version 150
#moj_import <fog.glsl>
// люди, снаряжение и руки: кости считает видеокарта
in vec3 Position; in vec2 UV0; in vec3 Normal; in vec4 Bone; in vec4 Weight; in vec3 Delta;
uniform sampler2D Sampler1; uniform sampler2D Sampler2;
uniform mat4 ModelViewMat; uniform mat4 ProjMat; uniform mat3 IViewRotMat; uniform int FogShape;
// Joint: начало кости, место сгиба; Bend: рука — локоть, ширина, скрутка предплечья, скрутка плеча; нога — колено, ширина, стопа, носок; торс — где поясница. Кость 6 — таз
uniform mat4 Pose; uniform mat3 NormalPose; uniform vec4 Bones[96]; uniform vec4 Joint[6]; uniform vec4 Bend[6]; uniform vec4 Deltas; uniform vec4 Spot; uniform vec4 Mode;
// своё тело от первого лица. Near: растяжение у глаз и расстояния, где оно сходит на нет (угол зрения рук и мира разный); Cut: где кончается плечо тела, правое и левое; Tail: рука перед камерой рисуется дальше этого места
uniform vec4 Near; uniform vec4 Cut; uniform vec4 Tail;
out float vCut;
out float vertexDistance; out vec4 lightMapColor; out vec4 overlayColor; out vec2 texCoord0; out vec3 vNormal; out vec3 vPos;
const float U = 0.0625;

float ss(float a, float b, float x) { float t = clamp((x - a) / (b - a), 0.0, 1.0); return t * t * (3.0 - 2.0 * t); }
void turnX(inout vec3 p, inout vec3 n, float a, float y0, float z0) { float c = cos(a), s = sin(a), y = p.y - y0, z = p.z - z0; p = vec3(p.x, y0 + y * c - z * s, z0 + y * s + z * c); n = vec3(n.x, n.y * c - n.z * s, n.y * s + n.z * c); }
void turnY(inout vec3 p, inout vec3 n, float a) { float c = cos(a), s = sin(a); p = vec3(p.x * c + p.z * s, p.y, -p.x * s + p.z * c); n = vec3(n.x * c + n.z * s, n.y, -n.x * s + n.z * c); }
void main() {
    int b0 = int(Bone.x + 0.5); vec3 src = Position + Delta * (Mode.x > 0.5 ? 0.0 : b0 == 2 ? Deltas.x : b0 == 3 ? Deltas.y : Deltas.z); bool man = Mode.z > 0.5;
    if (Mode.y > 0.5 && src.y < 1e5) { // борода и нос — внутрь маски
        float up = -(src.y + 0.0219) / 0.003086, fw = -(src.z + 0.0125) / 0.003086, pull = 0.17 * ss(9.5, 6.5, up) * ss(-3.5, -1.0, up) * ss(0.0, 4.0, fw);
        if (Mode.y > 1.5) pull = max(pull, 0.10 * ss(17.5, 15.5, up) * ss(-3.5, -1.0, up) * ss(0.0, 4.0, fw)); src.xz *= 1.0 - pull;
    }
    vec3 P = vec3(0.0), N = vec3(0.0);
    for (int i = 0; i < 4; i++) {
        float w = Weight[i]; if (w < 0.002) continue; int k = int(Bone[i] + 0.5); vec3 p = src, n = Normal; vec4 r0 = Bones[k * 3], r1 = Bones[k * 3 + 1], r2 = Bones[k * 3 + 2];
        if (man && k < 6) {
            p -= Joint[k].xyz; float y = p.y;
            if (k == 1) { float t = ss(Joint[1].w, Bend[1].y, y); if (t > 0.0) { r0 = mix(r0, Bones[18], t); r1 = mix(r1, Bones[19], t); r2 = mix(r2, Bones[20], t); } }
            if (k == 2 || k == 3) { float a = Bend[k].z * ss(5.2 * U, 9.6 * U, y) - Bend[k].w * (1.0 - ss(-0.5 * U, 4.6 * U, y)); if (abs(a) > 0.001) turnY(p, n, a); }
            if (k > 3) { // носок, потом голеностоп
                float t = Bend[k].w * (1.0 - ss(-2.6 * U, -1.5 * U, p.z)) * ss(12.6 * U, 13.4 * U, y); if (t > 0.001) turnX(p, n, -t, 14.3 * U, -1.9 * U);
                float a = Bend[k].z * ss(12.2 * U, 13.5 * U, y); if (abs(a) > 0.001) turnX(p, n, a, 13.15 * U, 0.25 * U);
            }
            float be = Bend[k].x; if (k > 1 && abs(be) > 0.001) { float t = clamp((y - Joint[k].w + Bend[k].y) / (2.0 * Bend[k].y), 0.0, 1.0); if (t > 0.0) turnX(p, n, be * t, Joint[k].w, 0.0); } // локоть и колено гнутся плавно
        }
        vec4 h = vec4(p, 1.0); P += w * vec3(dot(r0, h), dot(r1, h), dot(r2, h)); N += w * vec3(dot(r0.xyz, n), dot(r1.xyz, n), dot(r2.xyz, n));
    }
    vCut = 1.0; if (Mode.x > 0.5) vCut = dot(Position, Tail.xyz) - Tail.w; else if (b0 == 2) vCut = Cut.x - src.y; else if (b0 == 3) vCut = Cut.y - src.y;
    vec4 v = Pose * vec4(P, 1.0); if (Near.x != 1.0) v.xy *= mix(Near.x, Near.w, ss(Near.y, Near.z, length(v.xyz))); gl_Position = ProjMat * ModelViewMat * v; vPos = v.xyz; vNormal = NormalPose * N;
    vertexDistance = fog_distance(ModelViewMat, IViewRotMat * v.xyz, FogShape);
    lightMapColor = texelFetch(Sampler2, ivec2(Spot.xy) / 16, 0); overlayColor = texelFetch(Sampler1, ivec2(Spot.zw), 0); texCoord0 = UV0;
}
