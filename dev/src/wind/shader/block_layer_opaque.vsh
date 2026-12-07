#version 330 core

#import <sodium:include/fog.glsl>
#import <sodium:include/chunk_vertex.glsl>
#import <sodium:include/chunk_matrices.glsl>
#import <sodium:include/chunk_material.glsl>

out vec4 v_Color;
out vec2 v_TexCoord;

out float v_MaterialMipBias;
#ifdef USE_FRAGMENT_DISCARD
out float v_MaterialAlphaCutoff;
#endif

#ifdef USE_FOG
out float v_FragDistance;
#endif

uniform int u_FogShape;
uniform vec3 u_RegionOffset;

uniform sampler2D u_LightTex; // The light map texture sampler

vec4 _sample_lightmap(sampler2D lightMap, ivec2 uv) {
    return texture(lightMap, clamp(uv / 256.0, vec2(0.5 / 16.0), vec2(15.5 / 16.0)));
}

uvec3 _get_relative_chunk_coord(uint pos) {
    // Packing scheme is defined by LocalSectionIndex
    return uvec3(pos) >> uvec3(5u, 0u, 2u) & uvec3(7u, 3u, 7u);
}

vec3 _get_draw_translation(uint pos) {
    return _get_relative_chunk_coord(pos) * vec3(16.0);
}


// --- Сталкер: ветер для листвы и травы stalflora ---
// Деревья узнаются по текстуре: прямоугольники спрайтов передаёт мод stalwind.
uniform vec4 u_StalWind;      // x: время (с), y: сила ветра, z: число спрайтов
uniform vec4 u_StalSpr[16];   // u0, v0, u1, v1 спрайта в атласе блоков
uniform float u_StalSprT[16]; // 0 листва, 1 трава, 2 низ высокой травы, 3 верх высокой травы


// Деревья stalflora помечены альфой вершины: 160 + изгиб(0..14)*6 + листва(0..5)
vec3 _stal_tree(vec3 lp, inout vec4 color) {
    float am = floor(color.a * 255.0 + 0.5);
    if (am < 160.0 || am > 250.0) return vec3(-1.0);
    color.a = 1.0;
    float s = u_StalWind.y;
    if (s <= 0.0) return vec3(0.0);
    float idx = am - 160.0;
    float bq = floor(idx / 6.0);
    float bend = bq / 14.0;
    float flut = (idx - bq * 6.0) / 5.0;
    float t = u_StalWind.x;
    const float K = 6.28318530718 / 128.0;
    const float KY = 6.28318530718 / 64.0;
    float gust = 0.55 + 0.45 * sin(t * 0.37 - lp.x * K * 3.0 - lp.z * K * 1.0);
    float sway = sin(t * 1.15 + lp.x * K * 7.0 + lp.z * K * 5.0) * 0.6
               + sin(t * 2.30 + lp.x * K * 11.0 - lp.z * K * 9.0) * 0.25 + 0.3;
    vec3 d = vec3(0.94, 0.0, 0.34) * (sway * gust * bend * 0.45 * s);
    float a = t * 5.3 + lp.x * K * 96.0 + lp.y * KY * 40.0 + lp.z * K * 80.0;
    float b = t * 4.1 + lp.x * K * 72.0 - lp.y * KY * 56.0 + lp.z * K * 104.0;
    float e = t * 6.7 + lp.x * K * 64.0 + lp.y * KY * 24.0 + lp.z * K * 120.0;
    d += vec3(sin(a), sin(e) * 0.6, sin(b)) * (flut * 0.05 * (0.6 + 0.4 * s) * (0.5 + 0.7 * gust));
    return d;
}

vec3 _stal_wind(vec3 lp, vec2 uv) {
    float s = u_StalWind.y;
    int n = int(u_StalWind.z);
    if (s <= 0.0 || n <= 0) return vec3(0.0);
    int hit = -1;
    vec4 r = vec4(0.0);
    for (int i = 0; i < 16; i++) {
        if (i >= n) break;
        vec4 q = u_StalSpr[i];
        if (uv.x >= q.x && uv.x <= q.z && uv.y >= q.y && uv.y <= q.w) { hit = i; r = q; break; }
    }
    if (hit < 0) return vec3(0.0);
    float type = u_StalSprT[hit];
    float t = u_StalWind.x;
    // целое число волн на регион (128x64x128) — без швов на стыках регионов
    const float K = 6.28318530718 / 128.0;
    const float KY = 6.28318530718 / 64.0;
    vec3 dir = vec3(0.94, 0.0, 0.34);
    float gust = 0.5 + 0.5 * sin(t * 0.45 - lp.x * K * 3.0 - lp.z * K * 1.0);
    gust *= gust;
    float sway = sin(t * 1.3 + lp.x * K * 9.0 + lp.z * K * 7.0) * 0.55
               + sin(t * 2.6 + lp.x * K * 13.0 - lp.z * K * 11.0) * 0.2 + 0.35;
    float a = t * 5.3 + lp.x * K * 96.0 + lp.y * KY * 40.0 + lp.z * K * 80.0;
    float b = t * 4.1 + lp.x * K * 72.0 - lp.y * KY * 56.0 + lp.z * K * 104.0;
    float e = t * 6.7 + lp.x * K * 64.0 + lp.y * KY * 24.0 + lp.z * K * 120.0;
    vec3 flutter = vec3(sin(a), sin(e) * 0.6, sin(b));
    if (type < 0.5) return vec3(0.0); // листва деревьев — через метки в моделях
    if (false) {
        // листва: крона покачивается целиком и мелко дрожит
        return dir * (sway * (0.35 + gust) * 0.09 * s) + flutter * (0.04 * (0.6 + 0.4 * s) * (0.6 + gust));
    }
    // трава: двигается только верх, низ стоит на месте
    float vf = clamp((uv.y - r.y) / max(r.w - r.y, 1e-6), 0.0, 1.0);
    float w = 1.0 - vf;
    if (type > 2.5) w = 0.5 + 0.5 * w; else if (type > 1.5) w = 0.5 * w;
    w *= w;
    return (dir * (sway * (0.4 + gust) * 0.22 * s) + flutter * (0.05 * s)) * w;
}

void main() {
    _vert_init();

    // Transform the chunk-local vertex position into world model space
    vec3 translation = u_RegionOffset + _get_draw_translation(_draw_id);
    vec3 position = _vert_position + translation;
    vec3 _lp = _vert_position + _get_draw_translation(_draw_id);
    vec3 _td = _stal_tree(_lp, _vert_color);
    position += (_td.x == -1.0 && _td.y == -1.0) ? _stal_wind(_lp, _vert_tex_diffuse_coord) : _td;

#ifdef USE_FOG
    v_FragDistance = getFragDistance(u_FogShape, position);
#endif

    // Transform the vertex position into model-view-projection space
    gl_Position = u_ProjectionMatrix * u_ModelViewMatrix * vec4(position, 1.0);

    // Add the light color to the vertex color, and pass the texture coordinates to the fragment shader
    v_Color = _vert_color * _sample_lightmap(u_LightTex, _vert_tex_light_coord);
    v_TexCoord = _vert_tex_diffuse_coord;

    v_MaterialMipBias = _material_mip_bias(_material_params);
#ifdef USE_FRAGMENT_DISCARD
    v_MaterialAlphaCutoff = _material_alpha_cutoff(_material_params);
#endif
}
