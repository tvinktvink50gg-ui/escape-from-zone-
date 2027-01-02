package ru.tvink.stalgraf;

import org.lwjgl.opengl.GL20;

import java.nio.charset.StandardCharsets;
import java.util.*;
import java.util.function.Function;

/** Правка шейдера мира Embeddium. Не узнали текст или видеокарта не приняла — остаётся прежний, игра работает как раньше. */
public final class Patch {
    public static volatile boolean vert, frag; private static final Map<String, String> SRC = new HashMap<>();
    public static String text(String n) { return SRC.computeIfAbsent(n, k -> { try (var in = Patch.class.getResourceAsStream("/assets/stalgraf/shaders/" + k)) { return new String(in.readAllBytes(), StandardCharsets.UTF_8); } catch (Exception e) { throw new RuntimeException(e); } }); }
    public static boolean live() { return vert && frag; }
    /** parse — разбор вставок #import самим Embeddium */
    public static String apply(String path, String s, Function<String, String> parse) {
        boolean v = path.endsWith("block_layer_opaque.vsh"), f = path.endsWith("block_layer_opaque.fsh"); if (!v && !f) return s;
        try { String o = v ? vertex(s) : fragment(s); boolean ok = o != null && check(v, o, parse); if (v) vert = ok; else frag = ok; Uniforms.forget(); StalGraf.LOG.info("Картинка Зоны: шейдер мира {} — {}", v ? "vsh" : "fsh", ok ? "готов" : "оставлен прежний"); return ok ? o : s; }
        catch (Throwable t) { StalGraf.LOG.error("Картинка Зоны: шейдер", t); if (v) vert = false; else frag = false; return s; }
    }
    private static String swap(String s, String a, String b) { int i = s.indexOf(a); if (i < 0) throw new IllegalStateException("нет строки: " + a); return s.substring(0, i) + b + s.substring(i + a.length()); }
    private static String vertex(String s) {
        s = swap(s, "void main() {", text("noise.glsl") + text("air.glsl") + VERT + "\nvoid main() {"); int m = s.indexOf("void main() {"); String h = s.substring(0, m), b = s.substring(m); b = swap(b, "_vert_init();", "_vert_init();\n    sg_vert();"); b = swap(b, "gl_Position =", "sg_Pos = position; sg_air();\n    gl_Position ="); return h + b;
    }
    private static String fragment(String s) {
        s = swap(s, "void main() {", text("noise.glsl") + text("air.glsl") + text("world.glsl") + "\nvoid main() {"); int m = s.lastIndexOf("void main() {"); String h = s.substring(0, m), b = s.substring(m);
        b = swap(b, "texture(u_BlockTex, v_TexCoord, v_MaterialMipBias)", "sg_base(v_TexCoord, v_MaterialMipBias)"); b = swap(b, "v_FragDistance, u_FogColor, u_FogStart, u_FogEnd);", "(sg_On.x > 0.5 ? -1.0e9 : v_FragDistance), u_FogColor, u_FogStart, u_FogEnd);\n    fragColor = sg_final(fragColor, v_FragDistance);"); return h + b;
    }
    private static boolean check(boolean v, String s, Function<String, String> parse) {
        String t = parse.apply(s); int nl = t.indexOf('\n') + 1;
        for (String d : v ? new String[]{""} : new String[]{"", "#define USE_FRAGMENT_DISCARD\n"}) {
            String q = t.substring(0, nl) + "#define USE_FOG\n#define USE_FOG_SMOOTH\n#define USE_VERTEX_COMPRESSION\n#define VERT_POS_SCALE 0.00048828125\n#define VERT_POS_OFFSET -8.0\n#define VERT_TEX_SCALE 0.000030517578125\n" + d + t.substring(nl);
            int id = GL20.glCreateShader(v ? GL20.GL_VERTEX_SHADER : GL20.GL_FRAGMENT_SHADER); GL20.glShaderSource(id, q); GL20.glCompileShader(id); boolean ok = GL20.glGetShaderi(id, GL20.GL_COMPILE_STATUS) == 1; String log = GL20.glGetShaderInfoLog(id); GL20.glDeleteShader(id); if (!ok) { StalGraf.LOG.error("Картинка Зоны: видеокарта не приняла шейдер\n{}", log); return false; }
        }
        return true;
    }
    private static final String VERT = """
        out vec3 sg_Pos;
        out vec2 sg_Light;
        flat out uint sg_Mat;
        out vec4 sg_W0;
        out vec4 sg_W1;
        out vec3 sg_N;
        out vec4 sg_Fg;
        out vec2 sg_Nz;
        void sg_vert() {
            sg_Mat = _material_params; sg_W0 = vec4(0.0); sg_W1 = vec4(0.0); sg_N = vec3(0.0, 1.0, 0.0);
            if ((_material_params & 8u) != 0u) {                     // земля: вместо координат картинки — доли материалов, в старших битах света — нормаль
                uvec2 q = uvec2(_vert_tex_diffuse_coord * 32768.0 + 0.5); sg_W0 = vec4(q.x & 15u, (q.x >> 4u) & 15u, (q.x >> 8u) & 15u, (q.x >> 12u) & 15u) / 15.0; sg_W1 = vec4(q.y & 15u, (q.y >> 4u) & 15u, (q.y >> 8u) & 15u, (q.y >> 12u) & 15u) / 15.0;
                ivec2 l = _vert_tex_light_coord; vec2 n = (vec2((l >> 8) & ivec2(255)) - 127.0) / 127.0; _vert_tex_light_coord = l & ivec2(255); sg_N = vec3(n.x, sqrt(max(0.0, 1.0 - dot(n, n))), n.y); _vert_tex_diffuse_coord = vec2(-1.0); _vert_color.a = 1.0;
            }
            sg_Light = clamp(vec2(_vert_tex_light_coord) / 240.0, 0.0, 1.0);
        }
        void sg_air() {
            float l = length(sg_Pos); sg_Fg = vec4(sg_sky(normalize(vec3(sg_Pos.x, max(sg_Pos.y, 0.0) * 0.5, sg_Pos.z) + vec3(1e-4, 0.0, 0.0))), sg_fogAt(l, sg_Pos.y));
            sg_Nz = vec2(0.5); if ((sg_Mat & 8u) != 0u) { vec2 p = sg_Pos.xz + sg_Cam.xz; sg_Nz = vec2(sg_fbm(p * 0.045), sg_fbm(p * 0.21 + 17.0)); }
        }
        """;
}
