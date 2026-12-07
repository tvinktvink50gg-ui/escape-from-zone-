#version 150

uniform sampler2D Sampler0;   // копия экрана до пузыря
uniform vec2 ScreenSize;
uniform float GameTime;

in vec3 viewPos;
in vec3 viewNormal;
in vec3 objNormal;

out vec4 fragColor;

// дешёвый плавный 3D-шум
float hash(vec3 p) { p = fract(p * 0.3183099 + 0.1); p *= 17.0; return fract(p.x * p.y * p.z * (p.x + p.y + p.z)); }
float noise(vec3 x) {
    vec3 i = floor(x), f = fract(x); f = f * f * (3.0 - 2.0 * f);
    return mix(mix(mix(hash(i), hash(i + vec3(1,0,0)), f.x), mix(hash(i + vec3(0,1,0)), hash(i + vec3(1,1,0)), f.x), f.y),
               mix(mix(hash(i + vec3(0,0,1)), hash(i + vec3(1,0,1)), f.x), mix(hash(i + vec3(0,1,1)), hash(i + vec3(1,1,1)), f.x), f.y), f.z);
}

void main() {
    vec2 uv = gl_FragCoord.xy / ScreenSize;
    vec3 N = normalize(viewNormal);
    vec3 V = normalize(-viewPos);
    float ndv = clamp(dot(N, V), 0.0, 1.0);
    float edge = 1.0 - ndv;                         // 0 — центр, 1 — контур

    // профиль силы: ноль в центре и на самом контуре, максимум ближе к краю — без швов
    float prof = smoothstep(0.0, 0.55, edge) * (1.0 - smoothstep(0.82, 1.0, edge));

    // рябь «горячего воздуха»: шум по нормали объекта, завязан на время
    float t = GameTime * 1200.0;                    // GameTime — доля суток, *1200 = секунды
    vec3 q = objNormal * 3.0 + vec3(0.0, t * 0.35, t * 0.2);
    vec2 ripple = vec2(noise(q) - 0.5, noise(q + 7.31) - 0.5);

    // смещение экранных UV вдоль нормали; ближе к камере — сильнее, но аккуратно
    float dist = max(length(viewPos), 0.5);
    float k = clamp(2.5 / dist, 0.25, 1.4);
    vec2 off = (N.xy * 0.045 * prof + ripple * 0.012 * (0.3 + prof)) * k;
    vec2 suv = clamp(uv - off, vec2(0.001), vec2(0.999));

    // хроматическая аберрация 1–2 px только у ободка
    vec2 ca = normalize(N.xy + 1e-5) * (1.5 * pow(edge, 3.0)) / ScreenSize;
    vec3 col;
    col.r = texture(Sampler0, clamp(suv + ca, 0.001, 0.999)).r;
    col.g = texture(Sampler0, suv).g;
    col.b = texture(Sampler0, clamp(suv - ca, 0.001, 0.999)).b;

    // еле заметный блик по ободку и слабый переливчатый отлив
    float rim = pow(edge, 5.0);
    vec3 irid = 0.5 + 0.5 * cos(6.2831 * (edge * 1.6 + t * 0.05 + vec3(0.0, 0.33, 0.67)));
    col += rim * (0.12 + 0.06 * irid);
    fragColor = vec4(col, 1.0);
}
